"""Workspace feature shared kernel subpackage."""

from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)

__all__ = [
    "IWorkspaceAggregate",
    "IWorkspaceProvisionerProtocol",
]
