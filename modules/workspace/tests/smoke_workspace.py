"""Smoke tests for the workspace feature (FR-WORKSPACE-001)."""

from __future__ import annotations

from pathlib import Path

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)
from modules.workspace.src.agent_workspace_orchestrator import WorkspaceOrchestrator
from modules.workspace.src.capabilities_workspace_initializer import (
    WorkspaceProvisioner,
)


def test_public_contract_exists() -> None:
    """The feature exposes its protocol, aggregate, and implementing classes."""
    assert isinstance(
        WorkspaceProvisioner.initialize_workspace,
        type(IWorkspaceProvisionerProtocol.initialize_workspace),
    )
    assert issubclass(WorkspaceProvisioner, IWorkspaceProvisionerProtocol)
    assert issubclass(WorkspaceOrchestrator, IWorkspaceAggregate)


def test_smoke_initialize_workspace(tmp_path: Path) -> None:
    """Provisioning a fresh target directory reports a provisioned layout."""
    from modules.workspace.src.root_workspace_container import WorkspaceContainer
    result = WorkspaceContainer().provisioner.initialize_workspace(tmp_path)

    assert Path(result["target_dir"]) == tmp_path.resolve()
    assert (tmp_path / ".baa").is_dir()
    assert isinstance(result["symlinks"], dict)
