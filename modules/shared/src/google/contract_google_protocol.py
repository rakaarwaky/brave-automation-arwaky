"""Protocol contracts for Google authentication and session persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileName


class IGoogleLoginProtocol(ABC):
    """Protocol contract for Google login automation."""

    @abstractmethod
    async def login_google(
        self,
        page: Any,
        creds: Mapping[str, str],
        timeout_ms: int = 30000,
    ) -> dict[str, Any]:
        """Execute Google sign-in workflow on a Playwright Page instance."""
        ...

    @abstractmethod
    def load_profiles_from_csv(
        self,
        csv_path: Path | str,
    ) -> list[dict[str, str]]:
        """Load and validate profile login credentials from a CSV file."""
        ...


class IGoogleLogoutProtocol(ABC):
    """Protocol contract for Google logout automation."""

    @abstractmethod
    async def logout_google(
        self,
        page: Any,
        timeout_ms: int = 20000,
    ) -> dict[str, Any]:
        """Execute Google signout on a Playwright Page instance."""
        ...


class IGoogleSessionProtocol(ABC):
    """Protocol contract for Google session cookies storage and management."""

    @abstractmethod
    async def save_session_cookies(
        self,
        page: Any,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> Path | None:
        """Persist session cookies from the browser context."""
        ...

    @abstractmethod
    async def load_session_cookies(
        self,
        page: Any,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> bool:
        """Restore persisted session cookies into the browser context."""
        ...

    @abstractmethod
    def list_saved_sessions(
        self,
        session_dir: Path | None = None,
    ) -> list[dict[str, Any]]:
        """List all profiles that currently have saved session cookies."""
        ...

    @abstractmethod
    def clear_session_cookies(
        self,
        profile_name: str | ProfileName,
        session_dir: Path | None = None,
    ) -> bool:
        """Delete saved session cookies for a given profile."""
        ...
