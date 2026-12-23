from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QTableWidget

import src.gui.theme as gui_theme
from src.config.config_manager import AppConfig, HistoryCleanupConfig, load_config, save_config
from src.core.app_logging import PreviousSessionIncident
from src.core.backup_models import BackupPlan, BackupStatus, BackupSummary
from src.core.update_checker import UpdateCheckResult
from src.gui import app_window as app_window_module
from src.gui import main_window as main_window_module
from src.gui.app import parse_args
from src.gui.backup_confirmation import execution_confirmation_message, integrity_conflict_details
from src.gui.backup_worker import BackupProgressEvent
from src.gui.execution_summary_dialog import _summary_rows
from src.gui.history_cleanup_window import HistoryCleanupWindow
from src.gui.main_window import MainWindow
from src.gui.message_box import translate_yes_no_buttons
from src.gui.preview_table import (
    destination_display_text,
    populate_preview_table,
    source_files_text,
)
from src.gui.summary_text import format_summary_text
from src.gui.theme import ThemedComboBox, apply_theme


@pytest.fixture(autouse=True)
def no_deferred_startup_work(monkeypatch) -> None:
    """Keep timers from firing later, inside another test that runs the event loop."""

    monkeypatch.setattr(MainWindow, "schedule_startup_dialogs", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)


def test_smoke_test_exit_argument_is_available_only_for_automated_validation(monkeypatch) -> None:
    monkeypatch.setattr(
        "sys.argv",
        ["ied-backup-manager", "--smoke-test-exit-ms", "1500"],
    )

    assert parse_args().smoke_test_exit_ms == 1500


def test_source_files_text_shows_first_file_and_extra_count(tmp_path: Path) -> None:
    first = tmp_path / "SE-AAA_COMENTARIO.dz5"
    second = tmp_path / "SE-AAA_COMENTARIO.rdb"

    assert source_files_text((first,)) == "SE-AAA_COMENTARIO.dz5"
    assert source_files_text((first, second)) == "SE-AAA_COMENTARIO.dz5 + 1"
    assert source_files_text(()) == "-"


def test_yes_no_message_buttons_use_app_language() -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    message = QMessageBox()
    message.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )

    translate_yes_no_buttons(message, "pt_BR")

    assert message.button(QMessageBox.StandardButton.Yes).text() == "Sim"
    assert message.button(QMessageBox.StandardButton.No).text() == "Não"


def test_declining_crash_diagnostics_does_not_query_windows(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    incident = PreviousSessionIncident(
        session_id="session",
        started_at="2026-09-11T20:21:30+00:00",
        last_seen_at="2026-09-11T20:21:40+00:00",
        executable=r"C:\Projects\IED_Backup_Manager.exe",
        pid=123,
    )
    resolved = []
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    monkeypatch.setattr(app_window_module, "pending_previous_session", lambda: incident)
    monkeypatch.setattr(
        app_window_module,
        "question_yes_no",
        lambda *args, **kwargs: QMessageBox.StandardButton.No,
    )
    monkeypatch.setattr(
        app_window_module,
        "collect_windows_crash_diagnostics",
        lambda _incident: (_ for _ in ()).throw(AssertionError("unexpected query")),
    )
    monkeypatch.setattr(
        app_window_module,
        "resolve_pending_incident",
        lambda: resolved.append(True),
    )
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)

    window._offer_previous_crash_diagnostics()

    assert resolved == [True]


def test_update_notice_links_download_and_release_notes(monkeypatch, tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)

    window._on_update_check_finished(
        UpdateCheckResult(
            current_version="1.17.1",
            latest_version="1.18.0",
            release_url="https://example.invalid/download.exe",
            release_page_url="https://example.invalid/releases/v1.18.0",
            update_available=True,
        )
    )

    notice = window.update_available_label.text()
    assert "https://example.invalid/download.exe" in notice
    assert "https://example.invalid/releases/v1.18.0" in notice
    assert "O que há de novo?" in notice


