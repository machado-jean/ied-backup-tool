from __future__ import annotations

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from src.gui.message_box import show_timed_notice


def _show(seconds: int, action=None) -> tuple[float, list[str]]:
    app = QApplication.instance() or QApplication([])
    texts: list[str] = []

    def inspect() -> None:
        button = app.activeModalWidget().button(QMessageBox.StandardButton.Ok)
        texts.append(button.text())
        if action is not None:
            action(button)

    QTimer.singleShot(100, inspect)
    parent = QWidget()
    started = time.monotonic()
    show_timed_notice(parent, title="title", text="text", seconds=seconds)
    return time.monotonic() - started, texts


def test_timed_notice_closes_by_itself() -> None:
    elapsed, texts = _show(1)

    assert texts == ["OK (1)"]
    assert 0.9 <= elapsed < 10


def test_timed_notice_closes_with_the_button() -> None:
    elapsed, _texts = _show(60, action=lambda button: button.click())

    assert elapsed < 10
