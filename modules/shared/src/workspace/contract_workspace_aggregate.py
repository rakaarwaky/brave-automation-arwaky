"""Aggregate contract for workspace initialization."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory


class IWorkspaceAggregate(ABC):
    """Aggregate facade for workspace provisioning."""

    @abstractmethod
    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace structure and configuration."""
        ...
