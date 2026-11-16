"""Google Signout Automation Capability for Brave Profiles."""

from __future__ import annotations

import asyncio
import importlib
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
    from playwright.async_api import Page
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError
else:
    try:
        from playwright.async_api import Error as PlaywrightError
        from playwright.async_api import Page
        from playwright.async_api import TimeoutError as PlaywrightTimeoutError
    except ImportError:
        Page = object
        PlaywrightError = Exception
        PlaywrightTimeoutError = Exception

from modules.shared.src.common.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_discovery import resolve_profile_dir
from modules.shared.src.google.contract_google_protocol import IGoogleLogoutProtocol

GOOGLE_SIGNOUT_URL: Final[str] = "https://accounts.google.com/Logout"


# ─── Block 1: Module Declaration ─────────────────────────────
class GoogleLogoutAutomation(IGoogleLogoutProtocol):
    """Capability implementing Google logout automation."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    async def logout_google(
        self,
        page: Any,
        timeout_ms: int = 20000,
    ) -> dict[str, Any]:
        return await logout_google(page=page, timeout_ms=timeout_ms)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def to_config_error(self, message: str) -> ConfigurationError:
        """Helper to create ConfigurationError."""
        return ConfigurationError(message)

    def __repr__(self) -> str:
        return "GoogleLogoutAutomation()"


async def logout_google(
    page: Page,
    timeout_ms: int = 20000,
) -> dict[str, Any]:
    """Execute Google signout on a Playwright Page instance."""
    logger.info("Executing Google sign-out")
    try:
        await page.goto(
            GOOGLE_SIGNOUT_URL, wait_until="domcontentloaded", timeout=timeout_ms
        )
        await page.wait_for_timeout(3000)
        return {
            "status": "success",
            "message": "Successfully logged out from Google Account.",
        }
    except (
        PlaywrightError,
        PlaywrightTimeoutError,
        RuntimeError,
        TimeoutError,
        OSError,
    ) as exc:
        logger.warning("Error during Google logout", error=str(exc))
        return {
            "status": "failed",
            "message": f"Logout error: {exc}",
        }


async def logout_profile_async(
    profile_name: str,
    headless: bool = False,
    timeout_ms: int = 20000,
    user_data_dir: Path | None = None,
    session_dir: Path | None = None,
) -> dict[str, Any]:
    """Launch Brave for a profile, perform Google logout, and close cleanly."""
    prof_dir = resolve_profile_dir(profile_name, user_data_dir=user_data_dir)
    logger.info(
        "Connecting to Brave for profile logout",
        profile=profile_name,
        profile_dir=prof_dir,
    )

    browser_mod = importlib.import_module("modules.browser")
    session_mod = importlib.import_module(
        "modules.google.src.capabilities_google_session"
    )

    bpm = browser_mod.BraveProcessManager(port=0)
    try:
        bpm.start(profile=prof_dir, headless=headless)
        async with bpm.connect() as page:
            result = await logout_google(page=page, timeout_ms=timeout_ms)
            if result.get("status") == "success":
                session_mod.clear_session_cookies(profile_name, session_dir=session_dir)
            result["profile"] = profile_name
            result["dir_name"] = prof_dir
            return result
    except (
        BraveAutomationError,
        PlaywrightError,
        PlaywrightTimeoutError,
        OSError,
        RuntimeError,
        TimeoutError,
        KeyError,
        ValueError,
        TypeError,
    ) as exc:
        logger.error(
            "Error during profile Google logout", profile=profile_name, error=str(exc)
        )
        return {
            "profile": profile_name,
            "dir_name": prof_dir,
            "status": "failed",
            "message": str(exc),
        }
    finally:
        bpm.stop()


def logout_profile(
    profile_name: str,
    headless: bool = False,
    timeout_ms: int = 20000,
    user_data_dir: Path | None = None,
    session_dir: Path | None = None,
) -> dict[str, Any]:
    """Synchronous entry point for single profile Google logout."""
    coro = logout_profile_async(
        profile_name=profile_name,
        headless=headless,
        timeout_ms=timeout_ms,
        user_data_dir=user_data_dir,
        session_dir=session_dir,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()
