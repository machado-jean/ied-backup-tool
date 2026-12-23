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
    append_windows_crash_diagnostics,
    collect_windows_crash_diagnostics,
    pending_previous_session,
    resolve_pending_incident,
)
from src.core.i18n import ui_text
from src.core.self_updater import can_self_update
from src.gui.message_box import question_yes_no
from src.gui.resources import help_document_url, repository_url
from src.gui.self_update import SelfUpdate
from src.gui.theme import alert_color
from src.gui.update_worker import UpdateCheckWorker

INSTALL_UPDATE_LINK = "update:install"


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
        self.latest_release_url: str | None = None
        self.latest_release_page_url: str | None = None

    def _build_footer(self) -> QHBoxLayout:
        """Create the update notice and license button row."""

        footer = QHBoxLayout()
        self.update_available_label = QLabel()
        self.update_available_label.setTextFormat(Qt.TextFormat.RichText)
        self.update_available_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.update_available_label.linkActivated.connect(self.open_latest_release)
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

    def _offer_previous_crash_diagnostics(self) -> None:
        """Request consent before reading narrowly scoped Windows crash events."""

        incident = pending_previous_session()
        if incident is None:
            return
        try:
            approximate_time = datetime.fromisoformat(
                incident.last_seen_at.replace("Z", "+00:00")
            ).astimezone().strftime("%d/%m/%Y %H:%M:%S")
        except ValueError:
            approximate_time = incident.last_seen_at
        display_path = incident.executable.replace("\\", "\\\u200b").replace("/", "/\u200b")
        answer = question_yes_no(
            self,
            title=ui_text("crash_diagnostics_consent_title", self.language),
            text=ui_text("crash_diagnostics_consent_message", self.language).format(
                time=approximate_time,
                path=display_path,
            ),
            language=self.language,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.logger.info("User declined Windows crash diagnostic collection")
            resolve_pending_incident()
            return

        try:
            events = collect_windows_crash_diagnostics(incident)
            append_windows_crash_diagnostics(incident, events)
            message_key = "crash_diagnostics_found" if events else "crash_diagnostics_none"
            QMessageBox.information(
                self,
                ui_text("crash_diagnostics_result_title", self.language),
                ui_text(message_key, self.language).format(count=len(events)),
            )
        except Exception:
            self.logger.exception("Could not collect approved Windows crash diagnostics")
            QMessageBox.warning(
                self,
                ui_text("crash_diagnostics_result_title", self.language),
                ui_text("crash_diagnostics_failed", self.language),
            )
        finally:
            resolve_pending_incident()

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
        self.update_result = result
        if not result.update_available:
            self.latest_release_url = None
            self.latest_release_page_url = None
            self.update_available_label.setVisible(False)
            return

        self.latest_release_url = result.release_url
        self.latest_release_page_url = result.release_page_url
        self._set_update_available_text()
        self.update_available_label.setToolTip(
            ui_text(
                "update_install_tooltip"
                if can_self_update(result)
                else "update_available_tooltip",
                self.language,
            ).format(version=result.latest_version)
        )
        self.update_available_label.setVisible(True)

    def _on_update_check_failed(self, _message: str) -> None:
        """Keep startup quiet when update checks fail."""

        self.logger.info("Update check failed silently: %s", _message)
        self.latest_release_url = None
        self.latest_release_page_url = None
        self.update_available_label.setVisible(False)

    def _set_update_available_text(self) -> None:
        """Render download and release-notes links in the update notice."""

        if not self.latest_release_url or not self.latest_release_page_url:
            return
        if self.update_result is not None and can_self_update(self.update_result):
            link = INSTALL_UPDATE_LINK
            text = ui_text("update_install", self.language).format(
                version=self.update_result.latest_version
            )
        else:
            link = self.latest_release_url
            text = ui_text("update_available", self.language)
        self.update_available_label.setText(
            f'<a href="{link}" '
            f'style="color:{alert_color(self.current_theme)}; '
            f'text-decoration:none; font-weight:600;">'
            f"{text}</a>"
            f'&nbsp;&nbsp;<a href="{self.latest_release_page_url}" '
            f'style="text-decoration:underline;">'
            f'{ui_text("update_whats_new", self.language)}</a>'
        )

    def _clear_update_worker(self) -> None:
        """Release update worker/thread references after completion."""

        self.logger.info("Update worker thread stopped")
        self.update_thread = None
        self.update_worker = None

    def open_latest_release(self, url: str | None = None) -> None:
        """Open the latest release URL in the default browser."""

        if url == INSTALL_UPDATE_LINK:
            self.install_update()
            return
        target = url or self.latest_release_url
        if target:
            QDesktopServices.openUrl(QUrl(target))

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
