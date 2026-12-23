"""Orderly destruction of windows before the Python interpreter shuts down."""

from __future__ import annotations

import shiboken6
from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication


def destroy_windows() -> None:
    """Destroy the remaining windows, with their dialogs, while Qt is still alive.

    Windows kept in reference cycles would otherwise be destroyed in any order during
    interpreter shutdown, which can crash the process after all work is done. A window
    whose worker thread is still running is left alone.
    """

    if QApplication.instance() is None:
        return
    for widget in QApplication.topLevelWidgets():
        # Deleting one window also deletes its dialogs, listed here as well.
        if not shiboken6.isValid(widget) or widget.parent() is not None:
            continue
        if any(thread.isRunning() for thread in widget.findChildren(QThread)):
            continue
        shiboken6.delete(widget)
