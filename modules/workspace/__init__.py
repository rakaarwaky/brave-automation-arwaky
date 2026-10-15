"""
Workspace Provisioner Feature Module.

Re-exports public API from the internal src/ implementation.
"""

import sys

from .src import provisioner

sys.modules["modules.workspace.provisioner"] = provisioner
sys.modules["modules.workspace.src.provisioner"] = provisioner

WorkspaceProvisioner = provisioner.WorkspaceProvisioner

__all__ = ["WorkspaceProvisioner", "provisioner"]
