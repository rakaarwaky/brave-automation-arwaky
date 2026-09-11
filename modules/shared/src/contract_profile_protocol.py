"""Protocol contracts for browser profile discovery, guarding, and provisioning."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome


class IProfileDiscoveryProtocol(ABC):
    """Protocol contract for browser profile discovery operations."""

    @abstractmethod
    def discover_profiles(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Discover profile directories and Local State metadata."""
        ...

    @abstractmethod
    def get_existing_brave_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> list[str]:
        """Return list of existing profile directory names."""
        ...


class IProfileGuardProtocol(ABC):
    """Protocol contract for browser running state inspection."""

    @abstractmethod
    def brave_is_running(self, user_data_dir: Path | str | None = None) -> bool | None:
        """Return True if any browser process is currently running."""
        ...


class IProfileManagerProtocol(ABC):
    """Protocol contract for browser profile provisioning and Local State mutation."""

    @abstractmethod
    def ensure_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        user_data_dir: Path | None = None,
        dry_run: bool = False,
        assume_not_running: bool = False,
        csv_path: Path | str | None = None,
    ) -> list[ProfileOutcome]:
        """Ensure designated profiles exist in Local State and filesystem."""
        ...
