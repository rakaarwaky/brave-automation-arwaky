"""Password Domain Orchestrator Agent.

Orchestration only: delegates password operations to injected capability protocols.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
)
from modules.shared.src.taxonomy_common_vo import ProfileCreds


class PasswordOrchestrator(IPasswordAggregate):
    """Orchestrator coordinating password exports, credential queries, and resets."""

    def __init__(
        self,
        exporter: IPasswordExporterProtocol,
        importer: IPasswordImporterProtocol,
        resetter: IPasswordResetterProtocol | None = None,
        lister: IPasswordListerProtocol | None = None,
    ) -> None:
        self._exporter = exporter
        self._importer = importer
        if lister is None:
            from modules.password.src.capabilities_password_lister import PasswordLister

            self._lister: IPasswordListerProtocol = PasswordLister()
        else:
            self._lister = lister
        if resetter is None:
            from modules.password.src.capabilities_password_reset import PasswordResetter

            self._resetter: IPasswordResetterProtocol = PasswordResetter()
        else:
            self._resetter = resetter

    def export_passwords(
        self,
        csv_path: Path | str | None = None,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str | None = None,
        output_file: Path | str | None = None,
    ) -> dict[str, Any]:
        """Generate and export passwords.csv."""
        return self._exporter.export_password_csvs(
            creds=creds,
            output_all_dir=output_all_dir,
            csv_path=csv_path,
            output_file=output_file,
        )

    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        """List configured credentials through the injected lister capability."""
        return self._lister.list_credentials(csv_path=csv_path, environ=environ)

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

    def reset_passwords(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        """Wipe all saved passwords across all browser profiles."""
        return self._resetter.reset_all_passwords(user_data_dir=user_data_dir)

    def __repr__(self) -> str:
        return "PasswordOrchestrator()"
