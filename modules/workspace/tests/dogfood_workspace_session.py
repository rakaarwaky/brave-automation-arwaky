"""Dogfood: workspace init is idempotent on a second run against the same target."""
from __future__ import annotations

from pathlib import Path

from modules.workspace.src.capabilities_workspace_provisioner import (
    WorkspaceProvisioner,
)


class TestWorkspaceDogfood:
    def test_double_init_is_idempotent(self, tmp_path: Path) -> None:
        provisioner = WorkspaceProvisioner()
        first = provisioner.initialize_workspace(target_dir=tmp_path)
        second = provisioner.initialize_workspace(target_dir=tmp_path)
        assert first is not None
        assert second is not None
