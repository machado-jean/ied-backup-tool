"""Behavior shared by the top-level windows: updates, help, license, diagnostics."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from src.core.app_logging import (
    PreviousSessionIncident,
    log_dir,
    pending_previous_sessions,
    resolve_incident,
)
from src.core.i18n import ui_text
from src.core.self_updater import can_self_update
from src.gui.failure_checker import FailureChecker
from src.gui.message_box import confirm_open_logs, question_yes_no
from src.gui.resources import help_document_url, repository_url
from src.gui.self_update import SelfUpdate
from src.gui.update_worker import UpdateCheckWorker
from src.version import APP_VERSION

FAILURE_NOTICE_RETRY_MS = 1000


class AppWindowMixin:
    """Common actions for QMainWindow subclasses.

    The window provides ``language``, ``current_theme``, and ``logger``, and calls
    ``_init_update_state`` before building its layout.
    """

    def _init_update_state(self) -> None:
        """Prepare the update checker references."""

        self.update_thread: QThread | None = None
        self.update_worker: UpdateCheckWorker | None = None
        self.update_result = None
        self.self_update: SelfUpdate | None = None
        self.update_done = False
        self.failure_checker: FailureChecker | None = None
        self.failed_sessions: tuple[PreviousSessionIncident, ...] = ()

    def _build_footer(self) -> QHBoxLayout:
        """Create the update notice and license button row."""

        footer = QHBoxLayout()
        self.update_button = QPushButton()
        self.update_button.setProperty("role", "primary")
        self.update_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_button.clicked.connect(self._update_button_clicked)
        self.update_button.setVisible(False)
        footer.addWidget(self.update_button)
        self.update_available_label = QLabel()
        self.update_available_label.setTextFormat(Qt.TextFormat.RichText)
        self.update_available_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.update_available_label.setOpenExternalLinks(True)
        self.update_available_label.setVisible(False)
        footer.addWidget(self.update_available_label)
        footer.addStretch()
        self.license_button = QPushButton("©")
        self.license_button.setProperty("role", "icon")
        self.license_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.license_button.setFixedSize(28, 24)
        self.license_button.clicked.connect(self.show_license_notice)
        footer.addWidget(self.license_button)
        return footer

    def schedule_update_check(self) -> None:
        """Check for new public releases shortly after startup."""

        QTimer.singleShot(750, self._start_update_check)

    def _resize_to_available_screen(self) -> None:
        """Start wider on normal desktops while respecting the minimum size."""

        screen = QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        width = max(self.minimumWidth(), int(available.width() * 0.75))
        height = max(self.minimumHeight(), min(available.height(), 720))
        self.resize(width, height)

    def check_previous_failures(self) -> None:
        """Look in the background for a real failure in the previous sessions."""

        incidents = pending_previous_sessions()
        if not incidents or self.failure_checker is not None:
            return
        self.failure_checker = FailureChecker(self)
        self.failure_checker.finished.connect(self._on_failures_checked)
        self.failure_checker.start(incidents)

    def _on_failures_checked(self, failed: tuple[PreviousSessionIncident, ...]) -> None:
        self.failed_sessions = failed
        if failed:
            QTimer.singleShot(0, self._show_failure_notice)

    def _show_failure_notice(self) -> None:
        """Tell about the last failure once no other dialog or backup is in the way."""

        if QApplication.activeModalWidget() is not None or self._is_busy():
            QTimer.singleShot(FAILURE_NOTICE_RETRY_MS, self._show_failure_notice)
            return
        last_seen = datetime.fromisoformat(self.failed_sessions[0].last_seen_at)
        open_logs = confirm_open_logs(
            QApplication.activeWindow() or self,
            time=last_seen.astimezone().strftime("%d/%m/%Y %H:%M"),
            language=self.language,
        )
        for incident in self.failed_sessions:
            resolve_incident(incident)
        if open_logs:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(log_dir())))

    def open_help_document(self) -> None:
        """Open the public user help document with the system default browser."""

        url = help_document_url(self.language)
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.warning(
                self,
                ui_text("help", self.language),
                ui_text("help_open_failed", self.language).format(url=url),
            )

    def _start_update_check(self) -> None:
        """Start the background update checker if one is not already running."""

        if self.update_thread is not None:
            return

        self.logger.info(
            "Starting update check using the native operating-system TLS trust store"
        )
        self.update_thread = QThread(self)
        self.update_worker = UpdateCheckWorker()
        self.update_worker.moveToThread(self.update_thread)
        self.update_thread.started.connect(self.update_worker.run)
        self.update_worker.finished.connect(self._on_update_check_finished)
        self.update_worker.failed.connect(self._on_update_check_failed)
        self.update_worker.finished.connect(self.update_worker.deleteLater)
        self.update_worker.failed.connect(self.update_worker.deleteLater)
        self.update_worker.finished.connect(self.update_thread.quit)
        self.update_worker.failed.connect(self.update_thread.quit)
        self.update_thread.finished.connect(self.update_thread.deleteLater)
        self.update_thread.finished.connect(self._clear_update_worker)
        self.update_thread.start()

    def _on_update_check_finished(self, result) -> None:
        """Show the update notice only when a newer release exists."""

        self.logger.info(
            "Update check finished: current=%s, latest=%s, available=%s",
            result.current_version,
            result.latest_version,
            result.update_available,
        )
        self.update_result = result if result.update_available else None
        self._refresh_update_notice()

    def _on_update_check_failed(self, _message: str) -> None:
        """Keep startup quiet when update checks fail."""

        self.logger.info("Update check failed silently: %s", _message)
        self.update_result = None
        self._refresh_update_notice()

    def show_update_done(self) -> None:
        """Explain that the app restarted because of an update."""

        self.update_done = True
        self._refresh_update_notice()

    def _refresh_update_notice(self) -> None:
        """Show the available update or, without one, the update that was just installed."""

        result = self.update_result
        self.update_button.setVisible(result is not None)
        self.update_available_label.setVisible(result is not None or self.update_done)
        if result is not None:
            installs = can_self_update(result)
            text = ui_text("update_available", self.language).format(
                version=result.latest_version
            )
            page = result.release_page_url
            self.update_button.setText(
                ui_text("update_install" if installs else "update_download", self.language)
            )
            self.update_button.setToolTip(
                ui_text(
                    "update_install_tooltip" if installs else "update_available_tooltip",
                    self.language,
                ).format(version=result.latest_version)
            )
        elif self.update_done:
            text = ui_text("update_done", self.language).format(version=APP_VERSION)
            page = f"{repository_url()}/releases/tag/v{APP_VERSION}"
        else:
            return
        # Qt keeps the link color of the previous theme when the text does not change.
        self.update_available_label.clear()
        self.update_available_label.setText(
            f'{text}&nbsp;&nbsp;<a href="{page}">'
            f'{ui_text("update_whats_new", self.language)}</a>'
        )

    def _clear_update_worker(self) -> None:
        """Release update worker/thread references after completion."""

        self.logger.info("Update worker thread stopped")
        self.update_thread = None
        self.update_worker = None

    def _update_button_clicked(self) -> None:
        """Install the release, or open its download when this copy cannot be replaced."""

        if self.update_result is None:
            return
        if can_self_update(self.update_result):
            self.install_update()
        else:
            QDesktopServices.openUrl(QUrl(self.update_result.release_url))

    def _is_busy(self) -> bool:
        """Return whether files are being written; windows with backups override it."""

        return False

    def install_update(self) -> None:
        """Replace this executable by the latest release and restart."""

        if self.self_update is not None or self.update_result is None:
            return
        if self._is_busy():
            QMessageBox.information(
                self,
                ui_text("update_title", self.language),
                ui_text("update_busy", self.language),
            )
            return
        self.self_update = SelfUpdate(self, self.update_result, self.language)
        self.self_update.ended.connect(self._clear_self_update)
        self.self_update.start()

    def _clear_self_update(self) -> None:
        self.self_update.deleteLater()
        self.self_update = None

    def show_license_notice(self) -> None:
        """Show a compact copyright and license notice."""

        dialog = QDialog(self)
        dialog.setWindowTitle(ui_text("license", self.language))
        layout = QVBoxLayout(dialog)
        label = QLabel(
            ui_text("license_message", self.language).format(url=repository_url())
        )
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setOpenExternalLinks(True)
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        layout.addWidget(label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()

    def open_folder(self, folder: Path | None, label_key: str) -> None:
        """Open a configured folder, asking before recreating missing paths."""

        if not folder:
            return

        label = ui_text(label_key, self.language)
        target = folder.expanduser().resolve(strict=False)
        if target.exists() and not target.is_dir():
            QMessageBox.warning(
                self,
                ui_text("storage_paths_invalid_title", self.language),
                ui_text("storage_folder_not_directory", self.language).format(
                    label=label,
                    path=target,
                ),
            )
            return

        if not target.exists():
            answer = question_yes_no(
                self,
                title=ui_text("storage_folder_missing_title", self.language),
                text=ui_text("storage_folder_missing_message", self.language).format(
                    label=label,
                    path=target,
                ),
                language=self.language,
                default_button=QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            try:
                target.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                QMessageBox.critical(
                    self,
                    ui_text("storage_paths_invalid_title", self.language),
                    ui_text("storage_paths_create_failed", self.language).format(error=exc),
                )
                return

        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))):
            QMessageBox.warning(
                self,
                ui_text("storage_paths_invalid_title", self.language),
                ui_text("storage_folder_open_failed", self.language).format(path=target),
            )
