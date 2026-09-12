"""Profile Domain Orchestrator Agent.

Orchestration only: delegates domain operations to injected capability protocols.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileResetterProtocol,
)
from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome


class ProfileOrchestrator(IProfileAggregate):
    """Orchestrator coordinating profile listing, importing, exporting, and resetting."""

    def __init__(
        self,
        lister: IProfileListerProtocol,
        importer: IProfileImporterProtocol,
        exporter: IProfileExporterProtocol,
        resetter: IProfileResetterProtocol,
    ) -> None:
        self._lister = lister
        self._importer = importer
        self._exporter = exporter
        self._resetter = resetter

    def list_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """List and summarize discovered profiles."""
        return self._lister.discover_profiles(user_data_dir)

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
        clean_names: list[ProfileName | str] | None = list(names) if names is not None else None
        target_dir = Path(user_data_dir) if user_data_dir else None
        return self._importer.import_profiles(
            names=clean_names,
            user_data_dir=target_dir,
            dry_run=dry_run,
            assume_not_running=force,
            csv_path=csv_path,
        )

    def ensure_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        csv_path: Path | str | None = None,
        dry_run: bool = False,
        force: bool = False,
        user_data_dir: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> list[ProfileOutcome]:
        """Ensure designated profiles are created (alias for import_profiles)."""
        return self.import_profiles(
            names=names,
            csv_path=csv_path,
            dry_run=dry_run,
            force=force,
            user_data_dir=user_data_dir,
            environ=environ,
        )


    def export_profiles(
        self,
        output_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> dict[str, Any]:
        """Export discovered browser profiles to CSV format."""
        return self._exporter.export_profiles(
            output_path=output_path,
            user_data_dir=user_data_dir,
            browser_type=browser_type,
        )

    def reset_profiles(
        self,
        names: list[str] | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Wipe non-default or specified profiles from browser Local State and filesystem."""
        return self._resetter.reset_profiles(
            names=names,
            user_data_dir=user_data_dir,
            browser_type=browser_type,
            assume_not_running=assume_not_running,
        )

    def __repr__(self) -> str:
        return "ProfileOrchestrator()"

