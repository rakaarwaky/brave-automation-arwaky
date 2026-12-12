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

import json
import logging
import os
import re
import subprocess  # nosec B404
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Any

from playwright._impl._errors import TargetClosedError
from playwright._impl._errors import TimeoutError as PlaywrightTimeoutError

from modules.shared.src.taxonomy_common_constant import (
    BRAVE_BIN,
    CDP_PORT,
    DEFAULT_SESSION,
)
from modules.shared.src.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    CsvPath,
    EmailAddress,
    ProfileCount,
    ProfileName,
    StorageDbPath,
    TimeoutSeconds,
)

from .contract_9router_protocol import (
    INineRouterAgyProtocol,
    NineRouterDashboardSession,
)
from .taxonomy_9router_constant import (
    NINE_ROUTER_AGY_PROVIDER,
    NINE_ROUTER_CALLBACK_HOSTS,
)
from .utility_9router_sqlite import (
    existing_provider_emails,
)

if TYPE_CHECKING:
    from playwright.async_api import Page

logger = logging.getLogger(__name__)


# ─── Block 1: Module Declaration ──────────────────────────
class AgyNineRouterAutomation(INineRouterAgyProtocol):
    """Implements all protocol methods for agy provider connection on 9router."""

    # ─── Block 2: Module Contract ──────────────────────────
    def open_dashboard_session(
        self, base_url: BaseUrl, dash_password: BaseUrl, headless: bool = True
    ) -> NineRouterDashboardSession:
        """Obtain an agy auth URL from the 9router REST API (no dashboard browser needed)."""
        import hashlib
        import json
        import os
        import urllib.parse
        import urllib.request

        base_str = str(base_url).rstrip("/")
        machine_id = ""
        cli_secret = ""
        mid_path = os.path.expanduser("~/.9router/machine-id")
        cs_path = os.path.expanduser("~/.9router/auth/cli-secret")
        if os.path.exists(mid_path):
            with open(mid_path) as f:
                machine_id = f.read().strip()
        if os.path.exists(cs_path):
            with open(cs_path) as f:
                cli_secret = f.read().strip()
        token = (
            hashlib.sha256(
                (machine_id + "9r-cli-auth" + cli_secret).encode()
            ).hexdigest()[:16]
            if machine_id
            else ""
        )
        redirect_uri = "http://localhost:51121/oauth/callback"
        url = f"{base_str}/api/oauth/antigravity/authorize?redirect_uri={urllib.parse.quote(redirect_uri, safe='')}"
        req = urllib.request.Request(url, headers={"x-9r-cli-token": token})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
        session = NineRouterDashboardSession(
            pw=None,
            browser=None,
            page=None,
            base_url=BaseUrl(base_str),
            dash_password=dash_password,
        )
        session._last_auth_url = data["authUrl"]
        session._state = data["state"]
        session._code_verifier = data["codeVerifier"]
        session._redirect_uri = data.get("redirectUri", redirect_uri)
        logger.info(
            "9router agy authorize: got auth URL (state=%s).", data["state"][:8]
        )
        return session

    def dashboard_auth_url(self, session: NineRouterDashboardSession) -> AuthUrl:
        """Return the auto-generated auth URL from the 9router authorize API."""
        return AuthUrl(session._last_auth_url)

    def dashboard_submit_callback(
        self, session: NineRouterDashboardSession, callback_url: CallbackUrl
    ) -> dict[str, Any]:
        """Exchange the OAuth callback code for a provider connection via the 9router API."""
        import hashlib
        import json
        import os
        import urllib.parse
        import urllib.request

        cb_url_str = str(callback_url)
        parsed = urllib.parse.urlparse(cb_url_str)
        params = urllib.parse.parse_qs(parsed.query)
        code = (params.get("code") or [""])[0]
        state = (params.get("state") or [getattr(session, "_state", "")])[0]
        if not code:
            logger.warning("No code in callback URL: %s", cb_url_str[:120])
            return {"submitted": False, "callback_len": len(cb_url_str)}
        machine_id = ""
        cli_secret = ""
        mid_path = os.path.expanduser("~/.9router/machine-id")
        cs_path = os.path.expanduser("~/.9router/auth/cli-secret")
        if os.path.exists(mid_path):
            with open(mid_path) as f:
                machine_id = f.read().strip()
        if os.path.exists(cs_path):
            with open(cs_path) as f:
                cli_secret = f.read().strip()
        token = (
            hashlib.sha256(
                (machine_id + "9r-cli-auth" + cli_secret).encode()
            ).hexdigest()[:16]
            if machine_id
            else ""
        )
        base_str = str(session.base_url).rstrip("/")
        payload = {
            "code": code,
            "redirectUri": getattr(
                session, "_redirect_uri", "http://localhost:51121/oauth/callback"
            ),
            "codeVerifier": getattr(session, "_code_verifier", ""),
            "state": state,
        }
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{base_str}/api/oauth/antigravity/exchange",
            data=data,
            headers={"x-9r-cli-token": token, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
            logger.info("9router agy exchange: %s", str(result)[:120])
            return {
                "submitted": True,
                "callback_len": len(cb_url_str),
                "result": result,
            }
        except urllib.error.HTTPError as e:
            err = e.read().decode()[:200]
            logger.warning("9router agy exchange failed (%d): %s", e.code, err)
            return {"submitted": False, "callback_len": len(cb_url_str), "error": err}
        except (OSError, ValueError, KeyError) as e:
            logger.warning("9router agy exchange error: %s", e)
            return {
                "submitted": False,
                "callback_len": len(cb_url_str),
                "error": str(e),
            }

    def close_dashboard_session(self, session: NineRouterDashboardSession) -> None:
        # No browser was opened; nothing to close.
        logger.info("9router agy session closed (no browser).")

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
                return {
                    "ok": True,
                    "email": email_str,
                    "challenge": False,
                    "message": "oauth_callback",
                }

            consent_btns = page.get_by_role(
                "button",
                name=re.compile(r"Continue|Sign in|Agree|Accept", re.IGNORECASE),
            )
            if await consent_btns.count() > 0:
                await consent_btns.first.click(force=True)
                await page.wait_for_load_state("networkidle", timeout=30000)
                continue

            captcha_inputs = page.locator(
                "input[placeholder*='robot'], input[type='text'][autocomplete='off']"
            )
            if (
                await captcha_inputs.count() > 0
                or await page.locator("iframe[src*='recaptcha']").count() > 0
            ):
                logger.warning(
                    "CAPTCHA presented — please complete manually, then wait."
                )
                elapsed = int(time.time() - start)
                await page.wait_for_timeout(
                    min(60_000, (challenge_wait_seconds - elapsed) * 1000)
                )
                continue

            tfa = page.locator(
                "input[name='code'], input[placeholder*='code'], input[placeholder*='code']"
            )
            if (
                await tfa.count() > 0
                or await page.locator("[data-testid='twofactor']").count() > 0
            ):
                logger.warning(
                    "2FA / TOTP challenge — please complete manually, then wait."
                )
                elapsed = int(time.time() - start)
                await page.wait_for_timeout(
                    min(60_000, (challenge_wait_seconds - elapsed) * 1000)
                )
                continue

            error_el = page.locator("text=Sorry, we can't sign you in")
            if await error_el.count() > 0:
                logger.error(
                    "Google returned 'can't sign you in' — wrong credentials or blocked account."
                )
                return {
                    "ok": False,
                    "email": email_str,
                    "challenge": True,
                    "message": "google_error",
                }

            next_btns = page.locator(
                "button:has-text('Sign in'), button:has-text('Next'), a:has-text('Sign in')"
            )
            if await next_btns.count() > 0:
                await next_btns.first.click(force=True)
                await page.wait_for_load_state("networkidle", timeout=30000)
                continue

            elapsed = int(time.time() - start)
            remaining = challenge_wait_seconds - elapsed
            if remaining <= 0:
                break
            logger.debug("Polling... %ds/%ds", elapsed, challenge_wait_seconds)
            await page.wait_for_timeout(min(10_000, remaining * 1000))

        logger.warning("Challenge wait timed out for %s.", email_str)
        return {
            "ok": False,
            "email": email_str,
            "challenge": True,
            "message": "timeout",
        }

    def launch_brave_profile(self, profile: ProfileName) -> subprocess.Popen[Any]:
        """Launch Brave with the given profile on a CDP debugging port."""
        import importlib as _il
        _guard = _il.import_module("modules.feature_9router.src.utility_profile_guard")
        brave_is_running = _guard.brave_is_running
        close_running_brave = _guard.close_running_brave

        prof_str = str(profile)

        if brave_is_running():
            logger.info("Closing active Brave to acquire CDP lock")
            close_running_brave()

        try:
            subprocess.run(
                ["pkill", "-9", "-f", f"remote-debugging-port={CDP_PORT}"],
                capture_output=True,
                timeout=5,
                check=False,
            )
            time.sleep(1)
        except (subprocess.TimeoutExpired, OSError):
            pass

        env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":1")}
        cmd = [
            BRAVE_BIN,
            f"--profile-directory={prof_str}",
            f"--remote-debugging-port={CDP_PORT}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--lang=en-US",
            "about:blank",
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )

        for i in range(120):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2
                ):
                    logger.info(
                        "Brave CDP ready on port %d (attempt %d)", CDP_PORT, i + 1
                    )
                    return proc
            except (urllib.error.URLError, OSError, TimeoutError):
                pass
        proc.kill()
        raise RuntimeError(f"Brave CDP did not become ready on port {CDP_PORT}")

    def close_brave(self, proc: subprocess.Popen[Any] | None) -> None:
        """Terminate Brave and wait for the CDP port to fully release."""
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        try:
            subprocess.run(
                ["pkill", "-9", "-f", f"remote-debugging-port={CDP_PORT}"],
                capture_output=True,
                timeout=5,
                check=False,
            )
            time.sleep(1)
        except (subprocess.TimeoutExpired, OSError):
            pass
        for _ in range(10):
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=1
                ):
                    time.sleep(0.5)
                    continue
            except (urllib.error.URLError, OSError, TimeoutError):
                return

    def inject_session_cookies(self, ctx: Any, profile: ProfileName) -> ProfileCount:
        """Inject saved session cookies into the browser context if present."""
        prof_str = str(profile)
        cookie_path = Path(DEFAULT_SESSION) / f"{prof_str}_cookies.json"
        if not cookie_path.is_file():
            logger.warning("No session cookies file for profile %s", profile)
            return ProfileCount(0)
        try:
            with open(cookie_path) as f:
                cookies = json.load(f)
            valid = []
            now_ts = time.time()
            for c in cookies:
                c = dict(c)
                c["session"] = False
                if (
                    not isinstance(c.get("expires"), (int, float))
                    or c.get("expires", 0) <= 0
                ):
                    c["expires"] = now_ts + 365 * 24 * 3600
                if c.get("sameSite") not in ("Strict", "Lax", "None"):
                    c["sameSite"] = "Lax"
                valid.append(c)
            ctx.add_cookies(valid)
            logger.info("Injected %d session cookies for %s", len(valid), profile)
            return ProfileCount(len(valid))
        except (OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
            logger.warning("Failed injecting cookies for %s: %s", profile, exc)
            return ProfileCount(0)

    def drive_agy_oauth(
        self,
        auth_url: AuthUrl,
        email: EmailAddress,
        password: str = "",
        *,
        profile_name: ProfileName | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: TimeoutSeconds | None = None,
    ) -> dict[str, Any]:
        """Open the 9router agy Google OAuth URL in Brave (CDP) and capture the callback."""
        if challenge_wait_seconds is None:
            challenge_wait_seconds = TimeoutSeconds(300)
        from playwright.sync_api import sync_playwright

        auth_url_str = str(auth_url)
        email_str = str(email)
        prof_label = (
            str(profile_name) if profile_name is not None else email_str.split("@")[0]
        )
        callback_url = ""
        hard_deadline = time.time() + int(challenge_wait_seconds)
        acc_click_count = 0
        signed_out_handled = False

        def _drive(pw: Any) -> dict[str, Any]:
            nonlocal callback_url, acc_click_count, signed_out_handled
            browser = None
            for _cdp_attempt in range(3):
                try:
                    browser = pw.chromium.connect_over_cdp(
                        f"http://127.0.0.1:{CDP_PORT}", timeout=30000
                    )
                    break
                except (
                    urllib.error.URLError,
                    OSError,
                    TimeoutError,
                    RuntimeError,
                ) as exc:
                    logger.warning(
                        "CDP connect attempt %d failed: %s", _cdp_attempt + 1, exc
                    )
                    time.sleep(3)
            if browser is None:
                return {
                    "ok": False,
                    "email": email_str,
                    "message": "cdp_connect_failed",
                }
            ctx = browser.contexts[0]
            self.inject_session_cookies(ctx, ProfileName(prof_label))

            page = ctx.new_page()

            def _capture_request(req: Any) -> None:
                nonlocal callback_url
                u = req.url
                # A valid callback is the Antigravity local server (localhost:51121).
                # A bare "code=" on accounts.google.com is the consent redirect and
                # never reaches the local server, so it must not overwrite.
                if "localhost:51121" in u:
                    callback_url = u
                    logger.info("Captured agy callback request URL: %s", u[:120])

            page.on("request", _capture_request)

            try:
                page.goto(auth_url_str, wait_until="commit", timeout=20000)
            except (
                OSError,
                RuntimeError,
                ValueError,
                PlaywrightTimeoutError,
                TargetClosedError,
            ):
                pass
            page.wait_for_timeout(4000)

            while time.time() < hard_deadline:
                cur = page.url or ""

                if callback_url:
                    logger.info("Captured agy callback URL: %s", callback_url[:120])
                    try:
                        page.close()
                    except (OSError, RuntimeError, TargetClosedError):
                        pass
                    return {
                        "ok": True,
                        "email": email_str,
                        "message": "callback_captured",
                        "callback_url": callback_url,
                    }

                if "localhost:51121/oauth/callback" in cur:
                    callback_url = cur
                    logger.info("Captured agy callback URL: %s", callback_url[:120])
                    try:
                        page.close()
                    except (OSError, RuntimeError, TargetClosedError):
                        pass
                    return {
                        "ok": True,
                        "email": email_str,
                        "message": "callback_captured",
                        "callback_url": callback_url,
                    }

                if "accounts.google.com" in cur:
                    consent = page.get_by_role(
                        "button",
                        name=re.compile(
                            r"continue|agree|accept|allow|lanjutkan|berikutnya|setuju|izinkan",
                            re.IGNORECASE,
                        ),
                    )
                    if consent.count() and consent.first.is_visible():
                        logger.info("Clicking Google consent Continue button")
                        consent.first.click(force=True)
                        page.wait_for_timeout(5000)
                        continue
                    consent_link = page.locator(
                        'a:has-text("Continue"), a:has-text("Lanjutkan"), [role=button]:has-text("Continue"), [role=button]:has-text("Lanjutkan")'
                    )
                    if consent_link.count() and consent_link.first.is_visible():
                        logger.info("Clicking Google consent Continue link/role=button")
                        consent_link.first.click(force=True)
                        page.wait_for_timeout(5000)
                        continue

                    is_chooser = "accountchooser" in cur.lower()
                    if is_chooser:
                        body_text = page.locator("body").inner_text()
                        is_signed_out = "signed out" in body_text.lower()

                        if is_signed_out and not signed_out_handled:
                            logger.info(
                                "Account chooser shows 'Signed out' - clicking 'Use another account'"
                            )
                            signed_out_handled = True
                            other = page.get_by_role(
                                "link",
                                name=re.compile(
                                    r"use another account|akun lain|another account",
                                    re.IGNORECASE,
                                ),
                            )
                            if other.count():
                                other.first.click()
                                page.wait_for_timeout(4000)
                                continue
                            clicked_other = page.evaluate("""() => {
                                const els = document.querySelectorAll('[role=link], a, div, li, button');
                                for (const e of els) {
                                    const t = (e.innerText || '').trim().toLowerCase();
                                    if (t.includes('use another account') || t.includes('akun lain') || t.includes('another account')) {
                                        e.click();
                                        return true;
                                    }
                                }
                                return false;
                            }""")
                            if clicked_other:
                                page.wait_for_timeout(4000)
                                continue
                            try:
                                page.goto(
                                    auth_url_str, wait_until="commit", timeout=15000
                                )
                                page.wait_for_timeout(4000)
                            except (
                                OSError,
                                RuntimeError,
                                ValueError,
                                PlaywrightTimeoutError,
                                TargetClosedError,
                            ):
                                pass
                            continue

                        if not signed_out_handled:
                            acc_by_id = page.locator(f'[data-identifier="{email_str}"]')
                            if acc_by_id.count():
                                acc_click_count += 1
                                if acc_click_count <= 2:
                                    logger.info(
                                        "Selecting account: %s (attempt %d)",
                                        email_str,
                                        acc_click_count,
                                    )
                                    acc_by_id.first.click(force=True, timeout=5000)
                                    page.wait_for_timeout(5000)
                                    post_url = page.url or ""
                                    if "myaccount.google.com" in post_url:
                                        logger.info(
                                            "Chooser click led to myaccount - re-navigating to auth URL"
                                        )
                                        try:
                                            page.goto(
                                                auth_url_str,
                                                wait_until="commit",
                                                timeout=15000,
                                            )
                                            page.wait_for_timeout(4000)
                                        except (
                                            OSError,
                                            RuntimeError,
                                            ValueError,
                                            PlaywrightTimeoutError,
                                            TargetClosedError,
                                        ):
                                            pass
                                    continue

                            other = page.get_by_role(
                                "link",
                                name=re.compile(
                                    r"use another account|akun lain|another account",
                                    re.IGNORECASE,
                                ),
                            )
                            if other.count():
                                other.first.click()
                                page.wait_for_timeout(4000)
                                continue
                            other_btn = page.get_by_role(
                                "button",
                                name=re.compile(
                                    r"use another account|akun lain|another account",
                                    re.IGNORECASE,
                                ),
                            )
                            if other_btn.count():
                                other_btn.first.click()
                                page.wait_for_timeout(4000)
                                continue
                            try:
                                page.goto(
                                    auth_url_str, wait_until="commit", timeout=15000
                                )
                                page.wait_for_timeout(3000)
                            except (
                                OSError,
                                RuntimeError,
                                ValueError,
                                PlaywrightTimeoutError,
                                TargetClosedError,
                            ):
                                pass
                            continue

                    email_in = page.locator(
                        'input[name="identifier"], input[type="email"]'
                    )
                    if email_in.count() and email_in.first.is_visible():
                        logger.info("Filling Google email form: %s", email_str)
                        email_in.first.fill(email_str)
                        email_in.first.press("Enter")
                        page.wait_for_timeout(3000)
                        continue

                    pw_field = page.locator('input[type="password"]')
                    if pw_field.count() and pw_field.first.is_visible():
                        if password:
                            logger.info("Filling Google password field")
                            pw_field.first.fill(password)
                            pw_field.first.press("Enter")
                            page.wait_for_timeout(4000)
                            continue
                        page.close()
                        return {
                            "ok": False,
                            "email": email_str,
                            "message": "no_password",
                        }

                    body = page.locator("body").inner_text()
                    if re.search(
                        r"verifikasi|verify|challenge|reCAPTCHA|recaptcha|confirm you",
                        body,
                        re.IGNORECASE,
                    ):
                        logger.warning(
                            "Google security challenge for %s — waiting for manual resolution",
                            email_str,
                        )
                        page.wait_for_timeout(3_000)
                        continue

                    if "myaccount.google.com" in cur:
                        try:
                            page.goto(auth_url_str, wait_until="commit", timeout=15000)
                            page.wait_for_timeout(4000)
                        except (
                            OSError,
                            RuntimeError,
                            ValueError,
                            PlaywrightTimeoutError,
                            TargetClosedError,
                        ):
                            pass
                        continue

                    # Native-app consent screen (Google Antigravity) uses a "Login" button.
                    native_login = page.get_by_role(
                        "button",
                        name=re.compile(
                            r"^login$|^masuk$|^authorize$|^izinkan$|^setuju$",
                            re.IGNORECASE,
                        ),
                    )
                    if native_login.count() and native_login.first.is_visible():
                        logger.info("Clicking native-app Login/authorize button")
                        native_login.first.click(force=True)
                        page.wait_for_timeout(5000)
                        if callback_url:
                            logger.info(
                                "Captured agy callback URL after native login: %s",
                                callback_url[:120],
                            )
                            try:
                                page.close()
                            except (OSError, RuntimeError, TargetClosedError):
                                pass
                            return {
                                "ok": True,
                                "email": email_str,
                                "message": "callback_captured",
                                "callback_url": callback_url,
                            }
                        continue

                    logger.debug("Google page state unclear, waiting...")
                    try:
                        page.wait_for_timeout(1000)
                    except (TargetClosedError, OSError, RuntimeError, ValueError):
                        page.close()
                        logger.warning("agy auth interrupted for %s (browser closed).", email_str)
                        return {"ok": False, "email": email_str, "message": "browser_closed"}
                    continue

                logger.debug("Waiting on unknown page: %s", cur[:120])
                try:
                    page.wait_for_timeout(1000)
                except (TargetClosedError, OSError, RuntimeError, ValueError):
                    page.close()
                    logger.warning("agy auth interrupted for %s (browser closed).", email_str)
                    return {"ok": False, "email": email_str, "message": "browser_closed"}

            page.close()
            logger.warning("agy auth timed out for %s.", email_str)
            return {"ok": False, "email": email_str, "message": "timeout"}

        if shared_pw is not None:
            return _drive(shared_pw)
        with sync_playwright() as pw:
            return _drive(pw)

    def wait_for_agy_connection(
        self, email: EmailAddress, timeout: TimeoutSeconds | None = None
    ) -> bool:
        """Poll the 9router DB until ``email`` appears as an agy connection."""
        if timeout is None:
            timeout = TimeoutSeconds(90)
        email_str = str(email)
        start = time.time()
        while time.time() - start < int(timeout):
            time.sleep(5)
            if email_str in self.existing_agy_emails():
                logger.info("agy connection registered for %s", email_str)
                return True
        logger.warning("Timed out waiting for agy connection of %s", email_str)
        return False

    def existing_agy_emails(self, storage_db: StorageDbPath | None = None) -> set[str]:
        """Return set of emails already connected to agy in the local 9router DB."""
        return existing_provider_emails(NINE_ROUTER_AGY_PROVIDER, storage_db)

    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ok_count = sum(1 for r in results if r.get("ok"))
        return ok_count, len(results)

    def load_connect_targets(self, csv_path: CsvPath | None = None) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        import importlib as _il
        _cred = _il.import_module("modules.feature_9router.src.utility_profile_credential")
        load_profile_credentials_from_csv = _cred.load_profile_credentials_from_csv

        path = str(csv_path.value) if csv_path is not None else "profile.csv"
        records = load_profile_credentials_from_csv(path)
        out: dict[str, Any] = {}
        for name, record in records.items():
            out[name] = record
        return out

    def normalize_email(self, account: Any) -> EmailAddress:
        """Extract an email string from either a dict or dataclass credential shape."""
        if isinstance(account, dict):
            raw = account.get("email") or account.get("username") or ""
        else:
            raw = getattr(account, "email", getattr(account, "username", ""))
        return EmailAddress(str(raw))

    # ─── Block 3: Module Helpers ──────────────────────────
    async def _resolve_account(self, page: Page, email: str) -> None:
        """Auto-click the right account from Google's account chooser, else fill email manually."""
        email_clean = email.strip()
        for _ in range(30):
            acct = page.locator(f"[data-identifier='{email_clean}']").first
            if not await acct.count():
                acct = page.get_by_text(email_clean, exact=True).first
            if await acct.count():
                try:
                    await acct.click(timeout=5000)
                    await page.wait_for_load_state("networkidle", timeout=30000)
                    return
                except (OSError, RuntimeError):
                    pass
            pw_input = page.locator(
                "input[type='password'], input[name='Passwd'], input[name='password']"
            ).first
            if await pw_input.count() and await pw_input.is_visible():
                return
            await page.wait_for_timeout(1000)
        inp = page.locator(
            "input[type='email'], input[name='identifier'], input[type='text']"
        ).first
        if await inp.count() > 0:
            await inp.fill(email_clean, timeout=15000)
            next_btn = page.get_by_role(
                "button", name=re.compile(r"Next|Continue", re.IGNORECASE)
            )
            if await next_btn.count() > 0:
                await next_btn.click()
            await page.wait_for_load_state("networkidle", timeout=30000)

    async def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        """Fill password (or click through if already signed in)."""
        password_inp = page.locator(
            "input[type='password'], input[name='Passwd'], input[name='password']"
        ).first
        if await password_inp.count() > 0 and await password_inp.is_visible():
            await password_inp.fill(password, timeout=15000)
            submit_btn = page.get_by_role(
                "button",
                name=re.compile(r"Next|Sign in|Log in|Continue", re.IGNORECASE),
            )
            if await submit_btn.count() > 0:
                await submit_btn.click(force=True)
            await page.wait_for_load_state("networkidle", timeout=30000)
        # Handle consent screens
        for _ in range(5):
            consent = page.get_by_role(
                "button",
                name=re.compile(r"Continue|Agree|Accept|Allow|Next", re.IGNORECASE),
            )
            if await consent.count() > 0:
                await consent.first.click(force=True)
                await page.wait_for_load_state("networkidle", timeout=30000)
            else:
                break
