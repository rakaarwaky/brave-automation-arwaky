"""Protocol contract for workspace initialization operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileDirectory


class IWorkspaceProvisionerProtocol(ABC):
    """Protocol contract for workspace structure provisioning."""

    @abstractmethod
    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        ...
