"""Profile Domain Orchestrator Agent.

Orchestration only: delegates domain operations to injected capability protocols.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_profile_protocol import (
    IProfileDiscoveryProtocol,
    IProfileGuardProtocol,
    IProfileManagerProtocol,
)
from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome


class ProfileOrchestrator(IProfileAggregate):
    """Orchestrator coordinating profile discovery, guarding, and provisioning."""

    def __init__(
        self,
        discovery: IProfileDiscoveryProtocol,
        guard: IProfileGuardProtocol,
        manager: IProfileManagerProtocol,
    ) -> None:
        self._discovery = discovery
        self._guard = guard
        self._manager = manager

    def list_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """List and summarize discovered profiles."""
        return self._discovery.discover_profiles(user_data_dir)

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
        clean_names: list[ProfileName | str] | None = list(names) if names is not None else None
        target_dir = Path(user_data_dir) if user_data_dir else None
        return self._manager.ensure_profiles(
            names=clean_names,
            user_data_dir=target_dir,
            dry_run=dry_run,
            assume_not_running=force,
            csv_path=csv_path,
        )

    def __repr__(self) -> str:
        return "ProfileOrchestrator()"
