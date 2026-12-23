"""File operations that survive short locks and interrupted writes on Windows."""

from __future__ import annotations

import os
import time
import uuid
from collections.abc import Callable
from pathlib import Path

# Antivirus, indexers, and OneDrive hold new files for a moment.
LOCK_RETRY_DELAYS = (0.05, 0.1, 0.2, 0.4, 0.8)


def retry_when_locked[T](
    operation: Callable[[], T], delays: tuple[float, ...] = LOCK_RETRY_DELAYS
) -> T:
    """Repeat an operation refused by a short lock; the last error is raised."""

    for delay in delays:
        try:
            return operation()
        except PermissionError:
            time.sleep(delay)
    return operation()


def replace_file(source: Path, target: Path) -> None:
    """Move a finished file over its target in one step."""

    retry_when_locked(lambda: os.replace(source, target))


def delete_file(path: Path) -> None:
    """Delete a file that must not remain in place."""

    retry_when_locked(path.unlink)


def discard_file(path: Path) -> None:
    """Delete a leftover file; failing to do so does not invalidate the work."""

    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def write_text_atomic(path: Path, text: str) -> None:
    """Replace a text file only after the new content is safely on disk."""

    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with temporary.open("w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        replace_file(temporary, path)
    except OSError:
        discard_file(temporary)
        raise