def test_format_summary_text_uses_translated_labels() -> None:
    summary = BackupSummary(
        total=2,
        stored=1,
        replaced_current=0,
        archived_history=1,
        atu_duplicates=0,
        sha_conflicts=0,
        skipped_older=0,
        already_current=0,
    )

    text = format_summary_text(summary, "pt_BR")

    assert "Total analisado: 2" in text
    assert "Novos backups criados: 1" in text
    assert "Históricos arquivados: 1" in text


def test_execution_summary_rows_hide_zero_values() -> None:
    summary = BackupSummary(
        total=10,
        stored=0,
        replaced_current=1,
        archived_history=0,
        atu_duplicates=0,
        sha_conflicts=0,
        skipped_older=0,
        already_current=9,
    )

    rows = _summary_rows(summary, "pt_BR")

    assert rows == [
        ("Total analisado", 10),
        ("ATU atualizado", 1),
        ("Já estavam atuais", 9),
    ]


def test_populate_preview_table_writes_plan_columns(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    source = tmp_path / "SE-AAA_COMENTARIO.dz5"
    plan = BackupPlan(
        source_file=source,
        backup_name="DIGSI5-V10.00_SE-AAA_2026-06-22_13h50_COLABORADOR EXEMPLO_DEV.zip",
        destination_path=tmp_path / "IED-ATU" / "backup.zip",
        status="stored",
        software="DIGSI5-V10.00",
        project="SE-AAA",
        timestamp_text="2026-06-22_13h50",
        collaborator="COLABORADOR EXEMPLO",
        stage="DEV",
        project_type_key="digsi",
        project_type_label="DIGSI 5 (.dz5)",
        source_files=(source,),
    )
    table = QTableWidget()
    table.setColumnCount(6)

    populate_preview_table(table, plans=[plan], duplicate_plans=[], language="pt_BR")

    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "Novo"
    assert table.item(0, 1).text() == "SE-AAA_COMENTARIO.dz5"
    assert table.item(0, 2).text() == "SE-AAA"
    assert table.item(0, 5).text() == "ATU\\backup.zip"
    assert table.item(0, 5).toolTip() == str(tmp_path / "IED-ATU" / "backup.zip")

    light_status_color = table.item(0, 0).foreground().color().name()
    populate_preview_table(
        table,
        plans=[plan],
        duplicate_plans=[],
        language="pt_BR",
        theme="dark",
    )
    assert table.item(0, 0).foreground().color().name() != light_status_color


def test_destination_display_text_uses_storage_folder_alias(tmp_path: Path) -> None:
    assert destination_display_text(tmp_path / "IED-ATU" / "backup.zip") == "ATU\\backup.zip"
    assert destination_display_text(tmp_path / "IED-HIS" / "backup.zip") == "HIS\\backup.zip"
    assert destination_display_text(tmp_path / "OUTROS" / "backup.zip") == "backup.zip"


def test_confirmation_helpers_format_execution_and_conflicts(tmp_path: Path) -> None:
    source = tmp_path / "SE-AAA_COMENTARIO.dz5"
    plan = BackupPlan(
        source_file=source,
        backup_name="DIGSI5-V10.00_SE-AAA_2026-06-22_13h50_COLABORADOR EXEMPLO_DEV.zip",
        destination_path=tmp_path / "IED-ATU" / "backup.zip",
        status="sha_conflict",
        software="DIGSI5-V10.00",
        project="SE-AAA",
        timestamp_text="2026-06-22_13h50",
        collaborator="COLABORADOR EXEMPLO",
        stage="DEV",
        project_type_key="digsi5",
        project_type_label="DIGSI 5 (.dz5)",
        source_files=(source,),
    )
    summary = BackupSummary(
        total=1,
        stored=1,
        replaced_current=0,
        archived_history=0,
        atu_duplicates=0,
        sha_conflicts=0,
        skipped_older=0,
        already_current=0,
    )

    assert "SE-AAA_COMENTARIO.dz5 -> backup.zip" in integrity_conflict_details([plan])
    assert "Serão processados 1 backups." in execution_confirmation_message(
        summary,
        fix_duplicates=False,
        language="pt_BR",
    )


def test_cross_software_choice_keep_preserves_both_backups(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    monkeypatch.setattr(main_window_module, "ask_software_choice", lambda *args, **kwargs: "keep")
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    window.config = AppConfig(
        collaborator="COLABORADOR EXEMPLO",
        atu_path=tmp_path / "ATU",
        his_path=tmp_path / "HIS",
    )
    existing = (
        window.config.atu_path
        / "QUICKSET-V8.0.2_SE-AAA_2026-06-20_10h00_COLABORADOR EXEMPLO_DEV.zip"
    )
    window.current_plans = [_software_choice_plan(tmp_path, existing)]

    assert window._resolve_software_choices() is True
    assert window.current_plans[0].status == BackupStatus.STORED
    assert window.current_plans[0].additional_current_backups == ()


def test_onedrive_sync_checkbox_persists_choice_across_other_config_changes(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR EXEMPLO",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
        ),
    )
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)

    assert window.onedrive_sync_checkbox.isChecked()

    window.onedrive_sync_checkbox.setChecked(False)
    window.toggle_language()

    assert load_config(tmp_path / "config.json").verify_onedrive_sync is False
    reopened = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    assert not reopened.onedrive_sync_checkbox.isChecked()


