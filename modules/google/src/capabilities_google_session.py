"""Google Session Cookie Persistence Capability."""

from __future__ import annotations

import asyncio
import importlib as _importlib
import json
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
    from playwright.async_api import Page
else:
    try:
        from playwright.async_api import Error as PlaywrightError
        from playwright.async_api import Page
    except ImportError:
        Page = object
        PlaywrightError = Exception

from modules.shared.src.taxonomy_common_constant import DEFAULT_SESSION
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_common_fs import (
    ensure_private_dir,
    write_private_text,
)
from modules.shared.src.utility_common_logger import logger

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Resolve imports via importlib.
_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
validate_profile_name = _nr_cred_mod.validate_profile_name

from .contract_google_protocol import IGoogleSessionProtocol


# ─── Block 1: Module Declaration ─────────────────────────────
class GoogleSessionStorage(IGoogleSessionProtocol):
    """Capability implementing Google session cookie persistence."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    async def save_session_cookies(
        self,
        page: Any,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> Path | None:
        return await save_session_cookies(page, str(profile_name), session_dir)

    async def load_session_cookies(
        self,
        page: Any,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> bool:
        return await load_session_cookies(page, str(profile_name), session_dir)

    def list_saved_sessions(
        self,
        session_dir: Path | None = None,
    ) -> list[dict[str, Any]]:
        return list_saved_sessions(session_dir)

    def clear_session_cookies(
        self,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> bool:
        return clear_session_cookies(profile_name, session_dir)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "GoogleSessionStorage()"


def get_session_path(
    profile_name: str | ProfileName, session_dir: Path | None = None
) -> Path:
    """Resolve the file path for a profile's saved session cookies."""
    safe_name = validate_profile_name(str(profile_name))
    base_dir = (session_dir or DEFAULT_SESSION).resolve()
    ensure_private_dir(base_dir)
    return base_dir / f"{safe_name}_cookies.json"


def _read_cookies_from_disk(
    session_file: Path, profile_name: str
) -> list[dict[str, Any]] | None:
    """Read and decode JSON cookies from disk in a sync worker thread."""
    try:
        with open(session_file, "r", encoding="utf-8") as f:
            cookies = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        logger.warning(
            "Failed to read session cookies file; ignoring.",
            profile=profile_name,
            error=str(exc),
        )
        return None

    if not isinstance(cookies, list) or not cookies:
        return None
    return cookies


async def save_session_cookies(
    page: Page,
    profile_name: str,
    session_dir: Path | None = None,
) -> Path | None:
    """Export current browser context cookies and persist them securely to disk (0600)."""
    target_path = get_session_path(profile_name, session_dir)
    try:
        context = page.context
        cookies = await context.cookies()
    except (PlaywrightError, OSError, RuntimeError, AttributeError) as exc:
        logger.warning(
            "Could not export cookies; session not saved.",
            profile=profile_name,
            error=str(exc),
        )
        return None

    content = json.dumps(cookies, indent=2)
    write_private_text(target_path, content)

    logger.info(
        "Saved session cookies",
        profile=profile_name,
        cookie_count=len(cookies),
        path=str(target_path),
    )
    return target_path


async def load_session_cookies(
    page: Page,
    profile_name: str,
    session_dir: Path | None = None,
) -> bool:
    """Load persisted session cookies from disk and inject them into the browser context."""
    session_file = get_session_path(profile_name, session_dir)
    if not session_file.is_file():
        return False

    cookies = await asyncio.to_thread(
        _read_cookies_from_disk, session_file, profile_name
    )
    if not cookies:
        return False

    # Filter out expired cookies if timestamp is present, and mark cookies as
    # persistent so Chromium writes them to the profile SQLite DB on disk.
    # Chromium drops session-only cookies (no expires) on shutdown, which made
    # restored sessions disappear after baa closed the browser.
    valid_cookies: list[dict[str, Any]] = []
    now_ts = time.time()
    for c in cookies:
        if not isinstance(c, dict):
            continue
        expires = c.get("expires")
        if isinstance(expires, (int, float)) and 0 < expires < now_ts:
            continue
        cookie = dict(c)
        cookie["session"] = False
        if (
            not isinstance(cookie.get("expires"), (int, float))
            or cookie.get("expires", 0) <= 0
        ):
            cookie["expires"] = now_ts + 365 * 24 * 3600
        valid_cookies.append(cookie)

    if not valid_cookies:
        return False

    try:
        context: Any = page.context
        await context.add_cookies(valid_cookies)
        logger.info(
            "Restored session cookies",
            profile=profile_name,
            cookie_count=len(valid_cookies),
        )
        return True
    except (PlaywrightError, OSError, RuntimeError, ValueError) as exc:
        logger.warning(
            "Failed to inject session cookies into browser context.",
            profile=profile_name,
            error=str(exc),
        )
        return False


def clear_session_cookies(
    profile_name: str | ProfileName,
    session_dir: Path | None = None,
) -> bool:
    """Delete persisted session cookies for a given profile."""
    prof_str = str(profile_name)
    session_file = get_session_path(prof_str, session_dir)
    if session_file.is_file():
        try:
            session_file.unlink()
            logger.info("Cleared session cookies", profile=prof_str)
            return True
        except OSError as exc:
            logger.warning(
                "Could not delete session cookies file",
                profile=profile_name,
                error=str(exc),
            )
            return False
    return False


def list_saved_sessions(
    session_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """List all profiles with persisted session cookies."""
    base_dir = (session_dir or DEFAULT_SESSION).resolve()
    if not base_dir.is_dir():
        return []

    sessions: list[dict[str, Any]] = []
    for entry in sorted(base_dir.glob("*_cookies.json")):
        if entry.is_file():
            profile = entry.stem.removesuffix("_cookies")
            cookie_count = 0
            try:
                data = json.loads(entry.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    cookie_count = len(data)
                stat = entry.stat()
            except (
                OSError,
                UnicodeDecodeError,
                json.JSONDecodeError,
                ValueError,
            ) as exc:
                logger.warning(
                    "Could not inspect saved session cookies",
                    path=str(entry),
                    error=str(exc),
                )
                continue

            sessions.append(
                {
                    "profile": profile,
                    "path": str(entry),
                    "size_bytes": stat.st_size,
                    "modified": stat.st_mtime,
                    "cookie_count": cookie_count,
                }
            )

    return sessions
