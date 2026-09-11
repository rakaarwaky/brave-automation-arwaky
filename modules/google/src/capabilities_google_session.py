"""Google Session Cookie Persistence Capability."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from playwright.async_api import Page
else:
    try:
        from playwright.async_api import Page
    except ImportError:
        Page = object

from modules.shared.src.contract_google_protocol import IGoogleSessionProtocol
from modules.shared.src.taxonomy_common_constant import DEFAULT_SESSION
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_common_fs import (
    ensure_private_dir,
    write_private_text,
)
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import validate_profile_name


# ─── Block 1: Class Definition & Constructor ──────────────
class GoogleSessionStorage(IGoogleSessionProtocol):
    """Capability implementing Google session cookie persistence."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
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

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "GoogleSessionStorage()"


def get_session_path(profile_name: str | ProfileName, session_dir: Path | None = None) -> Path:
    """Resolve the file path for a profile's saved session cookies."""
    safe_name = validate_profile_name(str(profile_name))
    base_dir = (session_dir or DEFAULT_SESSION).resolve()
    ensure_private_dir(base_dir)
    return base_dir / f"{safe_name}_cookies.json"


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
    except Exception as exc:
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

    try:
        with open(session_file, "r", encoding="utf-8") as f:
            cookies = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        logger.warning(
            "Failed to read session cookies file; ignoring.",
            profile=profile_name,
            error=str(exc),
        )
        return False

    if not isinstance(cookies, list) or not cookies:
        return False

    # Filter out expired cookies if timestamp is present
    valid_cookies: list[dict[str, Any]] = []
    now_ts = time.time()
    for c in cookies:
        if not isinstance(c, dict):
            continue
        expires = c.get("expires")
        if isinstance(expires, (int, float)) and 0 < expires < now_ts:
            continue
        valid_cookies.append(c)

    if not valid_cookies:
        return False

    try:
        await page.context.add_cookies(valid_cookies)
        logger.info(
            "Restored session cookies",
            profile=profile_name,
            cookie_count=len(valid_cookies),
        )
        return True
    except Exception as exc:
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
                with open(entry, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        cookie_count = len(data)
            except Exception:
                pass

            stat = entry.stat()
            sessions.append({
                "profile": profile,
                "path": str(entry),
                "size_bytes": stat.st_size,
                "modified": stat.st_mtime,
                "cookie_count": cookie_count,
            })

    return sessions

