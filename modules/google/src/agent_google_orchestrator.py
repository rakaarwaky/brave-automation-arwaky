"""Google Domain Orchestrator Agent.

Orchestration only: coordinates login, logout, session persistence, and
browser session lifecycles through injected contracts.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError
else:
    try:
        from playwright.async_api import Error as PlaywrightError
        from playwright.async_api import TimeoutError as PlaywrightTimeoutError
    except ImportError:
        PlaywrightError = Exception
        PlaywrightTimeoutError = Exception

from modules.shared.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_profile_discovery import resolve_profile_dir


def _safe_failure_message(exc: Exception) -> str:
    """Avoid leaking potentially sensitive exception details to callers."""
    return f"{type(exc).__name__}: {exc}"


class GoogleOrchestrator(IGoogleAggregate):
    """Orchestrator coordinating Google authentication and session persistence workflows."""

    def __init__(
        self,
        login_automation: IGoogleLoginProtocol,
        logout_automation: IGoogleLogoutProtocol,
        session_storage: IGoogleSessionProtocol,
        browser_aggregate: IBrowserAggregate | None = None,
    ) -> None:
        self._login = login_automation
        self._logout = logout_automation
        self._session = session_storage
        self._browser = browser_aggregate

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name in domain ProfileName VO."""
        return ProfileName(name)

    def _get_browser(self) -> IBrowserAggregate:
        if self._browser is None:
            raise RuntimeError(
                "Browser aggregate was not injected into GoogleOrchestrator"
            )
        return self._browser

    def login(
        self,
        csv_path: Path | str | None = None,
        profile_name: str | None = None,
        timeout_ms: int = 30000,
        headless: bool = False,
        delay_between: float = 2.0,
        persist_session: bool = True,
    ) -> list[dict[str, Any]]:
        """Run Google login automation using injected contracts only."""
        target_csv = Path(csv_path or "profile.csv")
        profiles = self._login.load_profiles_from_csv(target_csv)

        if profile_name:
            wanted = profile_name.strip().lower()
            profiles = [
                p
                for p in profiles
                if str(p.get("profile", "")).strip().lower() == wanted
            ]

        if not profiles:
            return []

        browser = self._get_browser()

        async def _run_all() -> list[dict[str, Any]]:
            outcomes: list[dict[str, Any]] = []
            total = len(profiles)

            for idx, entry in enumerate(profiles, start=1):
                p_name = entry["profile"]
                u_name = entry["username"]

                try:
                    dir_name = resolve_profile_dir(p_name)
                except (ConfigurationError, OSError, ValueError, KeyError) as exc:
                    outcomes.append({
                        "profile": p_name,
                        "dir_name": "",
                        "username": u_name,
                        "status": "failed",
                        "message": _safe_failure_message(exc),
                    })
                    continue

                try:
                    async with browser.open_session(
                        profile=dir_name,
                        headless=headless,
                        browser_type="brave",
                    ) as page:
                        if persist_session:
                            await self._session.load_session_cookies(page, p_name)

                        creds: dict[str, str] = {
                            "username": u_name,
                            "password": entry["password"],
                        }
                        if entry.get("totp_secret"):
                            creds["totp_secret"] = entry["totp_secret"]

                        result = await self._login.login_google(
                            page=page,
                            creds=creds,
                            timeout_ms=timeout_ms,
                        )
                        result["profile"] = p_name
                        result["dir_name"] = dir_name
                        result["username"] = u_name

                        if persist_session and result.get("status") in {
                            "success",
                            "already_logged_in",
                        }:
                            await self._session.save_session_cookies(page, p_name)

                        outcomes.append(result)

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
                    outcomes.append({
                        "profile": p_name,
                        "dir_name": dir_name,
                        "username": u_name,
                        "status": "failed",
                        "message": _safe_failure_message(exc),
                    })

                if idx < total and delay_between > 0:
                    await asyncio.sleep(delay_between)

            return outcomes

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_run_all())

        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, _run_all()).result()

    def logout(
        self,
        profile_name: str,
        timeout_ms: int = 20000,
        headless: bool = False,
    ) -> dict[str, Any]:
        """Run Google logout automation using injected contracts only."""
        browser = self._get_browser()

        async def _run_logout() -> dict[str, Any]:
            try:
                dir_name = resolve_profile_dir(profile_name)
            except (ConfigurationError, OSError, ValueError, KeyError) as exc:
                return {
                    "profile": profile_name,
                    "dir_name": "",
                    "status": "failed",
                    "message": _safe_failure_message(exc),
                }

            try:
                async with browser.open_session(
                    profile=dir_name,
                    headless=headless,
                    browser_type="brave",
                ) as page:
                    result = await self._logout.logout_google(
                        page=page,
                        timeout_ms=timeout_ms,
                    )
                    if result.get("status") == "success":
                        self._session.clear_session_cookies(profile_name)

                    result["profile"] = profile_name
                    result["dir_name"] = dir_name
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
                return {
                    "profile": profile_name,
                    "dir_name": dir_name,
                    "status": "failed",
                    "message": _safe_failure_message(exc),
                }

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_run_logout())

        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, _run_logout()).result()

    def list_sessions(self) -> list[dict[str, Any]]:
        """List active saved sessions."""
        return self._session.list_saved_sessions()

    def clear_session(self, profile_name: ProfileName | str) -> bool:
        """Clear saved session for a profile."""
        return self._session.clear_session_cookies(str(profile_name))

    def __repr__(self) -> str:
        return "GoogleOrchestrator()"
