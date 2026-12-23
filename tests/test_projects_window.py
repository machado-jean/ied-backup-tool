from __future__ import annotations

import os
import shutil
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from src.config.config_manager import AppConfig, save_config
from src.config.project_store import ProjectConfigStore, ProjectRecord, ProjectStore, SharedSettings
from src.core.app_logging import PreviousSessionIncident
from src.core.backup_models import BackupStatus
from src.core.old_executables import find_old_executables
from src.core.project_status import ProjectStatus, StatusIssue, StatusLevel, StatusReason
from src.gui import app as app_module
from src.gui import app_window as app_window_module
from src.gui import failure_checker as failure_checker_module
from src.gui import main_window as main_window_module
from src.gui import project_dialog as project_dialog_module
from src.gui import project_status_checker as project_status_checker_module
from src.gui import projects_window as projects_window_module
from src.gui.app_style import APP_COLORS, STATUS_COLORS
from src.gui.main_window import MainWindow
from src.gui.project_dialog import ProjectDialog
from src.gui.projects_window import ProjectsWindow

EXAMPLES = Path(__file__).resolve().parent.parent / "docs" / "examples" / "sample-workspace"


@pytest.fixture(autouse=True)
def fail_on_unexpected_message(monkeypatch) -> None:
    """A modal message would block the offscreen test run forever."""

    def unexpected(*args, **_kwargs):
        raise AssertionError(f"unexpected message: {args[1:]}")

    for name in ("warning", "information", "critical", "exec"):
        monkeypatch.setattr(QMessageBox, name, unexpected)


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def store(tmp_path: Path, monkeypatch) -> ProjectStore:
    monkeypatch.setattr(ProjectsWindow, "schedule_update_check", lambda self: None)
    store = ProjectStore(tmp_path / "data")
    store.save_settings(
        SharedSettings("NOME", "SOBRENOME", theme="dark", show_startup_instructions=False)
    )
    return store


def _register(store: ProjectStore, tmp_path: Path, name: str) -> ProjectRecord:
    folder = tmp_path / name
    folder.mkdir()
    for kind in ("ATU", "HIS"):
        (tmp_path / f"{name}-{kind}").mkdir()
    project = ProjectRecord(
        name=name,
        project_dir=folder,
        atu_path=tmp_path / f"{name}-ATU",
        his_path=tmp_path / f"{name}-HIS",
        project_types=("sel",),
    )
    store.save_project(project)
    return project


def _wait(app: QApplication, predicate) -> None:
    deadline = time.monotonic() + 15
    while not predicate():
        assert time.monotonic() < deadline, "timeout"
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        time.sleep(0.01)


def _preview_idle(window: MainWindow) -> bool:
    return window.preview_thread is None and not window.preview_refresh_timer.isActive()


def test_backup_uses_only_the_open_project(app, store, tmp_path: Path, monkeypatch) -> None:
    first = _register(store, tmp_path, "SE-AAA")
    second = _register(store, tmp_path, "SE-BBB")
    shutil.copy(EXAMPLES / "SE-AAA_COMENTARIO-GENERICO_20260712_1035.rdb", first.project_dir)
    confirmations: list[str] = []

    def accept(*_args, text: str, **_kwargs):
        confirmations.append(text)
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(main_window_module, "question_yes_no", accept)
    monkeypatch.setattr(
        main_window_module, "show_execution_summary_dialog", lambda *args, **kwargs: None
    )
    home = ProjectsWindow(store)
    home.open_project(first)
    window = home.project_window
    assert window is not None
    assert window.windowTitle().startswith("SE-AAA - ")
    assert window.project_dir_label.full_text == str(first.project_dir)
    assert window.open_atu_button.toolTip() == str(first.atu_path)
    assert not home.centralWidget().isEnabled()
    window.stage_input.setCurrentIndex(1)
    _wait(app, lambda: _preview_idle(window) and bool(window.current_plans))

    window.generate_backup()
    event = QCloseEvent()
    home.closeEvent(event)
    assert not event.isAccepted()
    assert home.project_window is window, "a running backup must keep its project open"
    _wait(app, lambda: not window._is_busy() and _preview_idle(window))

    assert "SE-AAA" in confirmations[-1]
    assert str(first.his_path) in confirmations[-1]
    assert len(list(first.atu_path.glob("*.zip"))) == 1
    assert list(second.atu_path.iterdir()) == []
    assert not (first.project_dir / "config.json").exists()

    window.close()
    assert home.project_window is None
    assert home.centralWidget().isEnabled()
    _wait(app, lambda: not home.retired_windows)
    assert home.selected_project().project_id == first.project_id
    row = home.table.currentRow()
    _wait(app, lambda: first.project_id in home.statuses)
    assert home.statuses[first.project_id].level == StatusLevel.OK
    assert home.table.item(row, projects_window_module.BACKUP_COLUMN).text() != "-"

    home.open_project(store.load_project(second.project_id))
    assert home.project_window.project_dir == second.project_dir
    home.project_window.close()
    _wait(app, lambda: not home.retired_windows)


