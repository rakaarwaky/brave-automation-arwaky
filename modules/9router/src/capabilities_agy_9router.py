"""Antigravity (agy) provider connection automation for 9router via Google OAuth.

9router clone of ``modules.omniroute.src.capabilities_agy_omniroute``.

This capability drives the 9router dashboard (default
``http://localhost:20128``, dashboard at ``/dashboard/``, login at ``/login``):
it opens the dashboard, authenticates the admin session, submits an auth URL
from a provider-dialog callback, then launches Brave with CDP to run Google
OAuth for every profile in ``profile.csv`` — waiting interactively when Google
serves CAPTCHA or 2FA.

9router differences from OmniRoute:

- provider key is ``antigravity`` (not ``agy``);
- local DB is ``~/.9router/db/data.sqlite`` (not ``~/.omniroute/storage.sqlite``);
- provider table is ``providerConnections`` with a first-class ``email``
  column (not ``provider_connections`` + ``payload`` JSON);
- provider page is ``/dashboard/providers/antigravity``.
"""

from __future__ import annotations

import logging
import re
import time
from typing import TYPE_CHECKING, Any

from modules.shared.src.common.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    EmailAddress,
    StorageDbPath,
)
from modules.shared.src.ninerouter.contract_9router_protocol import (
    INineRouterAgyProtocol,
    NineRouterDashboardSession,
)
from modules.shared.src.ninerouter.taxonomy_9router_constant import (
    NINE_ROUTER_AGY_PROVIDER,
    NINE_ROUTER_CALLBACK_HOSTS,
    NINE_ROUTER_LOGIN_PATH,
)
from modules.shared.src.ninerouter.utility_9router_sqlite import (
    existing_provider_emails,
)

if TYPE_CHECKING:
    from playwright.async_api import Page

logger = logging.getLogger(__name__)


