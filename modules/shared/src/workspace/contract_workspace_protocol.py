"""Protocol contract for workspace initialization operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory


class IWorkspaceSymlinkProvisionerProtocol(ABC):
    """Protocol contract for XDG symlink provisioning inside the workspace."""

    @abstractmethod
    def provision_symlinks(
        self,
        target_dir: Path | str | ProfileDirectory,
    ) -> dict[str, Any]:
        """Create .baa symlinks to XDG paths and a .venv link. Returns link results."""
        ...


class IWorkspaceArtifactProvisionerProtocol(ABC):
    """Protocol contract for workspace artifact provisioning (profile.csv, .gitignore)."""

    @abstractmethod
    def provision_artifacts(
        self,
        target_dir: Path | str | ProfileDirectory,
    ) -> dict[str, Any]:
        """Provision profile.csv template and .gitignore entries. Returns artifact results."""
        ...


class IWorkspaceProvisionerProtocol(ABC):
    """Protocol contract for workspace structure provisioning."""

    @abstractmethod
    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        ...
