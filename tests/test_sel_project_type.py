from __future__ import annotations

import os
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from src.core.backup_service import plan_latest_backup, process_all_backups
from src.core.naming import BackupStage
from src.core.project_types.base import ProjectVersionRequiredError
from src.core.project_types.registry import get_project_type
from src.core.project_types.sel import SEL_PROJECT_TYPE
from src.core.zipper import BACKUP_INFO_FILENAME


def test_sel_project_type_is_registered() -> None:
    assert get_project_type("sel") is SEL_PROJECT_TYPE
    assert SEL_PROJECT_TYPE.extensions == (".rdb",)


def test_sel_backup_includes_same_stem_architect_file(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    atu = tmp_path / "IED-ATU"
    his = tmp_path / "IED-HIS"
    project_dir.mkdir()
    rdb = project_dir / "SE-FFF_DEV_01_20260619_0013.rdb"
    scd = project_dir / "SE-FFF_DEV_01_20260619_0013.scd"
    rdb.write_text(
        "Saved with Main Shell Version: 7.5.2.3\n"
        "Saved with Main Shell Version: 7.5.3.10\n",
        encoding="utf-8",
    )
    scd.write_text(
        '<Header id="ESD_AAA" version="388" revision="1.0" '
        'toolID="AcSELerator Architect 2.4.2.34" />',
        encoding="utf-8",
    )
    rdb_timestamp = datetime(2026, 6, 19, 0, 13).timestamp()
    scd_timestamp = datetime(2026, 6, 20, 9, 45).timestamp()
    os.utime(rdb, (rdb_timestamp, rdb_timestamp))
    os.utime(scd, (scd_timestamp, scd_timestamp))

    results = process_all_backups(
        project_dir=project_dir,
        atu_path=atu,
        his_path=his,
        collaborator="COLABORADOR EXEMPLO",
        stage=BackupStage.TAF,
        project_type=SEL_PROJECT_TYPE,
    )

    assert [result.status for result in results] == ["stored"]
    [zip_path] = list(atu.glob("*.zip"))
    assert zip_path.name == (
        "QUICKSET-V7.5.3.10-ARCHITECT-V2.4.2.34_SE-FFF_2026-06-20_09h45_"
        "COLABORADOR EXEMPLO_TAF.zip"
    )
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.namelist() == [
            BACKUP_INFO_FILENAME,
            "SE-FFF_DEV_01_20260619_0013.rdb",
            "SE-FFF_DEV_01_20260619_0013.scd",
        ]
        backup_info = archive.read(BACKUP_INFO_FILENAME).decode("utf-8")
        assert "SEL (.rdb): QUICKSET-V7.5.3.10-ARCHITECT-V2.4.2.34" in backup_info


def test_sel_latest_backup_uses_newest_related_file_timestamp(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    atu = tmp_path / "IED-ATU"
    his = tmp_path / "IED-HIS"
    project_dir.mkdir()

    older_rdb = project_dir / "SE-AAA.rdb"
    older_scd = project_dir / "SE-AAA.scd"
    newer_rdb = project_dir / "SE-BBB.rdb"
    for rdb in (older_rdb, newer_rdb):
        rdb.write_text("Saved with Main Shell Version: 7.5.3.10", encoding="utf-8")
    older_scd.write_text(
        '<Header toolID="AcSELerator Architect 2.4.2.34" />',
        encoding="utf-8",
    )

    old_primary_time = datetime(2026, 6, 19, 8, 0).timestamp()
    newest_related_time = datetime(2026, 6, 21, 10, 30).timestamp()
    newer_primary_time = datetime(2026, 6, 20, 9, 0).timestamp()
    os.utime(older_rdb, (old_primary_time, old_primary_time))
    os.utime(older_scd, (newest_related_time, newest_related_time))
    os.utime(newer_rdb, (newer_primary_time, newer_primary_time))

    plan = plan_latest_backup(
        project_dir=project_dir,
        atu_path=atu,
        his_path=his,
        collaborator="COLABORADOR EXEMPLO",
        stage=BackupStage.DEV,
        project_type=SEL_PROJECT_TYPE,
    )

    assert plan.source_file == older_rdb
    assert plan.source_files == (older_rdb, older_scd)
    assert plan.timestamp_text == "2026-06-21_10h30"


def _write_rdb(path: Path, when: datetime) -> Path:
    path.write_text("Saved with Main Shell Version: 7.5.3.10", encoding="utf-8")
    os.utime(path, (when.timestamp(), when.timestamp()))
    return path


def _write_architect(path: Path, when: datetime, version: str = "2.4.2.34") -> Path:
    path.write_text(f'<Header toolID="AcSELerator Architect {version}" />', encoding="utf-8")
    os.utime(path, (when.timestamp(), when.timestamp()))
    return path


def test_sel_companion_without_comment_joins_commented_rdb(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    atu = tmp_path / "IED-ATU"
    his = tmp_path / "IED-HIS"
    project_dir.mkdir()
    rdb = _write_rdb(project_dir / "SE-XXX_COMENTARIO-LONGO.rdb", datetime(2026, 6, 19, 8, 0))
    scd = _write_architect(project_dir / "SE-XXX.scd", datetime(2026, 6, 20, 9, 45))

    results = process_all_backups(
        project_dir=project_dir,
        atu_path=atu,
        his_path=his,
        collaborator="COLABORADOR EXEMPLO",
        stage=BackupStage.DEV,
        project_type=SEL_PROJECT_TYPE,
    )

    assert [result.status for result in results] == ["stored"]
    assert SEL_PROJECT_TYPE.get_related_files(rdb) == [rdb, scd]
    [zip_path] = list(atu.glob("*.zip"))
    assert zip_path.name == (
        "QUICKSET-V7.5.3.10-ARCHITECT-V2.4.2.34_SE-XXX_2026-06-20_09h45_"
        "COLABORADOR EXEMPLO_DEV.zip"
    )
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.namelist() == [
            BACKUP_INFO_FILENAME,
            "SE-XXX_COMENTARIO-LONGO.rdb",
            "SE-XXX.scd",
        ]


def test_sel_companion_with_different_comment_joins_rdb(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    project_dir.mkdir()
    rdb = _write_rdb(project_dir / "SE-XXX.rdb", datetime(2026, 6, 19, 8, 0))
    selaprj = _write_architect(
        project_dir / "SE-XXX_OUTRO-COMENTARIO.selaprj",
        datetime(2026, 6, 19, 9, 0),
    )
    _write_architect(project_dir / "SE-YYY.scd", datetime(2026, 6, 19, 9, 0))

    assert SEL_PROJECT_TYPE.get_related_files(rdb) == [rdb, selaprj]


def test_sel_unmatched_companion_joins_only_newest_rdb_of_project(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    project_dir.mkdir()
    older_rdb = _write_rdb(project_dir / "SE-XXX_REV-A.rdb", datetime(2026, 6, 19, 8, 0))
    newer_rdb = _write_rdb(project_dir / "SE-XXX_REV-B.rdb", datetime(2026, 6, 20, 8, 0))
    older_own_scd = _write_architect(
        project_dir / "SE-XXX_REV-A.scd",
        datetime(2026, 6, 19, 8, 30),
    )
    loose_scd = _write_architect(project_dir / "SE-XXX.scd", datetime(2026, 6, 20, 8, 30))

    assert SEL_PROJECT_TYPE.get_related_files(older_rdb) == [older_rdb, older_own_scd]
    assert SEL_PROJECT_TYPE.get_related_files(newer_rdb) == [newer_rdb, loose_scd]


def test_sel_version_fallback_is_used_when_quickset_is_missing(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    atu = tmp_path / "IED-ATU"
    his = tmp_path / "IED-HIS"
    project_dir.mkdir()
    rdb = project_dir / "SE-FFF_20260619_0013.rdb"
    rdb.write_text("old sel file", encoding="utf-8")
    timestamp = datetime(2026, 6, 19, 0, 13).timestamp()
    os.utime(rdb, (timestamp, timestamp))

    process_all_backups(
        project_dir=project_dir,
        atu_path=atu,
        his_path=his,
        collaborator="COLABORADOR EXEMPLO",
        stage=BackupStage.DEV,
        project_type=SEL_PROJECT_TYPE,
        software_version_override="7.5.2.3",
    )

    assert [path.name for path in atu.glob("*.zip")] == [
        "QUICKSET-V7.5.2.3_SE-FFF_2026-06-19_00h13_COLABORADOR EXEMPLO_DEV.zip"
    ]


def test_sel_requires_manual_version_when_quickset_is_missing(tmp_path: Path) -> None:
    project_dir = tmp_path / "IED-DES"
    project_dir.mkdir()
    (project_dir / "SE-FFF_20260619_0013.rdb").write_text("old sel file", encoding="utf-8")

    with pytest.raises(ProjectVersionRequiredError):
        SEL_PROJECT_TYPE.get_software_version(project_dir / "SE-FFF_20260619_0013.rdb")

