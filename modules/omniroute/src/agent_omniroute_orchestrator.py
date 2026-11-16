"""Orchestrator for agy / kilocode provider connections across Brave profiles."""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from collections.abc import Coroutine
from typing import Any

from modules.omniroute.src.capabilities_kilocode_omniroute import (
    KilocodeOmnirouteAutomation,
)
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)
from modules.shared.src.common.utility_profile_credential import (
    load_profile_credentials_from_csv,
)
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)
from modules.shared.src.omniroute.contract_omniroute_protocol import (
    IOmniRouteAgyProtocol,
)

logger = logging.getLogger(__name__)


class OmniRouteOrchestrator(IOmniRouteAggregate):
    """Wires browser + capability into a single aggregate execute()."""

    def __init__(
        self,
        capability: IOmniRouteAgyProtocol,
        browser_agg: IBrowserAggregate | None = None,
        kilocode_capability: KilocodeOmnirouteAutomation | None = None,
    ):
        self.capability = capability
        self.browser = browser_agg
        self.kilocode = kilocode_capability or KilocodeOmnirouteAutomation()

    # ── aggregate entry point ───────────────────────────────────

    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse:
        if request.op == "kilocode_connect":
            return self._execute_kilocode(request)
        if request.op != "agy_connect":
            return OmniRouteResponse(op=request.op, ok=False, payload=None, error=f"Unsupported op: {request.op}")
        if not request.profile_name:
            logger.info("No profile given; running full csv connect batch.")
            coro = self._batch_agy(request)
            return self._run_blocking(coro)
        logger.info("Connecting single profile: %s", request.profile_name)
        coro = self._single_agy(request)
        return self._run_blocking(coro)

    @staticmethod
    def _run_blocking(coro: Coroutine[Any, Any, OmniRouteResponse]) -> OmniRouteResponse:
        """Run an async coroutine to completion on this thread."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    # ── single-profile path ─────────────────────────────────────

    async def _single_agy(self, request: OmniRouteRequest) -> OmniRouteResponse:
        try:
            creds = self._load_creds(request.csv_path)
            if request.profile_name not in creds:
                return OmniRouteResponse(op="agy_connect", ok=False, payload=None,
                                         error=f"Profile {request.profile_name!r} not found in CSV")
            account = creds[request.profile_name]
            session = self.capability.open_dashboard_session(
                request.base_url, request.dash_password, headless=request.headless,
            )
            auth_url = self.capability.dashboard_auth_url(session)
            logger.info("Dashboard returns auth url for agy provider.")
            acct_email = self._extract_email(account)
            acct_pw = str(account.get("password", "") if isinstance(account, dict) else getattr(account, "password", ""))
            result = await self._run_oauth(session, auth_url, request, acct_email, acct_pw)
            self.capability.close_dashboard_session(session)
            return result
        except Exception as exc:
            logger.exception("Single-agy failed for %s", request.profile_name)
            return OmniRouteResponse(op="agy_connect", ok=False, payload=None, error=str(exc))

    # ── batch path ──────────────────────────────────────────────

    async def _batch_agy(self, request: OmniRouteRequest) -> OmniRouteResponse:
        results: list[dict[str, Any]] = []
        session = None
        try:
            session = self.capability.open_dashboard_session(
                request.base_url, request.dash_password, headless=request.headless,
            )
            auth_url = self.capability.dashboard_auth_url(session)
            existing = set()
            if request.skip_existing:
                existing = self.capability.existing_agy_emails()
                logger.info("Already-connected emails (%d): %s", len(existing), sorted(existing)[:5])
            creds = self._load_creds(request.csv_path)
            total = len(creds)
            for idx, (profile_name, account) in enumerate(creds.items(), start=1):
                acct_email = self._extract_email(account)
                acct_pw = str(account.get("password", "") if isinstance(account, dict) else getattr(account, "password", ""))
                if request.skip_existing and acct_email in existing:
                    msg = f"[{idx}/{total}] {profile_name}: skip (already connected)"
                    logger.info(msg)
                    print(msg)
                    results.append({"profile": profile_name, "ok": True, "email": acct_email, "skip": True})
                    continue
                msg = f"[{idx}/{total}] {profile_name} starting..."
                logger.info(msg)
                print(msg, flush=True)
                r = await self._run_oauth(
                    session, auth_url, request, acct_email, acct_pw,
                )
                summary = {"profile": profile_name, "ok": r.ok, "email": acct_email, "message": r.error or ""}
                results.append(summary)
                status = "OK" if r.ok else f"FAIL ({r.error})"
                conn_count = sum(1 for x in results if x["ok"])
                msg2 = f"[{idx}/{total}] {profile_name} -> {status}  {conn_count} connections"
                logger.info(msg2)
                print(msg2, flush=True)
                if request.delay_between > 0:
                    await asyncio.sleep(request.delay_between)
        except Exception as exc:
            logger.exception("Batch failed before first profile")
            return OmniRouteResponse(op="agy_connect", ok=False, payload=None, error=str(exc))
        finally:
            if session is not None:
                self.capability.close_dashboard_session(session)
        total_ok = sum(1 for r in results if r["ok"])
        msg = f"Done — {total_ok}/{len(results)} agy accounts connected."
        logger.info(msg)
        print("\n" + msg)
        return OmniRouteResponse(op="agy_connect", ok=(total_ok == len(results)), payload=results, error=None)

    # ── core oauth runner ───────────────────────────────────────

    async def _run_oauth(
        self,
        session: Any,
        auth_url: str,
        request: OmniRouteRequest,
        email: str,
        password: str,
    ) -> OmniRouteResponse:
        try:
            page = await self._launch_brave_for_profile(auth_url, request.headless)
        except (OSError, RuntimeError):
            logger.warning("Could not launch brave for profile — dashboard-only callback fallback.")
            cb_result = self.capability.dashboard_submit_callback(session, auth_url)
            return OmniRouteResponse(op="agy_connect", ok=bool(cb_result.get("submitted")), payload=cb_result, error=None)
        try:
            ok_result = await self.capability.connect_agy_oauth(
                page, auth_url, email, password, challenge_wait_seconds=request.challenge_wait_seconds,
            )
            callback_url = self._extract_callback_url(page.url, auth_url)
            if ok_result.get("ok"):
                final_result = self.capability.dashboard_submit_callback(session, callback_url)
                return OmniRouteResponse(op="agy_connect", ok=True, payload=final_result, error=None)
            payload = {"challenge": True, **ok_result}
            return OmniRouteResponse(op="agy_connect", ok=False, payload=payload, error=ok_result.get("message"))
        except Exception as exc:
            logger.warning("OAuth run for %s failed with exception.", email, exc_info=True)
            return OmniRouteResponse(op="agy_connect", ok=False, payload=None, error=str(exc))
        finally:
            try:
                await page.close()
            except (OSError, RuntimeError):
                pass

    # ── helpers ─────────────────────────────────────────────────

    async def _launch_brave_for_profile(self, initial_url: str, headless: bool) -> Any:
        """Launch Brave (headful so user can solve CAPTCHA) and navigate to ``initial_url``."""
        from playwright.async_api import async_playwright

        pw = await async_playwright().start()
        browser = await pw.chromium.launch(headless=False)
        ctx = await browser.new_context()
        page = await ctx.new_page()
        try:
            await page.goto(initial_url)
            await page.wait_for_load_state("domcontentloaded")
            return page
        except Exception:
            await page.close()
            raise

    @staticmethod
    def _extract_callback_url(redirect_url: str, auth_url: str) -> str:
        if "127.0.0.1:7777/callback" in redirect_url or "localhost:7777/callback" in redirect_url:
            return redirect_url
        return auth_url

    # ── kilocode provider path (device-auth flow, sync) ─────────

    def _execute_kilocode(self, request: OmniRouteRequest) -> OmniRouteResponse:
        """Connect profiles to Kilo Code: device-auth URL -> Brave Google session -> approval."""
        import time as _time

        creds = self._load_creds(request.csv_path)
        if request.profile_name:
            if request.profile_name not in creds:
                return OmniRouteResponse(op="kilocode_connect", ok=False, payload=None,
                                         error=f"Profile {request.profile_name!r} not found in CSV")
            targets = {request.profile_name: creds[request.profile_name]}
        else:
            targets = creds

        existing: set[str] = set()
        if request.skip_existing:
            existing = self.kilocode.existing_kilocode_emails()
            logger.info("Already-connected kilocode emails (%d).", len(existing))

        results: list[dict[str, Any]] = []
        total = len(targets)
        brave_proc: Any = None
        dash_pw: Any = None
        dash_browser: Any = None
        current_profile = ""
        try:
            for idx, (profile_name, account) in enumerate(targets.items(), start=1):
                current_profile = profile_name
                email = self._extract_email(account)
                if request.skip_existing and email in existing:
                    msg = f"[{idx}/{total}] {profile_name}: skip (already connected)"
                    logger.info(msg)
                    print(msg, flush=True)
                    results.append({"profile": profile_name, "ok": True, "email": email, "skip": True})
                    continue
                msg = f"[{idx}/{total}] {profile_name} starting..."
                logger.info(msg)
                print(msg, flush=True)
                dash_pw, dash_browser, _dash_page, dev_url = self.kilocode.open_dashboard_and_get_device_url_pw(
                    request.base_url, request.dash_password, headless=request.headless,
                )
                self.kilocode.close_brave(brave_proc)
                brave_proc = self.kilocode.launch_brave_profile(profile_name)
                outcome = self.kilocode.drive_device_auth(
                    dev_url,
                    email,
                    profile_name=profile_name,
                    shared_pw=dash_pw,
                    challenge_wait_seconds=request.challenge_wait_seconds,
                )
                self.kilocode.close_dashboard_session(dash_pw, dash_browser)
                dash_browser = None
                dash_pw = None
                ok = bool(outcome.get("ok"))
                if ok:
                    ok = self._wait_kilocode_email(email, timeout=90)
                summary = {"profile": profile_name, "ok": ok, "email": email,
                           "message": outcome.get("message", "")}
                results.append(summary)
                conn_count = sum(1 for x in results if x["ok"])
                status = "OK" if ok else f"FAIL ({summary['message']})"
                msg2 = f"[{idx}/{total}] {profile_name} -> {status}  {conn_count} connected"
                logger.info(msg2)
                print(msg2, flush=True)
                if request.delay_between > 0:
                    _time.sleep(request.delay_between)
        except Exception as exc:
            logger.exception("Kilocode batch failed at profile %s", current_profile)
            return OmniRouteResponse(op="kilocode_connect", ok=False, payload=results or None, error=str(exc))
        finally:
            self.kilocode.close_brave(brave_proc)
            if dash_browser is not None:
                self.kilocode.close_dashboard_session(dash_pw, dash_browser)
        total_ok = sum(1 for r in results if r["ok"])
        msg = f"Done — {total_ok}/{total} kilocode accounts connected."
        logger.info(msg)
        print("\n" + msg, flush=True)
        return OmniRouteResponse(op="kilocode_connect", ok=(total_ok == total), payload=results, error=None)

    def _wait_kilocode_email(self, email: str, timeout: int = 90) -> bool:
        """Poll the OmniRoute DB until the email appears as an active kilocode connection."""
        import time as _time

        start = _time.time()
        while _time.time() - start < timeout:
            _time.sleep(5)
            if email in self.kilocode.existing_kilocode_emails():
                logger.info("kilocode connection registered for %s", email)
                return True
        logger.warning("Timed out waiting for kilocode connection of %s", email)
        return False

    @staticmethod
    def _extract_email(account: Any) -> str:
        if isinstance(account, dict):
            return str(account.get("username") or account.get("email") or "")
        return str(getattr(account, "email", getattr(account, "username", "")))

    @staticmethod
    def _load_creds(csv_path: str | None) -> dict[str, Any]:
        path = csv_path or "profile.csv"
        records = load_profile_credentials_from_csv(path)
        out: dict[str, Any] = {}
        for name, record in records.items():
            out[name] = record
        return out
