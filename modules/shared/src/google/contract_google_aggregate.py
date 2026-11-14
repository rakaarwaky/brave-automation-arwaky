"""Aggregate contract for Google automation operations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import GoogleRequest, GoogleResponse


class IGoogleAggregate(ABC):
    """Single entry point over the Google feature."""

    @abstractmethod
    def execute(self, request: GoogleRequest) -> GoogleResponse:
        """Run the requested Google operation; return its response."""
        ...
