from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QWidget

from src.gui import storage_paths


@pytest.mark.parametrize(
    ("warn_synced_folders", "expected_warnings"),
    [(True, 1), (False, 0)],
)
def test_synced_folder_warning_can_be_skipped(
    monkeypatch,
    tmp_path: Path,
    warn_synced_folders: bool,
    expected_warnings: int,
) -> None:
    app = QApplication.instance() or QApplication([])
    _ = app
    synced = tmp_path / "OneDrive - Empresa"
    (synced / "ATU").mkdir(parents=True)
    (synced / "HIS").mkdir()
    warnings: list[str] = []
    monkeypatch.setattr(
        storage_paths.QMessageBox,
        "warning",
        lambda parent, title, text: warnings.append(title),
    )

    ready = storage_paths.confirm_storage_paths_ready(
        parent=QWidget(),
        atu_path=synced / "ATU",
        his_path=synced / "HIS",
        language="pt",
        warn_synced_folders=warn_synced_folders,
    )

    assert ready is True
    assert len(warnings) == expected_warnings
