"""Domain value objects and type definitions for Brave Automation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Self, TypedDict

ProfileStatus = Literal["exists", "created", "would-create"]
BrowserKind = Literal["brave", "chrome", "chromium", "edge"]


@dataclass(frozen=True)
class ErrorMessage:
    """Domain value object for error messages."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ErrorCode:
    """Domain value object for machine-readable error codes."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ErrorHint:
    """Domain value object for user-facing remediation hints."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ProfileName:
    """Value object representing a validated browser profile name."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ProfileDirectory:
    """Value object representing a browser profile directory name."""

    value: str

    def __str__(self) -> str:
        return self.value


class _ProfileCredsRequired(TypedDict):
    username: str
    password: str
    url: str


class ProfileCreds(_ProfileCredsRequired, total=False):
    """Credentials parsed from one profile environment variable."""

    totp_secret: str


class ProfileOutcome(TypedDict):
    """Result of ensuring one profile name against the real browser."""

    name: str
    dir_name: str
    status: ProfileStatus


class ProfileCount(int):
    """Domain value object representing a count of profiles."""

    def __new__(cls, value: int) -> Self:
        if value < 0:
            raise ValueError(f"ProfileCount must be non-negative, got {value}")
        return super().__new__(cls, value)


class PortNumber(int):
    """Domain value object representing a TCP port number (0-65535)."""

    def __new__(cls, value: int) -> Self:
        if not (0 <= value <= 65535):
            raise ValueError(f"PortNumber must be between 0 and 65535, got {value}")
        return super().__new__(cls, value)


class TimeoutSeconds(int):
    """Domain value object representing a timeout or poll interval in seconds."""

    def __new__(cls, value: int) -> Self:
        if value < 0:
            raise ValueError(f"TimeoutSeconds must be non-negative, got {value}")
        return super().__new__(cls, value)


# ─── OmniRoute / Dashboard VOs ────────────────────────────
@dataclass(frozen=True)
class BaseUrl:
    """Value object representing an OmniRoute dashboard base URL."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class DashPassword:
    """Value object representing the OmniRoute dashboard admin password."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class AuthUrl:
    """Value object representing an OAuth authorization URL."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class EmailAddress:
    """Value object representing an email address."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class CallbackUrl:
    """Value object representing an OAuth callback URL."""

    value: str

    def __str__(self) -> str:
        return self.value


# ─── Storage / DB VOs ─────────────────────────────────────
@dataclass(frozen=True)
class StorageDbPath:
    """Value object representing a Chromium Login Data storage database path."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class CsvPath:
    """Value object representing a profile credentials CSV file path."""

    value: str

    def __str__(self) -> str:
        return self.value


class SyncOutcome(TypedDict):
    """Result of synchronizing one profile to a Brave Sync Chain."""

    profile: str
    status: str
    error: str | None


# ─── Password feature aggregate VOs ───────────────────────
PasswordRequestOp = Literal[
    "export_passwords", "list_credentials", "import_password_csv", "reset_passwords"
]


@dataclass(frozen=True)
class PasswordRequest:
    """Request envelope for the password feature aggregate."""

    op: PasswordRequestOp
    csv_path: str | None = None
    sync_profiles: bool = True
    user_data_dir: str | None = None
    output_all_dir: str | None = None
    output_file: str | None = None
    environ: Mapping[str, str] | None = None


@dataclass(frozen=True)
class PasswordResponse:
    """Response envelope for the password feature aggregate."""

    op: PasswordRequestOp
    ok: bool
    payload: Any
    error: str | None = None


# ─── Profile feature aggregate VOs ────────────────────────
ProfileRequestOp = Literal[
    "list_profiles",
    "ensure_profiles",
    "import_profiles",
    "export_profiles",
    "reset_profiles",
    "sync_profiles",
    "get_sync_code",
    "rename_profiles",
    "reconcile_profiles",
]


