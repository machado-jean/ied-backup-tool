from __future__ import annotations

import hashlib
import io
import os
import subprocess
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from src.core import self_updater
from src.core.self_updater import (
    UpdateCanceledError,
    UpdateInstallError,
    download_update,
    ready_file,
    remove_leftovers,
    restore_executable,
    start_updated,
    swap_executable,
    without_update_argument,
)
from src.core.update_checker import UpdateCheckResult
from src.gui import self_update as self_update_module
from src.gui.main_window import MainWindow
from src.version import APP_VERSION

NEW = b"new version" * 100_000


def _result(content: bytes = NEW) -> UpdateCheckResult:
    return UpdateCheckResult(
        current_version="2.0.0",
        latest_version="2.0.1",
        release_url="https://example.invalid/download.exe",
        release_page_url="https://example.invalid/releases/v2.0.1",
        update_available=True,
        asset_url="https://example.invalid/IED_Backup_Manager.exe",
        asset_sha256=hashlib.sha256(content).hexdigest(),
        asset_size=len(content),
    )


def _opener(_request, *, timeout: float):
    assert timeout > 0
    return io.BytesIO(NEW)


@pytest.fixture
def executable(tmp_path: Path) -> Path:
    path = tmp_path / "IED_Backup_Manager.exe"
    path.write_bytes(b"old version")
    return path


def _names(executable: Path) -> list[str]:
    return sorted(path.name for path in executable.parent.iterdir())


def test_verified_download_replaces_the_executable_and_keeps_a_backup(executable) -> None:
    progress = []
    download = download_update(
        _result(), executable, on_progress=lambda *args: progress.append(args), opener=_opener
    )
    swap_executable(executable, download)

    assert executable.read_bytes() == NEW
    assert progress[-1] == (len(NEW), len(NEW))
    assert _names(executable) == ["IED_Backup_Manager.exe", "IED_Backup_Manager.exe.old"]
    restore_executable(executable)
    assert executable.read_bytes() == b"old version"
    assert _names(executable) == ["IED_Backup_Manager.exe"]


def test_wrong_hash_or_cancellation_leaves_nothing_behind(executable) -> None:
    with pytest.raises(UpdateInstallError, match="SHA256"):
        download_update(_result(b"other"), executable, opener=_opener)
    with pytest.raises(UpdateCanceledError):
        download_update(_result(), executable, is_canceled=lambda: True, opener=_opener)

    assert _names(executable) == ["IED_Backup_Manager.exe"]
    assert executable.read_bytes() == b"old version"


def test_failed_swap_restores_the_current_executable(executable) -> None:
    missing = executable.with_name("IED_Backup_Manager.exe.new")

    with pytest.raises(UpdateInstallError):
        swap_executable(executable, missing)

    assert executable.read_bytes() == b"old version"


def test_blocked_start_is_reported_as_an_update_error(executable, monkeypatch) -> None:
    # Starting an invalid program for real would open a Windows error window.
    def blocked(*_args, **_kwargs):
        raise PermissionError("blocked by policy")

    monkeypatch.setattr(self_updater.subprocess, "Popen", blocked)
    with pytest.raises(UpdateInstallError):
        start_updated(executable, [], self_updater.new_token())


def test_restart_keeps_arguments_but_not_the_previous_token() -> None:
    arguments = ["--data-dir", "X", "--after-update", "abc", "--project-dir", "Y"]

    assert without_update_argument(arguments) == ["--data-dir", "X", "--project-dir", "Y"]
    with pytest.raises(ValueError):
        ready_file(Path("data"), "../outside")


def test_leftovers_are_removed_only_when_free(executable, tmp_path: Path) -> None:
    backup = executable.with_name(executable.name + ".old")
    backup.touch()
    with backup.open("rb"):
        assert not remove_leftovers(executable, tmp_path)
    assert remove_leftovers(executable, tmp_path)
    assert _names(executable) == ["IED_Backup_Manager.exe"]


class _ExitedProcess:
    pid = 0
    returncode = 1

    def poll(self) -> int:
        return self.returncode


