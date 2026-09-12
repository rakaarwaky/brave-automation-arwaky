"""Protocol contracts for browser profile discovery, guarding, and provisioning."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome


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

