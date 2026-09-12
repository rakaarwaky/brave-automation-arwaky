"""Password Domain Orchestrator Agent.

Orchestration only: delegates password export and import to injected capability protocols.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
)
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    parse_profile_credentials,
)


class PasswordOrchestrator(IPasswordAggregate):
    """Orchestrator coordinating password exports and credential queries."""

    def __init__(
        self,
        exporter: IPasswordExporterProtocol,
        importer: IPasswordImporterProtocol,
    ) -> None:
        self._exporter = exporter
        self._importer = importer

    def export_passwords(
        self,
        csv_path: Path | str | None = None,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str = "password_manager",
    ) -> dict[str, Any]:
        """Generate and export passwords.csv."""
        return self._exporter.export_password_csvs(
            creds=creds,
            output_all_dir=output_all_dir,
            csv_path=csv_path,
        )

    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        """List configured credentials from profile.csv, passwords.csv, or environment."""
        target_csv = csv_path or "passwords.csv"
        csv_file = Path(target_csv).expanduser()
        if csv_file.is_file():
            return load_profile_credentials_from_csv(csv_file)
        if not csv_path:
            alt_file = Path("profile.csv").expanduser()
            if alt_file.is_file():
                return load_profile_credentials_from_csv(alt_file)
        return parse_profile_credentials(environ)

    def import_password_csv(
        self,
        csv_path: Path | str,
        sync_profiles: bool = True,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, ProfileCreds]:
        """Import and parse a Chromium password CSV via the importer capability."""
        return self._importer.import_password_csv(
            csv_path=csv_path,
            sync_profiles=sync_profiles,
            user_data_dir=user_data_dir,
        )

    def __repr__(self) -> str:
        return "PasswordOrchestrator()"
