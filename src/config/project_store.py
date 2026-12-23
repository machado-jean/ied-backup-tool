"""Central per-user storage for registered projects and shared preferences.

Everything lives in one folder under ``%LOCALAPPDATA%``: ``settings.json`` keeps
what belongs to the person and ``projects/<id>.json`` keeps what belongs to each
project, so one damaged file never takes the other projects down.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config.config_manager import (
    AppConfig,
    ConfigError,
    HistoryCleanupConfig,
    load_config,
    parse_config,
    save_config,
)
from src.core.i18n import DEFAULT_LANGUAGE
from src.core.naming import format_collaborator_name, normalize_person_name_part

LOCAL_CONFIG_NAME = "config.json"
SETTINGS_NAME = "settings.json"
INVALID_SETTINGS_NAME = "settings.invalid.json"
PROJECTS_DIR_NAME = "projects"
# Folders that never hold a project; the first group only counts at a drive root.
SKIPPED_ROOT_FOLDERS = frozenset(
    {
        "$recycle.bin",
        "$windows.~bt",
        "$windows.~ws",
        "program files",
        "program files (x86)",
        "programdata",
        "recovery",
        "system volume information",
        "windows",
        "windows.old",
    }
)
SKIPPED_FOLDERS = frozenset({".git", ".venv", "__pycache__", "appdata", "node_modules"})
# OFFLINE and RECALL_ON_DATA_ACCESS: reading the file would download it.
CLOUD_ONLY_ATTRIBUTES = 0x00001000 | 0x00400000
REPLACE_ATTEMPTS = 5
REPLACE_RETRY_SECONDS = 0.05


class ProjectStoreError(RuntimeError):
    """Raised when the central project storage cannot be read or written."""


class DuplicateProjectError(ProjectStoreError):
    """Raised when a folder is already registered by another project."""

    def __init__(self, existing: ProjectRecord) -> None:
        super().__init__(f"Pasta ja cadastrada no projeto: {existing.name}")
        self.existing = existing


@dataclass(frozen=True)
class SharedSettings:
    """Preferences that belong to the person, not to one project."""

    first_name: str = ""
    last_name: str = ""
    language: str = DEFAULT_LANGUAGE
    theme: str | None = None
    show_startup_instructions: bool = True

    @property
    def has_identity(self) -> bool:
        """Return whether backups can be named with this collaborator."""

        return bool(self.first_name and self.last_name)


@dataclass(frozen=True)
class ProjectRecord:
    """One registered project and its own backup configuration."""

    name: str
    project_dir: Path
    atu_path: Path | None = None
    his_path: Path | None = None
    project_types: tuple[str, ...] = ()
    software_versions: dict[str, str] = field(default_factory=dict)
    history_cleanup: HistoryCleanupConfig = HistoryCleanupConfig()
    verify_onedrive_sync: bool = True
    last_opened: str = ""
    project_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def is_configured(self) -> bool:
        """Return whether the project has the folders required for a backup."""

        return self.atu_path is not None and self.his_path is not None


@dataclass(frozen=True)
class ProjectListing:
    """Readable projects plus the files that could not be loaded."""

    projects: tuple[ProjectRecord, ...]
    invalid_files: tuple[Path, ...] = ()


class ProjectStore:
    """Read and write the central settings and project files."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.settings_path = root / SETTINGS_NAME
        self.projects_dir = root / PROJECTS_DIR_NAME

    def load_settings(self) -> SharedSettings:
        """Return shared preferences, keeping a copy of an unreadable file."""

        try:
            raw = _read_json_object(self.settings_path)
        except FileNotFoundError:
            return SharedSettings()
        except (OSError, ValueError):
            try:
                shutil.copy2(self.settings_path, self.root / INVALID_SETTINGS_NAME)
            except OSError:
                pass
            return SharedSettings()
        language = raw.get("language")
        theme = raw.get("theme")
        show_instructions = raw.get("show_startup_instructions")
        return SharedSettings(
            first_name=normalize_person_name_part(_text(raw.get("nome"))),
            last_name=normalize_person_name_part(_text(raw.get("sobrenome"))),
            language=language if language in ("pt_BR", "en_US") else DEFAULT_LANGUAGE,
            theme=theme if theme in ("light", "dark") else None,
            show_startup_instructions=(
                show_instructions if isinstance(show_instructions, bool) else True
            ),
        )

    def save_settings(self, settings: SharedSettings) -> None:
        """Persist shared preferences."""

        payload: dict[str, Any] = {
            "nome": settings.first_name,
            "sobrenome": settings.last_name,
            "language": settings.language,
            "show_startup_instructions": settings.show_startup_instructions,
        }
        if settings.theme is not None:
            payload["theme"] = settings.theme
        write_json_atomic(self.settings_path, payload)

    def list_projects(self) -> ProjectListing:
        """Load every project, reporting damaged files instead of failing."""

        projects: list[ProjectRecord] = []
        invalid: list[Path] = []
        try:
            paths = sorted(self.projects_dir.glob("*.json"))
        except OSError as exc:
            raise ProjectStoreError(str(exc)) from exc
        for path in paths:
            try:
                projects.append(_record_from_json(_read_json_object(path), path.stem))
            except (OSError, ValueError, ConfigError):
                invalid.append(path)
        projects.sort(key=lambda project: project.name.casefold())
        return ProjectListing(tuple(projects), tuple(invalid))

    def load_project(self, project_id: str) -> ProjectRecord:
        """Load one project by its identifier."""

        path = self._project_path(project_id)
        try:
            return _record_from_json(_read_json_object(path), path.stem)
        except (OSError, ValueError, ConfigError) as exc:
            raise ProjectStoreError(f"Projeto invalido: {path}") from exc

    def save_project(self, project: ProjectRecord) -> None:
        """Create or update a project; one folder belongs to one project only."""

        existing = self.find_by_folder(project.project_dir)
        if existing is not None and existing.project_id != project.project_id:
            raise DuplicateProjectError(existing)
        write_json_atomic(self._project_path(project.project_id), _record_to_json(project))

    def remove_project(self, project_id: str) -> None:
        """Forget a registration without touching project, ATU, or HIS files."""

        try:
            self._project_path(project_id).unlink(missing_ok=True)
        except OSError as exc:
            raise ProjectStoreError(str(exc)) from exc

    def find_by_folder(self, folder: Path) -> ProjectRecord | None:
        """Return the project registered for a folder, if any."""

        key = _folder_key(folder)
        for project in self.list_projects().projects:
            if _folder_key(project.project_dir) == key:
                return project
        return None

    def import_local_configs(self, folders: Iterable[Path]) -> tuple[ProjectRecord, ...]:
        """Register folders that have a config.json; the originals stay untouched."""

        imported: list[ProjectRecord] = []
        for folder in folders:
            if self.find_by_folder(folder) is not None:
                continue
            config = load_config(folder / LOCAL_CONFIG_NAME)
            project = record_from_config(config, folder)
            self.save_project(project)
            self.adopt_identity(config)
            imported.append(project)
        return tuple(imported)

    def adopt_identity(self, config: AppConfig) -> None:
        """Reuse the name from a config.json when none is registered yet."""

        settings = self.load_settings()
        if settings.has_identity:
            return
        self.save_settings(
            replace(
                settings,
                first_name=config.collaborator_first_name,
                last_name=config.collaborator_last_name,
            )
        )

    def _project_path(self, project_id: str) -> Path:
        return self.projects_dir / f"{project_id}.json"


