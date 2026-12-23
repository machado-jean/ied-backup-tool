from __future__ import annotations

import sys
from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def destroy_leftover_windows() -> Iterator[None]:
    """Keep windows of a finished test from crashing the interpreter shutdown."""

    yield
    if "PySide6.QtWidgets" in sys.modules:
        from src.gui.shutdown import destroy_windows

        destroy_windows()
