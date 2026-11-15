"""Protocol contracts for OmniRoute provider connection automation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class DashboardSession:
    """Mutable handle to a logged-in OmniRoute dashboard browser session."""

    pw: Any
    browser: Any
    page: Any
    base_url: str
    dash_password: str


class IOmniRouteAgyProtocol(ABC):
    """Protocol contract for Antigravity (agy) provider connection automation."""

    @abstractmethod
    def open_dashboard_session(self, base_url: str, dash_password: str, headless: bool = True) -> DashboardSession: ...

    @abstractmethod
    def dashboard_auth_url(self, session: DashboardSession) -> str: ...

    @abstractmethod
    def dashboard_submit_callback(self, session: DashboardSession, callback_url: str) -> dict[str, Any]: ...

    @abstractmethod
    def close_dashboard_session(self, session: DashboardSession) -> None: ...

    @abstractmethod
    async def connect_agy_oauth(
        self,
        page: Any,
        auth_url: str,
        email: str,
        password: str,
        challenge_wait_seconds: int = 900,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def existing_agy_emails(self, storage_db: str | None = None) -> set[str]: ...
