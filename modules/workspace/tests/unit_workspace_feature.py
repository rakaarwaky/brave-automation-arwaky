"""Unit: workspace provisioner instantiates without side effects."""

from __future__ import annotations


class TestWorkspaceProvisioner:
    def test_instantiates(self) -> None:
        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        assert WorkspaceContainer().provisioner is not None

    def test_repr(self) -> None:
        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        assert "WorkspaceProvisioner" in repr(WorkspaceContainer().provisioner)
