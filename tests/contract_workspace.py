"""
Contract tests for Workspace feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)
from modules.workspace.src.agent_workspace_orchestrator import WorkspaceOrchestrator
from modules.workspace.src.capabilities_workspace_artifact_provisioner import (
    WorkspaceArtifactProvisioner,
)
from modules.workspace.src.capabilities_workspace_initializer import (
    WorkspaceProvisioner,
)
from modules.workspace.src.capabilities_workspace_symlink_provisioner import (
    WorkspaceSymlinkProvisioner,
)


class TestWorkspaceContract:
    """Validate workspace capabilities and orchestrators against contract ABCs."""

    def test_workspace_provisioner_implements_protocol(self) -> None:
        assert issubclass(WorkspaceProvisioner, IWorkspaceProvisionerProtocol)
        from modules.workspace.src.root_workspace_container import WorkspaceContainer
        container = WorkspaceContainer()
        provisioner = container.provisioner
        assert isinstance(provisioner, IWorkspaceProvisionerProtocol)
        assert hasattr(provisioner, "initialize_workspace")
        assert callable(provisioner.initialize_workspace)

    def test_workspace_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(WorkspaceOrchestrator, IWorkspaceAggregate)
        orchestrator = WorkspaceOrchestrator(
            link_provisioner=WorkspaceSymlinkProvisioner(),
            artifact_provisioner=WorkspaceArtifactProvisioner(),
        )
        assert isinstance(orchestrator, IWorkspaceAggregate)
        assert hasattr(orchestrator, "initialize_workspace")
        assert callable(orchestrator.initialize_workspace)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(WorkspaceProvisioner)
        assert not inspect.isabstract(WorkspaceOrchestrator)
