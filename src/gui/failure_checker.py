"""Background check of the sessions that did not close normally."""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Signal

from src.core.app_logging import PreviousSessionIncident, get_logger
from src.core.crash_diagnostics import find_failed_sessions


class FailureChecker(QObject):
    """Read the log and the Windows events outside the GUI thread.

    A daemon thread is used, as in ``ProjectStatusChecker``, so closing the application
    never waits for a slow Windows query.
    """

    finished = Signal(object)

    def start(self, incidents: tuple[PreviousSessionIncident, ...]) -> None:
        threading.Thread(target=self._run, args=(incidents,), daemon=True).start()

    def _run(self, incidents: tuple[PreviousSessionIncident, ...]) -> None:
        try:
            self.finished.emit(find_failed_sessions(incidents))
        except RuntimeError:
            # The window was destroyed during the check.
            get_logger("diagnostics").info("Failure check ended after its window")
