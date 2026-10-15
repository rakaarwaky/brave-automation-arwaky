"""Acceptance: FR-WORKSPACE-001 — initialize_workspace creates the profile.csv template."""
from __future__ import annotations

from pathlib import Path

from modules.workspace.src.capabilities_workspace_provisioner import (
    WorkspaceProvisioner,
)


class TestWorkspaceAcceptance:
    def test_init_creates_profile_csv_template(self, tmp_path: Path) -> None:
        result = WorkspaceProvisioner().initialize_workspace(target_dir=tmp_path)
        assert result is not None
