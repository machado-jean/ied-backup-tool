"""Find out whether a session that did not close normally really failed.

A power cut or the Task Manager also leaves a session open, so only two things count
as a failure: an unhandled error in the application log, or a crash or hang that
Windows recorded for that same process.
"""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.core.app_logging import (
    CRASH_LOGGER_NAME,
    PreviousSessionIncident,
    daily_log_file,
    get_logger,
    parse_utc,
    resolve_incident,
)

CRASH_EVENT_ID = 1000
HANG_EVENT_ID = 1002
EVENT_PROVIDERS = {CRASH_EVENT_ID: "Application Error", HANG_EVENT_ID: "Application Hang"}
# Older Windows versions write the same values in this order, without names.
EVENT_FIELDS = {
    CRASH_EVENT_ID: (
        "AppName",
        "AppVersion",
        "AppTimeStamp",
        "ModuleName",
        "ModuleVersion",
        "ModuleTimeStamp",
        "ExceptionCode",
        "FaultingOffset",
        "ProcessId",
        "ProcessCreationTime",
        "AppPath",
        "ModulePath",
        "IntegratorReportId",
    ),
    HANG_EVENT_ID: (
        "AppName",
        "AppVersion",
        "ProcessId",
        "StartTime",
        "TerminationTime",
        "ExeFileName",
        "ReportId",
    ),
}
EVENT_WINDOW_BEFORE = timedelta(minutes=2)
# A frozen window stops the session heartbeat long before the user closes it.
EVENT_WINDOW_AFTER = timedelta(minutes=30)
QUERY_TIMEOUT_SECONDS = 5
EVENT_NAMESPACE = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}


@dataclass(frozen=True)
class WindowsFailureEvent:
    """Sanitized fields copied from a matching Windows Application event."""

    timestamp: str
    event_id: int
    application: str
    module: str
    exception_code: str
    report_id: str


def find_failed_sessions(
    incidents: Iterable[PreviousSessionIncident],
) -> tuple[PreviousSessionIncident, ...]:
    """Log what happened to each session and return only the ones that failed.

    A returned session stays pending until ``resolve_incident``, so its notice is not
    lost when the application closes first.
    """

    return tuple(incident for incident in incidents if _session_failed(incident))


def _session_failed(incident: PreviousSessionIncident) -> bool:
    logger = get_logger("diagnostics")
    checked = True
    logged_error = False
    events: list[WindowsFailureEvent] = []
    try:
        logged_error = _has_unhandled_error(incident)
    except Exception:
        checked = False
        logger.exception("Could not read the log of session %s", incident.session_id)
    try:
        events = _read_windows_events(incident)
    except Exception:
        checked = False
        logger.exception("Could not read the Windows events of session %s", incident.session_id)
    for event in events:
        logger.warning(
            "Windows failure event: session=%s, time=%s, event_id=%s, application=%s, "
            "module=%s, exception=%s, report_id=%s",
            incident.session_id,
            event.timestamp,
            event.event_id,
            event.application,
            event.module,
            event.exception_code,
            event.report_id,
        )
    if logged_error or events:
        logger.warning(
            "Previous session failed: session=%s, last_seen=%s, logged_error=%s, windows_events=%s",
            incident.session_id,
            incident.last_seen_at,
            logged_error,
            len(events),
        )
        return True
    if checked:
        logger.info(
            "Previous session was interrupted without a recorded failure: session=%s, last_seen=%s",
            incident.session_id,
            incident.last_seen_at,
        )
        resolve_incident(incident)
    # Otherwise the marker is kept, so the next start tries again.
    return False


def _has_unhandled_error(incident: PreviousSessionIncident) -> bool:
    """Look for the line written by the exception hooks in that session."""

    marker = f" CRITICAL [{CRASH_LOGGER_NAME}] [session={incident.session_id} "
    for day in _local_days(incident):
        path = daily_log_file(datetime(day.year, day.month, day.day))
        try:
            with path.open(encoding="utf-8", errors="replace") as lines:
                if any(marker in line for line in lines):
                    return True
        except FileNotFoundError:
            continue
    return False


def _local_days(incident: PreviousSessionIncident) -> list[date]:
    """Return the days of the session; its log stays in the file of the first one."""

    first = parse_utc(incident.started_at).astimezone().date()
    last = parse_utc(incident.last_seen_at).astimezone().date()
    return sorted({first, last})


def _read_windows_events(incident: PreviousSessionIncident) -> list[WindowsFailureEvent]:
    """Read crashes and hangs of the application near the end of the session."""

    if sys.platform != "win32":
        return []
    last_seen = parse_utc(incident.last_seen_at)
    providers = " or ".join(f"@Name='{name}'" for name in EVENT_PROVIDERS.values())
    query = (
        f"*[System[Provider[{providers}] and "
        f"TimeCreated[@SystemTime>='{_event_time(last_seen - EVENT_WINDOW_BEFORE)}' and "
        f"@SystemTime<='{_event_time(last_seen + EVENT_WINDOW_AFTER)}']]]"
    )
    result = subprocess.run(
        [
            "wevtutil.exe",
            "qe",
            "Application",
            f"/q:{query}",
            "/f:xml",
            "/rd:true",
            "/c:50",
            # The default output uses the Windows code page and breaks accented names.
            "/uni:true",
        ],
        capture_output=True,
        timeout=QUERY_TIMEOUT_SECONDS,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode(errors="replace").strip()
        raise RuntimeError(detail or f"wevtutil exited with code {result.returncode}")
    return parse_windows_events(result.stdout.decode("utf-16"), incident)


def parse_windows_events(
    raw_xml: str, incident: PreviousSessionIncident
) -> list[WindowsFailureEvent]:
    """Keep only the events written for the process of this session."""

    if not raw_xml.strip():
        return []
    root = ET.fromstring(f"<Events>{raw_xml}</Events>")
    events: list[WindowsFailureEvent] = []
    for node in root.findall("e:Event", EVENT_NAMESPACE):
        event_id = int(node.findtext("e:System/e:EventID", "0", EVENT_NAMESPACE))
        provider = node.find("e:System/e:Provider", EVENT_NAMESPACE)
        if provider is None or EVENT_PROVIDERS.get(event_id) != provider.get("Name"):
            continue
        data = node.findall("e:EventData/e:Data", EVENT_NAMESPACE)
        values = {
            item.get("Name") or name: item.text or ""
            for name, item in zip(EVENT_FIELDS[event_id], data, strict=False)
        }
        if not _belongs_to_session(values, incident):
            continue
        time_node = node.find("e:System/e:TimeCreated", EVENT_NAMESPACE)
        events.append(
            WindowsFailureEvent(
                timestamp=time_node.get("SystemTime", "") if time_node is not None else "",
                event_id=event_id,
                application=values["AppName"],
                module=values.get("ModuleName", ""),
                exception_code=values.get("ExceptionCode", ""),
                report_id=values.get("IntegratorReportId") or values.get("ReportId", ""),
            )
        )
    return events


def _belongs_to_session(values: dict[str, str], incident: PreviousSessionIncident) -> bool:
    executable = Path(incident.executable)
    if values.get("AppName", "").casefold() != executable.name.casefold():
        return False
    path = values.get("AppPath") or values.get("ExeFileName", "")
    if path and path.casefold() != str(executable).casefold():
        return False
    try:
        return int(values.get("ProcessId", ""), 16) == incident.pid
    except ValueError:
        # Without a process number, the name, path, and time already match.
        return True


def _event_time(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
