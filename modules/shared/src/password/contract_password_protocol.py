"""Protocol contracts for native password manager CSV operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileCreds


class IPasswordExporterProtocol(ABC):
    """Protocol contract for password CSV exporting."""

    @abstractmethod
    def export_password_csvs(
        self,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str | None = None,
        csv_path: Path | str | None = None,
        output_file: Path | str | None = None,
    ) -> dict[str, Any]:
        """Generate and export password CSV."""
        ...


class IPasswordImporterProtocol(ABC):
    """Protocol contract for importing password CSVs into browser profiles."""

    @abstractmethod
    def import_password_csv(
        self,
        csv_path: Path | str,
        sync_profiles: bool = True,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, ProfileCreds]:
        """Import and parse a Chromium password CSV file."""
        ...


class IPasswordListerProtocol(ABC):
    """Protocol contract for listing configured password credentials."""

    @abstractmethod
    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        """List configured credentials from CSV or environment."""
        ...


class IPasswordResetterProtocol(ABC):
    """Protocol contract for resetting/wiping passwords from browser profiles."""

    @abstractmethod
    def reset_all_passwords(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        """Wipe all saved passwords across all browser profiles."""
        ...