def test_returning_during_preview_does_not_destroy_the_running_thread(
    app, store, tmp_path: Path
) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    home = ProjectsWindow(store)
    home.open_project(project)
    window = home.project_window
    _wait(app, lambda: window.preview_thread is not None)

    window.close()

    assert home.retired_windows == [window]
    _wait(app, lambda: not home.retired_windows)


def test_theme_and_language_changed_in_project_reach_the_list(
    app, store, tmp_path: Path
) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    home = ProjectsWindow(store)
    home.open_project(project)
    home.project_window.toggle_language()
    home.project_window.toggle_theme()

    home.project_window.close()

    assert home.language == "en_US"
    assert home.title_label.text() == "Projects"
    assert home.current_theme == "light"
    _wait(app, lambda: not home.retired_windows)


def test_missing_folder_asks_for_a_new_location(app, store, tmp_path: Path, monkeypatch) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    project.project_dir.rmdir()
    warnings = []
    monkeypatch.setattr(
        projects_window_module.QMessageBox, "warning", lambda *args: warnings.append(args[-1])
    )
    monkeypatch.setattr(ProjectDialog, "exec", lambda self: 0)
    home = ProjectsWindow(store)

    home.open_project(project)

    assert str(project.project_dir) in warnings[0]
    assert home.project_window is None
    assert home.projects[project.project_id] == project


def test_filter_never_acts_on_a_hidden_project(app, store, tmp_path: Path) -> None:
    _register(store, tmp_path, "SE-AAA")
    _register(store, tmp_path, "SE-BBB")
    home = ProjectsWindow(store)
    home.table.selectRow(0)

    home.filter_input.setText("SE-BBB")

    assert home.table.isRowHidden(0) and not home.table.isRowHidden(1)
    assert home.selected_project() is None
    assert not home.open_button.isEnabled()


def test_new_project_dialog_reuses_local_config(app, tmp_path: Path, monkeypatch) -> None:
    store = ProjectStore(tmp_path / "data")
    folder = tmp_path / "SE-CCC"
    for path in (folder, tmp_path / "ATU", tmp_path / "HIS"):
        path.mkdir()
    save_config(
        folder / "config.json",
        AppConfig(
            collaborator="NOME SOBRENOME",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
            project_types=("pcm600",),
        ),
    )
    dialog = ProjectDialog(store=store)
    dialog.folder_input.setText(str(folder))
    dialog._project_folder_selected()

    dialog.save()

    assert dialog.project.name == "SE-CCC"
    assert dialog.project.project_types == ("pcm600",)
    assert store.load_settings().has_identity
    warnings = []
    monkeypatch.setattr(
        project_dialog_module.QMessageBox, "warning", lambda *args: warnings.append(args[-1])
    )
    repeated = ProjectDialog(store=store)
    repeated.folder_input.setText(str(folder))
    repeated._project_folder_selected()
    repeated.save()
    assert repeated.project is None
    assert "SE-CCC" in warnings[0]


