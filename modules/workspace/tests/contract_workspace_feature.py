"""Contract: workspace protocol ABC is abstract."""

from __future__ import annotations

import inspect

from modules.workspace.src.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)


class TestWorkspaceContract:
    def test_provisioner_is_abstract(self) -> None:
        assert inspect.isabstract(IWorkspaceProvisionerProtocol)
