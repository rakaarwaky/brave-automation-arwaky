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
        output_profile_dir: Path | str = "profile_passwords",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """Generate and export consolidated and per-profile password CSVs."""
        ...

    @abstractmethod
    def generate_password_csvs(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate password CSVs (backwards compatible alias)."""
        ...


class IPasswordImporterProtocol(ABC):
    """Protocol contract for importing password CSVs into browser profiles."""

    @abstractmethod
    def import_password_csv(
        self,
        csv_path: Path | str,
    ) -> dict[str, ProfileCreds]:
        """Import and parse a Chromium password CSV file."""
        ...
