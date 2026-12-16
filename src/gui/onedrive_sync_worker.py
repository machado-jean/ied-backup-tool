"""Worker-thread wait for OneDrive synchronization of batch files."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from src.core.onedrive_sync import SyncWaitResult, wait_for_sync


class OneDriveSyncWorker(QObject):
    """Wait outside the GUI thread until batch files are synced in OneDrive."""

    progress = Signal(int, int)
    finished = Signal(object)

    def __init__(
        self,
        *,
        paths: tuple[Path, ...],
        timeout_seconds: float | None,
        wait=wait_for_sync,
    ) -> None:
        super().__init__()
        self.paths = paths
        self.timeout_seconds = timeout_seconds
        self._wait = wait
        self._cancel_requested = False

    @Slot()
    def request_cancel(self) -> None:
        """Stop waiting at the next check; backups already written are kept."""

        self._cancel_requested = True

    @Slot()
    def run(self) -> None:
        """Poll the sync state and emit the final result."""

        try:
            result = self._wait(
                self.paths,
                timeout_seconds=self.timeout_seconds,
                is_canceled=lambda: self._cancel_requested,
                on_poll=self.progress.emit,
            )
        except Exception as exc:
            result = SyncWaitResult(synced=(), pending=self.paths, error=str(exc))
        self.finished.emit(result)
