"""Message builders used before backup execution starts."""

from __future__ import annotations

from pathlib import Path

from src.core.backup_models import BackupStatus
from src.core.i18n import ui_text
from src.gui.backup_application_service import executable_backup_count
from src.gui.preview_table import source_files_text

LARGE_FILE_MB = 100
MAX_LARGE_FILES_LISTED = 5
WRITTEN_STATUSES = (
    BackupStatus.STORED,
    BackupStatus.REPLACED_CURRENT,
    BackupStatus.ARCHIVED_HISTORY,
)


def large_source_files(plans) -> list[tuple[Path, int]]:
    """Return the files above the size limit that this batch will write, largest first."""

    sizes: dict[Path, int] = {}
    for plan in plans:
        if plan.status not in WRITTEN_STATUSES:
            continue
        for path in plan.source_files or (plan.source_file,):
            try:
                sizes[path] = path.stat().st_size
            except OSError:
                # The backup itself reports a file that cannot be read.
                continue
    limit = LARGE_FILE_MB * 1024 * 1024
    large = [(path, size) for path, size in sizes.items() if size > limit]
    return sorted(large, key=lambda item: item[1], reverse=True)


def large_files_text(files: list[tuple[Path, int]], language: str) -> str:
    """List the largest files and count the remaining ones."""

    lines = [
        f"- {path.name} ({size / (1024 * 1024):.0f} MB)"
        for path, size in files[:MAX_LARGE_FILES_LISTED]
    ]
    if len(files) > MAX_LARGE_FILES_LISTED:
        lines.append(
            ui_text("large_files_more", language).format(
                count=len(files) - MAX_LARGE_FILES_LISTED
            )
        )
    return "\n".join(lines)


def integrity_conflict_details(plans) -> str:
    """List planned files blocked by SHA conflicts."""

    return "\n".join(
        f"- {source_files_text(plan.source_files or (plan.source_file,))} "
        f"-> {plan.destination_path.name}"
        for plan in plans
        if plan.status == BackupStatus.SHA_CONFLICT
    )


def duplicate_problem_files(duplicate_plans) -> str:
    """List duplicate ATU files and which file will be kept."""

    return "\n".join(
        f"- {plan.source_file.name} (manter: {plan.keep_file.name})" for plan in duplicate_plans
    )


def execution_confirmation_message(summary, *, fix_duplicates: bool, language: str) -> str:
    """Build the final execution confirmation text."""

    return (
        f"{ui_text('files_to_process', language).format(count=executable_backup_count(summary))}\n"
        f"{ui_text('new', language)}: {summary.stored}\n"
        f"{ui_text('replaced_current', language)}: {summary.replaced_current}\n"
        f"{ui_text('archive_count', language)}: {summary.archived_history}\n"
        f"{ui_text('atu_corrections', language)}: "
        f"{summary.atu_duplicates if fix_duplicates else 0}\n"
        f"{ui_text('ignored', language)}: {summary.skipped_older}\n"
        f"{ui_text('continue_question', language)}"
    )
