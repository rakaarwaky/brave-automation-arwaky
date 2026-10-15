"""Smoke: workspace feature module imports and exposes its public class."""
from __future__ import annotations

from modules.workspace.src import capabilities_workspace_provisioner


class TestWorkspaceSmoke:
    def test_provisioner_module_exposes_class(self) -> None:
        assert hasattr(capabilities_workspace_provisioner, "WorkspaceProvisioner")
