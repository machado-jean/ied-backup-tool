from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pytest

from src.core import project_status as module
from src.core.project_status import StatusLevel, StatusReason, check_project_status

OLD = datetime(2026, 7, 1, 10, 30)
NEW = datetime(2026, 7, 2, 11, 45, 30)


def _touch(path: Path, when: datetime) -> Path:
    path.touch()
    os.utime(path, (when.timestamp(), when.timestamp()))
    return path


@pytest.fixture
def folders(tmp_path: Path) -> dict[str, Path]:
    result = {name: tmp_path / name for name in ("project", "ATU", "HIS")}
    for folder in result.values():
        folder.mkdir()
    return result


def _check(folders: dict[str, Path], *types: str, versions: dict[str, str] | None = None):
    return check_project_status(
        project_dir=folders["project"],
        atu_path=folders["ATU"],
        his_path=folders["HIS"],
        project_type_keys=types,
        software_versions=versions or {},
    )


def _backup(folders: dict[str, Path], software: str, project: str, when: datetime) -> Path:
    name = f"{software}_{project}_{when:%Y-%m-%d_%Hh%M}_NOME SOBRENOME_DEV.zip"
    return _touch(folders["ATU"] / name, datetime(2026, 8, 1, 9, 0))


def _reasons(status) -> list[StatusReason]:
    return [issue.reason for issue in status.issues]


def test_green_when_atu_has_the_newest_file(folders) -> None:
    _touch(folders["project"] / "SE-AAA_velho.rdb", OLD)
    _touch(folders["project"] / "SE-AAA_novo.rdb", NEW)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", NEW)

    status = _check(folders, "sel")

    assert status.level == StatusLevel.OK
    assert status.last_backup == datetime(2026, 8, 1, 9, 0)


def test_yellow_when_a_local_file_is_newer(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", NEW)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", OLD)

    status = _check(folders, "sel")

    assert status.level == StatusLevel.PENDING
    assert _reasons(status) == [StatusReason.OUTDATED]
    assert status.issues[0].backup_time == OLD


def test_companion_file_change_is_pending(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _touch(folders["project"] / "SE-AAA.scd", NEW)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", OLD)

    assert _reasons(_check(folders, "sel")) == [StatusReason.OUTDATED]


def test_backup_of_another_software_does_not_hide_a_pending_file(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _touch(folders["project"] / "SE-AAA.dz5", OLD)
    _backup(folders, "DIGSI5-V10.00", "SE-AAA", NEW)

    status = _check(folders, "sel", "digsi5")

    assert _reasons(status) == [StatusReason.ATU_NEWER, StatusReason.NEVER_BACKED_UP]
    assert status.issues[1].detail == "SE-AAA.rdb"


def test_package_covers_every_type(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _touch(folders["project"] / "SE-AAA.dz5", NEW)
    _backup(folders, "IED-PACK", "SE-AAA", NEW)

    assert _check(folders, "sel", "digsi5").level == StatusLevel.OK


def test_shared_atu_does_not_lend_the_date_of_another_project(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _backup(folders, "QUICKSET-V7.5", "SE-BBB", NEW)

    status = _check(folders, "sel")

    assert status.last_backup is None
    assert _reasons(status) == [StatusReason.NEVER_BACKED_UP]


def test_yellow_when_there_is_nothing_to_back_up(folders) -> None:
    assert _reasons(_check(folders, "sel")) == [StatusReason.NO_FILES]


@pytest.mark.parametrize(
    ("missing", "reason"),
    [
        ("project", StatusReason.PROJECT_FOLDER_MISSING),
        ("ATU", StatusReason.ATU_MISSING),
        ("HIS", StatusReason.HIS_MISSING),
    ],
)
def test_red_when_a_folder_is_missing(folders, missing: str, reason: StatusReason) -> None:
    folders[missing].rmdir()

    status = _check(folders, "sel")

    assert status.level == StatusLevel.ERROR
    assert _reasons(status) == [reason]
    assert not folders[missing].exists()


def test_red_when_the_configuration_is_incomplete(folders) -> None:
    assert _reasons(_check(folders)) == [StatusReason.NO_TYPES]
    assert _reasons(_check(folders, "ingeteam")) == [StatusReason.VERSION_REQUIRED]
    assert _reasons(_check({**folders, "HIS": folders["ATU"]}, "sel")) == [
        StatusReason.STORAGE_INVALID
    ]


def test_red_when_a_folder_cannot_be_read(folders, monkeypatch) -> None:
    def denied(*_args):
        raise PermissionError("denied")

    monkeypatch.setattr(module, "_atu_backups", denied)

    assert _reasons(_check(folders, "sel")) == [StatusReason.UNREADABLE]


def test_check_never_opens_files(folders, monkeypatch) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _touch(folders["project"] / "SE-AAA.dz5", OLD)
    _backup(folders, "IED-PACK", "SE-AAA", OLD)

    def opened(*_args, **_kwargs):
        raise AssertionError("cloud-only files would be downloaded")

    monkeypatch.setattr(Path, "open", opened)
    monkeypatch.setattr(Path, "read_bytes", opened)
    monkeypatch.setattr("builtins.open", opened)

    status = _check(folders, "sel", "digsi5")
    monkeypatch.undo()

    assert status.level == StatusLevel.OK


def test_blue_when_atu_is_newer_than_the_local_file(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", NEW)

    status = _check(folders, "sel")

    assert status.level == StatusLevel.ATU_NEWER
    assert _reasons(status) == [StatusReason.ATU_NEWER]
    assert status.issues[0].backup_time == NEW.replace(second=0)


def test_newer_package_is_compared_with_types_not_selected(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    dz5 = _touch(folders["project"] / "SE-AAA.dz5", NEW)
    _backup(folders, "IED-PACK", "SE-AAA", NEW)
    assert _check(folders, "sel").level == StatusLevel.OK

    dz5.unlink()
    assert _check(folders, "sel").level == StatusLevel.ATU_NEWER


def test_blue_comes_before_yellow_and_explains_both(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _touch(folders["project"] / "SE-BBB.rdb", NEW)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", NEW)
    _backup(folders, "QUICKSET-V7.5", "SE-BBB", OLD)

    status = _check(folders, "sel")

    assert status.level == StatusLevel.ATU_NEWER
    assert _reasons(status) == [StatusReason.ATU_NEWER, StatusReason.OUTDATED]


def test_newer_backup_of_another_software_is_not_blue(folders) -> None:
    _touch(folders["project"] / "SE-AAA.rdb", OLD)
    _backup(folders, "QUICKSET-V7.5", "SE-AAA", OLD)
    _backup(folders, "DIGSI5-V10.00", "SE-AAA", NEW)

    assert _check(folders, "sel").level == StatusLevel.OK
