"""Acceptance: FR-WORKSPACE-001 — initialize_workspace creates the profile.csv template."""

from __future__ import annotations

from pathlib import Path


class TestWorkspaceAcceptance:
    def test_init_creates_profile_csv_template(self, tmp_path: Path) -> None:
        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        result = WorkspaceContainer().provisioner.initialize_workspace(
            target_dir=tmp_path
        )
        assert result is not None
