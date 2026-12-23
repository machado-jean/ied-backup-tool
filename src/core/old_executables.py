"""Find copies of this application left in project folders by earlier versions."""

from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

EXECUTABLE_PATTERN = "IED_Backup_Manager*.exe"


def find_old_executables(
    folders: Iterable[Path], *, running: Path | None = None
) -> tuple[Path, ...]:
    """Return application executables directly inside the folders, except the running one.

    Only names are checked. Unreachable folders are skipped.
    """

    current = (running or Path(sys.executable)).resolve()
    found: dict[str, Path] = {}
    for folder in folders:
        try:
            for path in sorted(folder.glob(EXECUTABLE_PATTERN)):
                if path.is_file() and path.resolve() != current:
                    found.setdefault(str(path).casefold(), path)
        except OSError:
            continue
    return tuple(found.values())
