from __future__ import annotations

import subprocess
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.core import app_logging, crash_diagnostics
from src.core.app_logging import PreviousSessionIncident

EXECUTABLE = r"C:\Projects\IED_Backup_Manager.exe"
NAMED_CRASH = r"""
<Data Name='AppName'>IED_Backup_Manager.exe</Data>
<Data Name='ModuleName'>ucrtbase.dll</Data>
<Data Name='ExceptionCode'>c0000409</Data>
<Data Name='ProcessId'>{pid}</Data>
<Data Name='AppPath'>{path}</Data>
<Data Name='IntegratorReportId'>report-id</Data>
"""
UNNAMED_CRASH = "".join(
    f"<Data>{value}</Data>"
    for value in (
        "IED_Backup_Manager.exe",
        "2.0.2",
        "0",
        "ucrtbase.dll",
        "10.0",
        "0",
        "c0000409",
        "0001",
        "{pid}",
        "01d9",
        "{path}",
        "C:\\Windows\\ucrtbase.dll",
        "report-id",
    )
)
HANG = r"""
<Data Name='AppName'>IED_Backup_Manager.exe</Data>
<Data Name='ProcessId'>{pid}</Data>
<Data Name='ExeFileName'>{path}</Data>
<Data Name='ReportId'>report-id</Data>
"""


def _event(event_id: int, provider: str, data: str, *, pid="0x7b", path=EXECUTABLE) -> str:
    return (
        "<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
        f"<Provider Name='{provider}'/><EventID>{event_id}</EventID>"
        "<TimeCreated SystemTime='2026-09-11T20:21:40.000Z'/></System>"
        f"<EventData>{data.format(pid=pid, path=path)}</EventData></Event>"
    )


def _incident(marker: Path | str = "") -> PreviousSessionIncident:
    return PreviousSessionIncident(
        session_id="session",
        started_at="2026-09-11T20:21:30+00:00",
        last_seen_at="2026-09-11T20:21:40+00:00",
        executable=EXECUTABLE,
        pid=123,
        marker_path=str(marker),
    )


@pytest.mark.parametrize("data", [NAMED_CRASH, UNNAMED_CRASH])
def test_crash_of_the_same_process_is_read(data: str) -> None:
    xml = _event(1000, "Application Error", data)

    (event,) = crash_diagnostics.parse_windows_events(xml, _incident())

    assert event.module == "ucrtbase.dll"
    assert event.exception_code == "c0000409"
    assert event.report_id == "report-id"


def test_accented_path_is_read(monkeypatch) -> None:
    path = r"C:\Automação\IED_Backup_Manager.exe"
    _windows_returns(monkeypatch, _event(1000, "Application Error", NAMED_CRASH, path=path))
    incident = replace(_incident(), executable=path)

    assert len(crash_diagnostics._read_windows_events(incident)) == 1


def test_hang_of_the_same_process_is_read() -> None:
    xml = _event(1002, "Application Hang", HANG)

    (event,) = crash_diagnostics.parse_windows_events(xml, _incident())

    assert event.event_id == 1002


@pytest.mark.parametrize(
    "xml",
    [
        _event(1000, "Application Error", NAMED_CRASH, pid="0x7c"),
        _event(1000, "Application Error", NAMED_CRASH, path=r"C:\Other\IED_Backup_Manager.exe"),
        _event(1000, "Application Error", "<Data Name='AppName'>Other.exe</Data>"),
        _event(1002, "Another service", "<Data>stopped</Data>"),
        "",
    ],
)
def test_events_of_other_processes_are_ignored(xml: str) -> None:
    assert crash_diagnostics.parse_windows_events(xml, _incident()) == []


@pytest.fixture
def marker(monkeypatch, tmp_path: Path) -> Path:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    marker = app_logging.session_file("session")
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    return marker


def _windows_returns(monkeypatch, events: str) -> None:
    monkeypatch.setattr(crash_diagnostics.sys, "platform", "win32")
    monkeypatch.setattr(
        crash_diagnostics.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, events.encode("utf-16"), b""
        ),
    )


def test_interrupted_session_without_failure_is_silent(monkeypatch, marker: Path) -> None:
    _windows_returns(monkeypatch, "")

    assert crash_diagnostics.find_failed_sessions([_incident(marker)]) == ()
    assert not marker.exists()


def test_windows_failure_stays_pending_until_the_notice(monkeypatch, marker: Path) -> None:
    _windows_returns(monkeypatch, _event(1000, "Application Error", NAMED_CRASH))
    incident = _incident(marker)

    assert crash_diagnostics.find_failed_sessions([incident]) == (incident,)
    assert marker.exists(), "the notice was not shown yet"


@pytest.mark.parametrize(("session", "expected"), [("session", 1), ("another", 0)])
def test_unhandled_error_in_the_log_counts_as_failure(
    monkeypatch, marker: Path, session: str, expected: int
) -> None:
    _windows_returns(monkeypatch, "")
    started = datetime(2026, 9, 11, 20, 21, 30, tzinfo=timezone.utc).astimezone()
    app_logging.daily_log_file(started).write_text(
        "2026-09-11 17:21:40,000 CRITICAL [ied_backup_manager.crash] "
        f"[session={session} pid=123] Unhandled exception\n",
        encoding="utf-8",
    )

    assert len(crash_diagnostics.find_failed_sessions([_incident(marker)])) == expected


def test_unhandled_error_is_logged_in_the_format_the_check_expects(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(app_logging.sys, "excepthook", lambda *args: None)
    monkeypatch.setattr(app_logging.threading, "excepthook", lambda *args: None)
    _windows_returns(monkeypatch, "")
    app_logging.setup_application_logging("2.0.2")
    session = dict(app_logging._current_session)
    app_logging.sys.excepthook(ValueError, ValueError("test"), None)
    app_logging.mark_application_session_clean(0)
    incident = PreviousSessionIncident(
        session_id=str(session["session_id"]),
        started_at=str(session["started_at"]),
        last_seen_at=str(session["last_seen_at"]),
        executable=EXECUTABLE,
        pid=123,
        marker_path=str(tmp_path / "marker.json"),
    )

    assert crash_diagnostics.find_failed_sessions([incident]) == (incident,)


def test_failed_query_keeps_the_marker_for_the_next_start(monkeypatch, marker: Path) -> None:
    def timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired("wevtutil.exe", 5)

    monkeypatch.setattr(crash_diagnostics.sys, "platform", "win32")
    monkeypatch.setattr(crash_diagnostics.subprocess, "run", timeout)

    assert crash_diagnostics.find_failed_sessions([_incident(marker)]) == ()
    assert marker.exists()

    # An error already found in the log is reported even without the Windows events.
    monkeypatch.setattr(crash_diagnostics, "_has_unhandled_error", lambda _incident: True)
    assert len(crash_diagnostics.find_failed_sessions([_incident(marker)])) == 1
