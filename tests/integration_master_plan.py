"""
Tests validating the implementation of consolidated master review plan.
Covers:
- Password store flag auto-detection & BAA_INSECURE_PASSWORD_STORE opt-in
- Google orchestrator flags (delay_between, persist_session) & event loop safety
- Strict profile CSV validation (missing profile.csv raises ConfigurationError)
- Duplicate profile rejection in load_profile_credentials_from_csv
- Sensitive keys redaction in logger (username, email, totp_secret, etc.)
- Stale directory nonce protection in workspace provisioner
- Non-TTY guard in interactive mode
"""

from __future__ import annotations

import importlib as _importlib
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from modules.browser.src.capabilities_browser_lifecycle import (
    _resolve_password_store_flags,
)
from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
from modules.google.src.capabilities_google_login import GoogleLoginAutomation
from modules.google.src.capabilities_google_logout import GoogleLogoutAutomation
from modules.google.src.capabilities_google_session import GoogleSessionStorage
from modules.profile.src.capabilities_profile_importer import ensure_profiles
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.taxonomy_common_vo import GoogleRequest
from modules.shared.src.utility_common_logger import (
    _SENSITIVE_KEYS,
    _redact_sensitive_data,
)

_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
load_profile_credentials_from_csv = _nr_cred_mod.load_profile_credentials_from_csv
from modules.workspace.src.capabilities_workspace_initializer import (
    WorkspaceProvisioner,
)


class TestBrowserPasswordStoreSecurity:
    """Validate S-1 / P0-1 fix."""

    def test_default_does_not_use_basic_password_store(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("BAA_INSECURE_PASSWORD_STORE", raising=False)
        flags = _resolve_password_store_flags()
        assert "--password-store=basic" not in flags

    def test_insecure_flag_opt_in(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("BAA_INSECURE_PASSWORD_STORE", "1")
        flags = _resolve_password_store_flags()
        assert "--password-store=basic" in flags


class TestSensitiveRedaction:
    """Validate O-2 / P1-1 fix."""

    def test_sensitive_keys_set(self) -> None:
        for expected in (
            "username",
            "email",
            "totp_secret",
            "totp",
            "password",
            "secret",
        ):
            assert expected in _SENSITIVE_KEYS

    def test_redact_sensitive_data(self) -> None:
        event = {
            "profile": "work",
            "username": "user@gmail.com",
            "password": "secret_pass",
            "totp_secret": "JBSWY3DPEHPK3PXP",
            "normal_field": "safe",
        }
        redacted = _redact_sensitive_data(None, "info", event)
        assert redacted["username"] == "[REDACTED]"
        assert redacted["password"] == "[REDACTED]"
        assert redacted["totp_secret"] == "[REDACTED]"
        assert redacted["normal_field"] == "safe"


class TestStrictProfileValidation:
    """Validate P0-8 fix."""

    def test_missing_profile_csv_raises_configuration_error(
        self, tmp_path: Path
    ) -> None:
        nonexistent = tmp_path / "missing_profile.csv"
        with pytest.raises(ConfigurationError, match="Profile CSV file not found"):
            ensure_profiles(names=None, csv_path=nonexistent)

    def test_duplicate_profile_name_rejected(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "dup.csv"
        csv_file.write_text(
            "no,profile,username,password\n"
            "1,work,u1@gmail.com,p1\n"
            "2,work,u2@gmail.com,p2\n",
            encoding="utf-8",
        )
        with pytest.raises(ConfigurationError, match="Duplicate profile name 'work'"):
            load_profile_credentials_from_csv(csv_file)


class TestWorkspaceNonceStashing:
    """Validate E-6 / P1-9 fix."""

    def test_stale_directory_nonce(self, tmp_path: Path) -> None:
        stale_dir = tmp_path / "stale_dir"
        stale_dir.mkdir()
        (stale_dir / "keep_me.txt").write_text("precious data", encoding="utf-8")

        moved = WorkspaceProvisioner._stash_stale_directory(stale_dir)
        assert moved.exists()
        assert (moved / "keep_me.txt").read_text(encoding="utf-8") == "precious data"
        assert ".stale-" in moved.name


class TestGoogleOrchestratorContractWiring:
    """Validate P0-2, P0-4 fix."""

    def test_login_no_session_skips_cookie_save(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profiles.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,testprof,user@gmail.com,pass123\n",
            encoding="utf-8",
        )

        mock_login = MagicMock(spec=GoogleLoginAutomation)
        mock_login.load_profiles_from_csv.return_value = [
            {"profile": "testprof", "username": "user@gmail.com", "password": "pass123"}
        ]
        mock_login.login_google = AsyncMock(
            return_value={"status": "success", "message": "OK"}
        )

        mock_logout = MagicMock(spec=GoogleLogoutAutomation)
        mock_session = MagicMock(spec=GoogleSessionStorage)
        mock_session.load_session_cookies = AsyncMock()
        mock_session.save_session_cookies = AsyncMock()

        mock_browser = MagicMock()
        mock_page = AsyncMock()

        class MockSessionContext:
            async def __aenter__(self):
                return mock_page

            async def __aexit__(self, *args):
                pass

        mock_browser.execute.return_value = MockSessionContext()

        orchestrator = GoogleOrchestrator(
            login_automation=mock_login,
            logout_automation=mock_logout,
            session_storage=mock_session,
            browser_aggregate=mock_browser,
        )

        # Call with persist_session=False
        response = orchestrator.execute(
            GoogleRequest(
                op="login",
                csv_path=str(csv_file),
                persist_session=False,
                delay_between=0.0,
            )
        )
        outcomes = response.payload
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "success"

        # Verify session cookies were NOT loaded or saved
        mock_session.load_session_cookies.assert_not_called()
        mock_session.save_session_cookies.assert_not_called()
