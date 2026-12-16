"""OneDrive synchronization checks for files written by a backup batch.

OneDrive registers its folders as Windows Cloud Files sync roots. Once a file is
uploaded, the provider marks its placeholder as in sync. Files that are still
waiting or uploading are either plain files or placeholders without that flag.
The check is local and read-only: it does not contact the OneDrive service.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class SyncState(StrEnum):
    """Local synchronization state of one file or folder."""

    SYNCED = "synced"
    PENDING = "pending"
    OUTSIDE = "outside"


CF_PLACEHOLDER_STATE_PLACEHOLDER = 0x1
CF_PLACEHOLDER_STATE_SYNC_ROOT = 0x2
CF_PLACEHOLDER_STATE_IN_SYNC = 0x8
CF_PLACEHOLDER_STATE_INVALID = 0xFFFFFFFF

DEFAULT_START_TIMEOUT_SECONDS = 60.0
DEFAULT_POLL_INTERVAL_SECONDS = 2.0

PlaceholderReader = Callable[[Path], int | None]
FileSnapshot = dict[Path, tuple[int, int]]


@dataclass(frozen=True)
class SyncWaitResult:
    """Outcome of waiting for batch files to synchronize."""

    synced: tuple[Path, ...]
    pending: tuple[Path, ...]
    canceled: bool = False
    timed_out: bool = False
    error: str | None = None

    @property
    def complete(self) -> bool:
        """Return whether every tracked file reached the synced state."""

        return not self.pending and not self.canceled


def read_placeholder_state(path: Path) -> int | None:
    """Return the raw Cloud Files placeholder state, or None when unavailable."""

    if sys.platform != "win32":
        return None
    return _windows_placeholder_state(path)


def find_sync_root(path: Path, reader: PlaceholderReader = read_placeholder_state) -> Path | None:
    """Return the Cloud Files sync root that contains `path`, if any."""

    for candidate in (path, *path.parents):
        state = reader(candidate)
        if state is not None and state & CF_PLACEHOLDER_STATE_SYNC_ROOT:
            return candidate
    return None


def is_in_onedrive(folder: Path, reader: PlaceholderReader = read_placeholder_state) -> bool:
    """Return whether `folder` lives inside a synchronized cloud folder."""

    return find_sync_root(folder, reader) is not None


def file_sync_state(path: Path, reader: PlaceholderReader = read_placeholder_state) -> SyncState:
    """Classify a file as synced, pending upload or outside any sync root."""

    state = reader(path)
    if (
        state is not None
        and state & CF_PLACEHOLDER_STATE_PLACEHOLDER
        and state & CF_PLACEHOLDER_STATE_IN_SYNC
    ):
        return SyncState.SYNCED
    if find_sync_root(path.parent, reader) is None:
        return SyncState.OUTSIDE
    return SyncState.PENDING


def snapshot_files(folders: Iterable[Path]) -> FileSnapshot:
    """Record size and modification time of every file directly inside `folders`."""

    snapshot: FileSnapshot = {}
    for folder in folders:
        if not folder.is_dir():
            continue
        for entry in os.scandir(folder):
            if entry.is_file():
                stat = entry.stat()
                snapshot[Path(entry.path)] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


def files_changed_since(before: FileSnapshot, folders: Iterable[Path]) -> tuple[Path, ...]:
    """Return files that are new or changed in `folders` compared with `before`."""

    after = snapshot_files(folders)
    return tuple(
        sorted(path for path, signature in after.items() if before.get(path) != signature)
    )


def wait_for_sync(
    paths: Iterable[Path],
    *,
    timeout_seconds: float | None = DEFAULT_START_TIMEOUT_SECONDS,
    poll_interval_seconds: float = DEFAULT_POLL_INTERVAL_SECONDS,
    is_canceled: Callable[[], bool] = lambda: False,
    on_poll: Callable[[int, int], None] | None = None,
    reader: PlaceholderReader = read_placeholder_state,
    sleep: Callable[[float], None] = time.sleep,
    monotonic: Callable[[], float] = time.monotonic,
) -> SyncWaitResult:
    """Wait until every file is synced, the timeout expires or the user cancels.

    Files removed while waiting are no longer tracked. `on_poll` receives the
    number of synced files and the total after each check. With no timeout the
    wait only ends when everything is synced or the caller cancels.
    """

    tracked = list(dict.fromkeys(paths))
    deadline = None if timeout_seconds is None else monotonic() + timeout_seconds
    while True:
        tracked = [path for path in tracked if path.exists()]
        synced = [path for path in tracked if file_sync_state(path, reader) == SyncState.SYNCED]
        pending = [path for path in tracked if path not in synced]
        if on_poll:
            on_poll(len(synced), len(tracked))
        if not pending:
            return SyncWaitResult(synced=tuple(synced), pending=())
        if is_canceled():
            return SyncWaitResult(synced=tuple(synced), pending=tuple(pending), canceled=True)
        if deadline is not None and monotonic() >= deadline:
            return SyncWaitResult(synced=tuple(synced), pending=tuple(pending), timed_out=True)
        sleep(poll_interval_seconds)


def _windows_placeholder_state(path: Path) -> int | None:
    """Query Cloud Files through cldapi.dll with placeholders exposed."""

    import ctypes

    api = _windows_api()
    if api is None:
        return None
    kernel32, cldapi, ntdll = api

    # Without this, Windows hides placeholders from ordinary threads and every
    # OneDrive file looks like a plain local file. The mode is set only on the
    # current thread and restored right away, so other file operations of the
    # app keep the default behavior.
    previous_mode = ntdll.RtlSetThreadPlaceholderCompatibilityMode(
        ctypes.c_char(_PHCM_EXPOSE_PLACEHOLDERS)
    )
    try:
        return _query_placeholder_state(kernel32, cldapi, path)
    finally:
        ntdll.RtlSetThreadPlaceholderCompatibilityMode(previous_mode)


def _query_placeholder_state(kernel32, cldapi, path: Path) -> int | None:
    """Open `path` for attributes only and decode its placeholder state."""

    import ctypes
    from ctypes import wintypes

    handle = kernel32.CreateFileW(
        str(path),
        _FILE_READ_ATTRIBUTES,
        _FILE_SHARE_ALL,
        None,
        _OPEN_EXISTING,
        _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )
    if handle in (None, wintypes.HANDLE(-1).value):
        return None
    try:
        info = _FileAttributeTagInfo()
        if not kernel32.GetFileInformationByHandleEx(
            handle,
            _FILE_ATTRIBUTE_TAG_INFO_CLASS,
            ctypes.byref(info),
            ctypes.sizeof(info),
        ):
            return None
    finally:
        kernel32.CloseHandle(handle)

    state = cldapi.CfGetPlaceholderStateFromAttributeTag(info.FileAttributes, info.ReparseTag)
    return None if state == CF_PLACEHOLDER_STATE_INVALID else int(state)


_FILE_READ_ATTRIBUTES = 0x80
_FILE_SHARE_ALL = 0x7
_OPEN_EXISTING = 3
_FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
_FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
_FILE_ATTRIBUTE_TAG_INFO_CLASS = 9
_PHCM_EXPOSE_PLACEHOLDERS = 2
_WINDOWS_API = None

if sys.platform == "win32":
    import ctypes as _ctypes
    from ctypes import wintypes as _wintypes

    class _FileAttributeTagInfo(_ctypes.Structure):
        _fields_ = [
            ("FileAttributes", _wintypes.DWORD),
            ("ReparseTag", _wintypes.DWORD),
        ]


def _windows_api():
    """Load and configure the Windows APIs once; return None when unavailable."""

    global _WINDOWS_API
    if _WINDOWS_API is not None:
        return _WINDOWS_API or None

    import ctypes
    from ctypes import wintypes

    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        cldapi = ctypes.WinDLL("cldapi")
        ntdll = ctypes.WinDLL("ntdll")
    except OSError:
        _WINDOWS_API = False
        return None

    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel32.GetFileInformationByHandleEx.restype = wintypes.BOOL
    kernel32.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        wintypes.LPVOID,
        wintypes.DWORD,
    ]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    cldapi.CfGetPlaceholderStateFromAttributeTag.restype = wintypes.DWORD
    cldapi.CfGetPlaceholderStateFromAttributeTag.argtypes = [wintypes.DWORD, wintypes.DWORD]
    ntdll.RtlSetThreadPlaceholderCompatibilityMode.restype = ctypes.c_char
    ntdll.RtlSetThreadPlaceholderCompatibilityMode.argtypes = [ctypes.c_char]

    _WINDOWS_API = (kernel32, cldapi, ntdll)
    return _WINDOWS_API
