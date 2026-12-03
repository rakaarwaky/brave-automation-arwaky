"""Kilo Code provider connection automation for 9router via device-auth + Google OAuth.

9router clone of ``modules.omniroute.src.capabilities_kilocode_omniroute``.

This capability drives the 9router Kilo Code flow:
  1. Opens the 9router dashboard → kilocode provider page → clicks Connect
  2. Reads the device-auth URL from the resulting dialog (keeps dialog open!)
  3. Launches Brave with the target profile (CDP) and injects saved Google session cookies
  4. Opens the device-auth URL in Brave
  5. Clicks "Continue with Google" (navigating back from email form if needed)
  6. Handles Google account chooser/consent
  7. Clicks "Authorize" on Kilo Code device approval page
  8. Confirms the 9router dashboard registers the new connection in providerConnections

9router differences from OmniRoute: dashboard at ``http://localhost:20128``,
dashboard page ``/dashboard/`` + ``/dashboard/providers/kilocode``, login at
``/login``, local DB ``~/.9router/db/data.sqlite`` table ``providerConnections``
with first-class ``email`` column.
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
from typing import Any

from playwright.sync_api import Error as PlaywrightError

from modules.shared.src.taxonomy_common_constant import (
    BRAVE_BIN,
    CDP_PORT,
)
from modules.shared.src.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CsvPath,
    EmailAddress,
    ProfileCount,
    ProfileName,
    StorageDbPath,
    TimeoutSeconds,
)

from .contract_9router_protocol import (
    INineRouterKilocodeProtocol,
)
from .taxonomy_9router_constant import (
    NINE_ROUTER_KILOCODE_DEVICE_URL_PATTERN,
    NINE_ROUTER_KILOCODE_PROVIDER,
    NINE_ROUTER_KILOCODE_PROVIDER_PAGE,
    NINE_ROUTER_LOGIN_PATH,
)
from .utility_9router_sqlite import (
    existing_provider_emails,
)
from .utility_profile_credential import (
    load_profile_credentials_from_csv,
)
from .utility_profile_guard import (
    brave_is_running,
)

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT_SECONDS: TimeoutSeconds = TimeoutSeconds(90)
_DEFAULT_CHALLENGE_WAIT_SECONDS: TimeoutSeconds = TimeoutSeconds(900)


# ─── Block 1: Module Declaration ──────────────────────────
class KilocodeNineRouterAutomation(INineRouterKilocodeProtocol):
    """Automates device-auth connection flow for Kilo Code provider on 9router."""

    # ─── Block 2: Module Contract ──────────────────────────
    def open_dashboard_and_get_device_url(
        self,
        base_url: BaseUrl | str,
        dash_password: BaseUrl | str,
        headless: bool = True,
    ) -> tuple[Any, Any, str]:
        """Login to dashboard, navigate to kilocode, click Connect, return (browser, page, device_url)."""
        from playwright.sync_api import sync_playwright

        base_str = str(base_url).rstrip("/")
        dash_pwd = str(dash_password)

        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=headless)
        ctx = browser.new_context(accept_downloads=True)
        page = ctx.new_page()

        # Login
        page.goto(f"{base_str}{NINE_ROUTER_LOGIN_PATH}", wait_until="domcontentloaded")
        page.locator("input[type=password], #password").first.fill(dash_pwd)
        page.get_by_role(
            "button", name=re.compile(r"continue|sign in|login|submit", re.IGNORECASE)
        ).first.click()
        page.wait_for_url(lambda u: "login" not in u.lower(), timeout=20000)

        # Navigate to kilocode provider
        page.goto(
            f"{base_str}{NINE_ROUTER_KILOCODE_PROVIDER_PAGE}",
            wait_until="domcontentloaded",
        )
        page.wait_for_timeout(2500)

        # The 9router dashboard opens a modal containing a one-time device-auth code
        # (consumed once generated). Each attempt must start from a clean state —
        # navigate to /dashboard then back to the kilocode page so the provider view
        # re-initializes — before clicking "Add Connection" once.
        device_url = ""
        for _try in range(4):
            # Dismiss any stuck overlays from prior runs.
            try:
                page.keyboard.press("Escape")
                page.wait_for_timeout(200)
            except (
                OSError,
                RuntimeError,
                ValueError,
                TimeoutError,
                PlaywrightError,
            ) as exc:
                logger.debug("overlay dismiss failed: %s", exc)
            if _try > 0:
                page.goto(f"{base_str}/dashboard", wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
            page.goto(
                f"{base_str}{NINE_ROUTER_KILOCODE_PROVIDER_PAGE}",
                wait_until="domcontentloaded",
            )
            page.wait_for_timeout(2500)
            add_btn = _find_kilocode_add_button(page)
            if add_btn is not None:
                add_btn.click()
            m = None
            for _ in range(8):
                m = re.compile(NINE_ROUTER_KILOCODE_DEVICE_URL_PATTERN).search(
                    page.content()
                )
                if m:
                    break
                page.wait_for_timeout(1000)
            if m:
                device_url = m.group(0)
                break
        if not device_url:
            browser.close()
            pw.stop()
            raise RuntimeError(
                "Device-auth URL not found on 9router kilocode page after 4 Add-Connection attempts"
            )
        logger.info("Kilo device URL obtained: %s", device_url[:80])
        return browser, page, device_url

    def open_dashboard_and_get_device_url_pw(
        self, base_url: BaseUrl, dash_password: BaseUrl, headless: bool = True
    ):
        """Same as ``open_dashboard_and_get_device_url`` but also returns the playwright instance."""
        from playwright.sync_api import sync_playwright

        base_str = str(base_url).rstrip("/")
        dash_pwd = str(dash_password)

        if "DISPLAY" not in os.environ:
            os.environ["DISPLAY"] = ":1"

        pw = sync_playwright().start()
        # Dashboard always runs headless=True to avoid needing X display
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(accept_downloads=True)
        page = ctx.new_page()

        page.goto(f"{base_str}{NINE_ROUTER_LOGIN_PATH}", wait_until="domcontentloaded")
        page.locator("input[type=password], #password").first.fill(dash_pwd)
        page.get_by_role(
            "button", name=re.compile(r"continue|sign in|login|submit", re.IGNORECASE)
        ).first.click()
        page.wait_for_url(lambda u: "login" not in u.lower(), timeout=20000)
        page.goto(
            f"{base_str}{NINE_ROUTER_KILOCODE_PROVIDER_PAGE}",
            wait_until="domcontentloaded",
        )
        page.wait_for_timeout(2500)
        # The 9router dashboard opens a modal (a fixed z-50 overlay) containing the
        # one-time device-auth code after "Add Connection" is clicked. Read the URL
        # from the modal/page DOM; the overlay then blocks further clicks, so only
        # click again if the first attempt produced nothing (and reload first to
        # clear the stale overlay).
        # The 9router dashboard opens a modal containing a one-time device-auth code
        # (consumed once generated). Each attempt must therefore start from a clean
        # state — navigate to /dashboard then back to the kilocode page so the
        # provider view re-initializes — before clicking "Add Connection" once.
        device_url = ""
        for _try in range(4):
            # Clean re-navigation so a previously-consumed code does not block the UI.
            if _try > 0:
                page.goto(f"{base_str}/dashboard", wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
            page.goto(
                f"{base_str}{NINE_ROUTER_KILOCODE_PROVIDER_PAGE}",
                wait_until="domcontentloaded",
            )
            page.wait_for_timeout(2500)
            add_btn = _find_kilocode_add_button(page)
            if add_btn is not None:
                add_btn.click()
            m = None
            for _ in range(8):
                m = re.compile(NINE_ROUTER_KILOCODE_DEVICE_URL_PATTERN).search(
                    page.content()
                )
                if m:
                    break
                page.wait_for_timeout(1000)
            if m:
                device_url = m.group(0)
                break
        if not device_url:
            self.close_dashboard_session(pw, browser)
            raise RuntimeError(
                "Device-auth URL not found on 9router kilocode page after 4 Add-Connection attempts"
            )
        logger.info("Kilo device URL obtained: %s", device_url[:80])
        return pw, browser, page, device_url

    def close_dashboard_session(self, pw: Any, browser: Any) -> None:
        """Close the dashboard browser and stop its playwright instance."""
        try:
            browser.close()
        except OSError:
            pass
        try:
            pw.stop()
        except OSError:
            pass

    def wait_dashboard_connection(
        self,
        page: Any,
        target_count: int,
        timeout: int = 120,
    ) -> bool:
        """Reload the dashboard page until the kilocode connection count reaches target_count."""
        start = time.time()
        while time.time() - start < timeout:
            page.reload(wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            text = page.locator("body").inner_text()
            m = re.search(r"(\d+)\s+connections?", text)
            n = int(m.group(1)) if m else 0
            if n >= target_count:
                logger.info(
                    "Dashboard shows %d connections (target %d).", n, target_count
                )
                return True
            time.sleep(3)
        logger.warning(
            "Dashboard did not reach %d connections within %ds.", target_count, timeout
        )
        return False

    def launch_brave_profile(self, profile: ProfileName | str) -> subprocess.Popen[Any]:
        """Launch Brave with the given profile on a CDP debugging port."""
        from .utility_profile_guard import close_running_brave

        str(profile)

        if brave_is_running():
            logger.info("Closing active Brave to acquire CDP lock")
            close_running_brave()

        env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":1")}
        cmd = [
            BRAVE_BIN,
            f"--profile-directory={profile}",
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
        )  # nosec

        for i in range(120):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2
                ):  # nosec B310
                    # The HTTP /json/version endpoint can report ready before the CDP
                    # WebSocket target list is fully attached (observed on the arwaky90
                    # profile, where Playwright's connect_over_cdp stalls despite the
                    # HTTP endpoint responding). Wait until /json/list also answers so
                    # the protocol is attached before handing off to Playwright.
                    for _ws in range(20):
                        time.sleep(0.5)
                        try:
                            with urllib.request.urlopen(
                                f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=2
                            ) as _lst:  # nosec B310
                                _lst.read()
                            break
                        except (urllib.error.URLError, OSError, TimeoutError):
                            continue
                    logger.info(
                        "Brave CDP ready on port %d (attempt %d)", CDP_PORT, i + 1
                    )
                    return proc
            except (urllib.error.URLError, OSError, TimeoutError):
                pass
        proc.kill()
        raise RuntimeError(f"Brave CDP did not become ready on port {CDP_PORT}")

    # ─── Block 3: Module Helpers ──────────────────────────
    def close_brave(self, proc: subprocess.Popen[Any] | None) -> None:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def inject_session_cookies(self, ctx: Any, profile: ProfileName) -> ProfileCount:
        """Inject saved session cookies into the browser context if present."""
        from modules.shared.src.taxonomy_common_constant import DEFAULT_SESSION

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

    def drive_device_auth(
        self,
        device_url: AuthUrl,
        email: EmailAddress,
        *,
        password: str | None = None,
        profile_name: ProfileName | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: TimeoutSeconds = _DEFAULT_TIMEOUT_SECONDS,
    ) -> dict[str, Any]:
        """Open device-auth URL in Brave (CDP), click Google, complete chooser/consent."""
        from playwright.sync_api import sync_playwright

        device_url_str = str(device_url)
        email_str = str(email)
        prof_label = (
            str(profile_name) if profile_name is not None else email_str.split("@")[0]
        )

        def _drive(pw: Any) -> dict[str, Any]:
            try:
                browser = pw.chromium.connect_over_cdp(
                    f"http://127.0.0.1:{CDP_PORT}", timeout=30000
                )
            except (OSError, RuntimeError, TimeoutError, PlaywrightError) as conn_exc:
                logger.warning("CDP connect failed for %s: %s", prof_label, conn_exc)
                return {
                    "ok": False,
                    "email": email_str,
                    "message": f"cdp_connect_failed: {conn_exc}",
                }
            ctx = browser.contexts[0]
            self.inject_session_cookies(ctx, ProfileName(prof_label))

            page = ctx.new_page()
            page.goto(device_url_str, wait_until="commit", timeout=20000)
            page.wait_for_timeout(3000)

            start = time.time()
            while time.time() - start < challenge_wait_seconds:
                cur = page.url or ""

                # Check if DB has registered
                if email_str in self.existing_kilocode_emails():
                    logger.info("Connection confirmed in DB for %s", email_str)
                    page.close()
                    return {
                        "ok": True,
                        "email": email_str,
                        "message": "registered_in_db",
                    }

                # Kilo sign-in page: handle email form backtrack and Google button
                if "kilo.ai/users/sign_in" in cur:
                    back = page.get_by_role(
                        "button",
                        name=re.compile(r"back to sign in options|back", re.IGNORECASE),
                    )
                    if back.count() and page.locator("input[type=email]").count():
                        logger.info("Email form shown — clicking back to options")
                        back.first.click()
                        page.wait_for_timeout(1500)
                        continue
                    g = page.get_by_role(
                        "button", name=re.compile("continue with google", re.IGNORECASE)
                    )
                    if g.count():
                        logger.info("Clicking 'Continue with Google'")
                        g.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Google account chooser / consent
                if "accounts.google.com" in cur:
                    # 1. Password page (session invalid / captcha cleared): auto-fill.
                    pw_input = page.locator(
                        "input[type='password'], input[name='Passwd'], input[name='password']"
                    ).first
                    if pw_input.count():
                        try:
                            if pw_input.is_visible():
                                logger.info("Filling Google password for %s", email_str)
                                pw_input.fill(str(password or ""), timeout=15000)
                                submit_btn = page.get_by_role(
                                    "button",
                                    name=re.compile(
                                        r"next|sign in|log in|continue", re.IGNORECASE
                                    ),
                                )
                                if submit_btn.count():
                                    submit_btn.first.click()
                                page.wait_for_timeout(4000)
                                continue
                        except (OSError, RuntimeError) as exc:
                            logger.debug("Password fill failed: %s", exc)
                    # 2. Account chooser: click the account (prefer data-identifier selector).
                    acct = page.locator(f"[data-identifier='{email_str}']").first
                    if not acct.count():
                        acct = page.get_by_text(email_str, exact=True).first
                    if acct.count():
                        logger.info("Selecting account: %s", email_str)
                        # The chooser card is a role=link container; a transient overlay can
                        # intercept pointer events, so force-click and fall back to the text
                        # locator. A failed click is swallowed so the loop retries next
                        # iteration instead of aborting the whole batch.
                        try:
                            acct.click(timeout=10000, force=True)
                        except (OSError, RuntimeError, TimeoutError, PlaywrightError):
                            try:
                                page.get_by_text(email_str, exact=True).first.click(
                                    timeout=10000, force=True
                                )
                            except (
                                OSError,
                                RuntimeError,
                                TimeoutError,
                                PlaywrightError,
                            ) as exc:
                                logger.debug(
                                    "Account click failed for %s: %s", email_str, exc
                                )
                        page.wait_for_timeout(4000)
                        continue
                    # 3. Consent screen.
                    consent = page.get_by_role(
                        "button",
                        name=re.compile(
                            r"^continue$|^agree|^accept|^allow|^lanjutkan$|^berikutnya$|^setuju$|^izinkan$",
                            re.IGNORECASE,
                        ),
                    )
                    if consent.count():
                        logger.info("Clicking Google consent Continue")
                        consent.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Kilo device-auth approval page
                if "device-auth" in cur and "sign_in" not in cur:
                    auth_btn = page.get_by_role(
                        "button", name=re.compile(r"^authorize$", re.IGNORECASE)
                    )
                    if auth_btn.count():
                        logger.info(
                            "Clicking 'Authorize' button on Kilo Code device page"
                        )
                        auth_btn.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Success indicator on page
                try:
                    body = page.locator("body").inner_text()
                    if re.search(
                        r"(authorized|approved|success|you're all set|check back)",
                        body,
                        re.IGNORECASE,
                    ):
                        logger.info("Device-auth approved on page for %s", email_str)
                        page.close()
                        return {"ok": True, "email": email_str, "message": "approved"}
                except (OSError, RuntimeError) as exc:
                    logger.debug("Failed reading body for success check: %s", exc)

                time.sleep(2)

            page.close()
            logger.warning("Device-auth timed out for %s.", email)
            return {"ok": False, "email": email_str, "message": "timeout"}

        if shared_pw is not None:
            return _drive(shared_pw)
        with sync_playwright() as pw:
            return _drive(pw)

    def existing_kilocode_emails(
        self, storage_db: StorageDbPath | str | None = None
    ) -> set[str]:
        """Return set of emails already connected to kilocode in the local 9router DB."""
        return existing_provider_emails(NINE_ROUTER_KILOCODE_PROVIDER, storage_db)

    @staticmethod
    def normalize_email(account: Any) -> EmailAddress:
        """Extract an email string from either a dict or dataclass credential shape."""
        if isinstance(account, dict):
            raw = str(account.get("username") or account.get("email") or "")
            return EmailAddress(raw) if raw else EmailAddress("")
        raw = str(getattr(account, "email", getattr(account, "username", "")))
        return EmailAddress(raw) if raw else EmailAddress("")

    @staticmethod
    def summarize_connect_results(results: list[dict[str, Any]]) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ok_count = sum(1 for r in results if r.get("ok"))
        return ok_count, len(results)

    def wait_for_kilocode_connection(
        self, email: EmailAddress, timeout: TimeoutSeconds = _DEFAULT_TIMEOUT_SECONDS
    ) -> bool:
        """Poll the 9router DB until ``email`` appears as a kilocode connection."""
        email_str = str(email)
        start = time.time()
        while time.time() - start < timeout:
            time.sleep(5)
            if email_str in self.existing_kilocode_emails():
                logger.info("kilocode connection registered for %s", email_str)
                return True
        logger.warning("Timed out waiting for kilocode connection of %s", email_str)
        return False

    def load_connect_targets(self, csv_path: CsvPath | None = None) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        path = str(csv_path.value) if csv_path is not None else "profile.csv"
        records = load_profile_credentials_from_csv(path)
        out: dict[str, Any] = {}
        for name, record in records.items():
            out[name] = record
        return out


def _find_kilocode_add_button(page: Any) -> Any:
    """Return the standalone "add Add" connection button on the kilocode page.

    The 9router dashboard lists existing kilocode connections with per-row
    Edit/Delete controls plus a single standalone "add Add" button that
    generates a one-time device-auth code. Broad text regexes ("add connection",
    "connect") match the "Test Connection" and "Add Model" buttons instead, so
    this helper locates the button whose visible label is exactly "add Add".
    Returns None when no enabled button with that label is visible.
    """
    for i in range(page.get_by_role("button").count()):
        btn = page.get_by_role("button").nth(i)
        try:
            if not btn.is_visible():
                continue
            if btn.is_disabled():
                continue
        except (OSError, RuntimeError, ValueError, TimeoutError, PlaywrightError):
            continue
        label = btn.inner_text().strip().replace("\n", " ")
        if label.lower() == "add add":
            return btn
    return None