@dataclass(frozen=True)
class ProfileRequest:
    """Request envelope for the profile feature aggregate."""

    op: ProfileRequestOp
    names: tuple[str, ...] | None = None
    source_profile: str | None = None
    target_profiles: tuple[str, ...] | None = None
    sync_code: str | None = None
    profile: str | None = None
    csv_path: str | None = None
    output_path: str | None = None
    user_data_dir: str | None = None
    browser_type: str = "brave"
    dry_run: bool = False
    force: bool = False
    headless: bool = False
    sync_everything: bool = True
    custom_categories: Mapping[str, bool] | None = None
    environ: Mapping[str, str] | None = None
    prune: bool = False
    auto_fix: bool = False


@dataclass(frozen=True)
class ProfileResponse:
    """Response envelope for the profile feature aggregate."""

    op: ProfileRequestOp
    ok: bool
    payload: Any
    error: str | None = None


# ─── OmniRoute feature aggregate VOs ──────────────────────
OmniRouteRequestOp = Literal["agy_connect", "kilocode_connect", "cline_connect"]


@dataclass(frozen=True)
class OmniRouteRequest:
    """Request envelope for the OmniRoute feature aggregate."""

    op: OmniRouteRequestOp
    profile_name: str | None = None
    csv_path: str | None = None
    base_url: str = "http://127.0.0.1:7777"
    dash_password: str = "CHANGEME"
    headless: bool = False
    dry_run: bool = False
    skip_existing: bool = False
    challenge_wait_seconds: int = 900
    delay_between: float = 2.0
    attach_only: bool = False
    cdp_port: PortNumber | None = None


@dataclass(frozen=True)
class OmniRouteResponse:
    """Response envelope for the OmniRoute feature aggregate."""

    op: OmniRouteRequestOp
    ok: bool
    payload: Any
    error: str | None = None


# ─── Google feature aggregate VOs ──────────────────────────
GoogleRequestOp = Literal["login", "logout", "list_sessions", "clear_session"]


@dataclass(frozen=True)
class GoogleRequest:
    """Request envelope for the Google feature aggregate."""

    op: GoogleRequestOp
    profile_name: str | None = None
    csv_path: str | None = None
    timeout_ms: int = 30000
    headless: bool = False
    delay_between: float = 2.0
    persist_session: bool = True
    attach_only: bool = False
    cdp_port: PortNumber | None = None


@dataclass(frozen=True)
class GoogleResponse:
    """Response envelope for the Google feature aggregate."""

    op: GoogleRequestOp
    ok: bool
    payload: Any
    error: str | None = None


# ─── Browser exec feature aggregate VOs ──────────────────────
BrowserExecOp = Literal[
    "new_tab",
    "goto_url",
    "page_info",
    "click_at_xy",
    "type_text",
    "js",
    "cdp",
    "wait_for_load",
    "list_tabs",
    "screenshot",
]


@dataclass(frozen=True)
class PageInfo:
    """Current page info returned by a browser_exec primitive."""

    url: str
    title: str
    width: int
    height: int


@dataclass(frozen=True)
class TabInfo:
    """Info about one open tab in the profile's browser."""

    page_id: str
    url: str
    title: str


@dataclass(frozen=True)
class BrowserExecRequest:
    """Request envelope for the browser exec feature aggregate."""

    op: BrowserExecOp
    profile: ProfileName | str
    url: str | None = None
    x: int | None = None
    y: int | None = None
    text: str | None = None
    code: str | None = None
    method: str | None = None
    params: Mapping[str, Any] | None = None
    full_page: bool = True
    attach_only: bool = False
    cdp_port: PortNumber | None = None
    headless: bool = False


@dataclass(frozen=True)
class BrowserExecResponse:
    """Response envelope for the browser exec feature aggregate."""

    op: BrowserExecOp
    profile: ProfileName | str
    ok: bool
    payload: Any
    error: str | None = None
