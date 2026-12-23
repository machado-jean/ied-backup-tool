"""Read-only status of a registered project, shown in the project list.

Only names and modification times are used. File contents are never opened, so the
check does not download cloud-only files. The full preview remains the authority for
versions, SHA256 conflicts, and older files missing from HIS.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from src.core.path_validation import StoragePathValidationError, validate_storage_paths
from src.core.project_types.base import ProjectDetectionError, ProjectType
from src.core.project_types.registry import PROJECT_TYPES, get_project_type
from src.core.storage import (
    BackupFileInfo,
    parse_backup_filename,
    parse_legacy_backup_filename,
)

# Backups of another software never prove that this type is up to date. Packages
# and unknown prefixes (typed manually) count for every type.
SOFTWARE_FAMILY_TYPES = {
    "DIGSI4": "digsi5",
    "DIGSI5": "digsi5",
    "QUICKSET": "sel",
    "PCM600": "pcm600",
    "INGESYS": "ingeteam",
    "GE-MULTILIN": "ge_multilin",
}


class StatusLevel(StrEnum):
    """Colors of the project list."""

    OK = "ok"
    PENDING = "pending"
    ATU_NEWER = "atu_newer"
    ERROR = "error"


class StatusReason(StrEnum):
    """Why a project is not OK."""

    PROJECT_FOLDER_MISSING = "project_folder_missing"
    STORAGE_NOT_CONFIGURED = "storage_not_configured"
    ATU_MISSING = "atu_missing"
    HIS_MISSING = "his_missing"
    STORAGE_INVALID = "storage_invalid"
    NO_TYPES = "no_types"
    VERSION_REQUIRED = "version_required"
    UNREADABLE = "unreadable"
    NO_FILES = "no_files"
    NEVER_BACKED_UP = "never_backed_up"
    OUTDATED = "outdated"
    ATU_NEWER = "atu_newer"


PENDING_REASONS = frozenset(
    {StatusReason.NO_FILES, StatusReason.NEVER_BACKED_UP, StatusReason.OUTDATED}
)


@dataclass(frozen=True)
class StatusIssue:
    """One reason with the values needed to explain it."""

    reason: StatusReason
    detail: str = ""
    file_time: datetime | None = None
    backup_time: datetime | None = None


@dataclass(frozen=True)
class ProjectStatus:
    """Result of checking one project."""

    issues: tuple[StatusIssue, ...] = ()
    last_backup: datetime | None = None

    @property
    def level(self) -> StatusLevel:
        """Return the most serious level among the issues."""

        reasons = {issue.reason for issue in self.issues}
        if reasons - PENDING_REASONS - {StatusReason.ATU_NEWER}:
            return StatusLevel.ERROR
        if StatusReason.ATU_NEWER in reasons:
            # Working on an outdated copy is worse than a backup still to be made.
            return StatusLevel.ATU_NEWER
        return StatusLevel.PENDING if reasons else StatusLevel.OK


def check_project_status(
    *,
    project_dir: Path,
    atu_path: Path | None,
    his_path: Path | None,
    project_type_keys: tuple[str, ...],
    software_versions: Mapping[str, str],
) -> ProjectStatus:
    """Compare the newest local files with ATU without changing anything."""

    try:
        errors = _configuration_errors(
            project_dir, atu_path, his_path, project_type_keys, software_versions
        )
        backups = _atu_backups(atu_path)
        files = _newest_files(project_dir, project_type_keys)
        project_ids = {project_id for project_id, _ in files}
        last_backup = max(
            (
                datetime.fromtimestamp(info.path.stat().st_mtime)
                for info in backups
                # ATU may be shared, so other projects must not lend their date.
                if not project_ids or info.project.casefold() in project_ids
            ),
            default=None,
        )
        if errors:
            return ProjectStatus(tuple(errors), last_backup)
        if not files:
            return ProjectStatus((StatusIssue(StatusReason.NO_FILES),), last_backup)
        newer = _atu_newer_issues(project_dir, files, backups)
        return ProjectStatus((*newer, *_pending_issues(files, backups)), last_backup)
    except (OSError, ProjectDetectionError, ValueError) as exc:
        return ProjectStatus((StatusIssue(StatusReason.UNREADABLE, str(exc)),))


def _configuration_errors(
    project_dir: Path,
    atu_path: Path | None,
    his_path: Path | None,
    project_type_keys: tuple[str, ...],
    software_versions: Mapping[str, str],
) -> list[StatusIssue]:
    errors = []
    if not project_dir.is_dir():
        errors.append(StatusIssue(StatusReason.PROJECT_FOLDER_MISSING, str(project_dir)))
    if atu_path is None or his_path is None:
        errors.append(StatusIssue(StatusReason.STORAGE_NOT_CONFIGURED))
    else:
        try:
            validate_storage_paths(atu_path, his_path)
        except StoragePathValidationError as exc:
            errors.append(StatusIssue(StatusReason.STORAGE_INVALID, str(exc)))
        else:
            for path, reason in (
                (atu_path, StatusReason.ATU_MISSING),
                (his_path, StatusReason.HIS_MISSING),
            ):
                if not path.is_dir():
                    errors.append(StatusIssue(reason, str(path)))
    if not project_type_keys:
        errors.append(StatusIssue(StatusReason.NO_TYPES))
    for key in project_type_keys:
        project_type = get_project_type(key)
        if getattr(project_type, "manual_version_required", False) and not (
            software_versions.get(key, "").strip()
        ):
            errors.append(StatusIssue(StatusReason.VERSION_REQUIRED, project_type.label))
    return errors


def _atu_backups(atu_path: Path | None) -> list[BackupFileInfo]:
    """Return the ATU files named by this application, in either naming format."""

    backups = []
    if atu_path is None or not atu_path.is_dir():
        return backups
    for path in atu_path.glob("*.zip"):
        for parse in (parse_backup_filename, parse_legacy_backup_filename):
            try:
                backups.append(parse(path))
                break
            except ValueError:
                continue
    return backups


def _newest_files(
    project_dir: Path, project_type_keys: tuple[str, ...]
) -> dict[tuple[str, str], tuple[str, datetime]]:
    """Return name and time of the newest file per project identifier and type."""

    newest: dict[tuple[str, str], tuple[str, datetime]] = {}
    if not project_dir.is_dir():
        return newest
    for key in project_type_keys:
        project_type: ProjectType = get_project_type(key)
        try:
            files = project_type.find_files(project_dir)
        except ProjectDetectionError:
            # The project does not have files of this type.
            continue
        # Files come sorted by time, so the last one of each project wins.
        for path in files:
            project_id = project_type.get_project_id(path)
            # Backup names keep minutes only.
            file_time = project_type.get_backup_timestamp(path).replace(second=0, microsecond=0)
            newest[(project_id.casefold(), key)] = (path.name, file_time)
    return newest


def _pending_issues(
    files: dict[tuple[str, str], tuple[str, datetime]], backups: list[BackupFileInfo]
) -> list[StatusIssue]:
    issues = []
    for (project_id, key), (name, file_time) in sorted(files.items()):
        backup_time = max(
            (
                info.timestamp
                for info in backups
                if info.project.casefold() == project_id
                and SOFTWARE_FAMILY_TYPES.get(info.software_family, key) == key
            ),
            default=None,
        )
        if backup_time is None:
            issues.append(StatusIssue(StatusReason.NEVER_BACKED_UP, name, file_time))
        elif backup_time < file_time:
            issues.append(StatusIssue(StatusReason.OUTDATED, name, file_time, backup_time))
    return issues


def _atu_newer_issues(
    project_dir: Path,
    files: dict[tuple[str, str], tuple[str, datetime]],
    backups: list[BackupFileInfo],
) -> list[StatusIssue]:
    """Find local files that are older than the backup of the same project in ATU."""

    newest_overall: dict[str, datetime] | None = None
    issues = []
    for (project_id, key), (name, file_time) in sorted(files.items()):
        newer = [
            info
            for info in backups
            if info.project.casefold() == project_id
            and info.timestamp > file_time
            and SOFTWARE_FAMILY_TYPES.get(info.software_family, key) == key
        ]
        if any(info.software_family not in SOFTWARE_FAMILY_TYPES for info in newer):
            # A package carries the date of its newest file, which may be of any type.
            if newest_overall is None:
                newest_overall = _newest_per_project(project_dir)
            local_time = newest_overall.get(project_id, file_time)
            newer = [
                info
                for info in newer
                if info.software_family in SOFTWARE_FAMILY_TYPES or info.timestamp > local_time
            ]
        if newer:
            backup_time = max(info.timestamp for info in newer)
            issues.append(StatusIssue(StatusReason.ATU_NEWER, name, file_time, backup_time))
    return issues


def _newest_per_project(project_dir: Path) -> dict[str, datetime]:
    """Return the newest time per project identifier, including types not selected."""

    newest: dict[str, datetime] = {}
    every_type = tuple(project_type.key for project_type in PROJECT_TYPES)
    for (project_id, _key), (_name, file_time) in _newest_files(project_dir, every_type).items():
        newest[project_id] = max(file_time, newest.get(project_id, file_time))
    return newest
