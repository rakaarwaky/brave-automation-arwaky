"""Aggregate contract for profile operations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import ProfileRequest, ProfileResponse


class IProfileAggregate(ABC):
    """Single entry point over the profile feature."""

    @abstractmethod
    def execute(self, request: ProfileRequest) -> ProfileResponse:
        """Run the requested profile operation; return its response."""
        ...
