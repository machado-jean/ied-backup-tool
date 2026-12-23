"""Registry of project types available to the CLI and GUI."""

from __future__ import annotations

from pathlib import Path

from src.core.project_types.base import ProjectDetectionError, ProjectType
from src.core.project_types.digsi import DIGSI_PROJECT_TYPE
from src.core.project_types.ge_multilin import GE_MULTILIN_PROJECT_TYPE
from src.core.project_types.ingeteam import INGETEAM_PROJECT_TYPE
from src.core.project_types.pcm600 import PCM600_PROJECT_TYPE
from src.core.project_types.sel import SEL_PROJECT_TYPE

PROJECT_TYPES: tuple[ProjectType, ...] = (
    DIGSI_PROJECT_TYPE,
    SEL_PROJECT_TYPE,
    PCM600_PROJECT_TYPE,
    INGETEAM_PROJECT_TYPE,
    GE_MULTILIN_PROJECT_TYPE,
)
DEFAULT_PROJECT_TYPE = DIGSI_PROJECT_TYPE


def get_project_type(key: str) -> ProjectType:
    """Return a registered project type by key."""

    for project_type in PROJECT_TYPES:
        if project_type.key == key:
            return project_type
    raise ValueError(f"Tipo de projeto nao suportado: {key}")


def detect_project_types(project_dir: Path) -> tuple[str, ...]:
    """Return the keys of the types that have files in a folder, without opening them."""

    detected = []
    for project_type in PROJECT_TYPES:
        try:
            if project_type.find_files(project_dir):
                detected.append(project_type.key)
        except (ProjectDetectionError, OSError):
            continue
    return tuple(detected)
