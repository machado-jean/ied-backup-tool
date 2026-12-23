from __future__ import annotations

from pathlib import Path

import pytest

from src.core import file_ops


def test_retry_gives_up_and_reports_a_lasting_lock(monkeypatch) -> None:
    waits: list[float] = []
    monkeypatch.setattr(file_ops.time, "sleep", waits.append)

    def locked() -> None:
        raise PermissionError("in use")

    with pytest.raises(PermissionError):
        file_ops.retry_when_locked(locked)

    assert tuple(waits) == file_ops.LOCK_RETRY_DELAYS


def test_other_errors_are_not_repeated(monkeypatch) -> None:
    monkeypatch.setattr(file_ops.time, "sleep", lambda _seconds: pytest.fail("should not wait"))

    with pytest.raises(FileNotFoundError):
        file_ops.delete_file(Path("missing-file"))


def test_atomic_write_replaces_content_and_leaves_no_temporary(tmp_path: Path) -> None:
    path = tmp_path / "folder" / "file.json"
    file_ops.write_text_atomic(path, "um")
    file_ops.write_text_atomic(path, "dois é")

    assert path.read_text(encoding="utf-8") == "dois é"
    assert list(path.parent.iterdir()) == [path]
