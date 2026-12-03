"""Smoke: workspace feature module imports and exposes its public classes."""

from __future__ import annotations

from modules.workspace.src import (
    capabilities_workspace_artifact_provisioner,
    capabilities_workspace_initializer,
    capabilities_workspace_symlink_provisioner,
)


class TestWorkspaceSmoke:
    def test_initializer_module_exposes_class(self) -> None:
        assert hasattr(capabilities_workspace_initializer, "WorkspaceProvisioner")

    def test_symlink_provisioner_module_exposes_class(self) -> None:
        assert hasattr(
            capabilities_workspace_symlink_provisioner, "WorkspaceSymlinkProvisioner"
        )

    def test_artifact_provisioner_module_exposes_class(self) -> None:
        assert hasattr(
            capabilities_workspace_artifact_provisioner, "WorkspaceArtifactProvisioner"
        )
