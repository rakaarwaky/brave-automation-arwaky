"""Protocol contracts for OmniRoute provider connection automation."""

from __future__ import annotations

import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    EmailAddress,
    ProfileName,
    StorageDbPath,
)

# ─── Type aliases for values that cross subsystem boundaries ────────────────────

#: Handle returned by ``launch_brave_profile``. Concrete enough for type-checkers;
#: the orchestrator only passes it back through ``close_brave``.
BraveProcess = subprocess.Popen[bytes]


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


class IKilocodeOmnirouteProtocol(ABC):
    """Protocol contract for Kilo Code provider connection automation via device-auth."""

    @abstractmethod
    def open_dashboard_and_get_device_url_pw(
        self,
        base_url: str,
        dash_password: str,
        headless: bool = True,
    ) -> tuple[Any, Any, Any, str]:
        """Return (playwright_handle, browser_handle, page, device_auth_url)."""
        ...

    @abstractmethod
    def close_dashboard_session(self, pw: Any, browser: Any) -> None: ...

    @abstractmethod
    def launch_brave_profile(self, profile: ProfileName) -> BraveProcess: ...

    @abstractmethod
    def close_brave(self, proc: BraveProcess | None) -> None: ...

    @abstractmethod
    def drive_device_auth(
        self,
        device_url: str,
        email: str,
        *,
        profile_name: str,
        shared_pw: Any,
        challenge_wait_seconds: int = 90,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def existing_kilocode_emails(self, storage_db: StorageDbPath | None = None) -> set[str]: ...

    @abstractmethod
    def normalize_email(self, account: Any) -> EmailAddress:
        """Extract an email string from either a dict or dataclass credential shape."""
        ...

    @abstractmethod
    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ...


class IClineOmnirouteProtocol(ABC):
    """Protocol contract for Cline provider connection automation via OAuth redirect."""

    @abstractmethod
    def open_dashboard_and_get_auth_url(
        self,
        base_url: str,
        dash_password: str,
        headless: bool = True,
    ) -> tuple[Any, Any, str]:
        """Return (playwright_handle, browser_handle, cline_auth_url)."""
        ...

    @abstractmethod
    def close_dashboard_session(self, pw: Any, browser: Any) -> None: ...

    @abstractmethod
    def launch_brave_profile(self, profile: ProfileName) -> BraveProcess: ...

    @abstractmethod
    def close_brave(self, proc: BraveProcess | None) -> None: ...

    @abstractmethod
    def drive_cline_auth(
        self,
        auth_url: str,
        profile_email: str,
        *,
        profile_name: str | None = None,
        shared_pw: Any,
        challenge_wait_seconds: int = 90,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def dashboard_submit_callback(self, browser: Any, callback_url: str) -> dict[str, Any]: ...

    @abstractmethod
    def existing_cline_emails(self, storage_db: StorageDbPath | None = None) -> set[str]: ...