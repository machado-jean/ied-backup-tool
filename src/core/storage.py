"""Storage rules for the ATU/HIS backup folders.

ATU stores the current backup for each technical key (`SOFTWARE_FAMILY_PROJECT`).
HIS stores older backups and prevents technical duplicates based on
`SOFTWARE_PROJECT_TIMESTAMP`, regardless of collaborator or stage.
"""

from __future__ import annotations

import re
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.core.file_ops import delete_file, discard_file, replace_file
from src.core.naming import build_backup_name, compact_collaborator_name, format_technical_timestamp
from src.core.progress import ProgressCallback, copy_stream_with_progress


class StorageError(RuntimeError):
    pass


LEGACY_BACKUP_TIMESTAMP_PATTERN = re.compile(r"^\d{8}-\d{4}$")
BACKUP_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BACKUP_TIME_PATTERN = re.compile(r"^\d{2}h\d{2}$")
QUARANTINE_FOLDER_NAME = "IED-QUARENTENA"
KNOWN_SOFTWARE_FAMILIES = (
    "GE-MULTILIN",
    "QUICKSET",
    "DIGSI4",
    "DIGSI5",
    "PCM600",
    "INGESYS",
    "IED-PACK",
)


@dataclass(frozen=True)
class BackupFileInfo:
    """Parsed metadata from a generated backup filename."""

    path: Path
    software: str
    project: str
    timestamp: datetime
    collaborator: str
    stage: str

    @property
    def key(self) -> str:
        """Technical group that can have only one current file in ATU."""
        return f"{self.software_family}_{self.project}"

    @property
    def software_family(self) -> str:
        """Stable product family used for current-backup replacement."""
        return software_family(self.software)

    @property
    def identity(self) -> str:
        """Technical identity used to avoid duplicates across ATU and HIS."""
        return (
            f"{self.software}_{self.project}_"
            f"{format_technical_timestamp(self.timestamp)}"
        )


@dataclass(frozen=True)
class AtuDuplicateInfo:
    """Represents an older ATU file that should be moved to HIS."""

    key: str
    keep: BackupFileInfo
    duplicate: BackupFileInfo
    history_path: Path


@dataclass(frozen=True)
class QuarantineInfo:
    """Information about a file moved aside for manual recovery."""

    path: Path
    note_path: Path


@dataclass(frozen=True)
class LegacyBackupRenamePlan:
    """Planned filename migration from the legacy ZIP naming pattern."""

    source_path: Path
    destination_path: Path


def update_storage(
    *,
    new_backup: Path,
    atu_path: Path,
    his_path: Path,
    progress_callback: ProgressCallback | None = None,
    additional_current_backups: tuple[Path, ...] = (),
) -> Path:
    """Move a staged backup into ATU while preserving the previous current file in HIS."""

    new_info = parse_backup_filename(new_backup)
    validate_backup_zip(new_backup)
    atu_path.mkdir(parents=True, exist_ok=True)
    his_path.mkdir(parents=True, exist_ok=True)

    current = find_current_backup(atu_path, new_info.key)
    archive_targets = _validated_archive_targets(
        atu_path,
        current.path if current else None,
        additional_current_backups,
    )
    if current is not None:
        # A staged older backup must never replace a newer current backup.
        if current.timestamp > new_info.timestamp:
            discard_file(new_backup)
            raise StorageError("Ja existe um backup mais recente em ATU.")
        # Same technical identity means the current backup already exists.
        if current.identity == new_info.identity:
            for archive_target in archive_targets:
                if archive_target.resolve() == current.path.resolve():
                    continue
                move_to_history(
                    archive_target,
                    his_path,
                    progress_callback=progress_callback,
                )
            discard_file(new_backup)
            cleanup_quarantine_for_successful_backup(current.path)
            return current.path
        destination = atu_path / new_backup.name
        if destination.exists():
            discard_file(new_backup)
            raise StorageError(f"Ja existe um backup no destino: {destination}")

        return _publish_and_archive(
            new_backup, destination, archive_targets, his_path, progress_callback
        )

    destination = atu_path / new_backup.name
    if archive_targets:
        if destination.exists():
            discard_file(new_backup)
            raise StorageError(f"Ja existe um backup no destino: {destination}")
        return _publish_and_archive(
            new_backup, destination, archive_targets, his_path, progress_callback
        )
    if new_backup.resolve() != destination.resolve():
        place_staged_backup(new_backup, destination, progress_callback=progress_callback)
    validate_backup_zip(destination)
    cleanup_quarantine_for_successful_backup(destination)
    return destination


