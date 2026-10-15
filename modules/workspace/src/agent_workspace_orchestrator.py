"""Workspace Domain Orchestrator Agent.

Orchestration only: delegates workspace initialization to the injected
provisioner capability. The workspace feature has a single capability, so
the orchestrator is a thin routing facade that satisfies the aggregate
contract and exposes the capability's public method.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)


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
