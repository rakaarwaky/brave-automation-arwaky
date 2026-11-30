"""
Contract tests for the Google feature.

Verifies that the concrete capabilities implement the protocol ABCs and that
the orchestrator agent implements the aggregate ABC. Kept dependency-free so
it runs without Playwright or a live browser.
"""

from __future__ import annotations

import importlib

from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
from modules.google.src.capabilities_google_login import GoogleLoginAutomation
from modules.google.src.capabilities_google_logout import GoogleLogoutAutomation
from modules.google.src.capabilities_google_session import GoogleSessionStorage
from modules.google.src.root_google_container import GoogleContainer
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.google.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)

from modules.shared.src.common.taxonomy_common_vo import GoogleRequest, GoogleResponse


class TestGoogleContract:
    """Validate Google capabilities and orchestrator against the contracts."""

    def test_login_implements_protocol(self) -> None:
        assert issubclass(GoogleLoginAutomation, IGoogleLoginProtocol)
        login = GoogleLoginAutomation()
        assert isinstance(login, IGoogleLoginProtocol)
        assert callable(login.login_google)
        assert callable(login.load_profiles_from_csv)

    def test_logout_implements_protocol(self) -> None:
        assert issubclass(GoogleLogoutAutomation, IGoogleLogoutProtocol)
        logout = GoogleLogoutAutomation()
        assert isinstance(logout, IGoogleLogoutProtocol)
        assert callable(logout.logout_google)

    def test_session_implements_protocol(self) -> None:
        assert issubclass(GoogleSessionStorage, IGoogleSessionProtocol)
        session = GoogleSessionStorage()
        assert isinstance(session, IGoogleSessionProtocol)
        assert callable(session.save_session_cookies)
        assert callable(session.load_session_cookies)
        assert callable(session.list_saved_sessions)
        assert callable(session.clear_session_cookies)

    def test_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(GoogleOrchestrator, IGoogleAggregate)
        container = GoogleContainer(browser_aggregate=None)
        assert isinstance(container.orchestrator, IGoogleAggregate)
        assert callable(container.orchestrator.execute)

    def test_orchestrator_rejects_unknown_op(self) -> None:
        container = GoogleContainer(browser_aggregate=None)
        result = container.orchestrator.execute(
            GoogleRequest(op="unknown_op")  # type: ignore[arg-type]
        )
        assert isinstance(result, GoogleResponse)
        assert result.ok is False
        assert result.error is not None

    def test_importable_modules(self) -> None:
        for name in (
            "agent_google_orchestrator",
            "capabilities_google_login",
            "capabilities_google_logout",
            "capabilities_google_session",
            "root_google_container",
        ):
            assert importlib.import_module(f"modules.google.src.{name}") is not None
