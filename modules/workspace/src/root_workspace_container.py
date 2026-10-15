"""Workspace Feature DI Container.

Wires the workspace provisioning capabilities to the WorkspaceOrchestrator agent.
The orchestrator coordinates two subsystems: symlink provisioning and
artifact (profile.csv + .gitignore) provisioning.
"""

from __future__ import annotations

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceArtifactProvisionerProtocol,
    IWorkspaceProvisionerProtocol,
    IWorkspaceSymlinkProvisionerProtocol,
)
from modules.workspace.src.agent_workspace_orchestrator import (
    WorkspaceOrchestrator,
)
from modules.workspace.src.capabilities_workspace_artifact_provisioner import (
    WorkspaceArtifactProvisioner,
)
from modules.workspace.src.capabilities_workspace_initializer import (
    WorkspaceProvisioner,
)
from modules.workspace.src.capabilities_workspace_symlink_provisioner import (
    WorkspaceSymlinkProvisioner,
)


class WorkspaceContainer:
    """DI container wiring workspace capabilities and the agent orchestrator."""

    def __init__(self) -> None:
        self.links: IWorkspaceSymlinkProvisionerProtocol = (
            WorkspaceSymlinkProvisioner()
        )
        self.artifacts: IWorkspaceArtifactProvisionerProtocol = (
            WorkspaceArtifactProvisioner()
        )
        self.provisioner: IWorkspaceProvisionerProtocol = WorkspaceProvisioner(
            symlink_provisioner=self.links,
            artifact_provisioner=self.artifacts,
        )
        self.orchestrator: IWorkspaceAggregate = WorkspaceOrchestrator(
            link_provisioner=self.links,
            artifact_provisioner=self.artifacts,
        )

    def get_aggregate(self) -> IWorkspaceAggregate:
        """Return initialized workspace aggregate."""
        return self.orchestrator
