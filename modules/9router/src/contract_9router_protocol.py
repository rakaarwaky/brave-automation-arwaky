"""9router-domain capability contracts (AES `_protocol`).

9router clone of ``modules.shared.src.omniroute.contract_omniroute_protocol``.

One file for the 9router feature. Each class is one capability seam carrying
every method its capability implements, each with one concrete return type.
Shared VOs come from ``modules.shared.src.taxonomy_common_vo``.

Provider key differences vs OmniRoute are documented in
``taxonomy_9router_constant.py`` (9router uses ``antigravity`` for agy and a
``providerConnections`` table); the protocol surface is identical so the same
automation runs against either gateway.
"""

from __future__ import annotations

import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from modules.shared.src.taxonomy_common_vo import (
    AuthUrl,
    BaseUrl,
    CallbackUrl,
    CsvPath,
    EmailAddress,
    ProfileCount,
    ProfileName,
    StorageDbPath,
    TimeoutSeconds,
)

from .taxonomy_9router_constant import (
    NINE_ROUTER_PROVIDER_TABLE,
)

# ─── Type aliases for values that cross subsystem boundaries ────────────────────

#: Handle returned by ``launch_brave_profile``. Concrete enough for type-checkers;
#: the orchestrator only passes it back through ``close_brave``.
BraveProcess = subprocess.Popen[bytes]

#: Module-level default connection poll timeout (avoids a call in a signature default).
_CONNECT_TIMEOUT: TimeoutSeconds = TimeoutSeconds(90)


@dataclass
class NineRouterDashboardSession:
    """Mutable handle to a logged-in 9router dashboard browser session."""

    pw: Any
    browser: Any
    page: Any
    base_url: BaseUrl
    dash_password: BaseUrl
    _last_auth_url: str = field(default="", init=False, repr=False)


class INineRouterAgyProtocol(ABC):
    """Protocol contract for Antigravity (agy) provider connection automation on 9router."""

    @abstractmethod
    def open_dashboard_session(
        self, base_url: BaseUrl, dash_password: BaseUrl, headless: bool = True
    ) -> NineRouterDashboardSession: ...

    @abstractmethod
    def dashboard_auth_url(self, session: NineRouterDashboardSession) -> AuthUrl: ...

    @abstractmethod
    def dashboard_submit_callback(
        self, session: NineRouterDashboardSession, callback_url: CallbackUrl
    ) -> dict[str, Any]: ...

    @abstractmethod
    def close_dashboard_session(self, session: NineRouterDashboardSession) -> None: ...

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
    def launch_brave_profile(self, profile: ProfileName) -> BraveProcess: ...

    @abstractmethod
    def close_brave(self, proc: BraveProcess | None) -> None: ...

    @abstractmethod
    def inject_session_cookies(
        self, ctx: Any, profile: ProfileName
    ) -> ProfileCount: ...

    @abstractmethod
    def drive_agy_oauth(
        self,
        auth_url: AuthUrl,
        email: EmailAddress,
        password: str = "",
        *,
        profile_name: ProfileName | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: TimeoutSeconds = _CONNECT_TIMEOUT,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def wait_for_agy_connection(
        self, email: EmailAddress, timeout: TimeoutSeconds = _CONNECT_TIMEOUT
    ) -> bool: ...

    @abstractmethod
    def existing_agy_emails(
        self, storage_db: StorageDbPath | None = None
    ) -> set[str]: ...

    @abstractmethod
    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ...

    @abstractmethod
    def load_connect_targets(self, csv_path: CsvPath | None = None) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        ...

    @abstractmethod
    def normalize_email(self, account: Any) -> EmailAddress:
        """Extract an email string from either a dict or dataclass credential shape."""
        ...


class INineRouterKilocodeProtocol(ABC):
    """Protocol contract for Kilo Code provider connection automation on 9router via device-auth."""

    @abstractmethod
    def open_dashboard_and_get_device_url_pw(
        self,
        base_url: BaseUrl,
        dash_password: BaseUrl,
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
        device_url: AuthUrl,
        email: EmailAddress,
        *,
        profile_name: ProfileName | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: TimeoutSeconds = _CONNECT_TIMEOUT,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def existing_kilocode_emails(
        self, storage_db: StorageDbPath | None = None
    ) -> set[str]: ...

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

    @abstractmethod
    def inject_session_cookies(self, ctx: Any, profile: ProfileName) -> ProfileCount:
        """Inject saved Google session cookies into the browser context."""
        ...

    @abstractmethod
    def wait_for_kilocode_connection(
        self, email: EmailAddress, timeout: TimeoutSeconds = _CONNECT_TIMEOUT
    ) -> bool:
        """Poll the 9router DB until ``email`` appears as a kilocode connection."""
        ...

    @abstractmethod
    def load_connect_targets(self, csv_path: CsvPath | None = None) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        ...


class INineRouterClineProtocol(ABC):
    """Protocol contract for Cline provider connection automation on 9router via OAuth redirect."""

    @abstractmethod
    def open_dashboard_and_get_auth_url(
        self,
        base_url: BaseUrl,
        dash_password: BaseUrl,
        headless: bool = True,
    ) -> tuple[Any, Any, AuthUrl]:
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
        auth_url: AuthUrl,
        profile_email: EmailAddress,
        profile_password: str = "",
        *,
        profile_name: ProfileName | None = None,
        shared_pw: Any = None,
        challenge_wait_seconds: TimeoutSeconds = _CONNECT_TIMEOUT,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def dashboard_submit_callback(
        self, browser: Any, callback_url: CallbackUrl
    ) -> dict[str, Any]: ...

    @abstractmethod
    def existing_cline_emails(
        self, storage_db: StorageDbPath | None = None
    ) -> set[str]: ...

    @abstractmethod
    def inject_session_cookies(self, ctx: Any, profile: ProfileName) -> ProfileCount:
        """Inject saved Google session cookies into the browser context."""
        ...

    @abstractmethod
    def wait_for_cline_connection(
        self, email: EmailAddress, timeout: TimeoutSeconds = _CONNECT_TIMEOUT
    ) -> bool:
        """Poll the 9router DB until ``email`` appears as a cline connection."""
        ...

    @abstractmethod
    def load_connect_targets(self, csv_path: CsvPath | None = None) -> dict[str, Any]:
        """Load profile credentials for the connect batch from ``csv_path``."""
        ...

    @abstractmethod
    def summarize_connect_results(
        self, results: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Return (ok_count, total_count) from a list of per-profile connect results."""
        ...


__all__ = [
    "BraveProcess",
    "INineRouterAgyProtocol",
    "INineRouterClineProtocol",
    "INineRouterKilocodeProtocol",
    "NineRouterDashboardSession",
]

_layer_symbols = {
    "BraveProcess": BraveProcess,
    "INineRouterAgyProtocol": INineRouterAgyProtocol,
    "INineRouterClineProtocol": INineRouterClineProtocol,
    "INineRouterKilocodeProtocol": INineRouterKilocodeProtocol,
    "NineRouterDashboardSession": NineRouterDashboardSession,
}


#: Provider-connection table name used by the 9router gateway for agy lookups.
NINE_ROUTER_PROVIDER_TABLE_ALIAS: str = NINE_ROUTER_PROVIDER_TABLE
