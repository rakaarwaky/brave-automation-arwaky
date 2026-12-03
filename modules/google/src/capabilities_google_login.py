"""Google Login Automation Capability for Brave Profiles."""

from __future__ import annotations

import asyncio
import csv
import importlib
import time
from collections.abc import Mapping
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

from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_common_totp import generate_totp

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Resolve imports via importlib.
_nr_cred_mod = importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
validate_profile_name = _nr_cred_mod.validate_profile_name
from modules.shared.src.utility_profile_discovery import resolve_profile_dir

from .contract_google_protocol import IGoogleLoginProtocol

GOOGLE_SIGNIN_URL: Final[str] = "https://accounts.google.com"


# ─── Block 1: Module Declaration ─────────────────────────────
class GoogleLoginAutomation(IGoogleLoginProtocol):
    """Capability implementing Google login automation."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    async def login_google(
        self,
        page: Any,
        creds: Mapping[str, str],
        timeout_ms: int = 30000,
    ) -> dict[str, Any]:
        return await login_google(page=page, creds=creds, timeout_ms=timeout_ms)

    def load_profiles_from_csv(
        self,
        csv_path: Path | str,
    ) -> list[dict[str, str]]:
        return load_profiles_from_csv(csv_path)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "GoogleLoginAutomation()"


def load_profiles_from_csv(csv_path: Path | str) -> list[dict[str, str]]:
    """Load and validate profile login credentials from a CSV file."""
    path = Path(csv_path).expanduser()
    if not path.is_file():
        raise ConfigurationError(f"Profile CSV file not found: {path}")

    profiles: list[dict[str, str]] = []
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ConfigurationError(f"Empty or headerless CSV file: {path}")

        field_map = {name.strip().lower(): name for name in reader.fieldnames if name}
        if (
            "profile" not in field_map
            or "username" not in field_map
            or "password" not in field_map
        ):
            raise ConfigurationError(
                f"CSV must contain 'profile', 'username', and 'password' columns: {path}"
            )

        prof_col = field_map["profile"]
        user_col = field_map["username"]
        pass_col = field_map["password"]
        no_col = field_map.get("no")
        totp_col = (
            field_map.get("totp")
            or field_map.get("2fa")
            or field_map.get("totp_secret")
            or field_map.get("otp")
        )

        for row_idx, row in enumerate(reader, start=2):
            raw_prof = (row.get(prof_col) or "").strip()
            username = (row.get(user_col) or "").strip()
            password = row.get(pass_col) or ""

            if not raw_prof and not username:
                continue

            if not raw_prof or not username or not password:
                logger.warning(
                    "Skipping row with missing required fields in CSV",
                    file=str(path),
                    line=row_idx,
                    profile=raw_prof,
                )
                continue

            safe_prof = validate_profile_name(raw_prof)
            entry = {
                "profile": safe_prof,
                "username": username,
                "password": password,
            }
            if no_col and row.get(no_col):
                entry["no"] = row[no_col].strip()
            if totp_col and (row.get(totp_col) or "").strip():
                entry["totp_secret"] = (row.get(totp_col) or "").strip()
            profiles.append(entry)

    return profiles


async def login_google(
    page: Page,
    creds: Mapping[str, str],
    timeout_ms: int = 30000,
) -> dict[str, Any]:
    """Execute Google sign-in workflow on a Playwright Page instance.

    Wraps the underlying flow so that a browser/page closing mid-flow
    (Playwright ``TargetClosedError`` / ``Error`` about a closed target) is
    reported as a clear, structured failure instead of a raw traceback that
    leaves the caller guessing whether the browser or the login failed.
    """
    try:
        return await _login_google_impl(page, creds, timeout_ms)
    except (PlaywrightError, PlaywrightTimeoutError, RuntimeError) as exc:
        msg = str(exc)
        # Playwright raises these when the page/browser is closed underneath us
        # (e.g. Brave exited on its own during a challenge, or the CDP session
        # dropped). Translate into a domain outcome the orchestrator can report.
        lowered = msg.lower()
        if "target" in lowered and "closed" in lowered:
            logger.warning(
                "Browser/page closed during Google login",
                username=creds.get("username", ""),
            )
            return {
                "status": "browser_closed",
                "message": (
                    "Browser closed during login (target/page no longer "
                    "available). The browser may have exited on its own or "
                    "the CDP session dropped; retry the profile."
                ),
            }
        logger.error(
            "Google login failed unexpectedly",
            username=creds.get("username", ""),
            error=msg,
        )
        return {
            "status": "failed",
            "message": f"Login flow error: {msg}",
        }


async def _login_google_impl(
    page: Page,
    creds: Mapping[str, str],
    timeout_ms: int = 30000,
) -> dict[str, Any]:
    """Execute Google sign-in workflow on a Playwright Page instance."""
    username = creds["username"]
    password = creds["password"]

    logger.info("Starting Google login automation", username=username)

    await page.goto(
        GOOGLE_SIGNIN_URL, wait_until="domcontentloaded", timeout=timeout_ms
    )
    await page.wait_for_timeout(2000)

    current_url = page.url
    if "myaccount.google.com" in current_url:
        logger.info("Already authenticated to Google", username=username)
        return {
            "status": "already_logged_in",
            "message": "Account is already logged in.",
        }

    email_selector = "input[type='email'], #identifierId, input[name='identifier']"
    email_input_probe = await page.query_selector(email_selector)

    signed_in_selector = (
        "a[href*='SignOutOptions'], "
        "a[aria-label*='Google Account: '], "
        "a[aria-label*='Akun Google: '], "
        "a[aria-label*='Google Account ('], "
        "a[aria-label*='Akun Google (']"
    )
    if not email_input_probe and await page.query_selector(signed_in_selector):
        logger.info("Detected active Google session", username=username)
        return {
            "status": "already_logged_in",
            "message": "Account is already logged in.",
        }

    account_item = await page.query_selector(f"div[data-identifier='{username}']")
    if not account_item:
        account_item = await page.query_selector(f"li:has-text('{username}')")

    if account_item:
        logger.info("Found account in account chooser; clicking", username=username)
        await account_item.click()
        await page.wait_for_timeout(2000)
    else:
        use_another = await page.query_selector(
            "div:has-text('Use another account'), div:has-text('Gunakan akun lain')"
        )
        if use_another:
            await use_another.click()
            await page.wait_for_timeout(2000)

    email_selector = "input[type='email'], #identifierId, input[name='identifier']"
    try:
        email_input = await page.wait_for_selector(email_selector, timeout=8000)
    except PlaywrightTimeoutError:
        email_input = None

    if email_input:
        logger.info("Filling Google username/email", username=username)
        await email_input.fill("")
        await email_input.type(username, delay=30)
        await page.wait_for_timeout(500)

        next_button = await page.query_selector(
            "#identifierNext button, button#identifierNext, button:has-text('Next'), button:has-text('Berikutnya')"
        )
        if next_button:
            await next_button.click()
        else:
            await email_input.press("Enter")

        await page.wait_for_timeout(2500)

    password_selector = (  # nosec B105
        "input[type='password'], input[name='Passwd'], input[name='password']"
    )
    try:
        pass_input = await page.wait_for_selector(password_selector, timeout=8000)
    except PlaywrightTimeoutError:
        pass_input = None

    if not pass_input:
        # No password field means Google presented a verification challenge or
        # error instead of the password prompt. Wait for it to clear.
        logger.info(
            "Password input not immediately visible; waiting up to 45s for CAPTCHA or prompt resolution...",
            username=username,
        )
        error_el = await page.query_selector("div[aria-live='assertive'], div.o6cuAn")
        if error_el:
            err_text = (await error_el.text_content() or "").strip()
            if err_text:
                logger.warning(
                    "Google account error detected", error=err_text, username=username
                )
                logger.info(
                    ">>> Menunggu 60 detik untuk selesaikan CAPTCHA/verifikasi di layar. <<<"
                )
                for _ in range(30):
                    await page.wait_for_timeout(2000)
                    new_error = await page.query_selector(
                        "div[aria-live='assertive'], div.o6cuAn"
                    )
                    new_text = (
                        (await new_error.text_content() or "").strip()
                        if new_error
                        else ""
                    )
                    if not new_text or new_text != err_text:
                        logger.info("CAPTCHA/verifikasi selesai, melanjutkan login...")
                        break

        for _ in range(22):
            await page.wait_for_timeout(2000)
            pass_input = await page.query_selector(password_selector)
            if pass_input:
                break

    if pass_input:
        logger.info("Filling Google password", username=username)
        # Re-query for a fresh, attached handle: Google may re-render the
        # password field after a CAPTCHA/verification wait, detaching the
        # previously queried element handle from the DOM.
        fresh_pass = await page.wait_for_selector(password_selector, timeout=8000)
        if fresh_pass:
            await fresh_pass.fill("")
            await fresh_pass.type(password, delay=30)
            await page.wait_for_timeout(500)

            next_button = await page.query_selector(
                "#passwordNext button, button#passwordNext, button:has-text('Next'), button:has-text('Berikutnya')"
            )
            if next_button:
                await next_button.click()
            else:
                await fresh_pass.press("Enter")

            await page.wait_for_timeout(4000)
    else:
        content = await page.content()
        if any(
            w in content
            for w in (
                "2-Step Verification",
                "Verifikasi 2 Langkah",
                "Verify it's you",
                "Konfirmasi bahwa ini memang Anda",
                "This browser or app may not be secure",
                "Couldn't sign you in",
            )
        ):
            logger.info(
                ">>> Browser tetap terbuka. Silakan selesaikan CAPTCHA/verifikasi di layar. <<<"
            )
            await page.wait_for_timeout(120000)
            return {
                "status": "challenge_required",
                "message": "Security verification challenge required before password.",
            }

    for _ in range(6):
        curr_url = page.url
        if "myaccount.google.com" in curr_url or (
            "accounts.google.com" not in curr_url and "google.com" in curr_url
        ):
            logger.info("Google login successful", username=username)
            return {
                "status": "success",
                "message": "Successfully authenticated to Google Account.",
            }

        try:
            body_text = await page.inner_text("body")
        except (PlaywrightError, PlaywrightTimeoutError, RuntimeError, AttributeError):
            body_text = ""

        if "Wrong password" in body_text or "Sandi salah" in body_text:
            logger.error("Incorrect password for Google account", username=username)
            return {
                "status": "failed",
                "message": "Incorrect password.",
            }

        is_challenge_or_error = any(
            phrase in body_text
            for phrase in (
                "2-Step Verification",
                "Verifikasi 2 Langkah",
                "Check your phone",
                "Buka aplikasi",
                "Security key",
                "Kunci keamanan",
                "Enter code",
                "Masukkan kode",
                "Verify it's you",
                "Konfirmasi bahwa ini memang Anda",
            )
        )

        # Optional post-login pages (e.g. home address / phone number) are skippable:
        # they keep the URL on accounts.google.com without any error or challenge
        # phrase. Treat them as logged-in rather than stuck or failed.
        if "accounts.google.com" in curr_url and not is_challenge_or_error:
            logger.info(
                "Google login successful (optional post-login page skipped)",
                username=username,
            )
            return {
                "status": "success",
                "message": "Successfully authenticated to Google Account.",
            }

        if is_challenge_or_error:
            totp_secret = creds.get("totp_secret")
            if totp_secret:
                logger.info(
                    "2FA detected; attempting RFC 6238 TOTP automation",
                    username=username,
                )
                totp_selector = (
                    "input[name='totpPin'], #totpPin, input[type='tel'], "
                    "input[name='idvPin'], input[id='idvPin'], input[name='Pin']"
                )
                totp_input = await page.query_selector(totp_selector)
                if not totp_input:
                    auth_opt = await page.query_selector(
                        "div:has-text('Google Authenticator'), "
                        "div:has-text('Authenticator app'), "
                        "div:has-text('Aplikasi pengautentikasi')"
                    )
                    if auth_opt:
                        await auth_opt.click()
                        await page.wait_for_timeout(1500)
                        totp_input = await page.query_selector(totp_selector)

                if totp_input:
                    token = generate_totp(totp_secret)
                    logger.info("Submitting 6-digit TOTP token", username=username)
                    await totp_input.fill("")
                    await totp_input.type(token, delay=30)
                    await page.wait_for_timeout(500)

                    next_btn = await page.query_selector(
                        "#totpNext button, button#totpNext, button:has-text('Next'), button:has-text('Berikutnya')"
                    )
                    if next_btn:
                        await next_btn.click()
                    else:
                        await totp_input.press("Enter")

                    await page.wait_for_timeout(4000)
                    if "myaccount.google.com" in page.url or (
                        "accounts.google.com" not in page.url
                        and "google.com" in page.url
                    ):
                        logger.info(
                            "Google 2FA authentication succeeded via TOTP",
                            username=username,
                        )
                        return {
                            "status": "success",
                            "message": "Successfully authenticated to Google Account using 2FA/TOTP.",
                        }

            # Allow user time to tap Yes on phone or resolve interactive prompt
            logger.info(
                "Phone prompt / 2FA challenge active. Waiting up to 45s for phone approval or challenge completion...",
                username=username,
            )
            for _ in range(22):
                await page.wait_for_timeout(2000)
                curr_url = page.url
                if "myaccount.google.com" in curr_url or (
                    "accounts.google.com" not in curr_url and "google.com" in curr_url
                ):
                    logger.info(
                        "Google 2FA / challenge approved successfully",
                        username=username,
                    )
                    return {
                        "status": "success",
                        "message": "Successfully authenticated to Google Account after verification.",
                    }

            logger.warning("2FA or security challenge required", username=username)
            return {
                "status": "challenge_required",
                "message": "2FA or verification prompt required.",
            }

        await page.wait_for_timeout(1500)

    if "myaccount.google.com" in page.url:
        return {
            "status": "success",
            "message": "Successfully authenticated to Google Account.",
        }

    return {
        "status": "challenge_required" if "challenge" in page.url else "failed",
        "message": f"Login navigation ended at URL: {page.url}",
    }


async def login_profile_async(
    profile_name: str,
    username: str,
    password: str,
    headless: bool = False,
    timeout_ms: int = 30000,
    user_data_dir: Path | None = None,
    totp_secret: str | None = None,
    session_dir: Path | None = None,
    persist_session: bool = True,
) -> dict[str, Any]:
    """Launch Brave for a single profile, execute Google sign-in, and close cleanly."""
    prof_dir = resolve_profile_dir(profile_name, user_data_dir=user_data_dir)
    logger.info(
        "Connecting to Brave for profile login",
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
            if persist_session:
                await session_mod.load_session_cookies(
                    page, profile_name, session_dir=session_dir
                )

            creds_map: dict[str, str] = {"username": username, "password": password}
            if totp_secret:
                creds_map["totp_secret"] = totp_secret

            result = await login_google(
                page=page,
                creds=creds_map,
                timeout_ms=timeout_ms,
            )
            result["profile"] = profile_name
            result["dir_name"] = prof_dir
            result["username"] = username

            if persist_session and result.get("status") in (
                "success",
                "already_logged_in",
            ):
                await session_mod.save_session_cookies(
                    page, profile_name, session_dir=session_dir
                )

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
            "Error during profile Google login", profile=profile_name, error=str(exc)
        )
        return {
            "profile": profile_name,
            "dir_name": prof_dir,
            "username": username,
            "status": "failed",
            "message": str(exc),
        }
    finally:
        bpm.stop()


def login_profile(
    profile_name: str,
    username: str,
    password: str,
    headless: bool = False,
    timeout_ms: int = 30000,
    user_data_dir: Path | None = None,
    totp_secret: str | None = None,
    session_dir: Path | None = None,
    persist_session: bool = True,
) -> dict[str, Any]:
    """Synchronous entry point for single profile Google login."""
    coro = login_profile_async(
        profile_name=profile_name,
        username=username,
        password=password,
        headless=headless,
        timeout_ms=timeout_ms,
        user_data_dir=user_data_dir,
        totp_secret=totp_secret,
        session_dir=session_dir,
        persist_session=persist_session,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def login_all_profiles_from_csv(
    csv_path: Path | str = "profile.csv",
    profile_filter: list[str] | None = None,
    headless: bool = False,
    timeout_ms: int = 30000,
    delay_between: float = 2.0,
    user_data_dir: Path | None = None,
    session_dir: Path | None = None,
    persist_session: bool = True,
) -> list[dict[str, Any]]:
    """Read profiles from CSV and automate Google login for each profile."""
    profiles = load_profiles_from_csv(csv_path)
    if not profiles:
        logger.info("No profiles found in CSV", path=str(csv_path))
        return []

    if profile_filter:
        allowed = {p.strip().lower() for p in profile_filter}
        profiles = [p for p in profiles if p["profile"].lower() in allowed]

    outcomes: list[dict[str, Any]] = []
    total = len(profiles)

    logger.info("Starting Google login automation", count=total)

    for idx, p in enumerate(profiles, start=1):
        prof = p["profile"]
        user = p["username"]
        pwd = p["password"]
        totp = p.get("totp_secret")

        logger.info(
            "Processing profile",
            progress=f"[{idx}/{total}]",
            profile=prof,
            username=user,
        )
        outcome = login_profile(
            profile_name=prof,
            username=user,
            password=pwd,
            headless=headless,
            timeout_ms=timeout_ms,
            user_data_dir=user_data_dir,
            totp_secret=totp,
            session_dir=session_dir,
            persist_session=persist_session,
        )
        outcomes.append(outcome)

        status = outcome.get("status", "unknown")
        msg = outcome.get("message", "")
        logger.info(
            "Result for profile",
            progress=f"[{idx}/{total}]",
            profile=prof,
            status=status,
            message=msg,
        )

        if idx < total and delay_between > 0:
            time.sleep(delay_between)

    return outcomes