def test_onedrive_sync_option_is_available_only_inside_onedrive(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR EXEMPLO",
            atu_path=tmp_path / "OneDrive" / "ATU",
            his_path=tmp_path / "Local" / "HIS",
        ),
    )
    monkeypatch.setattr(
        main_window_module,
        "is_in_onedrive",
        lambda folder: "OneDrive" in folder.parts,
    )

    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    window._prepare_onedrive_verification()

    assert window.onedrive_sync_checkbox.isChecked()
    assert not window.onedrive_sync_checkbox.isEnabled()
    assert "HIS" in window.onedrive_sync_checkbox.toolTip()
    assert window.verify_sync_for_batch is False

    window.config = replace(window.config, his_path=tmp_path / "OneDrive" / "HIS")
    window._prepare_onedrive_verification()

    assert window.onedrive_sync_checkbox.isEnabled()
    assert window.verify_sync_for_batch is True


class _DialogClosedDuringSetValue:
    """Progress dialog whose setValue runs the pending "finished" handler, like Qt does."""

    def __init__(self, window: MainWindow) -> None:
        self.window = window
        self.labels: list[str] = []
        self.values: list[int] = []

    def setMaximum(self, value: int) -> None:  # noqa: N802 - mirrors the Qt API
        _ = value

    def setLabelText(self, text: str) -> None:  # noqa: N802 - mirrors the Qt API
        self.labels.append(text)

    def setValue(self, value: int) -> None:  # noqa: N802 - mirrors the Qt API
        self.values.append(value)
        self.window.progress_dialog = None


def test_progress_handlers_survive_dialog_closing_during_set_value(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)

    sync_dialog = _DialogClosedDuringSetValue(window)
    window.progress_dialog = sync_dialog
    window._on_sync_progress(1, 2)

    assert sync_dialog.values == [1]
    assert "1" in sync_dialog.labels[0]

    backup_dialog = _DialogClosedDuringSetValue(window)
    window.progress_dialog = backup_dialog
    window._on_backup_progress(
        BackupProgressEvent(
            index=1,
            total=1,
            file_text="SE-EXEMPLO.rdb",
            phase="zip",
            current_bytes=5,
            total_bytes=10,
        )
    )

    assert backup_dialog.values == [500]
    assert window.progress_dialog is None


