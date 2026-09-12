"""Aggregate contract for profile operations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome


class IProfileAggregate(ABC):
    """Aggregate facade for browser profile domain operations."""

    @abstractmethod
    def list_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """List and summarize discovered profiles."""
        ...

    @abstractmethod
    def ensure_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        csv_path: Path | str | None = None,
        dry_run: bool = False,
        force: bool = False,
        user_data_dir: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> list[ProfileOutcome]:
        """Ensure designated profiles are created."""
        ...

    @abstractmethod
    def import_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        csv_path: Path | str | None = None,
        dry_run: bool = False,
        force: bool = False,
        user_data_dir: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> list[ProfileOutcome]:
        """Import designated profiles into browser."""
        ...


    @abstractmethod
    def export_profiles(
        self,
        output_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> dict[str, Any]:
        """Export discovered browser profiles to CSV format."""
        ...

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

    @abstractmethod
    async def sync_profiles(
        self,
        source_profile: str | None = None,
        target_profiles: list[str] | None = None,
        sync_code: str | None = None,
        headless: bool = False,
        browser_type: str = "brave",
        sync_everything: bool = True,
        custom_categories: Mapping[str, bool] | None = None,
    ) -> dict[str, Any]:
        """Synchronize multiple Brave profiles to a shared Brave Sync Chain."""
        ...

    @abstractmethod
    async def get_sync_code(
        self,
        profile: str = "Default",
        headless: bool = False,
        browser_type: str = "brave",
    ) -> str:
        """Retrieve or create 24-word Brave Sync Chain code for a profile."""
        ...




