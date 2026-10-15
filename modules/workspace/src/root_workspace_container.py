"""Workspace Feature DI Container.

Wires WorkspaceProvisioner capability to WorkspaceOrchestrator agent.
"""

from __future__ import annotations

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)
from modules.workspace.src.agent_workspace_orchestrator import (
    WorkspaceOrchestrator,
)
from modules.workspace.src.capabilities_workspace_provisioner import (
    WorkspaceProvisioner,
)


class WorkspaceContainer:
    """DI container wiring workspace capabilities and agent orchestrator."""

    def __init__(self) -> None:
        self.provisioner: IWorkspaceProvisionerProtocol = WorkspaceProvisioner()
        self.orchestrator: IWorkspaceAggregate = WorkspaceOrchestrator(
            provisioner=self.provisioner,
        )

    def get_aggregate(self) -> IWorkspaceAggregate:
        """Return initialized workspace aggregate."""
        return self.orchestrator
