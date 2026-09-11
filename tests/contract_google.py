"""
Contract tests for Google feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
from modules.google.src.capabilities_google_login import GoogleLoginAutomation
from modules.google.src.capabilities_google_logout import GoogleLogoutAutomation
from modules.google.src.capabilities_google_session import GoogleSessionStorage
from modules.shared.src.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)


class TestGoogleContract:
    """Validate google capabilities and orchestrators against contract ABCs."""

    def test_google_login_implements_protocol(self) -> None:
        assert issubclass(GoogleLoginAutomation, IGoogleLoginProtocol)
        login = GoogleLoginAutomation()
        assert isinstance(login, IGoogleLoginProtocol)
        assert hasattr(login, "login_google")
        assert hasattr(login, "load_profiles_from_csv")
        assert callable(login.login_google)
        assert callable(login.load_profiles_from_csv)

    def test_google_logout_implements_protocol(self) -> None:
        assert issubclass(GoogleLogoutAutomation, IGoogleLogoutProtocol)
        logout = GoogleLogoutAutomation()
        assert isinstance(logout, IGoogleLogoutProtocol)
        assert hasattr(logout, "logout_google")
        assert callable(logout.logout_google)

    def test_google_session_implements_protocol(self) -> None:
        assert issubclass(GoogleSessionStorage, IGoogleSessionProtocol)
        session = GoogleSessionStorage()
        assert isinstance(session, IGoogleSessionProtocol)
        assert hasattr(session, "list_saved_sessions")
        assert hasattr(session, "clear_session_cookies")
        assert callable(session.list_saved_sessions)
        assert callable(session.clear_session_cookies)

    def test_google_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(GoogleOrchestrator, IGoogleAggregate)
        orchestrator = GoogleOrchestrator(
            login_automation=GoogleLoginAutomation(),
            logout_automation=GoogleLogoutAutomation(),
            session_storage=GoogleSessionStorage(),
        )
        assert isinstance(orchestrator, IGoogleAggregate)
        assert hasattr(orchestrator, "login")
        assert hasattr(orchestrator, "logout")
        assert hasattr(orchestrator, "list_sessions")
        assert hasattr(orchestrator, "clear_session")
        assert callable(orchestrator.login)
        assert callable(orchestrator.logout)
        assert callable(orchestrator.list_sessions)
        assert callable(orchestrator.clear_session)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(GoogleLoginAutomation)
        assert not inspect.isabstract(GoogleLogoutAutomation)
        assert not inspect.isabstract(GoogleSessionStorage)
        assert not inspect.isabstract(GoogleOrchestrator)
