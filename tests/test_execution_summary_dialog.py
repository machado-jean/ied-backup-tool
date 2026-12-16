from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QPushButton

from src.core.backup_models import BackupSummary
from src.core.i18n import ui_text
from src.gui.execution_summary_dialog import show_execution_summary_dialog

SUMMARY = BackupSummary(
    total=1,
    stored=1,
    replaced_current=0,
    archived_history=0,
    atu_duplicates=0,
    sha_conflicts=0,
    skipped_older=0,
    already_current=0,
)


def _shown_button_texts(monkeypatch: pytest.MonkeyPatch, **kwargs) -> list[str]:
    QApplication.instance() or QApplication([])
    texts: list[str] = []

    def fake_exec(dialog: QDialog) -> int:
        texts.extend(button.text() for button in dialog.findChildren(QPushButton))
        return 0

    monkeypatch.setattr(QDialog, "exec", fake_exec)
    show_execution_summary_dialog(
        None,
        title="Resumo",
        summary=SUMMARY,
        language="pt_BR",
        open_atu_action=lambda: None,
        **kwargs,
    )
    return texts


def test_summary_offers_open_atu_when_onedrive_sync_is_pending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    texts = _shown_button_texts(
        monkeypatch,
        sync_message="pendente",
        sync_pending=True,
    )

    assert ui_text("open_atu", "pt_BR") in texts


def test_summary_hides_open_atu_when_onedrive_sync_completed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    texts = _shown_button_texts(
        monkeypatch,
        sync_message="sincronizado",
        sync_pending=False,
    )

    assert ui_text("open_atu", "pt_BR") not in texts
