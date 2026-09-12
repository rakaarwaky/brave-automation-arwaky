"""Aggregate contract for password manager operations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileCreds


class IPasswordAggregate(ABC):
    """Aggregate facade for native password operations."""

    @abstractmethod
    def export_passwords(
        self,
        csv_path: Path | str | None = None,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str | None = None,
        output_file: Path | str | None = None,
    ) -> dict[str, Any]:
        """Generate and export passwords.csv."""
        ...

    @abstractmethod
    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        """List configured credentials from profile.csv or environment."""
        ...

    @abstractmethod
    def import_password_csv(
        self,
        csv_path: Path | str,
        sync_profiles: bool = True,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, ProfileCreds]:
        """Import and parse a Chromium password CSV file."""
        ...

    @abstractmethod
    def reset_passwords(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        """Wipe all saved passwords across all browser profiles."""
        ...
