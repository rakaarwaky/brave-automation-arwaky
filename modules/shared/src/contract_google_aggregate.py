"""Aggregate contract for Google automation operations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_vo import ProfileName


class IGoogleAggregate(ABC):
    """Aggregate facade for Google authentication and session workflows."""

    @abstractmethod
    def login(
        self,
        csv_path: Path | str | None = None,
        profile_name: str | None = None,
        timeout_ms: int = 30000,
        headless: bool = False,
        delay_between: float = 2.0,
        persist_session: bool = True,
    ) -> list[dict[str, Any]]:
        """Run Google login automation."""
        ...

    @abstractmethod
    def logout(
        self,
        profile_name: str,
        timeout_ms: int = 20000,
        headless: bool = False,
    ) -> dict[str, Any]:
        """Run Google logout automation."""
        ...

    @abstractmethod
    def list_sessions(self) -> list[dict[str, Any]]:
        """List active saved sessions."""
        ...

    @abstractmethod
    def clear_session(self, profile_name: ProfileName | str) -> bool:
        """Clear saved session for a profile."""
        ...
