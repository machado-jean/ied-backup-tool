import os
from pathlib import Path
from zipfile import ZipFile

import pytest

from src.core import storage
from src.core.storage import (
    StorageError,
    find_atu_duplicates,
    find_legacy_backup_rename_plans,
    parse_backup_filename,
    parse_legacy_backup_filename,
    quarantine_file,
    rename_legacy_backups,
    software_family,
    update_storage,
)


def test_parse_backup_filename_extracts_key_and_timestamp(tmp_path: Path) -> None:
    path = tmp_path / "DIGSI5-V10.00_SE_AAA_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    path.write_text("backup", encoding="utf-8")

    info = parse_backup_filename(path)

    assert info.key == "DIGSI5_SE_AAA"
    assert info.project == "SE_AAA"
    assert info.identity == "DIGSI5-V10.00_SE_AAA_20260612-1739"
    assert info.collaborator == "COLABORADOR EXEMPLO"
    assert info.stage == "DEV"


@pytest.mark.parametrize(
    ("software", "family"),
    [
        ("DIGSI5-V10.00", "DIGSI5"),
        ("DIGSI4-V4.95", "DIGSI4"),
        ("QUICKSET-V8.0.2-ARCHITECT-V3.2.0.28", "QUICKSET"),
        ("PCM600-V2.11", "PCM600"),
        ("INGESYS-V5.5.4", "INGESYS"),
        ("GE-MULTILIN-V8.30", "GE-MULTILIN"),
        ("IED-PACK", "IED-PACK"),
    ],
)
def test_software_family_ignores_version_but_keeps_product(
    software: str,
    family: str,
) -> None:
    assert software_family(software) == family


def test_parse_backup_filename_rejects_legacy_timestamp_pattern(tmp_path: Path) -> None:
    path = tmp_path / "DIGSI5-V10.00_SE_AAA_20260612-1739_COLABORADOR-EXEMPLO_DEV.zip"
    path.write_text("backup", encoding="utf-8")

    with pytest.raises(ValueError):
        parse_backup_filename(path)


def test_legacy_backup_rename_plan_converts_old_zip_name(tmp_path: Path) -> None:
    path = tmp_path / "DIGSI5-V10.00_SE_AAA_20260612-1739_NOME-DO-MEIO-SOBRENOME_DEV.zip"
    create_zip(path, "legacy")

    info = parse_legacy_backup_filename(path)
    plans = find_legacy_backup_rename_plans((tmp_path,))
    renamed = rename_legacy_backups(plans)

    assert info.identity == "DIGSI5-V10.00_SE_AAA_20260612-1739"
    assert info.collaborator == "NOME-DO-MEIO-SOBRENOME"
    assert len(plans) == 1
    assert renamed == [
        tmp_path / "DIGSI5-V10.00_SE_AAA_2026-06-12_17h39_NOME SOBRENOME_DEV.zip"
    ]
    assert not path.exists()
    assert renamed[0].exists()


def test_legacy_backup_rename_plan_keeps_single_collaborator_name(tmp_path: Path) -> None:
    path = tmp_path / "DIGSI5-V10.00_SE_AAA_20260612-1739_JEAN_DEV.zip"
    create_zip(path, "legacy")

    plans = find_legacy_backup_rename_plans((tmp_path,))
    renamed = rename_legacy_backups(plans)

    assert renamed == [tmp_path / "DIGSI5-V10.00_SE_AAA_2026-06-12_17h39_JEAN_DEV.zip"]


