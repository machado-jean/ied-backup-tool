from __future__ import annotations

from pathlib import Path

from src.core.onedrive_sync import SyncWaitResult
from src.gui.onedrive_sync_worker import OneDriveSyncWorker


def test_sync_worker_forwards_timeout_progress_and_cancel(tmp_path: Path) -> None:
    paths = (tmp_path / "a.zip",)
    calls: dict[str, object] = {}

    def fake_wait(tracked, *, timeout_seconds, is_canceled, on_poll):
        calls["paths"] = tracked
        calls["timeout"] = timeout_seconds
        on_poll(0, 1)
        worker.request_cancel()
        return SyncWaitResult(synced=(), pending=tracked, canceled=is_canceled())

    worker = OneDriveSyncWorker(paths=paths, timeout_seconds=None, wait=fake_wait)
    progress: list[tuple[int, int]] = []
    results: list[SyncWaitResult] = []
    worker.progress.connect(lambda synced, total: progress.append((synced, total)))
    worker.finished.connect(results.append)

    worker.run()

    assert calls == {"paths": paths, "timeout": None}
    assert progress == [(0, 1)]
    assert results[0].canceled


def test_sync_worker_reports_errors_as_pending_result(tmp_path: Path) -> None:
    paths = (tmp_path / "a.zip",)

    def failing_wait(*args, **kwargs):
        raise OSError("cldapi indisponivel")

    worker = OneDriveSyncWorker(paths=paths, timeout_seconds=60, wait=failing_wait)
    results: list[SyncWaitResult] = []
    worker.finished.connect(results.append)

    worker.run()

    assert results[0].error == "cldapi indisponivel"
    assert results[0].pending == paths
    assert not results[0].complete
