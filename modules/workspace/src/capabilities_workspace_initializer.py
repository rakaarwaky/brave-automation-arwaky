"""
Workspace initializer capability.

Implements ``IWorkspaceProvisionerProtocol``: the composite bootstrap entry
point that delegates to the injected symlink and artifact sub-capabilities.
Orchestration only — no I/O lives here. The sub-capability instances are
provided by the DI container (the composition root), so this file depends
only on shared protocol contracts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceArtifactProvisionerProtocol,
    IWorkspaceProvisionerProtocol,
    IWorkspaceSymlinkProvisionerProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class WorkspaceProvisioner(IWorkspaceProvisionerProtocol):
    """Composite workspace bootstrap capability coordinating two subsystems.

    The two sub-capability instances are injected by the DI container
    (composition root). The constructor requires both to be supplied so
    this file stays free of capability-layer imports.
    """

    def __init__(
        self,
        symlink_provisioner: IWorkspaceSymlinkProvisionerProtocol | None = None,
        artifact_provisioner: IWorkspaceArtifactProvisionerProtocol | None = None,
    ) -> None:
        if symlink_provisioner is None or artifact_provisioner is None:
            from modules.shared.src.common.taxonomy_common_error import (
                ConfigurationError,
            )

            raise ConfigurationError(
                "WorkspaceProvisioner requires both symlink_provisioner and "
                "artifact_provisioner to be injected by the DI container"
            )
        self._symlinks = symlink_provisioner
        self._artifacts = artifact_provisioner

    # ─── Block 2: Module Contract ─────────────────────────────
    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        links_result = self._symlinks.provision_symlinks(target_dir)
        artifacts_result = self._artifacts.provision_artifacts(target_dir)

        return {
            "target_dir": links_result["target_dir"],
            "dot_baa": links_result["dot_baa"],
            "symlinks": links_result["symlinks"],
            "profile_csv_created": artifacts_result["profile_csv_created"],
            "gitignore_updated": artifacts_result["gitignore_updated"],
        }

    def init_workspace(self, target_dir: Path | str = ".") -> dict[str, Any]:
        """Backward-compatible alias for ``initialize_workspace``."""
        return self.initialize_workspace(target_dir)

    @staticmethod
    def _stash_stale_directory(link_path: Path) -> Path:
        """Delegate to the shared stashing helper (no capability import needed)."""
        from modules.shared.src.common.utility_workspace_provisioning import (
            stash_stale_directory,
        )

        return stash_stale_directory(link_path)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "WorkspaceProvisioner()"
