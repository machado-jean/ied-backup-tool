from __future__ import annotations

import os
from pathlib import Path

from src.core.onedrive_sync import (
    CF_PLACEHOLDER_STATE_IN_SYNC,
    CF_PLACEHOLDER_STATE_PLACEHOLDER,
    CF_PLACEHOLDER_STATE_SYNC_ROOT,
    SyncState,
    file_sync_state,
    files_changed_since,
    find_sync_root,
    is_in_onedrive,
    snapshot_files,
    wait_for_sync,
)

SYNCED = CF_PLACEHOLDER_STATE_PLACEHOLDER | CF_PLACEHOLDER_STATE_IN_SYNC
ROOT = CF_PLACEHOLDER_STATE_PLACEHOLDER | CF_PLACEHOLDER_STATE_SYNC_ROOT | SYNCED


class FakeCloud:
    """Fake Cloud Files reader: `root` is a sync root, `states` holds file states."""

    def __init__(self, root: Path | None) -> None:
        self.root = root
        self.states: dict[Path, int] = {}

    def __call__(self, path: Path) -> int | None:
        if self.root is not None and path == self.root:
            return ROOT
        return self.states.get(path, 0)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_sync_root_is_found_from_nested_folder(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    cloud = FakeCloud(root)

    assert find_sync_root(root / "Backups" / "IED-ATU", cloud) == root
    assert is_in_onedrive(root / "Backups" / "IED-HIS", cloud)
    assert not is_in_onedrive(tmp_path / "Local" / "IED-ATU", cloud)


def test_file_state_distinguishes_synced_pending_and_outside(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    cloud = FakeCloud(root)
    synced = root / "IED-ATU" / "synced.zip"
    uploading_placeholder = root / "IED-ATU" / "uploading.zip"
    not_picked_up = root / "IED-ATU" / "new.zip"
    cloud.states[synced] = SYNCED
    cloud.states[uploading_placeholder] = CF_PLACEHOLDER_STATE_PLACEHOLDER

    assert file_sync_state(synced, cloud) == SyncState.SYNCED
    assert file_sync_state(uploading_placeholder, cloud) == SyncState.PENDING
    assert file_sync_state(not_picked_up, cloud) == SyncState.PENDING
    assert file_sync_state(tmp_path / "Local" / "a.zip", cloud) == SyncState.OUTSIDE


def test_changed_files_include_only_new_or_replaced_files(tmp_path: Path) -> None:
    atu = tmp_path / "IED-ATU"
    his = tmp_path / "IED-HIS"
    atu.mkdir()
    his.mkdir()
    untouched = his / "OLD_SE-AAA.zip"
    replaced = atu / "CURRENT_SE-BBB.zip"
    untouched.write_bytes(b"old")
    replaced.write_bytes(b"v1")
    os.utime(replaced, ns=(1_000_000_000, 1_000_000_000))
    before = snapshot_files((atu, his))

    replaced.write_bytes(b"v2-longer")
    moved = his / "PREVIOUS_SE-CCC.zip"
    moved.write_bytes(b"moved from ATU")
    created = atu / "NEW_SE-CCC.zip"
    created.write_bytes(b"new")

    assert files_changed_since(before, (atu, his)) == tuple(sorted((replaced, moved, created)))


def test_snapshot_ignores_missing_folders(tmp_path: Path) -> None:
    assert snapshot_files((tmp_path / "missing",)) == {}


def test_wait_returns_when_all_files_sync(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    root.mkdir()
    first = _file(root / "a.zip")
    second = _file(root / "b.zip")
    cloud = FakeCloud(root)
    cloud.states[first] = SYNCED
    clock = FakeClock()
    polls: list[tuple[int, int]] = []

    def sleep(seconds: float) -> None:
        clock.sleep(seconds)
        cloud.states[second] = SYNCED

    result = wait_for_sync(
        (first, second),
        reader=cloud,
        sleep=sleep,
        monotonic=clock.monotonic,
        on_poll=lambda synced, total: polls.append((synced, total)),
    )

    assert result.complete
    assert result.synced == (first, second)
    assert polls == [(1, 2), (2, 2)]


def test_wait_times_out_with_pending_files(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    root.mkdir()
    pending = _file(root / "a.zip")
    clock = FakeClock()

    result = wait_for_sync(
        (pending,),
        timeout_seconds=60,
        reader=FakeCloud(root),
        sleep=clock.sleep,
        monotonic=clock.monotonic,
    )

    assert result.timed_out
    assert not result.complete
    assert result.pending == (pending,)
    assert clock.now >= 60


def test_wait_without_timeout_stops_only_on_cancel(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    root.mkdir()
    pending = _file(root / "a.zip")
    clock = FakeClock()

    result = wait_for_sync(
        (pending,),
        timeout_seconds=None,
        reader=FakeCloud(root),
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        is_canceled=lambda: clock.now >= 600,
    )

    assert result.canceled
    assert not result.timed_out
    assert result.pending == (pending,)


def test_wait_stops_tracking_files_removed_meanwhile(tmp_path: Path) -> None:
    root = tmp_path / "OneDrive"
    root.mkdir()

    result = wait_for_sync(
        (root / "removed.zip",),
        reader=FakeCloud(root),
        sleep=lambda seconds: None,
    )

    assert result.complete
    assert result.synced == ()


def _file(path: Path) -> Path:
    path.write_bytes(b"zip")
    return path
