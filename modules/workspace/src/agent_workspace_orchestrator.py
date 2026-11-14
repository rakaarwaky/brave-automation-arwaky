"""Workspace Domain Orchestrator Agent.

Orchestration only: coordinates the two workspace provisioning subsystems
(symlink provisioning and artifact provisioning) behind the single
``initialize_workspace`` aggregate entry point. No I/O or domain logic
lives here — each step delegates to an injected protocol.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_VENV,
    XDG_CACHE_HOME,
    XDG_CONFIG_HOME,
    XDG_DATA_HOME,
    XDG_STATE_HOME,
)
from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceArtifactProvisionerProtocol,
    IWorkspaceSymlinkProvisionerProtocol,
)


class WorkspaceOrchestrator(IWorkspaceAggregate):
    """Orchestrator coordinating workspace symlink and artifact provisioning."""

    def __init__(
        self,
        link_provisioner: IWorkspaceSymlinkProvisionerProtocol,
        artifact_provisioner: IWorkspaceArtifactProvisionerProtocol,
    ) -> None:
        self._links = link_provisioner
        self._artifacts = artifact_provisioner

    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        links_result = self._links.provision_symlinks(target_dir)
        artifacts_result = self._artifacts.provision_artifacts(target_dir)

        return {
            "target_dir": links_result["target_dir"],
            "dot_baa": links_result["dot_baa"],
            "xdg": {
                "data": str(XDG_DATA_HOME),
                "state": str(XDG_STATE_HOME),
                "config": str(XDG_CONFIG_HOME),
                "cache": str(XDG_CACHE_HOME),
                "venv": str(DEFAULT_VENV),
            },
            "symlinks": links_result["symlinks"],
            "profile_csv_created": artifacts_result["profile_csv_created"],
            "gitignore_updated": artifacts_result["gitignore_updated"],
        }

    def __repr__(self) -> str:
        return "WorkspaceOrchestrator()"
