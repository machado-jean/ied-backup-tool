"""Capture reproducible GUI screenshots using only sanitized public examples."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QWidget

from src.config.project_store import (
    ProjectConfigStore,
    ProjectRecord,
    ProjectStore,
    SharedSettings,
)
from src.gui.history_cleanup_window import HistoryCleanupWindow
from src.gui.main_window import MainWindow
from src.gui.message_box import create_software_choice_message_box
from src.gui.project_dialog import ProjectDialog
from src.gui.projects_window import ProjectsWindow
from src.gui.resources import app_icon_path
from src.gui.startup_instructions import StartupInstructionsDialog
from src.version import APP_NAME, APP_VERSION

ALL_TYPES = ("digsi5", "sel", "pcm600", "ingeteam", "ge_multilin")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Capture documentation screenshots from a sanitized demo workspace."
    )
    parser.add_argument(
        "--demo-dir", type=Path, required=True, help="New folder; its path appears in the images."
    )
    parser.add_argument("--output-dir", type=Path, default=Path("docs/images"))
    return parser.parse_args()


def prepare_demo(demo_dir: Path) -> ProjectStore:
    """Create sanitized projects, one for each status, and their list."""

    if demo_dir.exists():
        raise FileExistsError(f"Demo target already exists: {demo_dir}")
    examples = Path(__file__).resolve().parent.parent / "docs" / "examples"
    store = ProjectStore(demo_dir / "data")
    store.save_settings(
        SharedSettings("NOME", "SOBRENOME", theme="dark", show_startup_instructions=False)
    )

    def add(
        name: str, types: tuple[str, ...], source: Path, storage: Path, active: bool = True
    ) -> None:
        store.save_project(
            ProjectRecord(
                name=name,
                project_dir=source,
                atu_path=storage / "ATU",
                his_path=storage / "HIS",
                project_types=types,
                software_versions={"ingeteam": "5.5.4"},
                active=active,
            )
        )

    pending = demo_dir / "Projetos" / "Regional-Exemplo"
    shutil.copytree(examples / "sample-workspace", pending)
    shutil.copytree(examples / "sample-storage", demo_dir / "Backups" / "Regional-Exemplo")
    add("Regional-Exemplo", ALL_TYPES, pending, demo_dir / "Backups" / "Regional-Exemplo")

    # The names carry the dates, while a Git checkout resets the file times.
    for path in demo_dir.rglob("*.*"):
        match = re.search(r"(\d{4})-?(\d\d)-?(\d\d)_(\d\d)h?(\d\d)", path.name)
        if match:
            moment = datetime(*map(int, match.groups())).timestamp()
            os.utime(path, (moment, moment))

    current = demo_dir / "Projetos" / "SE-AAA"
    storage = demo_dir / "Backups" / "SE-AAA"
    for folder in (current, storage / "ATU", storage / "HIS"):
        folder.mkdir(parents=True)
    (current / "SE-AAA_COMENTARIO-GENERICO.rdb").touch()
    stamp = time.strftime("%Y-%m-%d_%Hh%M", time.localtime())
    (storage / "ATU" / f"QUICKSET-V7.5.3.10_SE-AAA_{stamp}_NOME SOBRENOME_DEV.zip").touch()
    add("SE-AAA", ("sel",), current, storage)

    outdated = demo_dir / "Projetos" / "ETD-BBB"
    storage = demo_dir / "Backups" / "ETD-BBB"
    for folder in (outdated, storage / "ATU", storage / "HIS"):
        folder.mkdir(parents=True)
    local_file = outdated / "ETD-BBB_COMENTARIO-GENERICO.rdb"
    local_file.touch()
    moment = datetime(2026, 7, 12, 10, 40).timestamp()
    os.utime(local_file, (moment, moment))
    backup = storage / "ATU" / "QUICKSET-V7.5.3.10_ETD-BBB_2026-07-15_16h20_NOME SOBRENOME_DEV.zip"
    backup.touch()
    moment = datetime(2026, 7, 15, 16, 30).timestamp()
    os.utime(backup, (moment, moment))
    add("ETD-BBB", ("sel",), outdated, storage)

    missing = demo_dir / "Projetos" / "VAO-ZZZ"
    missing.mkdir()
    add("VAO-ZZZ", ("ingeteam",), missing, demo_dir / "Backups" / "VAO-ZZZ")

    finished = demo_dir / "Projetos" / "SE-CCC"
    storage = demo_dir / "Backups" / "SE-CCC"
    for folder in (finished, storage / "ATU", storage / "HIS"):
        folder.mkdir(parents=True)
    add("SE-CCC", ("sel",), finished, storage, active=False)
    return store


def wait_until(app: QApplication, predicate, *, timeout_seconds: float = 15.0) -> None:
    """Process Qt events until a screenshot prerequisite becomes true."""

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(0.02)
    raise TimeoutError("Timed out while preparing a documentation screenshot")


def capture(app: QApplication, widget: QWidget, path: Path) -> None:
    """Save one window as a PNG without showing it on the screen."""

    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    widget.show()
    app.processEvents()
    pixmap = widget.grab()
    path.parent.mkdir(parents=True, exist_ok=True)
    if pixmap.isNull() or not pixmap.save(str(path), "PNG"):
        raise RuntimeError(f"Could not save screenshot: {path}")


def main() -> int:
    args = parse_args()
    store = prepare_demo(args.demo_dir.resolve())
    output_dir = args.output_dir.resolve()

    # Sharper images for the Word manual and high-density screens.
    os.environ.setdefault("QT_SCALE_FACTOR", "1.5")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(app_icon_path())))

    # Documentation capture must stay deterministic and avoid network activity.
    MainWindow.schedule_update_check = lambda self: None  # type: ignore[method-assign]
    ProjectsWindow.schedule_update_check = lambda self: None  # type: ignore[method-assign]
    home = ProjectsWindow(store)
    home.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    home.show()
    wait_until(app, lambda: bool(home.statuses) and not home.status_checker.running)
    home.table.selectRow(0)
    capture(app, home, output_dir / "pt-project-list.png")
    home.toggle_theme()
    capture(app, home, output_dir / "pt-project-list-light.png")
    home.toggle_theme()
    home.toggle_language()
    wait_until(app, lambda: not home.status_checker.running)
    capture(app, home, output_dir / "en-project-list.png")
    home.toggle_language()

    projects = store.list_projects().projects
    project = next(item for item in projects if item.project_types == ALL_TYPES)
    dialog = ProjectDialog(store=store, project=project, language="pt_BR", parent=home)
    dialog.resize(760, dialog.sizeHint().height())
    capture(app, dialog, output_dir / "pt-settings-window.png")
    dialog.close()

    config_store = ProjectConfigStore(store, project)
    window = MainWindow(project_store=config_store, auto_startup_dialogs=False)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.resize(1440, 820)
    window.stage_input.setCurrentIndex(1)
    window.refresh_preview()
    window.show()
    try:
        wait_until(
            app,
            lambda: window.preview_thread is None
            and not window.preview_refresh_timer.isActive()
            and bool(window.current_plans),
        )
    except TimeoutError:
        thread_running = bool(window.preview_thread and window.preview_thread.isRunning())
        raise RuntimeError(
            "Preview did not become ready: "
            f"thread_running={thread_running}, "
            f"timer_active={window.preview_refresh_timer.isActive()}, "
            f"plans={len(window.current_plans)}, "
            f"log={window.log_output.toPlainText()!r}"
        ) from None
    capture(app, window, output_dir / "pt-main-window-preview.png")

    if window.config is None:
        raise RuntimeError("The sanitized configuration was not loaded")
    cleanup = HistoryCleanupWindow(
        config_path=config_store.path,
        config=window.config,
        language="pt_BR",
        parent=window,
    )
    cleanup.resize(1180, 620)
    capture(app, cleanup, output_dir / "pt-history-cleanup.png")
    cleanup.close()

    instructions = StartupInstructionsDialog(
        language="pt_BR", central=True, parent=window
    )
    instructions.resize(780, min(900, instructions.sizeHint().height()))
    capture(app, instructions, output_dir / "pt-startup-instructions.png")
    instructions.close()

    software_choice, _, _ = create_software_choice_message_box(
        window,
        project="SE-AAA",
        existing="QUICKSET",
        new="DIGSI5",
        language="pt_BR",
    )
    capture(app, software_choice, output_dir / "pt-software-choice.png")
    software_choice.close()

    window.toggle_theme()
    app.processEvents()
    capture(app, window, output_dir / "pt-main-window-light.png")

    window.toggle_language()
    app.processEvents()
    capture(app, window, output_dir / "en-main-window-preview.png")

    window.close()
    QCoreApplication.processEvents()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
