"""Protocol contracts for browser profile discovery, guarding, and provisioning."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    ProfileCount,
    ProfileName,
    ProfileOutcome,
)


class IProfileListerProtocol(ABC):
    """Protocol contract for browser profile discovery and listing operations."""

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


class IProfileImporterProtocol(ABC):
    """Protocol contract for browser profile import and provisioning."""

    @abstractmethod
    def import_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        user_data_dir: Path | None = None,
        dry_run: bool = False,
        assume_not_running: bool = False,
        csv_path: Path | str | None = None,
    ) -> list[ProfileOutcome]:
        """Import/provision designated profiles into Local State and filesystem."""
        ...


class IProfileExporterProtocol(ABC):
    """Protocol contract for exporting browser profiles to profile.csv."""

    @abstractmethod
    def export_profiles(
        self,
        output_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> dict[str, Any]:
        """Export discovered browser profiles to CSV format."""
        ...


class IProfileResetterProtocol(ABC):
    """Protocol contract for resetting/removing browser profiles."""

    @abstractmethod
    def reset_profiles(
        self,
        names: list[str] | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Wipe non-default or specified profiles from browser Local State and filesystem."""
        ...


class IProfileSyncProtocol(ABC):
    """Protocol contract for Brave Sync Chain automation across profiles."""

    @abstractmethod
    def get_or_create_sync_code(
        self,
        page: Any,
        timeout_ms: int = 15000,
    ) -> str:
        """Retrieve existing 24-word sync code or start a new sync chain and return the code."""
        ...

    @abstractmethod
    def join_sync_chain(
        self,
        page: Any,
        sync_code: str,
        sync_everything: bool = True,
        custom_categories: Mapping[str, bool] | None = None,
        timeout_ms: int = 15000,
        force: bool = False,
    ) -> bool:
        """Join an existing sync chain with the provided 24-word code and configure sync categories.

        Set ``force`` to True to skip the in-page already-enrolled short-circuit
        and always attempt to fill the code (used when the on-disk chain_id is
        empty or stale).
        """
        ...

    @abstractmethod
    def get_sync_status(
        self,
        page: Any,
        timeout_ms: int = 10000,
    ) -> dict[str, Any]:
        """Check sync enrollment status and configured sync types on page."""
        ...

    @abstractmethod
    def count_joined_profiles(self, outcomes: list[dict[str, Any]]) -> ProfileCount:
        """Count how many profile sync outcomes report a joined status."""
        ...

    @abstractmethod
    def backup_preferences(self, pref_path: Path) -> Path | None:
        """Create a backup of Preferences file before sync modifications."""
        ...


class IProfileRenamerProtocol(ABC):
    """Protocol contract for renaming existing browser profiles."""

    @abstractmethod
    def rename_profile(
        self,
        old_name: str,
        new_name: str,
        user_data_dir: Path | str | None = None,
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Rename a profile directory and atomically update Local State info_cache and profiles_order."""
        ...


class IProfileReconcilerProtocol(ABC):
    """Protocol contract for detecting and optionally remediating drift between Local State, on-disk profile directories, and profile.csv."""

    @abstractmethod
    def reconcile_profiles(
        self,
        csv_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        dry_run: bool = False,
        prune: bool = False,
        auto_fix: bool = False,
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Detect drift between Local State, on-disk directories, and profile.csv; optionally prune and auto-fix."""
        ...