def test_cross_software_choice_replace_marks_existing_for_history(
    monkeypatch,
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    monkeypatch.setattr(
        main_window_module,
        "ask_software_choice",
        lambda *args, **kwargs: "replace",
    )
    monkeypatch.setattr(
        main_window_module,
        "question_yes_no",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    window.config = AppConfig(
        collaborator="COLABORADOR EXEMPLO",
        atu_path=tmp_path / "ATU",
        his_path=tmp_path / "HIS",
    )
    existing = (
        window.config.atu_path
        / "QUICKSET-V8.0.2_SE-AAA_2026-06-20_10h00_COLABORADOR EXEMPLO_DEV.zip"
    )
    window.current_plans = [_software_choice_plan(tmp_path, existing)]

    assert window._resolve_software_choices() is True
    assert window.current_plans[0].status == BackupStatus.REPLACED_CURRENT
    assert window.current_plans[0].additional_current_backups == (existing,)


def _software_choice_plan(tmp_path: Path, existing: Path) -> BackupPlan:
    source = tmp_path / "SE-AAA_COMENTARIO.dz5"
    return BackupPlan(
        source_file=source,
        backup_name="DIGSI5-V10.00_SE-AAA_2026-06-22_13h50_COLABORADOR EXEMPLO_DEV.zip",
        destination_path=tmp_path / "ATU" / "new.zip",
        status=BackupStatus.SOFTWARE_CHOICE,
        software="DIGSI5-V10.00",
        project="SE-AAA",
        timestamp_text="2026-06-22_13h50",
        collaborator="COLABORADOR EXEMPLO",
        stage="DEV",
        project_type_key="digsi5",
        project_type_label="DIGSI 5 (.dz5)",
        source_files=(source,),
        covered_software_families=("DIGSI5",),
        other_current_backups=(existing,),
    )


def test_history_cleanup_window_shows_candidates(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    his_path = tmp_path / "HIS"
    his_path.mkdir()
    (his_path / "DIGSI5-V10.00_SE-AAA_2026-01-01_10h00_COLABORADOR_DEV.zip").write_bytes(
        b"old"
    )
    (his_path / "DIGSI5-V10.00_SE-AAA_2026-02-01_10h00_COLABORADOR_DEV.zip").write_bytes(
        b"latest"
    )
    config = AppConfig(
        collaborator="COLABORADOR",
        atu_path=tmp_path / "ATU",
        his_path=his_path,
    )

    window = HistoryCleanupWindow(
        config_path=tmp_path / "config.json",
        config=config,
        language="pt_BR",
    )

    assert window.windowTitle() == "Limpeza HIS"
    assert window.retention_input.minimumWidth() == 100
    assert window.retention_input.minimumHeight() == 30
    assert window.table.rowCount() == 1
    assert window.table.item(0, 0).checkState() == Qt.CheckState.Unchecked
    assert window.table.item(0, 1).text().startswith("DIGSI5-V10.00_SE-AAA_2026-01-01")


def test_history_cleanup_window_uses_checked_candidates(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    his_path = tmp_path / "HIS"
    his_path.mkdir()
    first = his_path / "DIGSI5-V10.00_SE-AAA_2026-01-01_10h00_COLABORADOR_DEV.zip"
    second = his_path / "DIGSI5-V10.00_SE-AAA_2026-01-02_10h00_COLABORADOR_DEV.zip"
    latest = his_path / "DIGSI5-V10.00_SE-AAA_2026-02-01_10h00_COLABORADOR_DEV.zip"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    latest.write_bytes(b"latest")
    config = AppConfig(
        collaborator="COLABORADOR",
        atu_path=tmp_path / "ATU",
        his_path=his_path,
    )
    window = HistoryCleanupWindow(
        config_path=tmp_path / "config.json",
        config=config,
        language="pt_BR",
    )

    assert window.table.rowCount() == 2
    assert window._selected_candidates() == []
    window.table.item(1, 0).setCheckState(Qt.CheckState.Checked)

    selected = window._selected_candidates()

    assert len(selected) == 1
    assert selected[0].path == second


def test_manual_history_cleanup_notice_does_not_delete_files(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    his_path = tmp_path / "HIS"
    atu_path = tmp_path / "ATU"
    his_path.mkdir()
    atu_path.mkdir()
    old_backup = his_path / "DIGSI5-V10.00_SE-AAA_2026-01-01_10h00_COLABORADOR_DEV.zip"
    latest_backup = his_path / "DIGSI5-V10.00_SE-AAA_2026-02-01_10h00_COLABORADOR_DEV.zip"
    old_backup.write_bytes(b"old")
    latest_backup.write_bytes(b"latest")
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=atu_path,
            his_path=his_path,
            history_cleanup=HistoryCleanupConfig(retention_days=30),
        ),
    )
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)

    message = window._handle_history_cleanup_after_backup()

    assert "Limpeza HIS" in message
    assert old_backup.exists()
    assert latest_backup.exists()


def test_startup_sequence_delays_preview_when_instructions_are_enabled(
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
            show_startup_instructions=True,
        ),
    )

    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=True)

    assert window.startup_sequence_active is True
    assert not window.preview_refresh_timer.isActive()


