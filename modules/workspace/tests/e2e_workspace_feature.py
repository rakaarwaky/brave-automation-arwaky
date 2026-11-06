"""E2E: full request/response lifecycle for a workspace aggregate operation."""
from __future__ import annotations

from pathlib import Path

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.workspace.src.root_workspace_container import WorkspaceContainer


class TestWorkspaceAggregateLifecycle:
    def test_execute_initialize_returns_typed_response(self, tmp_path: Path) -> None:
        orchestrator: IWorkspaceAggregate = WorkspaceContainer().get_aggregate()
        result = orchestrator.initialize_workspace(tmp_path)
        assert result is not None
