"""Protocol contracts for browser automation and CDP operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.taxonomy_common_vo import BrowserKind, PortNumber, ProfileName


class IBrowserResolverProtocol(ABC):
    """Protocol for resolving browser binary paths on Linux."""

    @abstractmethod
    def resolve_binary(
        self, browser_type: BrowserKind | str = "brave"
    ) -> tuple[str, list[str]]:
        """Detect and resolve browser executable binary and prefix arguments."""
        ...


class IBrowserSelectorProtocol(ABC):
    """Protocol for dynamic remote debugging port allocation."""

    @abstractmethod
    def select_free_port(self, base_port: PortNumber | None = None) -> PortNumber:
        """Scan and allocate an available TCP port for remote debugging."""
        ...


class IBrowserExecutorProtocol(ABC):
    """Protocol for browser subprocess lifecycle management."""

    @abstractmethod
    def execute_process(
        self,
        binary: str,
        args: list[str],
        port: PortNumber,
        profile: ProfileName | str | None = None,
        headless: bool = False,
    ) -> Any:
        """Spawn and monitor browser subprocess until debugging endpoint responds."""
        ...

    @abstractmethod
    def terminate_process(self, proc: Any) -> None:
        """Gracefully terminate or force-kill browser subprocess."""
        ...

    @abstractmethod
    def is_process_running(self, proc: Any) -> bool:
        """Check if browser process is currently active."""
        ...


class IBrowserConnectorProtocol(ABC):
    """Protocol for Playwright CDP connection management."""

    @abstractmethod
    def connect_cdp(self, port: PortNumber) -> AbstractAsyncContextManager[Any]:
        """Establish CDP connection context yielding active Page."""
        ...


class IBrowserDriverProtocol(ABC):
    """Combined legacy driver protocol for backward compatibility."""

    @abstractmethod
    def start(
        self, profile: ProfileName | str | None = None, headless: bool = False
    ) -> Any:
        """Start the browser process."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Terminate the browser process."""
        ...

    @abstractmethod
    def connect(self) -> AbstractAsyncContextManager[Any]:
        """Establish CDP connection to running browser."""
        ...
