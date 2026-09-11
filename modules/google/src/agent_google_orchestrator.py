"""Google Domain Orchestrator Agent.

Orchestration only: delegates authentication and session persistence to injected protocols.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.contract_browser_protocol import IBrowserDriverProtocol
from modules.shared.src.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)
from modules.shared.src.taxonomy_common_vo import ProfileName


class GoogleOrchestrator(IGoogleAggregate):
    """Orchestrator coordinating Google authentication and session persistence workflows."""

    def __init__(
        self,
        login_automation: IGoogleLoginProtocol,
        logout_automation: IGoogleLogoutProtocol,
        session_storage: IGoogleSessionProtocol,
        browser_driver: IBrowserDriverProtocol | None = None,
    ) -> None:
        self._login = login_automation
        self._logout = logout_automation
        self._session = session_storage
        self._browser = browser_driver

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name in domain ProfileName VO."""
        return ProfileName(name)

    def login(
        self,
        csv_path: Path | str | None = None,
        profile_name: str | None = None,
        timeout_ms: int = 30000,
        headless: bool = False,
    ) -> list[dict[str, Any]]:
        """Run Google login automation by delegating to capability automation."""
        from modules.google.src.capabilities_google_login import (
            login_all_profiles_from_csv,
        )

        target_csv = csv_path or "profile.csv"
        profile_filter = [profile_name] if profile_name else None
        return login_all_profiles_from_csv(
            csv_path=target_csv,
            profile_filter=profile_filter,
            headless=headless,
            timeout_ms=timeout_ms,
        )

    def logout(
        self,
        profile_name: str,
        timeout_ms: int = 20000,
        headless: bool = False,
    ) -> dict[str, Any]:
        """Run Google logout automation (browser sign-out + cookie purge)."""
        from modules.google.src.capabilities_google_logout import logout_profile

        return logout_profile(
            profile_name=profile_name,
            headless=headless,
            timeout_ms=timeout_ms,
        )

    def list_sessions(self) -> list[dict[str, Any]]:
        """List active saved sessions."""
        return self._session.list_saved_sessions()

    def clear_session(self, profile_name: ProfileName | str) -> bool:
        """Clear saved session for a profile."""
        return self._session.clear_session_cookies(str(profile_name))

    def __repr__(self) -> str:
        return "GoogleOrchestrator()"
