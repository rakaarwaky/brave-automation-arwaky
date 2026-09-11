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
        output_all_dir: Path | str = "password_manager",
        output_profile_dir: Path | str = "profile_passwords",
    ) -> dict[str, Any]:
        """Generate and export password CSVs."""
        ...

    @abstractmethod
    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        """List configured credentials from profile.csv or environment."""
        ...
