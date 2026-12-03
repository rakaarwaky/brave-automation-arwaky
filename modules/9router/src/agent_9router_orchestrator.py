"""Orchestrator for agy / kilocode / cline provider connections on 9router.

9router clone of ``modules.omniroute.src.agent_omniroute_orchestrator``.

Wires a shared browser aggregate + one 9router capability each for agy,
kilocode, and cline into a single ``INineRouterAggregate.execute`` entry
point. The three consumer verbs (``agy_connect``, ``kilocode_connect``,
``cline_connect``) are dispatched on the shared ``OmniRouteRequest`` envelope;
all provider-dialog and SQLite specifics live in the 9router capability files.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from collections.abc import Coroutine
from typing import TYPE_CHECKING, Any

from modules.browser.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    CsvPath,
    EmailAddress,
    OmniRouteRequest,
    OmniRouteResponse,
    ProfileName,
    TimeoutSeconds,
)

from .contract_9router_aggregate import INineRouterAggregate
from .contract_9router_protocol import (
    BraveProcess,
    INineRouterAgyProtocol,
    INineRouterClineProtocol,
    INineRouterKilocodeProtocol,
)
from .taxonomy_9router_constant import (
    NINE_ROUTER_DEFAULT_BASE_URL,
)

if TYPE_CHECKING:
    from playwright.async_api import Page

logger = logging.getLogger(__name__)


class NineRouterOrchestrator(INineRouterAggregate):
    """Wires browser + 9router capability into a single aggregate execute()."""

    def __init__(
        self,
        capability: INineRouterAgyProtocol,
        browser_agg: IBrowserAggregate | None = None,
        kilocode_capability: INineRouterKilocodeProtocol | None = None,
        cline_capability: INineRouterClineProtocol | None = None,
    ):
        self.capability = capability
        self.browser = browser_agg
        self.kilocode: INineRouterKilocodeProtocol | None = kilocode_capability
        self.cline: INineRouterClineProtocol | None = cline_capability

    # ── aggregate entry point ───────────────────────────────────

    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse:
        request = self._normalize_request(request)
        if request.op == "kilocode_connect":
            return self._execute_kilocode(request)
        if request.op == "cline_connect":
            return self._execute_cline(request)
        if request.op != "agy_connect":
            return OmniRouteResponse(
                op=request.op,
                ok=False,
                payload=None,
                error=f"Unsupported op: {request.op}",
            )
        if not request.profile_name:
            logger.info("No profile given; running full csv connect batch.")
            return self._run_agy_batch(request)
        logger.info("Connecting single profile: %s", request.profile_name)
        return self._run_agy_single(request)

    def _normalize_request(self, request: OmniRouteRequest) -> OmniRouteRequest:
        """Ensure the request targets the 9router dashboard when no URL is supplied.

        ``OmniRouteRequest`` defaults ``base_url`` to the OmniRoute dashboard; when
        a caller omits ``base_url`` we substitute the 9router default so the same
        aggregate runs against 9router. An explicitly supplied URL is kept.
        """
        if request.base_url in ("", "http://127.0.0.1:7777"):
            import dataclasses

            return dataclasses.replace(request, base_url=NINE_ROUTER_DEFAULT_BASE_URL)
        return request

    @staticmethod
    def _run_blocking(
        coro: Coroutine[Any, Any, OmniRouteResponse],
    ) -> OmniRouteResponse:
        """Run an async coroutine to completion on this thread."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    # ── single-profile path ─────────────────────────────────────

    def _run_agy_single(self, request: OmniRouteRequest) -> OmniRouteResponse:
        try:
            _csv = CsvPath(request.csv_path) if request.csv_path else None
            creds = self.capability.load_connect_targets(_csv)
            if request.profile_name not in creds:
                return OmniRouteResponse(
                    op="agy_connect",
                    ok=False,
                    payload=None,
                    error=f"Profile {request.profile_name!r} not found in CSV",
                )
            account = creds[request.profile_name]
            session = self.capability.open_dashboard_session(
                BaseUrl(request.base_url),
                BaseUrl(request.dash_password),
                headless=request.headless,
            )
            auth_url = self.capability.dashboard_auth_url(session)
            logger.info("Dashboard returns auth url for agy provider.")
            acct_email = str(self.capability.normalize_email(account))
            acct_pw = str(
                account.get("password", "")
                if isinstance(account, dict)
                else getattr(account, "password", "")
            )
            brave_proc = None
            try:
                self.capability.close_brave(brave_proc)
                brave_proc = self.capability.launch_brave_profile(
                    ProfileName(request.profile_name)
                )
                outcome = self.capability.drive_agy_oauth(
                    auth_url,
                    EmailAddress(acct_email),
                    acct_pw,
                    profile_name=ProfileName(request.profile_name),
                    challenge_wait_seconds=TimeoutSeconds(
                        request.challenge_wait_seconds
                    ),
                )
                callback_url = outcome.get("callback_url", "")
                if not callback_url:
                    summary = {
                        "profile": request.profile_name,
                        "ok": False,
                        "email": acct_email,
                        "message": outcome.get("message", "no_callback_url"),
                    }
                    return OmniRouteResponse(
                        op="agy_connect",
                        ok=False,
                        payload=summary,
                        error=summary["message"],
                    )
                final_result = self.capability.dashboard_submit_callback(
                    session, CallbackUrl(callback_url)
                )
                ok = bool(outcome.get("ok"))
                if ok:
                    ok = self.capability.wait_for_agy_connection(
                        EmailAddress(acct_email), timeout=TimeoutSeconds(90)
                    )
                summary = {
                    "profile": request.profile_name,
                    "ok": ok,
                    "email": acct_email,
                    "message": outcome.get("message", ""),
                    "submit": final_result,
                }
                return OmniRouteResponse(
                    op="agy_connect",
                    ok=ok,
                    payload=summary,
                    error=None if ok else summary["message"],
                )
            finally:
                self.capability.close_brave(brave_proc)
                self.capability.close_dashboard_session(session)
        except Exception as exc:
            logger.exception("Single-agy failed for %s", request.profile_name)
            return OmniRouteResponse(
                op="agy_connect", ok=False, payload=None, error=str(exc)
            )

    # ── batch path ──────────────────────────────────────────────

    def _run_agy_batch(self, request: OmniRouteRequest) -> OmniRouteResponse:
        results: list[dict[str, Any]] = []
        session = None
        brave_proc = None
        try:
            session = self.capability.open_dashboard_session(
                BaseUrl(request.base_url),
                BaseUrl(request.dash_password),
                headless=request.headless,
            )
            auth_url = self.capability.dashboard_auth_url(session)
            existing = set()
            if request.skip_existing:
                existing = self.capability.existing_agy_emails()
                logger.info(
                    "Already-connected emails (%d): %s",
                    len(existing),
                    sorted(existing)[:5],
                )
            _csv = CsvPath(request.csv_path) if request.csv_path else None
            creds = self.capability.load_connect_targets(_csv)
            total = len(creds)
            for idx, (profile_name, account) in enumerate(creds.items(), start=1):
                acct_email = str(self.capability.normalize_email(account))
                acct_pw = str(
                    account.get("password", "")
                    if isinstance(account, dict)
                    else getattr(account, "password", "")
                )
                if request.skip_existing and acct_email in existing:
                    msg = f"[{idx}/{total}] {profile_name}: skip (already connected)"
                    logger.info(msg)
                    results.append(
                        {
                            "profile": profile_name,
                            "ok": True,
                            "email": acct_email,
                            "skip": True,
                        }
                    )
                    continue
                msg = f"[{idx}/{total}] {profile_name} starting..."
                logger.info(msg)
                self.capability.close_brave(brave_proc)
                brave_proc = self.capability.launch_brave_profile(
                    ProfileName(profile_name)
                )
                outcome = self.capability.drive_agy_oauth(
                    auth_url,
                    EmailAddress(acct_email),
                    acct_pw,
                    profile_name=ProfileName(profile_name),
                    challenge_wait_seconds=TimeoutSeconds(
                        request.challenge_wait_seconds
                    ),
                )
                callback_url = outcome.get("callback_url", "")
                if not callback_url:
                    summary = {
                        "profile": profile_name,
                        "ok": False,
                        "email": acct_email,
                        "message": outcome.get("message", "no_callback_url"),
                    }
                    results.append(summary)
                    logger.warning(
                        "[%d/%d] %s -> no callback URL", idx, total, profile_name
                    )
                    continue
                final_result = self.capability.dashboard_submit_callback(
                    session, CallbackUrl(callback_url)
                )
                ok = bool(outcome.get("ok"))
                if ok:
                    ok = self.capability.wait_for_agy_connection(
                        EmailAddress(acct_email), timeout=TimeoutSeconds(90)
                    )
                summary = {
                    "profile": profile_name,
                    "ok": ok,
                    "email": acct_email,
                    "message": outcome.get("message", ""),
                    "submit": final_result,
                }
                results.append(summary)
                status = "OK" if ok else f"FAIL ({summary['message']})"
                msg2 = f"[{idx}/{total}] {profile_name} -> {status}"
                logger.info(msg2)
                if request.delay_between > 0:
                    import time as _time

                    _time.sleep(request.delay_between)
        except Exception as exc:
            logger.exception("Batch failed before first profile")
            return OmniRouteResponse(
                op="agy_connect", ok=False, payload=results or None, error=str(exc)
            )
        finally:
            self.capability.close_brave(brave_proc)
            if session is not None:
                self.capability.close_dashboard_session(session)
        total_ok, total_count = self.capability.summarize_connect_results(results)
        msg = f"Done — {total_ok}/{total_count} agy accounts connected."
        logger.info(msg)
        return OmniRouteResponse(
            op="agy_connect", ok=(total_ok == total_count), payload=results, error=None
        )

    # ── helpers ─────────────────────────────────────────────────

    async def _launch_brave_for_profile(self, initial_url: str, headless: bool) -> Page:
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
    def _extract_callback_url(redirect_url: str, auth_url: AuthUrl) -> str:
        from .taxonomy_9router_constant import (
            NINE_ROUTER_CALLBACK_HOSTS,
        )

        if any(host in redirect_url for host in NINE_ROUTER_CALLBACK_HOSTS):
            return redirect_url
        return str(auth_url)

    # ── kilocode provider path (device-auth flow, sync) ─────────

    def _execute_kilocode(self, request: OmniRouteRequest) -> OmniRouteResponse:
        """Connect profiles to Kilo Code: device-auth URL -> Brave Google session -> approval."""
        if self.kilocode is None:
            return OmniRouteResponse(
                op="kilocode_connect",
                ok=False,
                payload=None,
                error="Kilocode capability not configured",
            )

        import time as _time

        _csv = CsvPath(request.csv_path) if request.csv_path else None
        targets = self.kilocode.load_connect_targets(_csv)
        if request.profile_name:
            if request.profile_name not in targets:
                return OmniRouteResponse(
                    op="kilocode_connect",
                    ok=False,
                    payload=None,
                    error=f"Profile {request.profile_name!r} not found in CSV",
                )
            targets = {request.profile_name: targets[request.profile_name]}

        existing: set[str] = set()
        if request.skip_existing:
            existing = self.kilocode.existing_kilocode_emails()
            logger.info("Already-connected kilocode emails (%d).", len(existing))

        results: list[dict[str, Any]] = []
        total = len(targets)
        brave_proc: BraveProcess | None = None
        dash_pw: object | None = None
        dash_browser: object | None = None
        try:
            for idx, (profile_name, account) in enumerate(targets.items(), start=1):
                email = str(self.kilocode.normalize_email(account))
                if request.skip_existing and email in existing:
                    msg = f"[{idx}/{total}] {profile_name}: skip (already connected)"
                    logger.info(msg)
                    results.append(
                        {
                            "profile": profile_name,
                            "ok": True,
                            "email": email,
                            "skip": True,
                        }
                    )
                    continue
                current_profile = profile_name
                msg = f"[{idx}/{total}] {profile_name} starting..."
                logger.info(msg)
                try:
                    dash_pw, dash_browser, _dash_page, dev_url = (
                        self.kilocode.open_dashboard_and_get_device_url_pw(
                            BaseUrl(request.base_url),
                            BaseUrl(request.dash_password),
                            headless=request.headless,
                        )
                    )
                    self.kilocode.close_brave(brave_proc)
                    brave_proc = self.kilocode.launch_brave_profile(
                        ProfileName(profile_name)
                    )
                    outcome = self.kilocode.drive_device_auth(
                        AuthUrl(dev_url),
                        EmailAddress(email),
                        password=str(
                            account.get("password", "")
                            if isinstance(account, dict)
                            else getattr(account, "password", "")
                        ),
                        profile_name=ProfileName(profile_name),
                        shared_pw=dash_pw,
                        challenge_wait_seconds=TimeoutSeconds(
                            request.challenge_wait_seconds
                        ),
                    )
                    self.kilocode.close_dashboard_session(dash_pw, dash_browser)
                    dash_browser = None
                    dash_pw = None
                    ok = bool(outcome.get("ok"))
                    if ok:
                        ok = self.kilocode.wait_for_kilocode_connection(
                            EmailAddress(email), timeout=TimeoutSeconds(90)
                        )
                    summary = {
                        "profile": profile_name,
                        "ok": ok,
                        "email": email,
                        "message": outcome.get("message", ""),
                    }
                    results.append(summary)
                    ok_count, _ = self.kilocode.summarize_connect_results(results)
                    status = "OK" if ok else f"FAIL ({summary['message']})"
                    msg2 = f"[{idx}/{total}] {profile_name} -> {status}  {ok_count} connected"
                    logger.info(msg2)
                except (
                    OSError,
                    RuntimeError,
                    TimeoutError,
                    ValueError,
                    KeyError,
                ) as profile_exc:
                    # A single profile's CDP timeout / transient Playwright error must not
                    # abort the whole batch: record the failure and move on. The dashboard
                    # browser is still owned by this iteration; close it before continuing.
                    logger.warning(
                        "[%d/%d] %s -> error: %s",
                        idx,
                        total,
                        profile_name,
                        profile_exc,
                    )
                    try:
                        if dash_browser is not None:
                            self.kilocode.close_dashboard_session(dash_pw, dash_browser)
                        self.kilocode.close_brave(brave_proc)
                    except (OSError, RuntimeError, ValueError) as teardown_exc:
                        logger.debug("teardown cleanup failed: %s", teardown_exc)
                    dash_browser = None
                    dash_pw = None
                    results.append(
                        {
                            "profile": profile_name,
                            "ok": False,
                            "email": email,
                            "message": f"error: {profile_exc}",
                        }
                    )
                if request.delay_between > 0:
                    _time.sleep(request.delay_between)
        except Exception as exc:
            logger.exception("Kilocode batch failed at profile %s", current_profile)
            return OmniRouteResponse(
                op="kilocode_connect", ok=False, payload=results or None, error=str(exc)
            )
        finally:
            self.kilocode.close_brave(brave_proc)
            if dash_browser is not None:
                self.kilocode.close_dashboard_session(dash_pw, dash_browser)
        total_ok, total_count = self.kilocode.summarize_connect_results(results)
        msg = f"Done — {total_ok}/{total_count} kilocode accounts connected."
        logger.info(msg)
        return OmniRouteResponse(
            op="kilocode_connect",
            ok=(total_ok == total_count),
            payload=results,
            error=None,
        )

    # ── cline provider path (OAuth redirect flow, sync) ─────────

    def _execute_cline(self, request: OmniRouteRequest) -> OmniRouteResponse:
        """Connect profiles to Cline: auth URL -> Brave Google session -> callback paste."""
        if self.cline is None:
            return OmniRouteResponse(
                op="cline_connect",
                ok=False,
                payload=None,
                error="Cline capability not configured",
            )

        import time as _time

        _csv = CsvPath(request.csv_path) if request.csv_path else None
        targets = self.cline.load_connect_targets(_csv)
        if request.profile_name:
            if request.profile_name not in targets:
                return OmniRouteResponse(
                    op="cline_connect",
                    ok=False,
                    payload=None,
                    error=f"Profile {request.profile_name!r} not found in CSV",
                )
            targets = {request.profile_name: targets[request.profile_name]}

        existing: set[str] = set()
        if request.skip_existing:
            existing = self.cline.existing_cline_emails()
            logger.info("Already-connected cline emails (%d).", len(existing))

        results: list[dict[str, Any]] = []
        total = len(targets)
        brave_proc: BraveProcess | None = None
        dash_pw: object | None = None
        dash_browser: object | None = None
        try:
            for idx, (profile_name, account) in enumerate(targets.items(), start=1):
                email = (
                    account.get("username", f"{profile_name}@gmail.com")
                    if isinstance(account, dict)
                    else getattr(account, "username", "")
                )
                pw_str = str(
                    account.get("password", "")
                    if isinstance(account, dict)
                    else getattr(account, "password", "")
                )
                if request.skip_existing and email in existing:
                    msg = f"[{idx}/{total}] {profile_name}: skip (already connected)"
                    logger.info(msg)
                    results.append(
                        {
                            "profile": profile_name,
                            "ok": True,
                            "email": email,
                            "skip": True,
                        }
                    )
                    continue
                current_profile = profile_name
                msg = f"[{idx}/{total}] {profile_name} starting..."
                logger.info(msg)
                try:
                    dash_pw, dash_browser, auth_url = (
                        self.cline.open_dashboard_and_get_auth_url(
                            BaseUrl(request.base_url),
                            BaseUrl(request.dash_password),
                            headless=request.headless,
                        )
                    )
                    self.cline.close_brave(brave_proc)
                    brave_proc = self.cline.launch_brave_profile(
                        ProfileName(profile_name)
                    )
                    outcome = self.cline.drive_cline_auth(
                        auth_url,
                        EmailAddress(email),
                        pw_str,
                        profile_name=ProfileName(profile_name),
                        shared_pw=dash_pw,
                        challenge_wait_seconds=TimeoutSeconds(
                            min(request.challenge_wait_seconds, 120)
                        ),
                    )
                    callback_url = outcome.get("callback_url", "")
                    if not callback_url:
                        summary = {
                            "profile": profile_name,
                            "ok": False,
                            "email": email,
                            "message": "no_callback_url",
                        }
                        results.append(summary)
                        logger.warning(
                            "[%d/%d] %s -> no callback URL", idx, total, profile_name
                        )
                        # Always clean up dashboard before next profile
                        self.cline.close_dashboard_session(dash_pw, dash_browser)
                        dash_browser = None
                        dash_pw = None
                        continue
                    # Submit callback URL to dashboard
                    self.cline.dashboard_submit_callback(
                        dash_browser, CallbackUrl(callback_url)
                    )
                    ok = bool(outcome.get("ok"))
                    if ok:
                        ok = self.cline.wait_for_cline_connection(
                            EmailAddress(email), timeout=TimeoutSeconds(90)
                        )
                    self.cline.close_dashboard_session(dash_pw, dash_browser)
                    dash_browser = None
                    dash_pw = None
                    summary = {
                        "profile": profile_name,
                        "ok": ok,
                        "email": email,
                        "message": outcome.get("message", ""),
                    }
                    results.append(summary)
                    status = "OK" if ok else f"FAIL ({summary['message']})"
                    msg2 = f"[{idx}/{total}] {profile_name} -> {status}"
                    logger.info(msg2)
                except Exception as exc:
                    logger.warning(
                        "[%d/%d] %s failed with exception",
                        idx,
                        total,
                        profile_name,
                        exc_info=True,
                    )
                    results.append(
                        {
                            "profile": profile_name,
                            "ok": False,
                            "email": email,
                            "message": f"exception: {exc}",
                        }
                    )
                    # Clean up dashboard session on failure
                    try:
                        if dash_browser is not None:
                            self.cline.close_dashboard_session(dash_pw, dash_browser)
                    except (OSError, RuntimeError, ValueError) as close_exc:
                        logger.debug("Ignoring dashboard cleanup error: %s", close_exc)
                    dash_browser = None
                    dash_pw = None
                if request.delay_between > 0:
                    _time.sleep(request.delay_between)
        except Exception as exc:
            logger.exception("Cline batch failed at profile %s", current_profile)
            return OmniRouteResponse(
                op="cline_connect", ok=False, payload=results or None, error=str(exc)
            )
        finally:
            self.cline.close_brave(brave_proc)
            if dash_browser is not None:
                self.cline.close_dashboard_session(dash_pw, dash_browser)
        total_ok, total_count = self.cline.summarize_connect_results(results)
        msg = f"Done — {total_ok}/{total_count} cline accounts connected."
        logger.info(msg)
        return OmniRouteResponse(
            op="cline_connect", ok=(total_ok == total), payload=results, error=None
        )
