"""Google Domain Orchestrator Agent.

Orchestration only: dispatches the single Google aggregate entry point to the
injected login, logout, and session capability protocols.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
from collections.abc import Coroutine
from typing import Any

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.common.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import GoogleRequest, GoogleResponse
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_discovery import resolve_profile_dir
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.google.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)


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

    # ─── Block 2: Module Contract ──────────────────────────
    def execute(self, request: GoogleRequest) -> GoogleResponse:
        """Single entry point: dispatch the requested Google operation to its capability."""
        try:
            if request.op == "login":
                return GoogleResponse(
                    op="login", ok=True, payload=self._execute_login(request)
                )
            if request.op == "logout":
                return GoogleResponse(
                    op="logout", ok=True, payload=self._execute_logout(request)
                )
            if request.op == "list_sessions":
                return GoogleResponse(
                    op="list_sessions",
                    ok=True,
                    payload=self._session.list_saved_sessions(),
                )
            if request.op == "clear_session":
                if not request.profile_name:
                    raise ConfigurationError(
                        "Profile name is required for session clearing."
                    )
                cleared = self._session.clear_session_cookies(request.profile_name)
                return GoogleResponse(
                    op="clear_session", ok=bool(cleared), payload=cleared
                )
        except (
            BraveAutomationError,
            ConfigurationError,
            OSError,
            TimeoutError,
            ValueError,
            RuntimeError,
            KeyError,
        ) as exc:
            logger.error(
                "Google aggregate operation failed",
                op=request.op,
                error=self._safe_failure_message(exc),
            )
            return GoogleResponse(
                op=request.op,
                ok=False,
                payload=None,
                error=self._safe_failure_message(exc),
            )
        return GoogleResponse(
            op=request.op,
            ok=False,
            payload=None,
            error=f"Unsupported operation {request.op}",
        )

    # ─── Block 3: Module Helpers ──────────────────────────
    def _execute_login(self, request: GoogleRequest) -> list[dict[str, Any]]:
        """Run Google login automation using injected contracts only."""
        profiles = self._login.load_profiles_from_csv(request.csv_path or "profile.csv")

        if request.profile_name:
            wanted = request.profile_name.strip().lower()
            profiles = [
                p
                for p in profiles
                if str(p.get("profile", "")).strip().lower() == wanted
            ]

        if not profiles:
            return []

        if self._browser is None:
            raise RuntimeError(
                "Browser aggregate was not injected into GoogleOrchestrator"
            )
        browser = self._browser

        async def _run_all() -> list[dict[str, Any]]:
            outcomes: list[dict[str, Any]] = []
            total = len(profiles)

            for idx, entry in enumerate(profiles, start=1):
                p_name = entry["profile"]
                u_name = entry["username"]

                try:
                    dir_name = resolve_profile_dir(p_name)
                except (ConfigurationError, OSError, ValueError, KeyError) as exc:
                    outcomes.append(
                        {
                            "profile": p_name,
                            "dir_name": "",
                            "username": u_name,
                            "status": "failed",
                            "message": self._safe_failure_message(exc),
                        }
                    )
                    continue

                try:
                    async with browser.execute(
                        profile=dir_name,
                        headless=request.headless,
                        attach_only=getattr(request, "attach_only", False),
                        cdp_port=getattr(request, "cdp_port", None),
                    ) as page:
                        if request.persist_session:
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
                            timeout_ms=request.timeout_ms,
                        )
                        result["profile"] = p_name
                        result["dir_name"] = dir_name
                        result["username"] = u_name

                        if request.persist_session and result.get("status") in {
                            "success",
                            "already_logged_in",
                        }:
                            await self._session.save_session_cookies(page, p_name)

                        outcomes.append(result)
                except (
                    BraveAutomationError,
                    ConfigurationError,
                    OSError,
                    RuntimeError,
                    TimeoutError,
                    KeyError,
                    ValueError,
                    TypeError,
                ) as exc:
                    outcomes.append(
                        {
                            "profile": p_name,
                            "dir_name": dir_name,
                            "username": u_name,
                            "status": "failed",
                            "message": self._safe_failure_message(exc),
                        }
                    )

                if idx < total and request.delay_between > 0:
                    await asyncio.sleep(request.delay_between)

            return outcomes

        return self._run_blocking(_run_all())

    def _execute_logout(self, request: GoogleRequest) -> dict[str, Any]:
        """Run Google logout automation for a specified profile."""
        profile_name = request.profile_name or ""
        if not profile_name:
            raise ConfigurationError("Profile name is required for Google logout.")

        if self._browser is None:
            raise RuntimeError(
                "Browser aggregate was not injected into GoogleOrchestrator"
            )
        browser = self._browser

        try:
            dir_name = resolve_profile_dir(profile_name)
        except (ConfigurationError, OSError, ValueError, KeyError) as exc:
            return {
                "profile": profile_name,
                "dir_name": "",
                "status": "failed",
                "message": self._safe_failure_message(exc),
            }

        async def _run_logout() -> dict[str, Any]:
            async with browser.execute(
                profile=dir_name,
                headless=request.headless,
                attach_only=getattr(request, "attach_only", False),
                cdp_port=getattr(request, "cdp_port", None),
            ) as page:
                result = await self._logout.logout_google(
                    page=page,
                    timeout_ms=request.timeout_ms,
                )
                if result.get("status") == "success":
                    self._session.clear_session_cookies(profile_name)

                result["profile"] = profile_name
                result["dir_name"] = dir_name
                return result

        try:
            return self._run_blocking(_run_logout())
        except (
            BraveAutomationError,
            ConfigurationError,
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
                "message": self._safe_failure_message(exc),
            }

    def _safe_failure_message(self, exc: Exception) -> str:
        """Avoid leaking potentially sensitive exception details to callers."""
        return f"{type(exc).__name__}: {exc}"

    @staticmethod
    def _run_blocking(
        coro: Coroutine[Any, Any, Any],
    ) -> list[dict[str, Any]] | dict[str, Any]:
        """Run an async coroutine to completion on this thread."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    def __repr__(self) -> str:
        return "GoogleOrchestrator()"
