"""Cline provider connection automation via device-auth + Google OAuth.

This capability drives the ``baa omni cline`` flow:
  1. Opens the OmniRoute dashboard → cline provider page → clicks Connect
  2. Reads the authorization URL from the dialog (with consent "I understand, continue")
  3. Launches Brave with the target profile (CDP) and injects saved Google session cookies
  4. Opens the authorization URL in Brave
  5. Clicks "Continue with Google" (navigating back from email form if needed)
  6. Handles Google account chooser/consent (English & Indonesian)
  7. Captures the callback URL from the redirected page
  8. Pastes the callback URL into the dashboard dialog → confirms registration in storage.sqlite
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

logger = logging.getLogger(__name__)

BRAVE_BIN = "/opt/brave.com/brave-origin/brave"
CDP_PORT = 9333


class ClineOmnirouteAutomation:
    """Automates authorization flow for Cline provider."""

    # ── dashboard helpers (sync playwright) ─────────────────────

    def open_dashboard_and_get_auth_url(
        self,
        base_url: str,
        dash_password: str,
        headless: bool = True,
    ) -> tuple[Any, Any, Any, str]:
        """Login to dashboard, navigate to cline, click Connect, return (browser, page, pw, auth_url)."""
        from playwright.sync_api import sync_playwright

        if "DISPLAY" not in os.environ:
            os.environ["DISPLAY"] = ":1"

        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(accept_downloads=True)
        page = ctx.new_page()

        # Login
        page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        page.locator("input[type=password]").fill(dash_password)
        page.get_by_role("button", name=re.compile(r"continue|sign in|login|submit", re.IGNORECASE)).first.click()
        page.wait_for_url(lambda u: "login" not in u.lower(), timeout=20000)

        # Navigate to cline provider
        page.goto(f"{base_url}/dashboard/providers/cline", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)

        # Click Connect
        page.get_by_role("button", name=re.compile(r"^connect$", re.IGNORECASE)).first.click()
        page.wait_for_timeout(1500)

        # Handle consent warning
        consent = page.get_by_role("button", name="I understand, continue")
        if consent.count():
            consent.click()
            page.wait_for_timeout(2000)

        # Read auth URL from dialog input
        dlg = page.locator("[role=dialog], .modal, .dialog, [class*=modal]").last
        inputs = dlg.locator("input")
        auth_url = ""
        if inputs.count():
            for i in range(inputs.count()):
                v = inputs.nth(i).get_attribute("value")
                if v and "auth" in v and "cline" in v:
                    auth_url = v
                    break
        if not auth_url:
            text = dlg.inner_text() if dlg.count() else page.locator("body").inner_text()
            m = re.search(r"https://api\.cline\.bot/[^\s]*", text)
            if m:
                auth_url = m.group(0)
        if not auth_url:
            browser.close()
            pw.stop()
            raise RuntimeError("Cline auth URL not found in dialog")

        logger.info("Cline auth URL obtained: %s", auth_url[:80])
        return pw, browser, page, auth_url

    def dashboard_submit_callback(self, browser: Any, callback_url: str) -> dict[str, Any]:
        """Submit the callback URL to the Cline dashboard dialog to complete connection."""
        try:
            page = browser.contexts[0].new_page()
            page.goto("http://127.0.0.1:7777/dashboard/providers/cline", wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            # Click Connect and consent
            page.get_by_role("button", name=re.compile(r"^connect$", re.IGNORECASE)).first.click()
            page.wait_for_timeout(1500)
            consent = page.get_by_role("button", name="I understand, continue")
            if consent.count():
                consent.click()
                page.wait_for_timeout(2000)
            dlg = page.locator("[role=dialog], .modal, .dialog, [class*=modal]").last
            if dlg.count():
                inputs = dlg.locator("input")
                if inputs.count() >= 2:
                    inputs.nth(1).fill(callback_url)
                elif inputs.count() == 1:
                    inputs.first.fill(callback_url)
            page.get_by_role("button", name=re.compile(r"^connect$", re.IGNORECASE)).first.click()
            page.wait_for_timeout(3000)
            logger.info("Submitted callback URL to Cline dashboard")
            return {"ok": True}
        except (OSError, RuntimeError, ValueError) as exc:
            logger.warning("Failed to submit callback to dashboard: %s", exc)
            return {"ok": False, "error": str(exc)}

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

    # ── Brave CDP launch ────────────────────────────────────────

    def launch_brave_profile(self, profile: str) -> subprocess.Popen[Any]:
        """Launch Brave with the given profile on a CDP debugging port."""
        from modules.shared.src.common.utility_profile_guard import (
            brave_is_running,
            close_running_brave,
        )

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
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env)  # nosec

        for i in range(120):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2):  # nosec B310
                    logger.info("Brave CDP ready on port %d (attempt %d)", CDP_PORT, i + 1)
                    return proc
            except (urllib.error.URLError, OSError, TimeoutError):
                pass
        proc.kill()
        raise RuntimeError(f"Brave CDP did not become ready on port {CDP_PORT}")

    def close_brave(self, proc: subprocess.Popen[Any] | None) -> None:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    # ── Cookie injection helper ──────────────────────────────────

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

    # ── Cline OAuth flow (sync playwright over CDP) ─────────────

    def drive_cline_auth(
        self,
        auth_url: str,
        profile_email: str,
        profile_name: str | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: int = 900,
    ) -> dict[str, Any]:
        """Open Cline auth URL in Brave (CDP), click Google, complete chooser/consent.

        Cline uses AuthKit (authkit.cline.bot) which has:
        - "Continue with Google" as a <a> link (not button)
        - Google account chooser (may be in Indonesian)
        - After Google login, redirects to api.cline.bot/api/v1/auth/callback
        - Then redirects to localhost:7777/callback?code=...&state=...

        Returns dict with 'ok' and 'callback_url' (or error info).
        """
        from playwright.sync_api import sync_playwright

        prof_label = profile_name or profile_email.split("@")[0]
        callback_url = ""

        def _drive(pw: Any) -> dict[str, Any]:
            nonlocal callback_url
            browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP_PORT}")
            ctx = browser.contexts[0]
            self.inject_session_cookies(ctx, prof_label)

            page = ctx.new_page()
            page.goto(auth_url, wait_until="commit", timeout=20000)
            page.wait_for_timeout(4000)

            start = time.time()
            while time.time() - start < challenge_wait_seconds:
                cur = page.url or ""

                # Capture callback URL when redirected to localhost callback
                if "localhost:7777/callback" in cur or ("code=" in cur and "localhost" in cur):
                    callback_url = cur
                    logger.info("Captured Cline callback URL: %s", callback_url[:120])
                    page.close()
                    return {"ok": True, "email": profile_email, "message": "callback_captured", "callback_url": callback_url}

                # AuthKit sign-in page (authkit.cline.bot)
                if "authkit.cline.bot" in cur:
                    # "Continue with Google" is a link, not a button
                    google_lnk = page.get_by_role("link", name=re.compile(r"continue with google", re.IGNORECASE))
                    if google_lnk.count():
                        logger.info("Clicking 'Continue with Google' link on AuthKit page")
                        google_lnk.first.click()
                        page.wait_for_timeout(5000)
                        continue
                    # Fallback: check for any sign-in/continue button
                    cont_btn = page.get_by_role("button", name=re.compile(r"continue|authorize|allow|sign in|connect", re.IGNORECASE))
                    if cont_btn.count():
                        logger.info("Clicking continue/authorize button on Cline page")
                        cont_btn.first.click()
                        page.wait_for_timeout(3000)
                        continue
                    logger.debug("Waiting on AuthKit page...")
                    page.wait_for_timeout(1000)
                    continue

                # Google account chooser / consent / challenge
                if "accounts.google.com" in cur:
                    # Account chooser: click the email link
                    acc = page.get_by_text(profile_email, exact=False)
                    if acc.count():
                        logger.info("Selecting account: %s", profile_email)
                        acc.first.click()
                        page.wait_for_timeout(4000)
                        continue
                    # Consent page: click Continue/Allow/Lanjutkan
                    consent = page.get_by_role(
                        "button",
                        name=re.compile(r"^continue$|^agree|^accept|^allow|^lanjutkan$|^berikutnya$|^setuju$|^izinkan$", re.IGNORECASE),
                    )
                    if consent.count():
                        logger.info("Clicking Google consent Continue")
                        consent.first.click()
                        page.wait_for_timeout(4000)
                        continue
                    # Email input form
                    email_in = page.locator('input[type="email"]')
                    if email_in.count() and email_in.first.is_visible():
                        logger.info("Filling Google email form: %s", profile_email)
                        email_in.first.fill(profile_email)
                        email_in.first.press("Enter")
                        page.wait_for_timeout(3000)
                        continue
                    # Password field or security challenge: wait for manual
                    pw_field = page.locator('input[type="password"]')
                    body = page.locator("body").inner_text()
                    if pw_field.count() or re.search(r"password|kata sandi|verifikasi|verify|challenge|reCAPTCHA|recaptcha", body, re.IGNORECASE):
                        logger.info("Waiting for manual Google verification (challenge/password)")
                        deadline = time.time() + challenge_wait_seconds
                        while time.time() < deadline:
                            cur2 = page.url or ""
                            if "localhost:7777/callback" in cur2 or ("code=" in cur2 and "localhost" in cur2):
                                callback_url = cur2
                                logger.info("Callback captured after manual verification: %s", callback_url[:120])
                                page.close()
                                return {"ok": True, "email": profile_email, "message": "callback_captured", "callback_url": callback_url}
                            page.wait_for_timeout(1000)
                        return {"ok": False, "email": profile_email, "message": "challenge_timeout"}
                    logger.debug("Google page state unclear, waiting...")
                    page.wait_for_timeout(1000)
                    continue

                # api.cline.bot callback page - wait for redirect to localhost
                if "api.cline.bot" in cur:
                    logger.info("On Cline API callback page: %s", cur[:100])
                    page.wait_for_timeout(2000)
                    cur2 = page.url or ""
                    if "localhost:7777/callback" in cur2 or ("code=" in cur2 and "localhost" in cur2):
                        callback_url = cur2
                        logger.info("Captured Cline callback URL after API redirect: %s", callback_url[:120])
                        page.close()
                        return {"ok": True, "email": profile_email, "message": "callback_captured", "callback_url": callback_url}
                    continue

                # Unknown page - wait
                logger.debug("Waiting on unknown page: %s", cur[:120])
                page.wait_for_timeout(1000)

            page.close()
            logger.warning("Cline auth timed out for %s.", profile_email)
            return {"ok": False, "email": profile_email, "message": "timeout"}

        if shared_pw is not None:
            return _drive(shared_pw)
        with sync_playwright() as pw:
            return _drive(pw)

    # ── DB query ────────────────────────────────────────────────

    def existing_cline_emails(self, storage_db: str | None = None) -> set[str]:
        """Return set of emails already connected to cline in the local OmniRoute DB."""
        db_path = storage_db or "/home/raka/.omniroute/storage.sqlite"
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.execute(
                "SELECT email FROM provider_connections WHERE provider = ?",
                ("cline",),
            )
            return {row[0] for row in cur.fetchall() if row[0]}
        except sqlite3.Error as exc:
            logger.warning("Cannot read existing cline connections: %s", exc)
            return set()