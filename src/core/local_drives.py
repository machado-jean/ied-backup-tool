"""Local drive discovery used by the project search."""

from __future__ import annotations

import ctypes
import os
from pathlib import Path

DRIVE_FIXED = 3


def fixed_drives() -> tuple[Path, ...]:
    """Return local disks, leaving out network, optical, and removable drives."""

    if os.name != "nt":
        return (Path("/"),)
    return tuple(
        Path(drive)
        for drive in os.listdrives()
        if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(drive)) == DRIVE_FIXED
    )