def test_update_storage_moves_previous_atu_backup_to_his(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    old = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(old, "old")
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    final_path = update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert final_path == atu / new.name
    assert read_zip_payload(final_path) == "new"
    assert not old.exists()
    assert read_zip_payload(his / old.name) == "old"


def test_update_storage_treats_version_upgrade_as_same_current_slot(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    old = atu / "DIGSI5-V9.00_SE-AAA_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(old, "old")
    new = tmp_path / "DIGSI5-V10.00_SE-AAA_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    final_path = update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert final_path == atu / new.name
    assert not old.exists()
    assert (his / old.name).exists()


def test_update_storage_keeps_other_family_without_explicit_replacement(
    tmp_path: Path,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    sel = atu / "QUICKSET-V8.0.2_SE-AAA_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(sel, "sel")
    siemens = tmp_path / "DIGSI5-V10.00_SE-AAA_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(siemens, "siemens")

    update_storage(new_backup=siemens, atu_path=atu, his_path=his)

    assert sel.exists()
    assert (atu / siemens.name).exists()
    assert not list(his.glob("*.zip"))


def test_update_storage_archives_other_family_only_when_explicitly_selected(
    tmp_path: Path,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    sel = atu / "QUICKSET-V8.0.2_SE-AAA_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(sel, "sel")
    siemens = tmp_path / "DIGSI5-V10.00_SE-AAA_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(siemens, "siemens")

    update_storage(
        new_backup=siemens,
        atu_path=atu,
        his_path=his,
        additional_current_backups=(sel,),
    )

    assert not sel.exists()
    assert (his / sel.name).exists()
    assert (atu / siemens.name).exists()


def test_atu_duplicate_detection_groups_different_versions_of_same_family(
    tmp_path: Path,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    older = atu / "DIGSI5-V9.00_SE-AAA_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    newer = atu / "DIGSI5-V10.00_SE-AAA_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(older, "old")
    create_zip(newer, "new")

    duplicates = find_atu_duplicates(atu, his)

    assert len(duplicates) == 1
    assert duplicates[0].duplicate.path == older
    assert duplicates[0].keep.path == newer


def test_update_storage_recreates_files_in_destination(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    staged = tmp_path / "staging"
    staged.mkdir()
    new = staged / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    final_path = update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert final_path == atu / new.name
    assert read_zip_payload(final_path) == "new"
    assert not new.exists()


def test_update_storage_reports_copy_progress(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    staged = tmp_path / "staging"
    staged.mkdir()
    new = staged / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")
    total_bytes = new.stat().st_size
    events = []

    update_storage(
        new_backup=new,
        atu_path=atu,
        his_path=his,
        progress_callback=lambda phase, current, total: events.append((phase, current, total)),
    )

    assert events
    assert events[0] == ("copy_current", 0, total_bytes)
    assert events[-1] == ("copy_current", total_bytes, total_bytes)


def test_update_storage_quarantines_partial_copy_when_destination_copy_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    staged = tmp_path / "staging"
    staged.mkdir()
    new = staged / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    def fail_copy(input_file, output_file, **kwargs):
        output_file.write(input_file.read(16))
        raise OSError("disk unavailable")

    monkeypatch.setattr("src.core.storage.copy_stream_with_progress", fail_copy)

    with pytest.raises(StorageError, match="quarentena"):
        update_storage(new_backup=new, atu_path=atu, his_path=his)

    quarantine = tmp_path / "IED-QUARENTENA"
    quarantined_files = [path for path in quarantine.iterdir() if path.suffix == ".tmp"]
    notes = list(quarantine.glob("*.tmp.txt"))
    assert len(quarantined_files) == 1
    assert len(notes) == 1
    note_text = notes[0].read_text(encoding="utf-8")
    assert "Falha durante copia temporaria" in note_text
    assert "Erro original: OSError: disk unavailable" in note_text
    assert not list(atu.glob("*.zip"))
    assert new.exists()


def test_update_storage_cleans_matching_quarantine_after_success(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    quarantine = tmp_path / "IED-QUARENTENA"
    staged = tmp_path / "staging"
    staged.mkdir()
    partial = tmp_path / "partial.tmp"
    partial.write_text("partial", encoding="utf-8")
    original = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    quarantine_file(
        partial,
        quarantine_root=quarantine,
        original_path=original,
        reason="teste",
    )
    new = staged / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert not quarantine.exists()


def test_update_storage_keeps_newer_quarantine_after_success(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    quarantine = tmp_path / "IED-QUARENTENA"
    staged = tmp_path / "staging"
    staged.mkdir()
    partial = tmp_path / "partial.tmp"
    partial.write_text("partial", encoding="utf-8")
    newer_original = atu / "DIGSI5-V10.00_SE-BBB_2026-06-20_09h10_COLABORADOR EXEMPLO_DEV.zip"
    quarantine_file(
        partial,
        quarantine_root=quarantine,
        original_path=newer_original,
        reason="teste",
    )
    new = staged / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert quarantine.exists()
    assert list(quarantine.glob("*.tmp"))
    assert list(quarantine.glob("*.tmp.txt"))


def test_update_storage_keeps_different_project_in_atu(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    other = atu / "DIGSI5-V10.00_SE-GGG_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(other, "other")
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert other.exists()
    assert (atu / new.name).exists()
    assert not list(his.glob("*.zip"))


def test_update_storage_rejects_older_backup(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(current, "current")
    older = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(older, "older")

    with pytest.raises(StorageError, match="mais recente"):
        update_storage(new_backup=older, atu_path=atu, his_path=his)

    assert current.exists()
    assert not older.exists()
    assert not list(his.glob("*.zip"))


def test_update_storage_does_not_duplicate_identical_his_file(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    his.mkdir()
    old = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(old, "old atu")
    existing_his = his / old.name
    create_zip(existing_his, "old his")
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert not old.exists()
    assert read_zip_payload(existing_his) == "old his"
    assert len(list(his.glob("*.zip"))) == 1


def test_update_storage_treats_same_timestamp_with_different_stage_as_same_backup(
    tmp_path: Path,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "DIGSI5-V10.00_SE-AAA_2026-05-29_16h24_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(current, "current")
    same_identity = tmp_path / "DIGSI5-V10.00_SE-AAA_2026-05-29_16h24_OUTRO COLABORADOR_TAC.zip"
    create_zip(same_identity, "same")

    final_path = update_storage(new_backup=same_identity, atu_path=atu, his_path=his)

    assert final_path == current
    assert read_zip_payload(current) == "current"
    assert not same_identity.exists()
    assert not list(his.glob("*.zip"))


def test_same_identity_can_archive_explicit_other_family_without_replacing_current(
    tmp_path: Path,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "IED-PACK_SE-AAA_2026-06-20_10h00_COLABORADOR EXEMPLO_DEV.zip"
    individual = atu / "DIGSI5-V10.00_SE-AAA_2026-06-19_10h00_COLABORADOR EXEMPLO_DEV.zip"
    staged = tmp_path / current.name
    create_zip(current, "current")
    create_zip(individual, "individual")
    create_zip(staged, "same identity")

    final_path = update_storage(
        new_backup=staged,
        atu_path=atu,
        his_path=his,
        additional_current_backups=(individual,),
    )

    assert final_path == current
    assert read_zip_payload(current) == "current"
    assert not staged.exists()
    assert not individual.exists()
    assert (his / individual.name).exists()


def test_update_storage_validates_new_zip_before_touching_current(tmp_path: Path) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(current, "current")
    invalid = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    invalid.write_text("not a zip", encoding="utf-8")

    with pytest.raises(StorageError, match="invalido|ilegivel"):
        update_storage(new_backup=invalid, atu_path=atu, his_path=his)

    assert current.exists()
    assert read_zip_payload(current) == "current"
    assert not list(his.glob("*.zip"))


def test_update_storage_rolls_back_new_current_when_history_move_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(current, "current")
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    def fail_history(*args, **kwargs):
        raise StorageError("history unavailable")

    monkeypatch.setattr("src.core.storage.move_to_history", fail_history)

    with pytest.raises(StorageError, match="history unavailable"):
        update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert current.exists()
    assert read_zip_payload(current) == "current"
    assert not (atu / new.name).exists()


def create_zip(path: Path, payload: str) -> Path:
    with ZipFile(path, "w") as archive:
        archive.writestr("payload.txt", payload)
    return path


def read_zip_payload(path: Path) -> str:
    with ZipFile(path) as archive:
        return archive.read("payload.txt").decode("utf-8")



def test_atu_keeps_the_new_backup_once_the_previous_one_reached_his(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    current = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(current, "current")
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    def archive_then_fail(path, his_path, **_kwargs):
        path.rename(his_path / path.name)
        raise StorageError("failed after moving")

    monkeypatch.setattr("src.core.storage.move_to_history", archive_then_fail)

    with pytest.raises(StorageError, match="failed after moving"):
        update_storage(new_backup=new, atu_path=atu, his_path=his)

    assert read_zip_payload(atu / new.name) == "new"
    assert read_zip_payload(his / current.name) == "current"


def test_short_lock_does_not_fail_the_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")
    real_replace = os.replace
    attempts = []

    def locked_twice(source, target):
        attempts.append(target)
        if len(attempts) < 3:
            raise PermissionError("scanned by antivirus")
        real_replace(source, target)

    monkeypatch.setattr("os.replace", locked_twice)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    stored = update_storage(new_backup=new, atu_path=tmp_path / "ATU", his_path=tmp_path / "HIS")

    assert read_zip_payload(stored) == "new"
    assert not (tmp_path / "IED-QUARENTENA").exists()


def test_locked_staging_file_does_not_discard_a_stored_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")
    real_unlink = Path.unlink

    def locked(self, missing_ok=False):
        if self == new:
            raise PermissionError("scanned by antivirus")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", locked)

    stored = update_storage(new_backup=new, atu_path=tmp_path / "ATU", his_path=tmp_path / "HIS")

    assert read_zip_payload(stored) == "new"


def test_partial_archive_names_what_is_still_in_atu(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    atu = tmp_path / "ATU"
    his = tmp_path / "HIS"
    atu.mkdir()
    first = atu / "DIGSI5-V10.00_SE-BBB_2026-06-12_17h39_COLABORADOR EXEMPLO_DEV.zip"
    second = atu / "PCM600-V2.10_SE-BBB_2026-06-12_17h40_COLABORADOR EXEMPLO_DEV.zip"
    new = tmp_path / "SEL-V1.0_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    for path in (first, second, new):
        create_zip(path, path.name)
    real_move = storage.move_to_history

    def fail_second(path, his_path, **kwargs):
        if path.name == second.name:
            raise StorageError("history unavailable.")
        return real_move(path, his_path, **kwargs)

    monkeypatch.setattr(storage, "move_to_history", fail_second)

    with pytest.raises(StorageError, match="falta arquivar: PCM600"):
        update_storage(
            new_backup=new,
            atu_path=atu,
            his_path=his,
            additional_current_backups=(first, second),
        )

    assert (atu / new.name).exists()
    assert second.exists()
    assert (his / first.name).exists()


def test_locked_quarantine_folder_does_not_fail_a_stored_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "IED-QUARENTENA").mkdir()
    new = tmp_path / "DIGSI5-V10.00_SE-BBB_2026-06-15_09h10_COLABORADOR EXEMPLO_DEV.zip"
    create_zip(new, "new")

    def locked(_self):
        raise PermissionError("held by OneDrive")

    monkeypatch.setattr(Path, "rmdir", locked)

    stored = update_storage(new_backup=new, atu_path=tmp_path / "ATU", his_path=tmp_path / "HIS")

    assert read_zip_payload(stored) == "new"