# ─── Block 1: Module Declaration ──────────────────────────
class AgyNineRouterAutomation(INineRouterAgyProtocol):
    """Implements all protocol methods for agy provider connection on 9router."""

    # ─── Block 2: Module Contract ──────────────────────────
    def open_dashboard_session(self, base_url: BaseUrl, dash_password: BaseUrl, headless: bool = True) -> NineRouterDashboardSession:
        """Authenticate into the 9router dashboard and return the session handle."""
        from playwright.sync_api import sync_playwright

        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=headless)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        base_str = str(base_url)
        dash_pwd_str = str(dash_password)
        try:
            login_url = f"{base_str.rstrip('/')}{NINE_ROUTER_LOGIN_PATH}"
            page.goto(login_url)
            page.wait_for_load_state("domcontentloaded")
            if "login" in page.url.lower():
                page.locator("input[type=password], #password").first.fill(dash_pwd_str)
                page.get_by_role("button", name=re.compile(r"SIGN IN|LOGIN|SIGNIN|SUBMIT|CONTINUE", re.IGNORECASE)).first.click()
                page.wait_for_url(lambda u: "login" not in u.lower(), timeout=30000)
                logger.info("Dashboard logged in via password form.")
            else:
                logger.info("Already at %s; assuming dashboard-authenticated.", page.url)
        except Exception as exc:
            browser.close()
            pw.stop()
            raise RuntimeError(f"Dashboard login failed: {exc}") from exc

        return NineRouterDashboardSession(pw=pw, browser=browser, page=page, base_url=base_url, dash_password=dash_password)

    def dashboard_auth_url(self, session: NineRouterDashboardSession) -> AuthUrl:
        """Read the auto-generated auth URL from the dashboard's agy dialog."""
        page = session.page
        dialog = page.locator(".dialog-content, .modal-content, .bg-white, [role='dialog']")
        page.wait_for_selector(dialog, state="visible", timeout=60000)
        textarea = dialog.locator("textarea", has_text="auth_url")
        if not textarea.count():
            textarea = page.locator("textarea").first
        auth_url = textarea.input_value(timeout=15000)
        stored = auth_url.strip()
        session._last_auth_url = stored
        return AuthUrl(stored)

    def dashboard_submit_callback(self, session: NineRouterDashboardSession, callback_url: CallbackUrl) -> dict[str, Any]:
        """Submit the OAuth callback + optionally the auth_url to the dashboard."""
        page = session.page
        cb_input = page.locator("[placeholder*='callback'], input[type='text']").first
        auth_area = page.locator("[placeholder*='auth_url'], textarea").first
        ok = False
        cb_url_str = str(callback_url)
        try:
            cb_input.fill(cb_url_str, timeout=15000)
            ok = True
        except (OSError, RuntimeError):
            logger.warning("No callback input found; skipping manual submission.")
        if ok:
            stored_auth = getattr(session, "_last_auth_url", "")
            try:
                auth_area.click()
                auth_area.fill(stored_auth, timeout=15000)
            except (OSError, RuntimeError):
                pass
            btn = page.get_by_role("button", name=re.compile(r"CONNECT|ADD|SUBMIT|SAVE", re.IGNORECASE))
            if btn.count():
                btn.click()
                page.wait_for_timeout(3000)
                logger.info("Submitted agy callback to dashboard.")
        return {"submitted": ok, "callback_len": len(cb_url_str)}

    def close_dashboard_session(self, session: NineRouterDashboardSession) -> None:
        try:
            session.browser.close()
        except OSError:
            pass
        try:
            session.pw.stop()
        except OSError:
            pass
        logger.info("Dashboard browser closed.")

    async def connect_agy_oauth(
        self,
        page: Page,
        auth_url: AuthUrl,
        email: EmailAddress,
        password: str,
        challenge_wait_seconds: int = 900,
    ) -> dict[str, Any]:
        """Run the Google OAuth side of agy connection; may pause for manual CAPTCHA / 2FA."""
        start = time.time()
        auth_url_str = str(auth_url)
        email_str = str(email)
        logger.info("Opening auth url ...")
        await page.goto(auth_url_str)
        await page.wait_for_load_state("domcontentloaded")

        await self._resolve_account(page, email_str)
        await self._submit_credentials(page, email_str, password)

        while time.time() - start < challenge_wait_seconds:
            curr = page.url or ""
            if any(host in curr for host in NINE_ROUTER_CALLBACK_HOSTS):
                logger.info("Callback detected; done.")
                return {"ok": True, "email": email_str, "challenge": False, "message": "oauth_callback"}

            consent_btns = page.get_by_role("button", name=re.compile(r"Continue|Sign in|Agree|Accept", re.IGNORECASE))
            if await consent_btns.count() > 0:
                await consent_btns.first.click()
                await page.wait_for_load_state("networkidle", timeout=30000)
                continue

            captcha_inputs = page.locator("input[placeholder*='robot'], input[type='text'][autocomplete='off']")
            if await captcha_inputs.count() > 0 or await page.locator("iframe[src*='recaptcha']").count() > 0:
                logger.warning("CAPTCHA presented — please complete manually, then wait.")
                elapsed = int(time.time() - start)
                await page.wait_for_timeout(min(60_000, (challenge_wait_seconds - elapsed) * 1000))
                continue

            tfa = page.locator("input[name='code'], input[placeholder*='code'], input[placeholder*='code']")
            if await tfa.count() > 0 or await page.locator("[data-testid='twofactor']").count() > 0:
                logger.warning("2FA / TOTP challenge — please complete manually, then wait.")
                elapsed = int(time.time() - start)
                await page.wait_for_timeout(min(60_000, (challenge_wait_seconds - elapsed) * 1000))
                continue

            error_el = page.locator("text=Sorry, we can't sign you in")
            if await error_el.count() > 0:
                logger.error("Google returned 'can't sign you in' — wrong credentials or blocked account.")
                return {"ok": False, "email": email_str, "challenge": True, "message": "google_error"}

            next_btns = page.locator("button:has-text('Sign in'), button:has-text('Next'), a:has-text('Sign in')")
            if await next_btns.count() > 0:
                await next_btns.first.click()
                await page.wait_for_load_state("networkidle", timeout=30000)
                continue

            elapsed = int(time.time() - start)
            remaining = challenge_wait_seconds - elapsed
            if remaining <= 0:
                break
            logger.debug("Polling... %ds/%ds", elapsed, challenge_wait_seconds)
            await page.wait_for_timeout(min(10_000, remaining * 1000))

        logger.warning("Challenge wait timed out for %s.", email_str)
        return {"ok": False, "email": email_str, "challenge": True, "message": "timeout"}

    def existing_agy_emails(self, storage_db: StorageDbPath | None = None) -> set[str]:
        """Return set of emails already connected to agy in the local 9router DB."""
        return existing_provider_emails(NINE_ROUTER_AGY_PROVIDER, storage_db)

    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ok_count = sum(1 for r in results if r.get("ok"))
        return ok_count, len(results)

    def load_connect_targets(
        self, csv_path: str | None = None
    ) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        from modules.shared.src.common.utility_profile_credential import (
            load_profile_credentials_from_csv,
        )

        path = csv_path or "profile.csv"
        records = load_profile_credentials_from_csv(path)
        out: dict[str, Any] = {}
        for name, record in records.items():
            out[name] = record
        return out

    def normalize_email(self, account: Any) -> EmailAddress:
        """Extract an email string from either a dict or dataclass credential shape."""
        if isinstance(account, dict):
            raw = account.get("email", "")
        else:
            raw = getattr(account, "email", "")
        return EmailAddress(str(raw))

    # ─── Block 3: Module Helpers ──────────────────────────
    async def _resolve_account(self, page: Page, email: str) -> None:
        """Auto-click the right account from Google's account chooser, else fill email manually."""
        email_clean = email.strip()
        selector = f"text={email_clean}"
        for _ in range(30):
            accounts = page.locator(selector)
            if await accounts.count() > 0:
                await page.wait_for_timeout(500)
                await accounts.first.click()
                await page.wait_for_load_state("networkidle", timeout=30000)
                return
            await page.wait_for_timeout(1000)
        inp = page.locator("input[type='email'], input[name='identifier'], input[type='text']").first
        if await inp.count() > 0:
            await inp.fill(email_clean, timeout=15000)
            next_btn = page.get_by_role("button", name=re.compile(r"Next|Continue", re.IGNORECASE))
            if await next_btn.count() > 0:
                await next_btn.click()
            await page.wait_for_load_state("networkidle", timeout=30000)

    async def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        """Fill password (or click through if already signed in)."""
        password_inp = page.locator("input[type='password'], input[name='Passwd'], input[name='password']").first
        if await password_inp.count() > 0 and await password_inp.is_visible():
            await password_inp.fill(password, timeout=15000)
            submit_btn = page.get_by_role("button", name=re.compile(r"Next|Sign in|Log in|Continue", re.IGNORECASE))
            if await submit_btn.count() > 0:
                await submit_btn.click()
            await page.wait_for_load_state("networkidle", timeout=30000)
