"""Download, verify, and swap the running executable without elevation.

Windows does not allow overwriting a running executable, but allows renaming it. The
current file therefore becomes a backup, the verified download takes its name, and the
backup is restored whenever the new version cannot be started.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from urllib.request import Request, urlopen

from src.core.app_logging import REPLACED_EXECUTABLE_SUFFIX
from src.core.update_checker import UpdateCheckResult, native_tls_context

BACKUP_SUFFIX = REPLACED_EXECUTABLE_SUFFIX
DOWNLOAD_SUFFIX = ".new"
AFTER_UPDATE_ARGUMENT = "--after-update"
CHUNK_SIZE = 256 * 1024
DOWNLOAD_TIMEOUT_SECONDS = 30
RENAME_ATTEMPTS = 10
RENAME_RETRY_SECONDS = 0.3
MAX_READY_FILE_AGE_SECONDS = 24 * 60 * 60


class UpdateInstallError(RuntimeError):
    """The update could not be installed; the current version remains in place."""


class UpdateCanceledError(RuntimeError):
    """The user canceled the download."""


def can_self_update(result: UpdateCheckResult) -> bool:
    """Return whether the release can replace this packaged executable."""

    return bool(getattr(sys, "frozen", False) and result.asset_url and result.asset_sha256)


def download_update(
    result: UpdateCheckResult,
    executable: Path,
    *,
    on_progress: Callable[[int, int], None] = lambda _received, _total: None,
    is_canceled: Callable[[], bool] = lambda: False,
    opener=None,
) -> Path:
    """Download the release next to the executable and return it after verification."""

    target = _sibling(executable, DOWNLOAD_SUFFIX)
    request = Request(result.asset_url, headers={"User-Agent": "IED-Backup-Manager"})
    digest = hashlib.sha256()
    received = 0
    try:
        if opener is None:
            response = urlopen(
                request, timeout=DOWNLOAD_TIMEOUT_SECONDS, context=native_tls_context()
            )
        else:
            response = opener(request, timeout=DOWNLOAD_TIMEOUT_SECONDS)
        with response, target.open("wb") as output:
            while chunk := response.read(CHUNK_SIZE):
                if is_canceled():
                    raise UpdateCanceledError
                output.write(chunk)
                digest.update(chunk)
                received += len(chunk)
                on_progress(received, result.asset_size)
        if is_canceled():
            raise UpdateCanceledError
        if digest.hexdigest() != result.asset_sha256:
            raise UpdateInstallError("SHA256 mismatch")
    except BaseException as exc:
        _discard(target)
        if isinstance(exc, OSError):
            raise UpdateInstallError(str(exc)) from exc
        raise
    return target


def swap_executable(executable: Path, download: Path) -> None:
    """Put the download in place of the executable, keeping the old one as a backup."""

    backup = _sibling(executable, BACKUP_SUFFIX)
    try:
        backup.unlink(missing_ok=True)
        executable.rename(backup)
    except OSError as exc:
        _discard(download)
        raise UpdateInstallError(str(exc)) from exc
    try:
        download.rename(executable)
    except OSError as exc:
        restore_executable(executable)
        _discard(download)
        raise UpdateInstallError(str(exc)) from exc


def restore_executable(executable: Path) -> None:
    """Give the backup its original name again after a failed update."""

    backup = _sibling(executable, BACKUP_SUFFIX)
    for attempt in range(RENAME_ATTEMPTS):
        try:
            backup.replace(executable)
            return
        except OSError as exc:
            if attempt == RENAME_ATTEMPTS - 1:
                raise UpdateInstallError(str(exc)) from exc
            # A process that has just been stopped may hold the file a little longer.
            time.sleep(RENAME_RETRY_SECONDS)


def start_updated(executable: Path, arguments: list[str], token: str) -> subprocess.Popen:
    """Start the new version, which confirms with ``signal_ready`` that it works."""

    environment = os.environ.copy()
    # Without this, the new one-file executable would reuse the files of this process.
    environment["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    try:
        return subprocess.Popen(
            [str(executable), *without_update_argument(arguments), AFTER_UPDATE_ARGUMENT, token],
            env=environment,
            close_fds=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    except OSError as exc:
        raise UpdateInstallError(str(exc)) from exc


def stop_updated(process: subprocess.Popen) -> None:
    """Stop the new version started by this process, including its one-file child."""

    if process.poll() is None:
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def without_update_argument(arguments: list[str]) -> list[str]:
    """Remove the hand-over argument left by a previous update."""

    kept = list(arguments)
    while AFTER_UPDATE_ARGUMENT in kept:
        index = kept.index(AFTER_UPDATE_ARGUMENT)
        del kept[index : index + 2]
    return kept


def new_token() -> str:
    """Return the identifier shared by both versions during one update."""

    return uuid.uuid4().hex


def ready_file(data_dir: Path, token: str) -> Path:
    """Return the file that confirms the start of the new version."""

    if not re.fullmatch(r"[0-9a-f]{32}", token):
        raise ValueError("Invalid update token")
    return data_dir / f"update-{token}.ready"


def signal_ready(data_dir: Path, token: str) -> None:
    """Tell the previous version that this one is running."""

    path = ready_file(data_dir, token)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def remove_leftovers(executable: Path, data_dir: Path) -> bool:
    """Delete files of finished updates; return False while the backup is still in use."""

    _discard(_sibling(executable, DOWNLOAD_SUFFIX))
    for path in data_dir.glob("update-*.ready"):
        try:
            if time.time() - path.stat().st_mtime > MAX_READY_FILE_AGE_SECONDS:
                path.unlink()
        except OSError:
            continue
    return _discard(_sibling(executable, BACKUP_SUFFIX))


def _sibling(executable: Path, suffix: str) -> Path:
    return executable.with_name(executable.name + suffix)


def _discard(path: Path) -> bool:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        return False
    return True
