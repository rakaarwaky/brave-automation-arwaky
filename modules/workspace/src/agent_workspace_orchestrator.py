"""Workspace Domain Orchestrator Agent.

Orchestration only: delegates workspace initialization to injected provisioner protocol.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.contract_workspace_aggregate import IWorkspaceAggregate
from modules.shared.src.contract_workspace_protocol import IWorkspaceProvisionerProtocol
from modules.shared.src.taxonomy_common_vo import ProfileDirectory


class WorkspaceOrchestrator(IWorkspaceAggregate):
    """Orchestrator coordinating workspace structure provisioning."""

    def __init__(self, provisioner: IWorkspaceProvisionerProtocol) -> None:
        self._provisioner = provisioner

    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        return self._provisioner.initialize_workspace(target_dir)

    def __repr__(self) -> str:
        return "WorkspaceOrchestrator()"
