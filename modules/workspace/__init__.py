"""
Workspace Provisioner Feature Module.

Re-exports public API from the internal src/ implementation.
"""

import sys

from .src import capabilities_workspace_artifact_provisioner as artifact_provisioner
from .src import capabilities_workspace_initializer as initializer
from .src import capabilities_workspace_symlink_provisioner as symlink_provisioner

sys.modules["modules.workspace.initializer"] = initializer
sys.modules["modules.workspace.src.initializer"] = initializer
sys.modules["modules.workspace.symlink_provisioner"] = symlink_provisioner
sys.modules["modules.workspace.src.symlink_provisioner"] = symlink_provisioner
sys.modules["modules.workspace.artifact_provisioner"] = artifact_provisioner
sys.modules["modules.workspace.src.artifact_provisioner"] = artifact_provisioner

WorkspaceProvisioner = initializer.WorkspaceProvisioner
WorkspaceSymlinkProvisioner = symlink_provisioner.WorkspaceSymlinkProvisioner
WorkspaceArtifactProvisioner = artifact_provisioner.WorkspaceArtifactProvisioner

__all__ = [
    "WorkspaceArtifactProvisioner",
    "WorkspaceProvisioner",
    "WorkspaceSymlinkProvisioner",
    "artifact_provisioner",
    "initializer",
    "symlink_provisioner",
]
