"""Kilo Code provider connection automation via device-auth + Google OAuth.

This capability drives the ``baa omni kilocode`` flow:
  1. Opens the OmniRoute dashboard → kilocode provider page → clicks Connect
  2. Reads the device-auth URL from the resulting dialog (keeps dialog open!)
  3. Launches Brave with the target profile (CDP) and injects saved Google session cookies
  4. Opens the device-auth URL in Brave
  5. Clicks "Continue with Google" (navigating back from email form if needed)
  6. Handles Google account chooser/consent
  7. Clicks "Authorize" on Kilo Code device approval page
  8. Confirms OmniRoute dashboard registers the new connection in storage.sqlite
"""

from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import subprocess  # nosec B404
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    EmailAddress,
    ProfileName,
    StorageDbPath,
)
from modules.shared.src.omniroute.contract_omniroute_protocol import (
    IKilocodeOmnirouteProtocol,
)

logger = logging.getLogger(__name__)


# ─── Block 1: Module Declaration ──────────────────────────
class KilocodeOmnirouteAutomation(IKilocodeOmnirouteProtocol):
    """Automates device-auth connection flow for Kilo Code provider."""

    BRAVE_BIN = "/opt/brave.com/brave-origin/brave"
    CDP_PORT = 9333

    # ─── Block 2: Module Contract ──────────────────────────
    def open_dashboard_and_get_device_url(
        self,
        base_url: str,
        dash_password: str,
        headless: bool = True,
    ) -> tuple[Any, Any, str]:
        """Login to dashboard, navigate to kilocode, click Connect, return (browser, page, device_url)."""
        from playwright.sync_api import sync_playwright

        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=headless)
        ctx = browser.new_context(accept_downloads=True)
        page = ctx.new_page()

        # Login
        page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        page.locator("input[type=password]").fill(dash_password)
        page.get_by_role("button", name=re.compile(r"continue|sign in|login|submit", re.IGNORECASE)).first.click()
        page.wait_for_url(lambda u: "login" not in u.lower(), timeout=20000)

        # Navigate to kilocode provider
        page.goto(f"{base_url}/dashboard/providers/kilocode", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)

        # Click Connect
        page.get_by_role("button", name=re.compile(r"^connect$", re.IGNORECASE)).click()
        page.wait_for_timeout(1500)

        # Handle consent warning
        consent = page.get_by_role("button", name="I understand, continue")
        if consent.count():
            consent.click()
            page.wait_for_timeout(2000)

        # Read device URL from dialog
        dlg = page.locator("[role=dialog], .modal, .dialog, [class*=modal]").last
        text = dlg.inner_text() if dlg.count() else page.locator("body").inner_text()
        m = re.search(r"https://app\.kilo\.ai/device-auth[^\s]*", text)
        if not m:
            browser.close()
            pw.stop()
            raise RuntimeError(f"Device-auth URL not found in dialog text: {text[:300]}")

        device_url = m.group(0)
        logger.info("Kilo device URL obtained: %s", device_url[:60])
        return browser, page, device_url

    def open_dashboard_and_get_device_url_pw(self, base_url: str, dash_password: str, headless: bool = True):
        """Same as ``open_dashboard_and_get_device_url`` but also returns the playwright instance."""
        from playwright.sync_api import sync_playwright

        if "DISPLAY" not in os.environ:
            os.environ["DISPLAY"] = ":1"

        pw = sync_playwright().start()
        # Dashboard always runs headless=True to avoid needing X display
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(accept_downloads=True)
        page = ctx.new_page()

        page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        page.locator("input[type=password]").fill(dash_password)
        page.get_by_role("button", name=re.compile(r"continue|sign in|login|submit", re.IGNORECASE)).first.click()
        page.wait_for_url(lambda u: "login" not in u.lower(), timeout=20000)
        page.goto(f"{base_url}/dashboard/providers/kilocode", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.get_by_role("button", name=re.compile(r"^connect$", re.IGNORECASE)).click()
        page.wait_for_timeout(1500)
        consent = page.get_by_role("button", name="I understand, continue")
        if consent.count():
            consent.click()
            page.wait_for_timeout(2000)
        dlg = page.locator("[role=dialog], .modal, .dialog, [class*=modal]").last
        text = dlg.inner_text() if dlg.count() else page.locator("body").inner_text()
        m = re.search(r"https://app\.kilo\.ai/device-auth[^\s]*", text)
        if not m:
            self.close_dashboard_session(pw, browser)
            raise RuntimeError(f"Device-auth URL not found in dialog text: {text[:300]}")
        device_url = m.group(0)
        logger.info("Kilo device URL obtained: %s", device_url[:60])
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
                logger.info("Dashboard shows %d connections (target %d).", n, target_count)
                return True
            time.sleep(3)
        logger.warning("Dashboard did not reach %d connections within %ds.", target_count, timeout)
        return False

    def launch_brave_profile(self, profile: ProfileName | str) -> subprocess.Popen[Any]:
        """Launch Brave with the given profile on a CDP debugging port."""
        prof_name = str(profile)
        from modules.shared.src.common.utility_profile_guard import (
            brave_is_running,
            close_running_brave,
        )

        if brave_is_running():
            logger.info("Closing active Brave to acquire CDP lock")
            close_running_brave()

        env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":1")}
        cmd = [
            self.BRAVE_BIN,
            f"--profile-directory={profile}",
            f"--remote-debugging-port={self.CDP_PORT}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--lang=en-US",
            "about:blank",
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env)  # nosec

        for i in range(120):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.CDP_PORT}/json/version", timeout=2):  # nosec B310
                    logger.info("Brave CDP ready on port %d (attempt %d)", self.CDP_PORT, i + 1)
                    return proc
            except (urllib.error.URLError, OSError, TimeoutError):
                pass
        proc.kill()
        raise RuntimeError(f"Brave CDP did not become ready on port {self.CDP_PORT}")

    # ─── Block 3: Module Helpers ──────────────────────────
    def close_brave(self, proc: subprocess.Popen[Any] | None) -> None:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def inject_session_cookies(self, ctx: Any, profile: str) -> int:
        """Inject saved session cookies into the browser context if present."""
        cookie_path = Path(f"/home/raka/.local/share/baa/session/{profile}_cookies.json")
        if not cookie_path.is_file():
            logger.warning("No session cookies file for profile %s", profile)
            return 0
        try:
            with open(cookie_path) as f:
                cookies = json.load(f)
            valid = []
            now_ts = time.time()
            for c in cookies:
                c = dict(c)
                c["session"] = False
                if not isinstance(c.get("expires"), (int, float)) or c.get("expires", 0) <= 0:
                    c["expires"] = now_ts + 365 * 24 * 3600
                if c.get("sameSite") not in ("Strict", "Lax", "None"):
                    c["sameSite"] = "Lax"
                valid.append(c)
            ctx.add_cookies(valid)
            logger.info("Injected %d session cookies for %s", len(valid), profile)
            return len(valid)
        except (OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
            logger.warning("Failed injecting cookies for %s: %s", profile, exc)
            return 0

    def drive_device_auth(
        self,
        device_url: str,
        profile_email: str,
        profile_name: str | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: int = 900,
    ) -> dict[str, Any]:
        """Open device-auth URL in Brave (CDP), click Google, complete chooser/consent."""
        from playwright.sync_api import sync_playwright

        prof_label = profile_name or profile_email.split("@")[0]

        def _drive(pw: Any) -> dict[str, Any]:
            browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{self.CDP_PORT}")
            ctx = browser.contexts[0]
            self.inject_session_cookies(ctx, prof_label)

            page = ctx.new_page()
            page.goto(device_url, wait_until="commit", timeout=20000)
            page.wait_for_timeout(3000)

            start = time.time()
            while time.time() - start < challenge_wait_seconds:
                cur = page.url or ""

                # Check if DB has registered
                if profile_email in self.existing_kilocode_emails():
                    logger.info("Connection confirmed in DB for %s", profile_email)
                    page.close()
                    return {"ok": True, "email": profile_email, "message": "registered_in_db"}

                # Kilo sign-in page: handle email form backtrack and Google button
                if "kilo.ai/users/sign_in" in cur:
                    back = page.get_by_role("button", name=re.compile(r"back to sign in options|back", re.IGNORECASE))
                    if back.count() and page.locator("input[type=email]").count():
                        logger.info("Email form shown — clicking back to options")
                        back.first.click()
                        page.wait_for_timeout(1500)
                        continue
                    g = page.get_by_role("button", name=re.compile("continue with google", re.IGNORECASE))
                    if g.count():
                        logger.info("Clicking 'Continue with Google'")
                        g.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Google account chooser / consent
                if "accounts.google.com" in cur:
                    acc = page.get_by_text(profile_email, exact=False)
                    if acc.count():
                        logger.info("Selecting account: %s", profile_email)
                        acc.first.click()
                        page.wait_for_timeout(3000)
                        continue
                    consent = page.get_by_role(
                        "button",
                        name=re.compile(r"^continue$|^agree|^accept|^allow|^lanjutkan$|^berikutnya$|^setuju$|^izinkan$", re.IGNORECASE),
                    )
                    if consent.count():
                        logger.info("Clicking Google consent Continue")
                        consent.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Kilo device-auth approval page
                if "device-auth" in cur and "sign_in" not in cur:
                    auth_btn = page.get_by_role("button", name=re.compile(r"^authorize$", re.IGNORECASE))
                    if auth_btn.count():
                        logger.info("Clicking 'Authorize' button on Kilo Code device page")
                        auth_btn.first.click()
                        page.wait_for_timeout(3000)
                        continue

                # Success indicator on page
                try:
                    body = page.locator("body").inner_text()
                    if re.search(r"(authorized|approved|success|you're all set|check back)", body, re.IGNORECASE):
                        logger.info("Device-auth approved on page for %s", profile_email)
                        page.close()
                        return {"ok": True, "email": profile_email, "message": "approved"}
                except (OSError, RuntimeError) as exc:
                    logger.debug("Failed reading body for success check: %s", exc)

                time.sleep(2)

            page.close()
            logger.warning("Device-auth timed out for %s.", profile_email)
            return {"ok": False, "email": profile_email, "message": "timeout"}

        if shared_pw is not None:
            return _drive(shared_pw)
        with sync_playwright() as pw:
            return _drive(pw)

    def existing_kilocode_emails(self, storage_db: StorageDbPath | str | None = None) -> set[str]:
        """Return set of emails already connected to kilocode in the local OmniRoute DB."""
        db_path = str(storage_db) if storage_db else "/home/raka/.omniroute/storage.sqlite"
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.execute(
                "SELECT email FROM provider_connections WHERE provider = ?",
                ("kilocode",),
            )
            return {row[0] for row in cur.fetchall() if row[0]}
        except sqlite3.Error as exc:
            logger.warning("Cannot read existing kilocode connections: %s", exc)
            return set()

    @staticmethod
    def normalize_email(account: Any) -> EmailAddress | str:
        """Extract an email string from either a dict or dataclass credential shape."""
        if isinstance(account, dict):
            raw = str(account.get("username") or account.get("email") or "")
            return EmailAddress(raw) if raw else ""
        raw = str(getattr(account, "email", getattr(account, "username", "")))
        return EmailAddress(raw) if raw else ""

    @staticmethod
    def summarize_connect_results(results: list[dict[str, Any]]) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ok_count = sum(1 for r in results if r.get("ok"))
        return ok_count, len(results)
