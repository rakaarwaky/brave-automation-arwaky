"""Domain value objects and type definitions for Brave Automation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from typing_extensions import Self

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


class PortNumber(int):
    """Domain value object representing a TCP port number (0-65535)."""

    def __new__(cls, value: int) -> Self:
        if not (0 <= value <= 65535):
            raise ValueError(f"PortNumber must be between 0 and 65535, got {value}")
        return super().__new__(cls, value)


class SyncOutcome(TypedDict):
    """Result of synchronizing one profile to a Brave Sync Chain."""
    profile: str
    status: str
    error: str | None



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

@dataclass(frozen=True)
class GoogleResponse:
    """Response envelope for the Google feature aggregate."""
    op: GoogleRequestOp
    ok: bool
    payload: Any
    error: str | None = None
