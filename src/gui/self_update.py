"""Guide one executable update: download, swap, restart, and undo on failure."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from time import monotonic

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog, QWidget

from src.core.app_logging import app_data_dir, get_logger
from src.core.i18n import ui_text
from src.core.self_updater import (
    UpdateCanceledError,
    UpdateInstallError,
    download_update,
    new_token,
    ready_file,
    remove_leftovers,
    restore_executable,
    start_updated,
    stop_updated,
    swap_executable,
)
from src.core.update_checker import UpdateCheckResult

START_TIMEOUT_SECONDS = 90
POLL_MS = 200
CLEANUP_RETRY_MS = 2_000
CLEANUP_ATTEMPTS = 15
MEGABYTE = 1024 * 1024


class SelfUpdate(QObject):
    """Update the running executable while a modal dialog blocks other actions."""

    ended = Signal()
    _progress = Signal(int, int)
    _downloaded = Signal(object)
    _failed = Signal(str)
    _canceled = Signal()

    def __init__(self, parent: QWidget, result: UpdateCheckResult, language: str) -> None:
        super().__init__(parent)
        self.window = parent
        self.result = result
        self.language = language
        self.logger = get_logger("self_update")
        self.executable = Path(sys.executable).resolve()
        self.cancel_event = threading.Event()
        self.process = None
        self.token = new_token()
        self.deadline = 0.0
        self.dialog = QProgressDialog(parent)
        self.dialog.setWindowTitle(ui_text("update_title", language))
        self.dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.dialog.setCancelButtonText(ui_text("cancel", language))
        self.dialog.setMinimumWidth(420)
        self.dialog.setMinimumDuration(0)
        self.dialog.setAutoClose(False)
        self.dialog.setAutoReset(False)
        self.dialog.canceled.connect(self.cancel_event.set)
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_MS)
        self.timer.timeout.connect(self._check_started)
        self._progress.connect(self._show_progress)
        self._downloaded.connect(self._install)
        self._failed.connect(self._fail)
        self._canceled.connect(self._finish)

    def start(self) -> None:
        """Download in the background; the dialog stays responsive."""

        self.logger.info("Update started: latest=%s", self.result.latest_version)
        self._show_progress(0, self.result.asset_size)
        self.dialog.show()
        threading.Thread(target=self._download, daemon=True).start()

    def _download(self) -> None:
        try:
            path = download_update(
                self.result,
                self.executable,
                on_progress=self._progress.emit,
                is_canceled=self.cancel_event.is_set,
            )
        except UpdateCanceledError:
            self._canceled.emit()
        except Exception as exc:  # noqa: BLE001 - any failure falls back to the page
            self._failed.emit(str(exc))
        else:
            self._downloaded.emit(path)

    def _show_progress(self, received: int, total: int) -> None:
        if self.dialog.wasCanceled():
            return
        self.dialog.setMaximum(max(total, received, 1))
        self.dialog.setValue(received)
        self.dialog.setLabelText(
            ui_text("update_downloading", self.language).format(
                version=self.result.latest_version,
                received=f"{received / MEGABYTE:.0f}",
                total=f"{total / MEGABYTE:.0f}",
            )
        )

    def _install(self, download: Path) -> None:
        """Swap the files and start the new version."""

        if self.cancel_event.is_set():
            download.unlink(missing_ok=True)
            self._finish()
            return
        # From here on the swap either completes or is undone.
        self.dialog.setCancelButton(None)
        self.dialog.setMaximum(0)
        self.dialog.setLabelText(ui_text("update_restarting", self.language))
        self.dialog.show()
        QApplication.processEvents()
        try:
            swap_executable(self.executable, download)
        except UpdateInstallError as exc:
            self._fail(str(exc))
            return
        try:
            self.process = start_updated(self.executable, sys.argv[1:], self.token)
        except UpdateInstallError as exc:
            self._undo(str(exc))
            return
        self.deadline = monotonic() + START_TIMEOUT_SECONDS
        self.timer.start()

    def _check_started(self) -> None:
        """Quit after the new version confirms its start, or go back to this one."""

        marker = ready_file(app_data_dir(), self.token)
        if marker.exists():
            self.timer.stop()
            marker.unlink(missing_ok=True)
            self.logger.info("New version started; closing this one")
            self._quit_when_idle()
        elif self.process.poll() is not None:
            self._undo(f"new version exited: code={self.process.returncode}")
        elif monotonic() > self.deadline:
            self._undo("new version did not start in time")

    def _quit_when_idle(self) -> None:
        """Let running work finish before Qt destroys its thread."""

        if any(
            getattr(window, name, None) is not None
            for window in QApplication.topLevelWidgets()
            for name in ("backup_thread", "sync_thread", "preview_thread", "update_thread")
        ):
            QTimer.singleShot(POLL_MS, self._quit_when_idle)
            return
        QApplication.quit()

    def _undo(self, reason: str) -> None:
        self.timer.stop()
        if self.process is not None:
            stop_updated(self.process)
        try:
            restore_executable(self.executable)
        except UpdateInstallError as exc:
            reason = f"{reason}; restore failed: {exc}"
        self._fail(reason)

    def _fail(self, reason: str) -> None:
        """Explain that this version was kept and open the download page."""

        self.logger.warning("Update failed: %s", reason)
        self._finish()
        QMessageBox.warning(
            self.window,
            ui_text("update_title", self.language),
            ui_text("update_failed", self.language).format(error=reason),
        )
        QDesktopServices.openUrl(QUrl(self.result.release_page_url))

    def _finish(self) -> None:
        self.dialog.canceled.disconnect()
        self.dialog.close()
        self.dialog.deleteLater()
        self.ended.emit()


def schedule_update_cleanup(parent: QObject, attempts: int = CLEANUP_ATTEMPTS) -> None:
    """Remove the previous executable once its process is gone."""

    if not getattr(sys, "frozen", False):
        return

    def clean() -> None:
        if not remove_leftovers(Path(sys.executable).resolve(), app_data_dir()):
            if attempts > 1:
                schedule_update_cleanup(parent, attempts - 1)
            else:
                get_logger("self_update").warning("Previous executable is still in use")

    QTimer.singleShot(CLEANUP_RETRY_MS, parent, clean)
