"""Unit: workspace provisioner instantiates without side effects."""
from __future__ import annotations

from modules.workspace.src.capabilities_workspace_provisioner import (
    WorkspaceProvisioner,
)


class TestWorkspaceProvisioner:
    def test_instantiates(self) -> None:
        assert WorkspaceProvisioner() is not None

    def test_repr(self) -> None:
        assert "WorkspaceProvisioner" in repr(WorkspaceProvisioner())