def test_startup_sequence_allows_direct_preview_when_instructions_are_disabled(
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
            show_startup_instructions=False,
        ),
    )

    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=True)

    assert window.startup_sequence_active is False
    assert window.preview_refresh_timer.isActive()


def test_theme_toggle_applies_and_persists_explicit_preference(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    save_config(
        tmp_path / "config.json",
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
            theme="light",
            show_startup_instructions=False,
        ),
    )
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    window.resize(1200, 720)
    # Style metrics exist only after the first polish, as on a visible window.
    window.grab()
    window.centralWidget().layout().activate()

    assert window.current_theme == "light"
    assert window.theme_button.text() == "☾"
    assert window.stage_input.itemText(0) == "Selecione uma etapa"
    assert "QGroupBox" in app.styleSheet()
    assert "QComboBox QAbstractItemView" in app.styleSheet()
    light_geometry = (
        window.summary_group.geometry(),
        window.preview_group.geometry(),
        window.action_group.geometry(),
    )

    window.toggle_theme()
    window.centralWidget().layout().activate()

    assert window.current_theme == "dark"
    assert window.theme_button.text() == "☀"
    assert "QGroupBox" in app.styleSheet()
    assert (
        window.summary_group.geometry(),
        window.preview_group.geometry(),
        window.action_group.geometry(),
    ) == light_geometry
    assert parse_config_json(tmp_path / "config.json")["theme"] == "dark"
    window.close()


def test_system_theme_applies_a_complete_matching_palette(monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(gui_theme, "effective_theme", lambda _app, _preference: "dark")

    resolved = apply_theme(app, None)

    assert resolved == "dark"
    assert app.font().family() == "Segoe UI"
    assert app.font().pointSize() == 10
    assert app.palette().window().color().name() == "#202328"
    assert app.palette().buttonText().color().name() == "#e6e9ed"
    assert "font-weight: 600" in app.styleSheet()
    assert "QSpinBox::up-button, QSpinBox::down-button" in app.styleSheet()
    assert "subcontrol-origin: border" in app.styleSheet()


def test_native_title_bar_uses_windows_10_and_11_theme_bridge(monkeypatch) -> None:
    calls = []

    class FakeWindow:
        def winId(self) -> int:
            return 12345

    monkeypatch.setattr(gui_theme.sys, "platform", "win32")
    monkeypatch.setattr(
        gui_theme,
        "_set_windows_title_bar_dark",
        lambda handle, enabled: calls.append((handle, enabled)) or True,
    )

    assert gui_theme.sync_native_title_bar(FakeWindow(), "dark") is True
    assert calls == [(12345, True)]


def test_theme_combo_popup_uses_uniform_frame() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")
    combo = ThemedComboBox()
    combo.addItems(["Selecione uma etapa", "DEV"])
    combo.showPopup()

    popup = combo.view().window()
    margins = popup.layout().contentsMargins()
    assert popup.frameShape() == popup.Shape.Box
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (1, 1, 1, 1)
    assert popup.palette().windowText().color().name() == "#7f8c99"
    image = popup.grab().toImage()
    border_colors = {
        image.pixelColor(image.width() // 2, 0).name(),
        image.pixelColor(0, image.height() // 2).name(),
        image.pixelColor(image.width() - 1, image.height() // 2).name(),
        image.pixelColor(image.width() // 2, image.height() - 1).name(),
    }
    assert border_colors == {"#7f8c99"}

    combo.hidePopup()
    combo.close()


def parse_config_json(path: Path) -> dict:
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def test_windows_are_destroyed_before_interpreter_shutdown() -> None:
    import shiboken6
    from PySide6.QtWidgets import QApplication, QDialog, QWidget

    from src.gui.shutdown import destroy_windows

    app = QApplication.instance() or QApplication([])
    window = QWidget()
    dialog = QDialog(window)

    destroy_windows()

    assert not shiboken6.isValid(window)
    assert not shiboken6.isValid(dialog)
    assert shiboken6.isValid(app)
