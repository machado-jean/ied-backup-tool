from pathlib import Path

import pytest

from src.core.path_validation import (
    StoragePathValidationError,
    create_missing_storage_paths,
    synced_folder_labels,
    validate_storage_paths,
)


def test_validate_storage_paths_rejects_same_folder(tmp_path: Path) -> None:
    folder = tmp_path / "ATU"
    folder.mkdir()

    with pytest.raises(StoragePathValidationError, match="mesma pasta"):
        validate_storage_paths(folder, folder)


def test_validate_storage_paths_rejects_files(tmp_path: Path) -> None:
    atu_file = tmp_path / "atu.txt"
    atu_file.write_text("not a folder", encoding="utf-8")
    his = tmp_path / "HIS"

    with pytest.raises(StoragePathValidationError, match="arquivo"):
        validate_storage_paths(atu_file, his)


def test_validate_storage_paths_reports_missing_folders(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"

    validation = validate_storage_paths(atu, his)

    assert validation.missing_paths == (atu, his)


def test_create_missing_storage_paths_creates_expected_folders(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    validation = validate_storage_paths(atu, his)

    create_missing_storage_paths(validation)

    assert atu.is_dir()
    assert his.is_dir()


def test_validate_storage_paths_warns_when_one_folder_is_nested(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = atu / "HIS"

    validation = validate_storage_paths(atu, his)

    assert validation.nested_warning == f"HIS esta dentro de ATU: {his}"


def test_synced_folders_are_described() -> None:
    atu = Path("C:/Users/Usuario/OneDrive - Empresa/ATU")
    his = Path("C:/Backups/HIS")

    expected = f"ATU: {atu.resolve(strict=False)} (OneDrive - Empresa)"
    assert synced_folder_labels(atu, his) == (expected,)


def test_regular_folders_are_not_described_as_synced(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"

    assert synced_folder_labels(atu, his) == ()
