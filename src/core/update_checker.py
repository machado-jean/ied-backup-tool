"""GitHub release update checks."""

from __future__ import annotations

import json
import ssl
from dataclasses import dataclass
from urllib.request import Request, urlopen

import truststore

LATEST_RELEASE_API_URL = (
    "https://api.github.com/repos/machado-jean/ied-backup-tool/releases/latest"
)
LATEST_RELEASE_PAGE_URL = (
    "https://github.com/machado-jean/ied-backup-tool/releases/latest"
)
LATEST_EXECUTABLE_DOWNLOAD_URL = (
    "https://github.com/machado-jean/ied-backup-tool/releases/latest/download/"
    "IED_Backup_Manager.exe"
)
EXECUTABLE_ASSET_NAME = "IED_Backup_Manager.exe"
# Only files published in this repository may replace the executable.
ASSET_URL_PREFIX = "https://github.com/machado-jean/ied-backup-tool/releases/download/"
SHA256_PREFIX = "sha256:"


@dataclass(frozen=True)
class UpdateCheckResult:
    """Result from comparing the installed version against GitHub Releases."""

    current_version: str
    latest_version: str
    release_url: str
    release_page_url: str
    update_available: bool
    asset_url: str = ""
    asset_sha256: str = ""
    asset_size: int = 0


def check_latest_release(
    current_version: str,
    *,
    api_url: str = LATEST_RELEASE_API_URL,
    timeout: float = 4,
    opener=None,
) -> UpdateCheckResult:
    """Fetch the latest GitHub release and compare it with the current version."""

    request = Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "IED-Backup-Manager",
        },
    )
    if opener is None:
        response_context = native_tls_context()
        response = urlopen(request, timeout=timeout, context=response_context)
    else:
        response = opener(request, timeout=timeout)

    with response:
        payload = json.loads(response.read().decode("utf-8"))

    latest_version = _normalize_version(payload.get("tag_name", ""))
    asset_url, asset_sha256, asset_size = _executable_asset(payload)
    return UpdateCheckResult(
        current_version=current_version,
        latest_version=latest_version,
        release_url=LATEST_EXECUTABLE_DOWNLOAD_URL,
        release_page_url=payload.get("html_url") or LATEST_RELEASE_PAGE_URL,
        update_available=is_version_newer(latest_version, current_version),
        asset_url=asset_url,
        asset_sha256=asset_sha256,
        asset_size=asset_size,
    )


def _executable_asset(payload: dict) -> tuple[str, str, int]:
    """Return URL, SHA256, and size of the published executable, or empty values."""

    for asset in payload.get("assets") or ():
        url = str(asset.get("browser_download_url") or "")
        digest = str(asset.get("digest") or "").lower()
        if (
            asset.get("name") == EXECUTABLE_ASSET_NAME
            and url.startswith(ASSET_URL_PREFIX)
            and digest.startswith(SHA256_PREFIX)
        ):
            return url, digest.removeprefix(SHA256_PREFIX), int(asset.get("size") or 0)
    return "", "", 0


def is_version_newer(candidate: str, current: str) -> bool:
    """Return whether candidate is newer than current using semantic version parts."""

    return _version_key(candidate) > _version_key(current)


def _normalize_version(version: str) -> str:
    """Remove a leading tag prefix from a version string."""

    return version.strip().lstrip("vV")


def native_tls_context() -> ssl.SSLContext:
    """Use the operating system trust store without disabling TLS verification."""

    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


PRERELEASE_RANKS = {"alpha": 0, "beta": 1, "rc": 2}
FINAL_RELEASE_RANK = len(PRERELEASE_RANKS)


def _version_key(version: str) -> tuple[int, int, int, int, int]:
    """Convert a version string to a comparable tuple.

    Pre-releases sort alpha < beta < rc < final for the same numbers, so a
    `1.19.0-alpha.1` user is still notified when `1.19.0-beta.1` or the final
    `1.19.0` is published.
    """

    core, separator, prerelease = _normalize_version(version).partition("-")
    parts = core.split(".")
    numbers: list[int] = []
    for part in parts[:3]:
        digits = "".join(char for char in part if char.isdigit())
        numbers.append(int(digits) if digits else 0)
    while len(numbers) < 3:
        numbers.append(0)
    if not separator:
        return (*numbers[:3], FINAL_RELEASE_RANK, 0)
    label = "".join(char for char in prerelease if char.isalpha()).lower()
    prerelease_digits = "".join(char for char in prerelease if char.isdigit())
    return (
        *numbers[:3],
        PRERELEASE_RANKS.get(label, 0),
        int(prerelease_digits) if prerelease_digits else 0,
    )