def _publish_and_archive(
    new_backup: Path,
    destination: Path,
    archive_targets: tuple[Path, ...],
    his_path: Path,
    progress_callback: ProgressCallback | None,
) -> Path:
    """Put the new backup in ATU, then archive the ones it replaces."""

    prepared_backup = _copy_to_destination_temp(
        new_backup,
        destination,
        phase="copy_current",
        progress_callback=progress_callback,
    )
    try:
        replace_file(prepared_backup, destination)
        validate_backup_zip(destination)
        for archive_target in archive_targets:
            move_to_history(archive_target, his_path, progress_callback=progress_callback)
    except Exception as exc:
        discard_file(prepared_backup)
        remaining = [target.name for target in archive_targets if target.exists()]
        # Undo only while every previous backup is still in ATU. Once one of them
        # reached HIS, removing the new file could leave ATU without a backup.
        if len(remaining) == len(archive_targets):
            _undo_publication(destination)
        elif remaining:
            raise StorageError(
                f"{exc} O backup novo ficou em ATU, mas falta arquivar: {', '.join(remaining)}"
            ) from exc
        raise
    discard_file(new_backup)
    cleanup_quarantine_for_successful_backup(destination)
    return destination


def _undo_publication(destination: Path) -> None:
    """Remove the new backup without hiding the error that caused the undo."""

    try:
        if destination.exists():
            delete_file(destination)
    except OSError:
        pass


def find_current_backup(atu_path: Path, key: str) -> BackupFileInfo | None:
    """Return the newest ATU backup for a project key, ignoring invalid filenames."""

    candidates = []
    for path in atu_path.glob("*.zip"):
        try:
            info = parse_backup_filename(path)
        except ValueError:
            continue
        if info.key == key:
            candidates.append(info)
    return max(candidates, key=lambda info: info.timestamp, default=None)


def find_current_project_backups(atu_path: Path, project: str) -> list[BackupFileInfo]:
    """Return every valid current backup belonging to a project."""

    backups = []
    if not atu_path.exists():
        return backups
    for path in atu_path.glob("*.zip"):
        try:
            info = parse_backup_filename(path)
        except ValueError:
            continue
        if info.project == project:
            backups.append(info)
    return sorted(backups, key=lambda info: (info.software_family, info.timestamp))


def software_family(software: str) -> str:
    """Normalize a versioned software prefix to its stable product family."""

    normalized = software.strip().upper()
    for family in KNOWN_SOFTWARE_FAMILIES:
        if normalized == family or normalized.startswith(f"{family}-"):
            return family
    match = re.match(r"^(.*?)-V\d", normalized)
    return match.group(1) if match else normalized


def _validated_archive_targets(
    atu_path: Path,
    current_path: Path | None,
    additional_paths: tuple[Path, ...],
) -> list[Path]:
    """Validate and deduplicate files explicitly selected for ATU replacement."""

    atu_resolved = atu_path.resolve()
    targets: list[Path] = []
    for path in ((current_path,) if current_path else ()) + tuple(additional_paths):
        resolved = path.resolve()
        if resolved.parent != atu_resolved:
            raise StorageError(f"Backup a arquivar nao pertence a ATU: {path}")
        if not path.exists():
            raise StorageError(f"Backup atual nao encontrado em ATU: {path}")
        if resolved not in {item.resolve() for item in targets}:
            targets.append(path)
    return targets


def find_atu_duplicates(atu_path: Path, his_path: Path) -> list[AtuDuplicateInfo]:
    """Find extra ATU files for the same key, keeping only the newest one current."""

    grouped: dict[str, list[BackupFileInfo]] = {}
    for path in atu_path.glob("*.zip"):
        try:
            info = parse_backup_filename(path)
        except ValueError:
            continue
        grouped.setdefault(info.key, []).append(info)

    duplicates = []
    for key, items in grouped.items():
        if len(items) < 2:
            continue
        ordered = sorted(items, key=lambda info: (info.timestamp, info.path.name), reverse=True)
        keep = ordered[0]
        for duplicate in ordered[1:]:
            duplicates.append(
                AtuDuplicateInfo(
                    key=key,
                    keep=keep,
                    duplicate=duplicate,
                    history_path=his_path / duplicate.path.name,
                )
            )
    return duplicates