def test_duplicate_reuses_settings_but_not_history(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    folder = tmp_path / "SE-DDD"
    folder.mkdir()
    dialog = ProjectDialog(store=store, project=project, is_new=True)
    assert dialog.folder_input.text() == ""
    dialog.folder_input.setText(str(folder))

    dialog.save()

    assert dialog.project.project_id != project.project_id
    assert dialog.project.project_types == project.project_types
    assert dialog.project.atu_path == project.atu_path
    assert len(store.list_projects().projects) == 2


def test_startup_mode_preserves_executables_next_to_config(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(app_module, "get_runtime_project_dir", lambda: tmp_path)
    assert app_module.local_project_dir(None, central_requested=False) is None

    (tmp_path / "config.json").write_text("{}", encoding="utf-8")

    assert app_module.local_project_dir(None, central_requested=False) == tmp_path
    assert app_module.local_project_dir(None, central_requested=True) is None
    other = tmp_path / "other"
    assert app_module.local_project_dir(other, central_requested=True) == other


def test_only_one_project_list_per_data_folder(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "data")
    first = app_module.ProjectNavigation(store)
    second = app_module.ProjectNavigation(store)

    assert first.acquire_lock()
    assert not second.acquire_lock()
    first.lock.unlock()
    assert second.acquire_lock()


def test_local_window_moves_to_the_list(app, store, tmp_path: Path, monkeypatch) -> None:
    folder = tmp_path / "SE-EEE"
    folder.mkdir()
    config = AppConfig(
        collaborator="NOME SOBRENOME", atu_path=tmp_path / "ATU", his_path=tmp_path / "HIS"
    )
    save_config(folder / "config.json", config)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    monkeypatch.setattr(
        projects_window_module,
        "question_yes_no",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )
    local = MainWindow(project_dir=folder, auto_startup_dialogs=False)
    navigation = app_module.ProjectNavigation(store)

    navigation.open_from_local(local)

    assert navigation.window.selected_project().project_dir == folder
    assert (folder / "config.json").exists()
    navigation.window.close()
    _wait(app, lambda: local.preview_thread is None)


def _shortcut_buttons(home: ProjectsWindow, row: int) -> list[QPushButton]:
    column = home.table.columnCount() - 1
    assert home.table.horizontalHeaderItem(column).text() == "Atalhos"
    return home.table.cellWidget(row, column).findChildren(QPushButton)


def test_list_shows_the_path_only_for_the_selection(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    home = ProjectsWindow(store)

    assert home.path_label.full_text == str(project.project_dir)
    texts = [button.text() for button in _shortcut_buttons(home, 0)]
    assert texts == ["Pasta", "ATU", "HIS"]


def test_shortcuts_open_the_folders_of_their_row(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    _register(store, tmp_path, "SE-AAA")
    second = _register(store, tmp_path, "SE-BBB")
    opened = []
    monkeypatch.setattr(
        ProjectsWindow, "open_folder", lambda self, folder, _label: opened.append(folder)
    )
    home = ProjectsWindow(store)
    home.table.selectRow(0)

    for button in _shortcut_buttons(home, 1):
        button.click()

    assert opened == [second.project_dir, second.atu_path, second.his_path]


def test_missing_project_folder_is_never_created_by_its_shortcut(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    project.project_dir.rmdir()
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))

    ProjectsWindow(store).open_shortcut(project, "project_dir")

    assert warnings
    assert not project.project_dir.exists()


def test_search_registers_only_the_checked_projects(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    folders = [tmp_path / "disk" / name for name in ("SE-AAA", "SE-COPIA")]
    for folder in folders:
        folder.mkdir(parents=True)
        save_config(
            folder / "config.json",
            AppConfig(
                collaborator="NOME SOBRENOME",
                atu_path=tmp_path / "ATU",
                his_path=tmp_path / "HIS",
            ),
        )

    def uncheck_copy(dialog) -> int:
        dialog.list.item(1).setCheckState(Qt.CheckState.Unchecked)
        return int(dialog.DialogCode.Accepted)

    monkeypatch.setattr(projects_window_module.FoundProjectsDialog, "exec", uncheck_copy)
    monkeypatch.setattr(projects_window_module, "fixed_drives", lambda: (tmp_path / "disk",))
    home = ProjectsWindow(store)

    home.search_computer()
    _wait(app, lambda: bool(home.projects) and home.search_thread is None)

    assert [project.name for project in home.projects.values()] == ["SE-AAA"]


def test_status_dot_explains_each_project_and_follows_changes(
    app, store, tmp_path: Path
) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    broken = _register(store, tmp_path, "SE-BBB")
    broken.his_path.rmdir()
    source = project.project_dir / "SE-AAA.rdb"
    source.touch()
    home = ProjectsWindow(store)
    _wait(app, lambda: len(home.statuses) == 2 and not home.status_checker.running)
    dots = [home.table.item(row, 0) for row in (0, 1)]

    assert "SE-AAA.rdb" in dots[0].toolTip()
    assert str(broken.his_path) in dots[1].toolTip()
    assert dots[0].foreground().color() != dots[1].foreground().color()

    stamp = time.strftime("%Y-%m-%d_%Hh%M", time.localtime(source.stat().st_mtime))
    (project.atu_path / f"QUICKSET-V1.0_SE-AAA_{stamp}_NOME_DEV.zip").touch()
    home.check_statuses()
    _wait(app, lambda: home.statuses[project.project_id].level == StatusLevel.OK)

    assert home.table.item(0, 0).toolTip().startswith("Tudo certo")


def test_status_filters_count_and_hide_projects(app, store, tmp_path: Path) -> None:
    pending = _register(store, tmp_path, "SE-AAA")
    (pending.project_dir / "SE-AAA.rdb").touch()
    broken = _register(store, tmp_path, "SE-BBB")
    broken.his_path.rmdir()
    home = ProjectsWindow(store)
    _wait(app, lambda: len(home.statuses) == 2 and not home.status_checker.running)

    texts = [home.filter_buttons[level].text().split()[-1] for level in (None, *StatusLevel)]
    assert texts == ["2", "0", "1", "0", "1"]
    assert home.filter_buttons[projects_window_module.INACTIVE_FILTER].text().endswith(" 0")

    home.filter_buttons[StatusLevel.ERROR].click()
    assert [home.table.isRowHidden(row) for row in (0, 1)] == [True, False]

    home.filter_buttons[StatusLevel.OK].click()
    assert home.list_stack.currentWidget() is home.empty_label
    assert home.selected_project() is None
    assert not home.open_button.isEnabled()


def test_selected_project_shows_its_status_reason(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    project.his_path.rmdir()
    home = ProjectsWindow(store)
    _wait(app, lambda: bool(home.statuses))

    assert home.name_label.full_text == "SE-AAA"
    assert str(project.his_path) in home.reason_label.full_text


def _contrast(first: str, second: str) -> float:
    def luminance(color: str) -> float:
        channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
            for value in channels
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_colors_are_readable_in_both_themes(theme: str) -> None:
    colors = APP_COLORS[theme]
    for text, background in (
        ("text", "surface"),
        ("text", "selected"),
        ("muted", "surface"),
        ("accent", "surface"),
        ("accent", "selected"),
        ("danger", "surface"),
        ("primary_text", "primary"),
        ("primary_text", "primary_hover"),
    ):
        assert _contrast(colors[text], colors[background]) >= 4.5, (text, background)
    for color in STATUS_COLORS[theme].values():
        assert _contrast(color, colors["surface"]) >= 3


def test_new_project_starts_with_the_types_found_in_the_folder(app, store, tmp_path: Path) -> None:
    folder = tmp_path / "SE-AAA"
    for path in (folder, tmp_path / "ATU", tmp_path / "HIS"):
        path.mkdir()
    for name in ("SE-AAA_A.dz5", "SE-AAA_B.rdb", "notas.txt"):
        (folder / name).touch()
    dialog = ProjectDialog(store=store)
    dialog.folder_input.setText(str(folder))
    dialog._project_folder_selected()
    dialog.atu_input.setText(str(tmp_path / "ATU"))
    dialog.his_input.setText(str(tmp_path / "HIS"))

    dialog.save()

    assert dialog.project.project_types == ("digsi5", "sel")


def test_only_checked_old_executables_are_recycled(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    executables = []
    for name in ("SE-AAA", "SE-BBB"):
        project = _register(store, tmp_path, name)
        path = project.project_dir / "IED_Backup_Manager.exe"
        path.touch()
        (project.project_dir / "outro.exe").touch()
        executables.append(path)
    recycled = []

    class FakeFile:
        def __init__(self, path: str) -> None:
            self.path = path

        def moveToTrash(self) -> bool:  # noqa: N802 - Qt API
            recycled.append(Path(self.path))
            return True

    def check_first(dialog) -> int:
        items = [dialog.list.item(row) for row in range(dialog.list.count())]
        assert len(items) == 2
        assert not dialog.selected_paths() and not dialog.action_button.isEnabled()
        items[0].setCheckState(Qt.CheckState.Checked)
        return int(dialog.DialogCode.Accepted)

    monkeypatch.setattr(projects_window_module, "QFile", FakeFile)
    monkeypatch.setattr(projects_window_module.OldExecutablesDialog, "exec", check_first)
    home = ProjectsWindow(store)

    home.review_old_executables()

    assert recycled == [executables[0]]


def test_executable_that_cannot_be_recycled_is_kept_and_reported(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    path = _register(store, tmp_path, "SE-AAA").project_dir / "IED_Backup_Manager.exe"
    path.touch()

    def check_all(dialog) -> int:
        dialog._set_all(Qt.CheckState.Checked)
        return int(dialog.DialogCode.Accepted)

    warnings = []
    monkeypatch.setattr(projects_window_module.OldExecutablesDialog, "exec", check_all)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))
    monkeypatch.setattr(
        projects_window_module, "QFile", lambda _path: SimpleNamespace(moveToTrash=lambda: False)
    )
    ProjectsWindow(store).review_old_executables()

    assert path.exists()
    assert str(path) in warnings[0]


def test_running_executable_is_never_listed_as_old(tmp_path: Path) -> None:
    running = tmp_path / "IED_Backup_Manager.exe"
    old = tmp_path / "IED_Backup_Manager_v1.19.0.exe"
    running.touch()
    old.touch()

    found = find_old_executables((tmp_path, tmp_path, tmp_path / "ausente"), running=running)

    assert found == (old,)


def test_newer_backup_in_atu_recommends_updating_this_pc(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    (project.project_dir / "SE-AAA.rdb").touch()
    name = "QUICKSET-V7.5_SE-AAA_2099-01-01_10h00_NOME SOBRENOME_DEV.zip"
    (project.atu_path / name).touch()
    home = ProjectsWindow(store)
    _wait(app, lambda: len(home.statuses) == 1 and not home.status_checker.running)
    home.table.selectRow(0)

    assert home.statuses[project.project_id].level == StatusLevel.ATU_NEWER
    assert "é mais atual que SE-AAA.rdb" in home.reason_label.full_text
    assert "Recomendado: atualizar a pasta deste PC" in home.advice_label.full_text
    assert not home.advice_label.isHidden()
    tooltip = home.table.item(0, 0).toolTip()
    assert "01/01/2099 10:00" in tooltip and "Recomendado" in tooltip


def test_statuses_refresh_by_button_and_by_timer(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    local_file = project.project_dir / "SE-AAA.rdb"
    local_file.touch()
    home = ProjectsWindow(store)
    home.show()

    def idle_with(level: StatusLevel) -> bool:
        status = home.statuses.get(project.project_id)
        return status is not None and status.level == level and not home.status_checker.running

    _wait(app, lambda: idle_with(StatusLevel.PENDING))
    assert home.status_timer.isActive()
    assert home.refresh_button.isEnabled()
    assert home.refresh_button.shortcut().toString() == "F5"
    assert home.check_label.full_text.startswith("Verificado às")

    backup = project.atu_path / "QUICKSET-V7.5_SE-AAA_2099-01-01_10h00_NOME SOBRENOME_DEV.zip"
    backup.touch()
    home.refresh_button.click()
    assert not home.refresh_button.isEnabled()
    assert home.check_label.full_text == "Verificando..."
    _wait(app, lambda: idle_with(StatusLevel.ATU_NEWER))

    backup.unlink()
    home.status_timer.timeout.emit()
    _wait(app, lambda: idle_with(StatusLevel.PENDING))
    home.close()
    assert not home.status_timer.isActive()


def test_periodic_refresh_waits_while_a_project_is_open(app, store, tmp_path: Path) -> None:
    _register(store, tmp_path, "SE-AAA")
    home = ProjectsWindow(store)
    home.show()
    _wait(app, lambda: not home.status_checker.running)
    checks = []
    home.status_checker.start = lambda projects: checks.append(projects)

    home.project_window = object()
    home.status_timer.timeout.emit()
    assert not checks

    home.project_window = None
    home.status_timer.timeout.emit()
    assert len(checks) == 1
    home.close()


def test_update_notice_follows_language_and_theme(app, store) -> None:
    home = ProjectsWindow(store)
    home.show()
    home.show_update_done()

    def link_color_is_drawn() -> bool:
        app.processEvents()
        image = home.update_available_label.grab().toImage()
        link = app.palette().link().color().name()
        return any(
            image.pixelColor(x, y).name() == link
            for x in range(image.width())
            for y in range(image.height())
        )

    for _ in range(2):
        home.toggle_theme()
        assert link_color_is_drawn()
    home.toggle_language()
    assert "restarted on version" in home.update_available_label.text()
    home.close()


def _shown_names(home: ProjectsWindow) -> list[str]:
    header = home.table.verticalHeader()
    return [
        home.table.item(header.logicalIndex(position), projects_window_module.NAME_COLUMN).text()
        for position in range(home.table.rowCount())
    ]


def _status(level: StatusLevel, day: int | None) -> ProjectStatus:
    backup = datetime(2026, 12, day) if day else None
    reasons = {
        StatusLevel.ERROR: (StatusReason.ATU_MISSING,),
        StatusLevel.ATU_NEWER: (StatusReason.ATU_NEWER,),
        StatusLevel.PENDING: (StatusReason.OUTDATED,),
        StatusLevel.OK: (),
    }[level]
    return ProjectStatus(tuple(StatusIssue(reason) for reason in reasons), backup)


def test_header_click_cycles_ascending_descending_and_default(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(ProjectsWindow, "check_statuses", lambda self: None)
    first, second, third, fourth = (
        _register(store, tmp_path, name) for name in ("SE-AAA", "SE-BBB", "SE-CCC", "SE-DDD")
    )
    home = ProjectsWindow(store)
    home.statuses = {
        first.project_id: _status(StatusLevel.OK, 10),
        second.project_id: _status(StatusLevel.ERROR, None),
        third.project_id: _status(StatusLevel.PENDING, 5),
    }
    click = home.table.horizontalHeader().sectionClicked.emit
    backup = projects_window_module.BACKUP_COLUMN
    default = ["SE-BBB", "SE-CCC", "SE-AAA", "SE-DDD"]
    home._apply_sort()
    assert _shown_names(home) == default

    click(backup)
    assert _shown_names(home) == ["SE-CCC", "SE-AAA", "SE-BBB", "SE-DDD"]
    assert home.table.horizontalHeaderItem(backup).text().endswith("▲")
    click(backup)
    assert _shown_names(home) == ["SE-AAA", "SE-CCC", "SE-BBB", "SE-DDD"]
    assert home.table.horizontalHeaderItem(backup).text().endswith("▼")
    click(backup)
    assert _shown_names(home) == default
    assert not home.table.horizontalHeaderItem(backup).text().endswith(("▲", "▼"))

    click(projects_window_module.STATUS_COLUMN)
    assert _shown_names(home) == default
    click(projects_window_module.STATUS_COLUMN)
    assert _shown_names(home) == ["SE-AAA", "SE-CCC", "SE-BBB", "SE-DDD"]
    by_name = ["SE-DDD", "SE-CCC", "SE-BBB", "SE-AAA"]
    click(projects_window_module.NAME_COLUMN)
    click(projects_window_module.NAME_COLUMN)
    assert _shown_names(home) == by_name
    click(projects_window_module.SHORTCUTS_COLUMN)
    assert _shown_names(home) == by_name


@pytest.mark.parametrize("clicks", [0, 1, 2])
def test_equal_statuses_stay_in_alphabetical_order(
    app, store, tmp_path: Path, monkeypatch, clicks: int
) -> None:
    monkeypatch.setattr(ProjectsWindow, "check_statuses", lambda self: None)
    levels = {
        "SE-EEE": StatusLevel.ERROR,
        "SE-DDD": StatusLevel.OK,
        "SE-CCC": StatusLevel.ATU_NEWER,
        "SE-BBB": StatusLevel.OK,
        "SE-AAA": StatusLevel.ERROR,
    }
    home = ProjectsWindow(store)
    home.statuses = {
        _register(store, tmp_path, name).project_id: _status(level, 1)
        for name, level in levels.items()
    }
    home.reload_projects()

    for _ in range(clicks):
        home.table.horizontalHeader().sectionClicked.emit(projects_window_module.STATUS_COLUMN)

    expected = ["SE-AAA", "SE-EEE", "SE-CCC", "SE-BBB", "SE-DDD"]
    if clicks == 2:
        expected = ["SE-BBB", "SE-DDD", "SE-CCC", "SE-AAA", "SE-EEE"]
    assert _shown_names(home) == expected


def test_sorted_rows_keep_their_project_and_the_choice_is_remembered(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(ProjectsWindow, "check_statuses", lambda self: None)
    first = _register(store, tmp_path, "SE-AAA")
    second = _register(store, tmp_path, "SE-BBB")
    opened: list[Path] = []
    monkeypatch.setattr(
        ProjectsWindow, "open_folder", lambda self, folder, _label: opened.append(folder)
    )
    home = ProjectsWindow(store)
    name = projects_window_module.NAME_COLUMN
    home.table.horizontalHeader().sectionClicked.emit(name)
    home.table.horizontalHeader().sectionClicked.emit(name)

    # Saving a project rewrites the shared preferences and must keep the order.
    config_store = ProjectConfigStore(store, first)
    config_store.save(replace(config_store.load(), theme="light"))
    reopened = ProjectsWindow(store)

    assert _shown_names(reopened) == ["SE-BBB", "SE-AAA"]
    row = reopened.table.verticalHeader().logicalIndex(0)
    reopened.table.selectRow(row)
    assert reopened.selected_project().project_id == second.project_id
    _shortcut_buttons(reopened, row)[1].click()
    assert opened == [second.atu_path]


def test_synced_folder_notice_appears_once_per_project_or_for_large_files(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    project = replace(
        _register(store, tmp_path, "SE-AAA"),
        atu_path=tmp_path / "OneDrive" / "ATU",
        his_path=tmp_path / "OneDrive" / "HIS",
    )
    store.save_project(project)
    notices: list[str] = []
    monkeypatch.setattr(
        main_window_module,
        "show_timed_notice",
        lambda _parent, *, title, text: notices.append(text),
    )
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    large = tmp_path / "SE-AAA_GRANDE.rdb"
    with large.open("wb") as file:
        file.truncate(101 * 1024 * 1024)

    def open_window() -> MainWindow:
        window = MainWindow(
            project_store=ProjectConfigStore(store, store.load_project(project.project_id)),
            auto_startup_dialogs=False,
        )
        return window

    window = open_window()
    window._notify_synced_folders([])
    window._notify_synced_folders([])
    assert len(notices) == 1
    window = open_window()
    window._notify_synced_folders([])
    assert len(notices) == 1

    plan = SimpleNamespace(
        status=BackupStatus.ALREADY_CURRENT, source_files=(large,), source_file=large
    )
    window._notify_synced_folders([plan])
    assert len(notices) == 1, "a file that will not be written does not matter"
    plan.status = BackupStatus.STORED
    window._notify_synced_folders([plan])
    assert len(notices) == 2
    assert "SE-AAA_GRANDE.rdb (101 MB)" in notices[-1]


def test_only_a_real_failure_shows_a_notice(app, store, monkeypatch) -> None:
    incident = PreviousSessionIncident(
        session_id="session",
        started_at="2026-12-23T09:00:00+00:00",
        last_seen_at="2026-12-23T09:10:00+00:00",
        executable="IED_Backup_Manager.exe",
        pid=123,
    )
    failed: list[PreviousSessionIncident] = []
    notices: list[str] = []
    monkeypatch.setattr(app_window_module, "pending_previous_sessions", lambda: (incident,))
    monkeypatch.setattr(
        failure_checker_module, "find_failed_sessions", lambda _items: tuple(failed)
    )
    monkeypatch.setattr(
        app_window_module,
        "confirm_open_logs",
        lambda _parent, *, time, language: notices.append(time) or False,
    )
    resolved: list[PreviousSessionIncident] = []
    monkeypatch.setattr(app_window_module, "resolve_incident", resolved.append)
    home = ProjectsWindow(store)

    home.failed_sessions = None
    home.check_previous_failures()
    _wait(app, lambda: home.failed_sessions == ())
    app.processEvents()
    assert notices == []

    failed.append(incident)
    home = ProjectsWindow(store)
    home.check_previous_failures()
    _wait(app, lambda: notices)
    assert len(notices) == 1
    assert resolved == [incident]


def test_unsaved_notice_flag_does_not_stop_the_backup(app, store, tmp_path, monkeypatch) -> None:
    project = replace(
        _register(store, tmp_path, "SE-AAA"),
        atu_path=tmp_path / "OneDrive" / "ATU",
        his_path=tmp_path / "OneDrive" / "HIS",
    )
    store.save_project(project)
    monkeypatch.setattr(main_window_module, "show_timed_notice", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    window = MainWindow(
        project_store=ProjectConfigStore(store, project), auto_startup_dialogs=False
    )

    def locked(_config) -> None:
        raise PermissionError("locked")

    monkeypatch.setattr(window.config_store, "save", locked)

    window._notify_synced_folders([])

    assert window.config.synced_folder_notified


def test_only_the_confirmed_plans_are_executed(app, store, tmp_path, monkeypatch) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    shutil.copy(EXAMPLES / "SE-AAA_COMENTARIO-GENERICO_20260712_1035.rdb", project.project_dir)
    started: list[object] = []
    monkeypatch.setattr(
        MainWindow, "_start_backup_worker", lambda self, plans, *_args: started.append(plans)
    )
    window = MainWindow(
        project_store=ProjectConfigStore(store, project), auto_startup_dialogs=False
    )
    window.stage_input.setCurrentIndex(1)
    _wait(app, lambda: _preview_idle(window) and bool(window.current_plans))
    confirmed = window.current_plans

    def refresh_while_asking(*_args, **_kwargs):
        window.current_plans = [*confirmed, *confirmed]
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(main_window_module, "question_yes_no", refresh_while_asking)

    window.generate_backup()

    assert started == [confirmed]


def test_selection_stays_visible_after_sorting(app, store, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(ProjectsWindow, "check_statuses", lambda self: None)
    for index in range(30):
        _register(store, tmp_path, f"SE-{index:03d}")
    home = ProjectsWindow(store)
    home.show()
    home.table.selectRow(0)
    for _ in range(2):
        home.table.horizontalHeader().sectionClicked.emit(projects_window_module.NAME_COLUMN)
    app.processEvents()

    rect = home.table.visualItemRect(home.table.item(0, projects_window_module.NAME_COLUMN))
    assert home.table.viewport().rect().intersects(rect)


def test_inactive_project_keeps_its_data_and_is_not_checked(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    _register(store, tmp_path, "SE-AAA")
    finished = _register(store, tmp_path, "SE-BBB")
    checked: list[str] = []
    monkeypatch.setattr(
        project_status_checker_module,
        "check_project_status",
        lambda *, project_dir, **_kwargs: checked.append(project_dir.name) or ProjectStatus(),
    )
    home = ProjectsWindow(store)

    def settled() -> bool:
        return not home.status_checker.running

    def shown() -> list[str]:
        name = projects_window_module.NAME_COLUMN
        return [
            home.table.item(row, name).text()
            for row in range(home.table.rowCount())
            if not home.table.isRowHidden(row)
        ]

    _wait(app, settled)
    home.table.selectRow(1)
    checked.clear()
    home.active_button.click()
    _wait(app, settled)

    assert checked == ["SE-AAA"]
    assert store.load_project(finished.project_id) == replace(finished, active=False)
    assert shown() == ["SE-AAA", "SE-BBB"]
    assert home.selected_project().project_id == finished.project_id

    home.filter_buttons[projects_window_module.INACTIVE_FILTER].click()
    assert shown() == ["SE-BBB"]
    assert home.filter_buttons[projects_window_module.INACTIVE_FILTER].text().endswith(" 1")
    home.table.selectRow(1)
    assert home.path_label.full_text == str(finished.project_dir)
    assert home.reason_label.full_text == "Inativo: o status não é verificado."
    assert home.active_button.text() == "Reativar"

    # Saving from the backup window keeps the project inactive.
    config_store = ProjectConfigStore(store, store.load_project(finished.project_id))
    config_store.save(replace(config_store.load(), project_types=("digsi5",)))
    assert not store.load_project(finished.project_id).active

    checked.clear()
    home.active_button.click()
    _wait(app, settled)
    assert checked == ["SE-AAA", "SE-BBB"]
    assert store.load_project(finished.project_id).active


def test_list_with_only_inactive_projects_checks_nothing(app, store, tmp_path: Path) -> None:
    project = _register(store, tmp_path, "SE-AAA")
    store.save_project(replace(project, active=False))

    home = ProjectsWindow(store)

    assert not home.status_checker.running
    assert not home.refresh_button.isEnabled()
    assert home.selected_project() is None
    home.filter_buttons[projects_window_module.INACTIVE_FILTER].click()
    assert not home.table.isRowHidden(0)


def test_duplicate_of_an_inactive_project_is_active(app, store, tmp_path: Path) -> None:
    project = replace(_register(store, tmp_path, "SE-AAA"), active=False)
    folder = tmp_path / "SE-DDD"
    folder.mkdir()
    dialog = ProjectDialog(store=store, project=project, is_new=True)
    dialog.folder_input.setText(str(folder))

    dialog.save()

    assert dialog.project.active


def test_inactive_projects_come_last_in_status_order(
    app, store, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(ProjectsWindow, "check_statuses", lambda self: None)
    inactive = _register(store, tmp_path, "SE-AAA")
    store.save_project(replace(inactive, active=False))
    _register(store, tmp_path, "SE-BBB")
    healthy = _register(store, tmp_path, "SE-CCC")
    broken = _register(store, tmp_path, "SE-DDD")
    home = ProjectsWindow(store)
    home.statuses = {
        healthy.project_id: _status(StatusLevel.OK, 1),
        broken.project_id: _status(StatusLevel.ERROR, 1),
    }
    home.reload_projects()

    def click(column: int) -> None:
        home.table.horizontalHeader().sectionClicked.emit(column)

    # SE-BBB is active, but its status is not known yet.
    assert _shown_names(home) == ["SE-DDD", "SE-CCC", "SE-BBB", "SE-AAA"]
    click(projects_window_module.STATUS_COLUMN)
    click(projects_window_module.STATUS_COLUMN)
    assert _shown_names(home) == ["SE-CCC", "SE-DDD", "SE-BBB", "SE-AAA"]
    click(projects_window_module.NAME_COLUMN)
    assert _shown_names(home) == ["SE-AAA", "SE-BBB", "SE-CCC", "SE-DDD"]
