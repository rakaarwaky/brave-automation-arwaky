"""Protocol contracts for native password manager CSV operations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileCreds


class IPasswordExporterProtocol(ABC):
    """Protocol contract for password CSV exporting."""

    @abstractmethod
    def export_password_csvs(
        self,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str = "password_manager",
        csv_path: Path | str | None = None,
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
