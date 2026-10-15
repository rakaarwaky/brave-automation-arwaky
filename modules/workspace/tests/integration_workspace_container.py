"""Integration: workspace DI container wires the orchestrator behind the aggregate."""
from __future__ import annotations

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.workspace.src.root_workspace_container import WorkspaceContainer


class TestWorkspaceContainer:
    def test_container_provides_aggregate(self) -> None:
        assert isinstance(WorkspaceContainer().get_aggregate(), IWorkspaceAggregate)