def fix_atu_duplicates(
    atu_path: Path,
    his_path: Path,
    progress_callback: ProgressCallback | None = None,
) -> list[Path]:
    """Move older duplicate ATU files into HIS."""

    his_path.mkdir(parents=True, exist_ok=True)
    moved = []
    for duplicate in find_atu_duplicates(atu_path, his_path):
        moved.append(
            move_to_history(
                duplicate.duplicate.path,
                his_path,
                progress_callback=progress_callback,
            )
        )
    return moved


def move_to_history(
    path: Path,
    his_path: Path,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    """Move a backup to HIS, reusing an existing file with the same identity if present."""

    source_info = parse_backup_filename(path)
    validate_backup_zip(path)
    destination = find_backup_by_identity(his_path, source_info.identity)
    if destination is None:
        destination = his_path / path.name
    if destination.exists():
        validate_backup_zip(destination)
        delete_file(path)
        return destination
    moved = _move_inheriting_destination_acl(
        path,
        destination,
        phase="archive_current",
        progress_callback=progress_callback,
    )
    validate_backup_zip(moved)
    cleanup_quarantine_for_successful_backup(moved)
    return moved


def validate_backup_zip(path: Path) -> None:
    """Ensure a backup ZIP exists, is non-empty, and can be read by the zip module."""

    try:
        if not path.exists() or path.stat().st_size == 0:
            raise StorageError(f"Backup compactado vazio ou inexistente: {path}")
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
    except (OSError, zipfile.BadZipFile) as exc:
        raise StorageError(f"Backup compactado invalido ou ilegivel: {path}") from exc

    if bad_member is not None:
        raise StorageError(f"Backup compactado invalido. Entrada corrompida: {bad_member}")


def place_staged_backup(
    source: Path,
    destination: Path,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    """Place a new staged ZIP in its final folder only after destination validation."""

    if destination.exists():
        raise StorageError(f"Ja existe um backup no destino: {destination}")

    temp_path = _copy_to_destination_temp(
        source,
        destination,
        phase="copy_current",
        progress_callback=progress_callback,
    )
    try:
        replace_file(temp_path, destination)
        validate_backup_zip(destination)
    except Exception as exc:
        quarantined_paths = []
        if temp_path.exists():
            quarantined_paths.append(
                quarantine_file(
                    temp_path,
                    quarantine_root=_quarantine_root_for(destination),
                    original_path=destination,
                    reason="Falha antes de publicar o backup final.",
                    original_error=exc,
                ).path
            )
        if destination.exists():
            quarantined_paths.append(
                quarantine_file(
                    destination,
                    quarantine_root=_quarantine_root_for(destination),
                    original_path=destination,
                    reason="Backup final suspeito apos falha de publicacao.",
                    original_error=exc,
                ).path
            )
        if quarantined_paths:
            raise StorageError(
                "Falha ao publicar backup. Arquivo movido para quarentena: "
                + ", ".join(str(path) for path in quarantined_paths)
            ) from exc
        raise
    discard_file(source)
    cleanup_quarantine_for_successful_backup(destination)
    return destination


def _copy_to_destination_temp(
    source: Path,
    destination: Path,
    *,
    phase: str,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    """Copy a staged ZIP to a temporary file inside the destination folder."""

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_handle = tempfile.NamedTemporaryFile(
        delete=False,
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
    )
    temp_path = Path(temp_handle.name)
    try:
        with temp_handle:
            with source.open("rb") as input_file:
                copy_stream_with_progress(
                    input_file,
                    temp_handle,
                    total_bytes=source.stat().st_size,
                    phase=phase,
                    progress_callback=progress_callback,
        )
        validate_backup_zip(temp_path)
    except Exception as exc:
        if temp_path.exists():
            quarantined = quarantine_file(
                temp_path,
                quarantine_root=_quarantine_root_for(destination),
                original_path=destination,
                reason="Falha durante copia temporaria do backup.",
                original_error=exc,
            )
            raise StorageError(
                f"Falha ao copiar backup. Arquivo parcial movido para quarentena: "
                f"{quarantined.path}"
            ) from exc
        raise
    return temp_path


def _move_inheriting_destination_acl(
    source: Path,
    destination: Path,
    *,
    phase: str,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    """Move a file by recreating it in the destination folder.

    A direct same-volume move on Windows can preserve the source file ACL. Backups
    staged in temporary folders should inherit the ACL from ATU/HIS instead.
    """

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_handle = tempfile.NamedTemporaryFile(
        delete=False,
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
    )
    temp_path = Path(temp_handle.name)
    try:
        with temp_handle:
            with source.open("rb") as input_file:
                copy_stream_with_progress(
                    input_file,
                    temp_handle,
                    total_bytes=source.stat().st_size,
                    phase=phase,
                    progress_callback=progress_callback,
                )
        replace_file(temp_path, destination)
        delete_file(source)
    except Exception as exc:
        quarantined_paths = []
        if temp_path.exists():
            quarantined_paths.append(
                quarantine_file(
                    temp_path,
                    quarantine_root=_quarantine_root_for(destination),
                    original_path=destination,
                    reason="Falha antes de arquivar backup em HIS.",
                    original_error=exc,
                ).path
            )
        if destination.exists() and source.exists():
            quarantined_paths.append(
                quarantine_file(
                    destination,
                    quarantine_root=_quarantine_root_for(destination),
                    original_path=destination,
                    reason="Arquivo arquivado suspeito; origem ainda existe.",
                    original_error=exc,
                ).path
            )
        if quarantined_paths:
            raise StorageError(
                "Falha ao arquivar backup. Arquivo movido para quarentena: "
                + ", ".join(str(path) for path in quarantined_paths)
            ) from exc
        raise
    return destination


def quarantine_file(
    path: Path,
    *,
    quarantine_root: Path,
    original_path: Path,
    reason: str,
    original_error: BaseException | None = None,
) -> QuarantineInfo:
    """Move a suspicious file to quarantine and write a recovery note."""

    quarantine_root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = _unique_quarantine_path(quarantine_root / f"{timestamp}_{path.name}")
    replace_file(path, target)
    note_path = target.with_suffix(target.suffix + ".txt")
    lines = [
        "IED Backup Manager - Quarentena",
        "",
        f"Arquivo original: {original_path}",
        f"Arquivo em quarentena: {target}",
        f"Motivo: {reason}",
    ]
    if original_error is not None:
        lines.append(
            f"Erro original: {type(original_error).__name__}: {original_error}",
        )
    lines.extend(
        [
            f"Data/hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "Analise este arquivo manualmente antes de apagar ou restaurar.",
        ]
    )
    note_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return QuarantineInfo(path=target, note_path=note_path)


def cleanup_quarantine_for_successful_backup(successful_backup: Path) -> list[Path]:
    """Remove older/equal quarantine entries covered by a successful backup."""

    try:
        successful_info = parse_backup_filename(successful_backup)
    except ValueError:
        return []

    quarantine_root = _quarantine_root_for(successful_backup)
    if not quarantine_root.exists():
        return []

    removed: list[Path] = []
    for note_path in sorted(quarantine_root.glob("*.txt")):
        note = _read_quarantine_note(note_path)
        original_path_text = note.get("Arquivo original")
        quarantined_path_text = note.get("Arquivo em quarentena")
        if not original_path_text or not quarantined_path_text:
            continue

        try:
            original_info = parse_backup_filename(Path(original_path_text))
        except ValueError:
            continue

        if original_info.key != successful_info.key:
            continue
        if original_info.timestamp > successful_info.timestamp:
            continue

        quarantined_path = Path(quarantined_path_text)
        try:
            if quarantined_path.exists():
                quarantined_path.unlink()
                removed.append(quarantined_path)
            note_path.unlink(missing_ok=True)
        except OSError:
            # Cleaning old leftovers must not fail a backup that is already stored.
            continue
        removed.append(note_path)

    _remove_empty_quarantine_folder(quarantine_root)
    return removed


def _quarantine_root_for(destination: Path) -> Path:
    """Return the quarantine folder beside the destination storage folder."""

    return destination.parent.parent / QUARANTINE_FOLDER_NAME


def _read_quarantine_note(note_path: Path) -> dict[str, str]:
    """Read key/value fields written beside quarantined files."""

    fields: dict[str, str] = {}
    try:
        lines = note_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return fields
    for line in lines:
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    return fields


def _remove_empty_quarantine_folder(quarantine_root: Path) -> None:
    """Delete the quarantine folder only when there is nothing left inside."""

    try:
        if not any(quarantine_root.iterdir()):
            quarantine_root.rmdir()
    except OSError:
        return


def _unique_quarantine_path(path: Path) -> Path:
    """Avoid overwriting an existing quarantine file."""

    if not path.exists():
        return path
    for index in range(1, 1000):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise StorageError(f"Nao foi possivel criar caminho unico de quarentena: {path}")


def find_backup_by_identity(folder: Path, identity: str) -> Path | None:
    """Find a backup by technical identity inside a folder."""

    if not folder.exists():
        return None
    for path in folder.glob("*.zip"):
        try:
            info = parse_backup_filename(path)
        except ValueError:
            continue
        if info.identity == identity:
            return path
    return None


def parse_backup_filename(path: Path) -> BackupFileInfo:
    """Parse the standard backup filename into structured metadata."""

    timestamp_parts = _find_current_backup_timestamp_parts(path.stem.split("_"))
    return _parse_backup_filename_with_timestamp_parts(path, timestamp_parts)


def parse_legacy_backup_filename(path: Path) -> BackupFileInfo:
    """Parse a legacy backup filename only for explicit migration."""

    timestamp_parts = _find_legacy_backup_timestamp_parts(path.stem.split("_"))
    return _parse_backup_filename_with_timestamp_parts(path, timestamp_parts)


def find_legacy_backup_rename_plans(
    folders: list[Path] | tuple[Path, ...],
) -> list[LegacyBackupRenamePlan]:
    """Find legacy ZIP files that can be renamed to the current filename pattern."""

    plans: list[LegacyBackupRenamePlan] = []
    for folder in folders:
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.zip")):
            try:
                info = parse_legacy_backup_filename(path)
            except ValueError:
                continue
            migrated_name = build_backup_name(
                software_version=info.software,
                project_id=info.project,
                timestamp=info.timestamp,
                collaborator=compact_collaborator_name(info.collaborator),
                stage=info.stage,
            )
            destination = path.with_name(migrated_name)
            if destination == path:
                continue
            plans.append(LegacyBackupRenamePlan(source_path=path, destination_path=destination))
    return plans


def rename_legacy_backups(plans: list[LegacyBackupRenamePlan]) -> list[Path]:
    """Rename legacy backup files after user confirmation."""

    renamed: list[Path] = []
    for plan in plans:
        if plan.destination_path.exists():
            raise StorageError(f"Ja existe um backup no destino: {plan.destination_path}")
        plan.source_path.rename(plan.destination_path)
        renamed.append(plan.destination_path)
    return renamed


def _parse_backup_filename_with_timestamp_parts(
    path: Path,
    timestamp_parts: tuple[int, int, str, str] | None,
) -> BackupFileInfo:
    """Parse a backup filename using preselected timestamp tokens."""

    stem = path.stem
    parts = stem.split("_")
    if len(parts) < 5:
        raise ValueError(f"Nome de backup invalido: {path.name}")

    if timestamp_parts is None:
        raise ValueError(f"Nome de backup invalido: {path.name}")
    timestamp_index, timestamp_end_index, raw_timestamp, timestamp_format = timestamp_parts

    if timestamp_index < 2 or timestamp_end_index > len(parts) - 2:
        raise ValueError(f"Nome de backup invalido: {path.name}")

    software = parts[0]
    project = "_".join(parts[1:timestamp_index])
    collaborator = "_".join(parts[timestamp_end_index:-1])
    stage = parts[-1]
    try:
        timestamp = datetime.strptime(raw_timestamp, timestamp_format)
    except ValueError as exc:
        raise ValueError(f"Data/hora invalida no backup: {path.name}") from exc

    return BackupFileInfo(
        path=path,
        software=software,
        project=project,
        timestamp=timestamp,
        collaborator=collaborator,
        stage=stage,
    )


def _find_current_backup_timestamp_parts(
    parts: list[str],
) -> tuple[int, int, str, str] | None:
    """Locate the current timestamp format in a ZIP name."""

    for index, part in enumerate(parts):
        if (
            BACKUP_DATE_PATTERN.match(part)
            and index + 1 < len(parts)
            and BACKUP_TIME_PATTERN.match(parts[index + 1])
        ):
            return index, index + 2, f"{part}_{parts[index + 1]}", "%Y-%m-%d_%Hh%M"
    return None


def _find_legacy_backup_timestamp_parts(
    parts: list[str],
) -> tuple[int, int, str, str] | None:
    """Locate the legacy timestamp format in a ZIP name."""

    for index, part in enumerate(parts):
        if LEGACY_BACKUP_TIMESTAMP_PATTERN.match(part):
            return index, index + 1, part, "%Y%m%d-%H%M"
    return None
