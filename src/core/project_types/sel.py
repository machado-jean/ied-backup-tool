"""SEL project type implementation for QuickSet and Architect backups."""

from __future__ import annotations

import re
from pathlib import Path

from src.core.naming import get_project_id, sanitize_filename_part
from src.core.project_types.base import BaseProjectType, ProjectVersionRequiredError

QUICKSET_VERSION_RE = re.compile(
    r"Saved\s+with\s+Main\s+Shell\s+Version:\s*([0-9]+(?:\.[0-9]+)+)",
    re.IGNORECASE,
)
ARCHITECT_VERSION_RE = re.compile(
    r"AcSELerator\s+Architect\s+([0-9]+(?:\.[0-9]+)+)",
    re.IGNORECASE,
)
COMPANION_EXTENSIONS = (".scd", ".selaprj")


class SelProjectType(BaseProjectType):
    """Project type adapter for SEL `.rdb` backups and optional Architect files."""

    key = "sel"
    label = "SEL (.rdb)"
    extensions = (".rdb",)

    def get_project_id(self, project_file: Path) -> str:
        """Use the same first-underscore policy already applied to other IED files."""

        return get_project_id(project_file.name)

    def get_software_version(
        self,
        project_file: Path,
        fallback_version: str | None = None,
    ) -> str:
        """Return a filename-safe SEL software prefix.

        QuickSet is mandatory for automatic detection. Architect is optional and
        is included when a companion `.scd` or `.selaprj` file exposes its toolID.
        """

        text = _read_text_lossy(project_file)
        quickset_version = _last_match(QUICKSET_VERSION_RE, text)
        if not quickset_version:
            if fallback_version:
                return _manual_sel_version(fallback_version)
            raise ProjectVersionRequiredError(
                project_type_label=self.label,
                project_file=project_file,
            )

        parts = [f"QUICKSET-V{quickset_version}"]
        architect_version = self._get_architect_version(project_file)
        if architect_version:
            parts.append(f"ARCHITECT-V{architect_version}")
        return "-".join(parts)

    def get_related_files(self, project_file: Path) -> list[Path]:
        """Include the `.rdb` plus its Architect companion files when present.

        A same-stem companion always belongs to its `.rdb`. Otherwise the text
        after the first underscore is only a user comment, so a companion with
        the same project identifier joins the newest `.rdb` of that project.
        """

        related = [project_file]
        for extension in COMPANION_EXTENSIONS:
            companion = self._find_companion(project_file, extension)
            if companion is not None:
                related.append(companion)
        return related

    def _find_companion(self, project_file: Path, extension: str) -> Path | None:
        """Return the companion with `extension` that belongs to `project_file`."""

        same_stem = project_file.with_suffix(extension)
        if same_stem.is_file():
            return same_stem

        project_id = _project_id_or_none(project_file.name)
        if project_id is None:
            return None

        folder_files = [path for path in project_file.parent.iterdir() if path.is_file()]
        project_rdbs = [
            path
            for path in folder_files
            if path.suffix.lower() in self.extensions
            and _project_id_or_none(path.name) == project_id
        ]
        newest_rdb = max(
            project_rdbs,
            key=lambda path: (path.stat().st_mtime, path.name),
            default=project_file,
        )
        if newest_rdb.name.lower() != project_file.name.lower():
            return None

        rdb_stems = {path.stem.lower() for path in project_rdbs}
        candidates = [
            path
            for path in folder_files
            if path.suffix.lower() == extension
            and path.stem.lower() not in rdb_stems
            and _project_id_or_none(path.name) == project_id
        ]
        return max(
            candidates,
            key=lambda path: (path.stat().st_mtime, path.name),
            default=None,
        )

    def _get_architect_version(self, project_file: Path) -> str | None:
        """Read optional Architect companion files and return the latest match."""

        for companion in self.get_related_files(project_file)[1:]:
            version = _last_match(ARCHITECT_VERSION_RE, _read_text_lossy(companion))
            if version:
                return version
        return None


def _project_id_or_none(filename: str) -> str | None:
    """Return the project identifier, or None for names without one."""

    try:
        return get_project_id(filename)
    except ValueError:
        return None


def _read_text_lossy(path: Path) -> str:
    """Read mixed text/binary SEL files while preserving searchable ASCII snippets."""

    return path.read_bytes().decode("utf-8", errors="ignore")


def _last_match(pattern: re.Pattern[str], text: str) -> str | None:
    """Return the last version match because SEL files may contain saved history."""

    matches = pattern.findall(text)
    return matches[-1] if matches else None


def _manual_sel_version(version: str) -> str:
    """Normalize a manually supplied SEL version into a backup-name prefix."""

    normalized = sanitize_filename_part(version.strip())
    if not normalized:
        raise ProjectVersionRequiredError(
            project_type_label=SEL_PROJECT_TYPE.label,
            project_file=Path("SEL"),
        )
    if normalized.upper().startswith("QUICKSET-"):
        return normalized.upper()
    return f"QUICKSET-V{normalized.upper()}"


SEL_PROJECT_TYPE = SelProjectType()