class LocalConfigStore:
    """Configuration kept in a config.json inside the project folder."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> AppConfig | None:
        """Return the saved configuration or None before the first setup."""

        return load_config(self.path) if self.path.exists() else None

    def save(self, config: AppConfig) -> None:
        save_config(self.path, config)


class ProjectConfigStore:
    """Expose one central project through the configuration used by the main window."""

    def __init__(self, store: ProjectStore, project: ProjectRecord) -> None:
        self.store = store
        self.project = project

    @property
    def path(self) -> Path:
        return self.store.projects_dir / f"{self.project.project_id}.json"

    def load(self) -> AppConfig | None:
        """Combine shared preferences and project settings."""

        settings = self.store.load_settings()
        project = self.project
        if (
            not settings.has_identity
            or project.atu_path is None
            or project.his_path is None
        ):
            return None
        return AppConfig(
            collaborator=format_collaborator_name(settings.first_name, settings.last_name),
            collaborator_first_name=settings.first_name,
            collaborator_last_name=settings.last_name,
            atu_path=project.atu_path,
            his_path=project.his_path,
            language=settings.language,
            theme=settings.theme,
            project_types=project.project_types,
            software_versions=dict(project.software_versions),
            show_startup_instructions=settings.show_startup_instructions,
            history_cleanup=project.history_cleanup,
            verify_onedrive_sync=project.verify_onedrive_sync,
        )

    def save(self, config: AppConfig) -> None:
        """Split the configuration back into its shared and project parts."""

        settings = SharedSettings(
            first_name=config.collaborator_first_name,
            last_name=config.collaborator_last_name,
            language=config.language,
            theme=config.theme,
            show_startup_instructions=config.show_startup_instructions,
        )
        if settings != self.store.load_settings():
            self.store.save_settings(settings)
        self.save_project(_apply_config(self.project, config))

    def save_project(self, project: ProjectRecord) -> None:
        """Persist a changed record and keep it as the current one."""

        if project != self.project:
            self.store.save_project(project)
            self.project = project


def record_from_config(config: AppConfig, folder: Path) -> ProjectRecord:
    """Build a new project from an existing local configuration."""

    return _apply_config(ProjectRecord(name=folder.name or str(folder), project_dir=folder), config)


def read_local_config(folder: Path) -> AppConfig | None:
    """Return a valid config.json from a folder, ignoring unrelated files."""

    try:
        return load_config(folder / LOCAL_CONFIG_NAME)
    except (ConfigError, OSError, ValueError, AttributeError):
        return None


def find_local_config_folders(
    roots: Iterable[Path],
    *,
    on_folder: Callable[[int, int], bool] = lambda _visited, _found: True,
) -> tuple[Path, ...]:
    """Find folders with a valid config.json anywhere below the given roots.

    Only folders the current user can already read are visited: anything else is
    skipped silently, so no elevation is needed. ``on_folder`` receives the visited
    and found counts and returns False to cancel.
    """

    found: list[Path] = []
    visited = 0
    for root in roots:
        for current, folders, files in os.walk(root):
            visited += 1
            if not on_folder(visited, len(found)):
                return ()
            folder = Path(current)
            skipped = SKIPPED_FOLDERS
            if folder == Path(folder.anchor):
                skipped = SKIPPED_FOLDERS | SKIPPED_ROOT_FOLDERS
            folders[:] = [name for name in folders if name.casefold() not in skipped]
            if any(name.casefold() == LOCAL_CONFIG_NAME for name in files) and (
                _may_read_config(folder, files) and read_local_config(folder) is not None
            ):
                found.append(folder)
    return tuple(sorted(set(found), key=lambda item: str(item).casefold()))


def _may_read_config(folder: Path, files: list[str]) -> bool:
    """Avoid downloading unrelated cloud files just to look inside them."""

    try:
        attributes = getattr((folder / LOCAL_CONFIG_NAME).stat(), "st_file_attributes", 0)
    except OSError:
        return False
    if not attributes & CLOUD_ONLY_ATTRIBUTES:
        return True
    return any(
        name.casefold().startswith("ied") and name.casefold().endswith(".exe") for name in files
    )


def timestamp_now() -> str:
    """Return the local time stored in project records."""

    return datetime.now().isoformat(timespec="seconds")


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    """Replace a JSON file only after the new content is completely written."""

    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        _replace_with_retry(temporary, path)
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise ProjectStoreError(f"Nao foi possivel gravar {path}: {exc}") from exc


def _replace_with_retry(source: Path, target: Path) -> None:
    """Tolerate the short locks antivirus and indexers place on Windows files."""

    for attempt in range(REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(REPLACE_RETRY_SECONDS)


def _read_json_object(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        raise ValueError(f"JSON object expected: {path}")
    return raw


def _record_from_json(raw: Any, project_id: str) -> ProjectRecord:
    """Validate one project, reusing the config.json rules for shared fields."""

    if not isinstance(raw, dict):
        raise ValueError("project object expected")
    name = _text(raw.get("name")).strip()
    project_dir = _text(raw.get("project_dir")).strip()
    if not name or not project_dir:
        raise ValueError("project name and folder are required")
    atu = _text(raw.get("atu_path")).strip()
    his = _text(raw.get("his_path")).strip()
    # The placeholders only satisfy required fields that this record stores elsewhere.
    config = parse_config({**raw, "nome": "X", "atu_path": atu or "-", "his_path": his or "-"})
    record = _apply_config(
        ProjectRecord(
            name=name,
            project_dir=Path(project_dir),
            last_opened=_text(raw.get("last_opened")),
            project_id=project_id,
        ),
        config,
    )
    return replace(
        record,
        atu_path=Path(atu) if atu else None,
        his_path=Path(his) if his else None,
    )


def _record_to_json(project: ProjectRecord) -> dict[str, Any]:
    return {
        "name": project.name,
        "project_dir": str(project.project_dir),
        "atu_path": str(project.atu_path) if project.atu_path else "",
        "his_path": str(project.his_path) if project.his_path else "",
        "project_types": list(project.project_types),
        "software_versions": project.software_versions,
        "history_cleanup": {"retention_days": project.history_cleanup.retention_days},
        "verify_onedrive_sync": project.verify_onedrive_sync,
        "last_opened": project.last_opened,
    }


def _apply_config(project: ProjectRecord, config: AppConfig) -> ProjectRecord:
    """Copy the project-specific part of a configuration into a record."""

    return replace(
        project,
        atu_path=config.atu_path,
        his_path=config.his_path,
        project_types=config.project_types,
        software_versions=dict(config.software_versions or {}),
        history_cleanup=config.history_cleanup,
        verify_onedrive_sync=config.verify_onedrive_sync,
    )


def _folder_key(folder: Path) -> str:
    return os.path.normcase(os.path.abspath(folder))


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""
