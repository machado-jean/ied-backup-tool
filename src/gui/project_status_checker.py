"""Background status checks for the project list."""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Signal

from src.config.project_store import ProjectRecord
from src.core.app_logging import get_logger
from src.core.project_status import check_project_status


class ProjectStatusChecker(QObject):
    """Check projects one by one outside the GUI thread.

    A daemon thread is used instead of QThread because an unreachable network folder
    can block for a long time, and closing the application must not wait for it.
    """

    checked = Signal(object, object)
    finished = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.running = False
        self._next: tuple[ProjectRecord, ...] | None = None
        self._stop = threading.Event()
        self.finished.connect(self._on_finished)

    def start(self, projects: tuple[ProjectRecord, ...]) -> None:
        """Check the projects, replacing a check that is still running."""

        if self.running:
            self._next = projects
            self._stop.set()
            return
        if not projects:
            return
        self.running = True
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(projects, self._stop), daemon=True).start()

    def stop(self) -> None:
        """Skip the remaining projects."""

        self._next = None
        self._stop.set()

    def _run(self, projects: tuple[ProjectRecord, ...], stop: threading.Event) -> None:
        try:
            for project in projects:
                if stop.is_set():
                    break
                try:
                    status = check_project_status(
                        project_dir=project.project_dir,
                        atu_path=project.atu_path,
                        his_path=project.his_path,
                        project_type_keys=project.project_types,
                        software_versions=project.software_versions,
                    )
                except Exception:
                    get_logger("project_status").exception("Project status check failed")
                    continue
                if not stop.is_set():
                    self.checked.emit(project, status)
            self.finished.emit()
        except RuntimeError:
            # The window was destroyed while this thread was reading a folder.
            return

    def _on_finished(self) -> None:
        self.running = False
        projects, self._next = self._next, None
        if projects is not None:
            self.start(projects)
