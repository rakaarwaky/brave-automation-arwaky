"""Protocol contracts for OmniRoute provider connection automation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    EmailAddress,
    StorageDbPath,
)


@dataclass
class DashboardSession:
    """Mutable handle to a logged-in OmniRoute dashboard browser session."""

    pw: Any
    browser: Any
    page: Any
    base_url: BaseUrl
    dash_password: BaseUrl
    _last_auth_url: str = field(default="", init=False, repr=False)


class IOmniRouteAgyProtocol(ABC):
    """Protocol contract for Antigravity (agy) provider connection automation."""

    @abstractmethod
    def open_dashboard_session(
        self, base_url: BaseUrl, dash_password: BaseUrl, headless: bool = True
    ) -> DashboardSession: ...

    @abstractmethod
    def dashboard_auth_url(self, session: DashboardSession) -> AuthUrl: ...

    @abstractmethod
    def dashboard_submit_callback(
        self, session: DashboardSession, callback_url: CallbackUrl
    ) -> dict[str, Any]: ...

    @abstractmethod
    def close_dashboard_session(self, session: DashboardSession) -> None: ...

    @abstractmethod
    async def connect_agy_oauth(
        self,
        page: Any,
        auth_url: AuthUrl,
        email: EmailAddress,
        password: str,
        challenge_wait_seconds: int = 900,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def existing_agy_emails(self, storage_db: StorageDbPath | None = None) -> set[str]: ...

    @abstractmethod
    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ...
