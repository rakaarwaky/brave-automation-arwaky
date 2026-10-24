"""
Unit tests for Google login and logout automation workflows.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from modules.google import (
    GOOGLE_SIGNOUT_URL,
    clear_session_cookies,
    list_saved_sessions,
    load_profiles_from_csv,
    load_session_cookies,
    login_google,
    logout_google,
    resolve_profile_dir,
    save_session_cookies,
)
from modules.shared import ConfigurationError


class TestLoadProfilesFromCsv:
    """Tests for CSV profile credential loading."""

    def test_load_real_profile_csv(self) -> None:
        csv_file = Path("profile.csv")
        if not csv_file.is_file():
            pytest.skip("profile.csv not found in root")

        profiles = load_profiles_from_csv(csv_file)
        assert len(profiles) >= 1
        assert "profile" in profiles[0]
        assert "username" in profiles[0]
        assert "password" in profiles[0]
        assert len(profiles[0]["password"]) > 0

    def test_load_custom_csv(self, tmp_path: Path) -> None:
        custom_csv = tmp_path / "test_profiles.csv"
        custom_csv.write_text(
            "no,profile,username,password\n"
            "1,test1,test1@gmail.com,pass1\n"
            "2,test2,test2@gmail.com,pass2\n",
            encoding="utf-8",
        )
        profiles = load_profiles_from_csv(custom_csv)
        assert len(profiles) == 2
        assert profiles[0]["profile"] == "test1"
        assert profiles[1]["profile"] == "test2"

    def test_load_custom_csv_with_totp(self, tmp_path: Path) -> None:
        custom_csv = tmp_path / "totp_profiles.csv"
        custom_csv.write_text(
            "no,profile,username,password,totp\n"
            "1,test1,test1@gmail.com,pass1,JBSWY3DPEHPK3PXP\n",
            encoding="utf-8",
        )
        profiles = load_profiles_from_csv(custom_csv)
        assert len(profiles) == 1
        assert profiles[0]["profile"] == "test1"
        assert profiles[0]["totp_secret"] == "JBSWY3DPEHPK3PXP"

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        missing = tmp_path / "nonexistent.csv"
        with pytest.raises(ConfigurationError, match="Profile CSV file not found"):
            load_profiles_from_csv(missing)

    def test_missing_columns_raises(self, tmp_path: Path) -> None:
        bad_csv = tmp_path / "bad.csv"
        bad_csv.write_text("no,username,other\n1,user,data\n", encoding="utf-8")
        with pytest.raises(ConfigurationError, match="CSV must contain 'profile', 'username', and 'password'"):
            load_profiles_from_csv(bad_csv)


class TestResolveProfileDir:
    """Tests for resolving profile display names to directory names."""

    def test_resolve_exact_and_display_name(self) -> None:
        fake_info = {
            "Default": {"name": "arwaky90"},
            "Profile 1": {"name": "arwaky1005"},
            "arwaky001": {"name": "arwaky001"},
        }
        with patch("modules.shared.src.utility_profile_discovery.discover_profiles", return_value=fake_info):
            # Exact match
            assert resolve_profile_dir("arwaky001") == "arwaky001"
            # Display name match
            assert resolve_profile_dir("arwaky90") == "Default"
            assert resolve_profile_dir("ARWAKY90") == "Default"
            assert resolve_profile_dir("arwaky1005") == "Profile 1"
            # Unknown fallback
            assert resolve_profile_dir("unknown_profile") == "unknown_profile"


class TestLoginGoogle:
    """Tests for login_google workflow with mocked Playwright Page."""

    def test_already_logged_in_by_url(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            mock_page.url = "https://myaccount.google.com/intro"
            mock_page.query_selector.return_value = None

            res = await login_google(
                mock_page,
                {"username": "test@gmail.com", "password": "pass"},
            )
            assert res["status"] == "already_logged_in"

        asyncio.run(run())

    def test_login_success_flow(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            mock_page.url = "https://accounts.google.com/signin/v2"

            mock_email = AsyncMock()
            mock_pass = AsyncMock()
            mock_button = AsyncMock()

            async def wait_selector_side_effect(selector: str, timeout: int = 0):
                if "email" in selector or "identifier" in selector:
                    return mock_email
                if "password" in selector or "Passwd" in selector:
                    return mock_pass
                return None

            async def query_selector_side_effect(selector: str):
                if "SignOutOptions" in selector or "Google Account" in selector or "gb_k" in selector:
                    return None
                if "identifierNext" in selector or "passwordNext" in selector or "Next" in selector:
                    return mock_button
                return None

            mock_page.wait_for_selector.side_effect = wait_selector_side_effect
            mock_page.query_selector.side_effect = query_selector_side_effect
            mock_page.inner_text.return_value = "Welcome to Google"

            call_count = 0

            def url_property():
                nonlocal call_count
                call_count += 1
                if call_count > 3:
                    return "https://myaccount.google.com"
                return "https://accounts.google.com/signin"

            type(mock_page).url = property(lambda self: url_property())

            res = await login_google(
                mock_page,
                {"username": "test@gmail.com", "password": "pass"},
            )
            assert res["status"] == "success"
            assert mock_email.fill.called or mock_email.type.called
            assert mock_pass.fill.called or mock_pass.type.called

        asyncio.run(run())

    def test_login_2fa_challenge(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            mock_page.url = "https://accounts.google.com/signin/challenge"

            mock_email = AsyncMock()
            mock_pass = AsyncMock()

            async def wait_selector_side_effect(selector: str, timeout: int = 0):
                if "email" in selector or "identifier" in selector:
                    return mock_email
                if "password" in selector or "Passwd" in selector:
                    return mock_pass
                return None

            mock_page.wait_for_selector.side_effect = wait_selector_side_effect
            mock_page.query_selector.return_value = None
            mock_page.inner_text.return_value = "2-Step Verification required. Check your phone."

            res = await login_google(
                mock_page,
                {"username": "test@gmail.com", "password": "pass"},
            )
            assert res["status"] == "challenge_required"

        asyncio.run(run())

    def test_login_wrong_password(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            mock_page.url = "https://accounts.google.com/signin/v2/challenge/pwd"

            mock_email = AsyncMock()
            mock_pass = AsyncMock()

            async def wait_selector_side_effect(selector: str, timeout: int = 0):
                if "email" in selector or "identifier" in selector:
                    return mock_email
                if "password" in selector or "Passwd" in selector:
                    return mock_pass
                return None

            mock_page.wait_for_selector.side_effect = wait_selector_side_effect
            mock_page.query_selector.return_value = None
            mock_page.inner_text.return_value = "Wrong password. Try again or click Forgot password."

            res = await login_google(
                mock_page,
                {"username": "test@gmail.com", "password": "pass"},
            )
            assert res["status"] == "failed"
            assert "Incorrect password" in res["message"]

        asyncio.run(run())


class TestLogoutGoogle:
    """Tests for logout_google workflow."""

    def test_logout_success(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            res = await logout_google(mock_page)
            assert res["status"] == "success"
            mock_page.goto.assert_called_once_with(
                GOOGLE_SIGNOUT_URL, wait_until="domcontentloaded", timeout=20000
            )

        asyncio.run(run())


class TestLoginGoogleWithTotp:
    """Tests for 2FA TOTP automation in login_google."""

    def test_login_2fa_with_totp_secret_success(self) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            mock_page.url = "https://accounts.google.com/signin/challenge"

            mock_email = AsyncMock()
            mock_pass = AsyncMock()
            mock_totp_input = AsyncMock()
            mock_button = AsyncMock()

            async def wait_selector_side_effect(selector: str, timeout: int = 0):
                if "email" in selector or "identifier" in selector:
                    return mock_email
                if "password" in selector or "Passwd" in selector:
                    return mock_pass
                return None

            async def query_selector_side_effect(selector: str):
                if "totpPin" in selector or "tel" in selector or "idvPin" in selector:
                    return mock_totp_input
                if "totpNext" in selector:
                    return mock_button
                return None

            mock_page.wait_for_selector.side_effect = wait_selector_side_effect
            mock_page.query_selector.side_effect = query_selector_side_effect
            mock_page.inner_text.return_value = "2-Step Verification. Enter the 6-digit code."

            call_count = 0

            def url_property():
                nonlocal call_count
                call_count += 1
                if call_count > 2:
                    return "https://myaccount.google.com"
                return "https://accounts.google.com/signin/challenge"

            type(mock_page).url = property(lambda self: url_property())

            res = await login_google(
                mock_page,
                {
                    "username": "test@gmail.com",
                    "password": "pass",
                    "totp_secret": "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
                },
            )
            assert res["status"] == "success"
            assert "2FA/TOTP" in res["message"]
            assert mock_totp_input.type.called

        asyncio.run(run())


class TestSessionCookiePersistence:
    """Tests for saving, restoring, and clearing session cookies."""

    def test_save_and_load_session_cookies(self, tmp_path: Path) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            fake_cookies = [
                {"name": "SID", "value": "xyz123", "domain": ".google.com", "path": "/"},
                {"name": "HSID", "value": "abc456", "domain": ".google.com", "path": "/"},
            ]
            mock_page.context.cookies.return_value = fake_cookies

            # 1. Save cookies
            saved_file = await save_session_cookies(
                page=mock_page,
                profile_name="test_prof",
                session_dir=tmp_path,
            )
            assert saved_file is not None
            assert saved_file.is_file()
            assert (saved_file.stat().st_mode & 0o777) == 0o600

            # 2. Load cookies into new page mock
            load_page = AsyncMock()
            loaded = await load_session_cookies(
                page=load_page,
                profile_name="test_prof",
                session_dir=tmp_path,
            )
            assert loaded is True
            load_page.context.add_cookies.assert_called_once()
            called_cookies = load_page.context.add_cookies.call_args[0][0]
            assert len(called_cookies) == 2
            for cookie in called_cookies:
                assert cookie["session"] is False
                assert isinstance(cookie.get("expires"), (int, float))

            # 3. List saved sessions
            sessions = list_saved_sessions(session_dir=tmp_path)
            assert len(sessions) == 1
            assert sessions[0]["profile"] == "test_prof"
            assert sessions[0]["cookie_count"] == 2

            # 4. Clear cookies
            cleared = clear_session_cookies(profile_name="test_prof", session_dir=tmp_path)
            assert cleared is True
            assert not saved_file.exists()

            # 5. Clear again returns False
            assert clear_session_cookies(profile_name="test_prof", session_dir=tmp_path) is False

        asyncio.run(run())

    def test_load_nonexistent_session_returns_false(self, tmp_path: Path) -> None:
        async def run() -> None:
            mock_page = AsyncMock()
            loaded = await load_session_cookies(
                page=mock_page,
                profile_name="nonexistent",
                session_dir=tmp_path,
            )
            assert loaded is False

        asyncio.run(run())
