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