def _run_update(monkeypatch, executable: Path, tmp_path: Path, process) -> tuple[list, list]:
    """Run the guided update until it ends and return the messages and opened pages."""

    app = QApplication.instance() or QApplication([])
    messages, pages, ended = [], [], []
    monkeypatch.setattr(self_update_module.sys, "executable", str(executable))
    monkeypatch.setattr(self_update_module, "app_data_dir", lambda: tmp_path / "data")
    monkeypatch.setattr(
        self_update_module,
        "download_update",
        lambda result, path, **kwargs: download_update(result, path, opener=_opener, **kwargs),
    )
    monkeypatch.setattr(self_update_module, "start_updated", process)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[-1]))
    monkeypatch.setattr(
        self_update_module,
        "QDesktopServices",
        SimpleNamespace(openUrl=lambda url: pages.append(url.toString())),
    )
    monkeypatch.setattr(QApplication, "quit", lambda: ended.append("quit"))
    window = QWidget()
    update = self_update_module.SelfUpdate(window, _result(), "pt_BR")
    update.ended.connect(lambda: ended.append("ended"))
    update.start()
    deadline = time.monotonic() + 15
    while not ended:
        assert time.monotonic() < deadline, "timeout"
        app.processEvents()
        time.sleep(0.01)
    update.timer.stop()
    update.dialog.close()
    return messages, pages


def test_new_version_that_does_not_open_is_undone_and_page_opens(
    executable, tmp_path: Path, monkeypatch
) -> None:
    messages, pages = _run_update(
        monkeypatch, executable, tmp_path, lambda *_args: _ExitedProcess()
    )

    assert executable.read_bytes() == b"old version"
    assert _names(executable) == ["IED_Backup_Manager.exe"]
    assert "versão atual foi mantida" in messages[0]
    assert pages == ["https://example.invalid/releases/v2.0.1"]


def test_current_version_closes_only_after_the_new_one_confirms(
    executable, tmp_path: Path, monkeypatch
) -> None:
    def start(_executable, _arguments, token):
        self_updater.signal_ready(tmp_path / "data", token)
        return SimpleNamespace(poll=lambda: None)

    messages, pages = _run_update(monkeypatch, executable, tmp_path, start)

    assert executable.read_bytes() == NEW
    assert not messages and not pages


def test_notice_installs_only_in_the_packaged_app_and_never_during_a_backup(
    tmp_path: Path, monkeypatch
) -> None:
    _app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    window._on_update_check_finished(_result())
    assert window.update_button.text() == "Baixar"

    monkeypatch.setattr(self_updater.sys, "frozen", True, raising=False)
    window._on_update_check_finished(_result())
    assert window.update_button.text() == "Atualizar agora"

    messages = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: messages.append(args[-1]))
    monkeypatch.setattr(window, "_is_busy", lambda: True)
    window.update_button.click()
    assert window.self_update is None
    assert "fim do backup" in messages[0]


def test_restart_after_an_update_is_explained_until_a_newer_version_exists(
    tmp_path: Path, monkeypatch
) -> None:
    _app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(MainWindow, "refresh_preview", lambda self: None)
    monkeypatch.setattr(MainWindow, "schedule_update_check", lambda self: None)
    window = MainWindow(project_dir=tmp_path, auto_startup_dialogs=False)
    assert window.update_available_label.isHidden() and window.update_button.isHidden()

    window.show_update_done()
    window._on_update_check_finished(replace(_result(), update_available=False))

    assert not window.update_available_label.isHidden() and window.update_button.isHidden()
    assert f"reiniciado na versão {APP_VERSION}" in window.update_available_label.text()
    assert f"/releases/tag/v{APP_VERSION}" in window.update_available_label.text()

    window._on_update_check_finished(_result())
    assert not window.update_button.isHidden()
    assert "2.0.1 disponível" in window.update_available_label.text()


def test_stop_updated_ignores_a_finished_process() -> None:
    process = subprocess.Popen(["cmd", "/c", "exit", "0"])
    process.wait(10)
    self_updater.stop_updated(process)
