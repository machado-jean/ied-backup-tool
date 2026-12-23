"""Worker that searches folders with an existing config.json."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from src.config.project_store import find_local_config_folders

PROGRESS_FOLDER_STEP = 500


class FolderSearchWorker(QObject):
    """Search outside the GUI thread because a whole disk takes time."""

    progress = Signal(int, int)
    finished = Signal(object)

    def __init__(self, roots: tuple[Path, ...]) -> None:
        super().__init__()
        self.roots = roots
        self.canceled = False

    def request_cancel(self) -> None:
        """Stop at the next folder; called directly while the worker is busy."""

        self.canceled = True

    def _on_folder(self, visited: int, found: int) -> bool:
        """Report progress and return whether the search must continue."""

        if visited % PROGRESS_FOLDER_STEP == 0:
            self.progress.emit(visited, found)
        return not self.canceled

    @Slot()
    def run(self) -> None:
        folders: tuple[Path, ...] = ()
        try:
            folders = find_local_config_folders(self.roots, on_folder=self._on_folder)
        finally:
            self.finished.emit(folders)
