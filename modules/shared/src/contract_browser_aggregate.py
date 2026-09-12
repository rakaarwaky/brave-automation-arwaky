"""Aggregate contract for browser automation orchestration."""
from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.taxonomy_common_vo import BrowserKind, PortNumber, ProfileName


class IBrowserAggregate(ABC):
    """Aggregate facade coordinating browser resolution, port allocation, process execution, and CDP."""

    @abstractmethod
    def open_session(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> AbstractAsyncContextManager[Any]:
        """Orchestrated session: launches browser, connects CDP, yields Page, and ensures teardown."""
        ...

    @abstractmethod
    def start_browser(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> PortNumber:
        """Start browser subprocess and return allocated CDP port."""
        ...

    @abstractmethod
    def stop_browser(self) -> None:
        """Terminate active browser subprocess and cleanup connections."""
        ...

    @abstractmethod
    def is_running(self) -> bool:
        """Check if browser process is actively running."""
        ...
