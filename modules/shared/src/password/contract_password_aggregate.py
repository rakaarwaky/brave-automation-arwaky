"""Aggregate contract for password manager operations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import (
    PasswordRequest,
    PasswordResponse,
)


class IPasswordAggregate(ABC):
    """Single entry point over the password feature."""

    @abstractmethod
    def execute(self, request: PasswordRequest) -> PasswordResponse:
        """Run the requested password operation; return its response."""
        ...
