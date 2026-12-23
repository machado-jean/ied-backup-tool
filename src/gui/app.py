"""GUI entry point for the packaged Windows application."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt, QTimer, qInstallMessageHandler
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen

from src.config.project_store import LOCAL_CONFIG_NAME, ProjectStore
from src.core.app_logging import (
    app_data_dir,
    get_logger,
    mark_application_session_clean,
    setup_application_logging,
    touch_application_session,
)
from src.core.i18n import DEFAULT_LANGUAGE, ui_text
from src.core.self_updater import AFTER_UPDATE_ARGUMENT, signal_ready
from src.gui.resources import app_icon_path
from src.gui.runtime import get_runtime_project_dir
from src.gui.self_update import schedule_update_cleanup
from src.gui.shutdown import destroy_windows
from src.gui.theme import apply_theme, normalize_theme
from src.version import APP_NAME, APP_VERSION

# Time for the previous version to close after an update.
UPDATE_LOCK_TIMEOUT_MS = 30_000


def parse_args() -> argparse.Namespace:
    """Parse development-only GUI arguments."""

    parser = argparse.ArgumentParser(description="IED Backup Manager GUI")
    parser.add_argument(
        "--project-dir",
        type=Path,
        help="Abre direto uma pasta, com o config.json dela, sem a lista de projetos.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        help="Pasta da lista de projetos. Uso principal: testes isolados.",
    )
    parser.add_argument(
        "--smoke-test-exit-ms",
        type=int,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(AFTER_UPDATE_ARGUMENT, metavar="TOKEN", help=argparse.SUPPRESS)
    return parser.parse_args()


def create_splash_screen(app: QApplication, *, language: str = DEFAULT_LANGUAGE) -> QSplashScreen:
    """Create a compact startup splash that follows the active Qt palette."""

    pixmap = QPixmap(460, 240)
    palette = app.palette()
    background = palette.window().color()
    foreground = palette.windowText().color()
    muted = QColor(foreground)
    muted.setAlpha(165)
    accent = QColor("#d8b23f")

    pixmap.fill(background)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    icon = QPixmap(str(app_icon_path())).scaled(
        56,
        56,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    painter.drawPixmap(42, 44, icon)

    title_font = QFont()
    title_font.setPointSize(18)
    title_font.setBold(True)
    painter.setFont(title_font)
    painter.setPen(foreground)
    painter.drawText(118, 62, APP_NAME)

    version_font = QFont()
    version_font.setPointSize(10)
    painter.setFont(version_font)
    painter.setPen(muted)
    painter.drawText(120, 88, f"v{APP_VERSION}")

    loading_font = QFont()
    loading_font.setPointSize(11)
    loading_font.setBold(True)
    painter.setFont(loading_font)
    painter.setPen(foreground)
    painter.drawText(42, 148, ui_text("splash_loading", language))

    painter.setPen(QColor(accent))
    painter.drawLine(42, 172, 418, 172)

    status_font = QFont()
    status_font.setPointSize(9)
    painter.setFont(status_font)
    painter.setPen(muted)
    painter.drawText(42, 202, ui_text("splash_preparing_interface", language))
    painter.end()

    splash = QSplashScreen(pixmap)
    splash.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    return splash


def close_splash_screen(splash: QSplashScreen, window) -> None:
    """Close the splash reliably after the main window has been shown."""

    splash.hide()
    splash.close()
    splash.deleteLater()


def main() -> int:
    """Start the Qt application and show the main window."""

    log_file = setup_application_logging(APP_VERSION)
    logger = get_logger("startup")
    qInstallMessageHandler(_qt_message_handler)
    try:
        return _run_app()
    except Exception as exc:
        logger.exception("Fatal application error")
        _show_fatal_error(exc, log_file)
        return 1


def _run_app() -> int:
    """Run the Qt event loop after diagnostics are ready."""

    logger = get_logger("startup")
    logger.info("Parsing arguments")
    args = parse_args()
    store = ProjectStore((args.data_dir or app_data_dir()).resolve())
    local_dir = local_project_dir(args.project_dir, central_requested=args.data_dir is not None)
    if local_dir is not None:
        language, theme = _startup_preferences(local_dir)
    else:
        settings = store.load_settings()
        language, theme = settings.language, settings.theme
    logger.info("Startup mode: %s", "project folder" if local_dir else "project list")
    logger.info("Creating QApplication")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(app_icon_path())))
    apply_theme(app, theme)
    app.aboutToQuit.connect(lambda: logger.info("QApplication about to quit"))
    session_heartbeat = QTimer(app)
    session_heartbeat.setInterval(10_000)
    session_heartbeat.timeout.connect(touch_application_session)
    session_heartbeat.start()

    navigation = ProjectNavigation(store)
    lock_timeout_ms = 0
    if args.after_update:
        # Loading the windows proves that the new executable works on this computer.
        import src.gui.main_window
        import src.gui.projects_window  # noqa: F401

        signal_ready(app_data_dir(), args.after_update)
        lock_timeout_ms = UPDATE_LOCK_TIMEOUT_MS
    if local_dir is None and not navigation.acquire_lock(lock_timeout_ms):
        navigation.show_already_open(None, language)
        mark_application_session_clean(0)
        return 0

    logger.info("Showing splash screen")
    splash = create_splash_screen(app, language=language)
    splash.show()
    splash.showMessage(
        ui_text("splash_loading_modules", language),
        Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
        app.palette().windowText().color(),
    )
    app.processEvents()

    logger.info("Importing main window")
    from src.gui.main_window import MainWindow

    splash.showMessage(
        ui_text("splash_reading_settings", language),
        Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
        app.palette().windowText().color(),
    )
    app.processEvents()

    logger.info("Creating main window")
    if local_dir is not None:
        window = MainWindow(project_dir=local_dir, auto_startup_dialogs=False)
        window.projects_requested.connect(lambda: navigation.open_from_local(window))
        startup_dialogs = window.schedule_startup_dialogs
    else:
        window = navigation.create_projects_window()

        def startup_dialogs() -> None:
            QTimer.singleShot(0, window.run_startup_dialogs)

    splash.showMessage(
        ui_text("splash_opening_application", window.language),
        Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
        app.palette().windowText().color(),
    )
    app.processEvents()
    logger.info("Showing main window")
    window.show()
    close_splash_screen(splash, window)
    app.processEvents()
    logger.info("Scheduling startup dialogs")
    startup_dialogs()
    window.check_previous_failures()
    if args.after_update:
        window.show_update_done()
    schedule_update_cleanup(app)
    if args.smoke_test_exit_ms is not None:
        QTimer.singleShot(max(args.smoke_test_exit_ms, 0), app.quit)
    logger.info("Entering Qt event loop")
    exit_code = app.exec()
    logger.info("Qt event loop exited: code=%s", exit_code)
    mark_application_session_clean(exit_code)
    destroy_windows()
    return exit_code


def local_project_dir(project_dir: Path | None, *, central_requested: bool) -> Path | None:
    """Return the folder for the original mode, or None to open the project list.

    An executable that still sits next to a config.json keeps working as before.
    """

    if project_dir is not None:
        return project_dir
    if central_requested:
        return None
    runtime_dir = get_runtime_project_dir()
    return runtime_dir if (runtime_dir / LOCAL_CONFIG_NAME).is_file() else None


class ProjectNavigation:
    """Own the single project-list window allowed per data folder."""

    def __init__(self, store: ProjectStore) -> None:
        self.store = store
        self.window = None
        self.lock: QLockFile | None = None

    def acquire_lock(self, timeout_ms: int = 0) -> bool:
        """Prevent two project lists from writing the same settings and backups."""

        if self.lock is not None:
            return True
        self.store.root.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(self.store.root / "projects.lock"))
        # Never expire by age: Qt still discards the lock of a process that died.
        lock.setStaleLockTime(0)
        if not lock.tryLock(timeout_ms):
            if lock.error() == QLockFile.LockError.LockFailedError:
                return False
            raise OSError(f"Sem permissao para gravar em {self.store.root}")
        self.lock = lock
        return True

    def create_projects_window(self):
        """Create the project list; imported late to keep the splash responsive."""

        from src.gui.projects_window import ProjectsWindow

        self.window = ProjectsWindow(self.store)
        return self.window

    def show_already_open(self, parent, language: str) -> None:
        QMessageBox.information(
            parent, APP_NAME, ui_text("projects_already_open", language)
        )

    def open_from_local(self, local_window) -> None:
        """Move from a window in the original mode to the project list."""

        if not self.acquire_lock():
            self.show_already_open(local_window, local_window.language)
            return
        window = self.create_projects_window()
        window.setGeometry(local_window.geometry())
        window.show()
        local_window.retire()
        window.offer_local_folder(local_window.project_dir)


def _qt_message_handler(mode, _context, message: str) -> None:
    """Forward Qt runtime messages to the daily log."""

    level = logging.WARNING
    if "critical" in str(mode).lower() or "fatal" in str(mode).lower():
        level = logging.ERROR
    get_logger("qt").log(level, message)


def _show_fatal_error(exc: Exception, log_file: Path) -> None:
    """Show a last-resort startup error dialog when possible."""

    try:
        app = QApplication.instance() or QApplication(sys.argv)
        language = _startup_language(Path.cwd())
        QMessageBox.critical(
            None,
            "IED Backup Manager",
            ui_text("fatal_startup_error", language).format(
                error=exc,
                log_file=log_file,
            ),
        )
        app.processEvents()
    except Exception:
        get_logger("startup").exception("Could not show fatal error dialog")


def _startup_preferences(project_dir: Path) -> tuple[str, str | None]:
    """Read display preferences before the main window/config loader is available."""

    config_path = project_dir / "config.json"
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_LANGUAGE, None
    language = raw.get("language")
    if language in {"pt_BR", "en_US"}:
        return language, normalize_theme(raw.get("theme"))
    return DEFAULT_LANGUAGE, normalize_theme(raw.get("theme"))


def _startup_language(project_dir: Path) -> str:
    """Return the saved startup language for fatal-error compatibility."""

    return _startup_preferences(project_dir)[0]


if __name__ == "__main__":
    raise SystemExit(main())
