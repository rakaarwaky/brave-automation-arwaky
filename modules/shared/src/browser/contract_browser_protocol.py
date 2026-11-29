"""Protocol contracts for browser automation and CDP operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    BrowserKind,
    PortNumber,
    ProfileName,
)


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


class IBrowserLifecycleProtocol(ABC):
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


class IBrowserSessionFlushProtocol(ABC):
    """Protocol for CDP session cookie flushing after disconnect."""

    @abstractmethod
    def flush_cookies(self, proc: Any) -> None:
        """Hold teardown for the bounded flush window so Chromium flushes injected cookies."""
        ...


class IBrowserKindSelectorProtocol(ABC):
    """Protocol for selecting the browser kind before binary resolution."""

    @abstractmethod
    def select_browser_kind(self, browser_type: BrowserKind | str) -> BrowserKind:
        """Validate the requested browser kind against the known Chromium-based set."""
        ...


class IBrowserExecProtocol(ABC):
    """Protocol contract for multi-profile browser execution primitives."""

    @abstractmethod
    def new_tab(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Open a new tab in the profile's browser and navigate to url."""
        ...

    @abstractmethod
    def goto_url(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Navigate the current tab of the profile's browser to url."""
        ...

    @abstractmethod
    def page_info(self, profile: ProfileName | str) -> dict[str, Any]:
        """Return current page info: url, title, width, height, etc."""
        ...

    @abstractmethod
    def click_at_xy(
        self,
        profile: ProfileName | str,
        x: int,
        y: int,
    ) -> dict[str, Any]:
        """Click at screen coordinates in the profile's browser."""
        ...

    @abstractmethod
    def type_text(
        self,
        profile: ProfileName | str,
        text: str,
    ) -> dict[str, Any]:
        """Type text into the focused element of the profile's browser."""
        ...

    @abstractmethod
    def js(
        self,
        profile: ProfileName | str,
        code: str,
    ) -> dict[str, Any]:
        """Run JavaScript in the profile's current page."""
        ...

    @abstractmethod
    def cdp(
        self,
        profile: ProfileName | str,
        method: str,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a raw Chrome DevTools Protocol command."""
        ...

    @abstractmethod
    def wait_for_load(self, profile: ProfileName | str) -> dict[str, Any]:
        """Wait for the profile's current page to finish loading."""
        ...

    @abstractmethod
    def list_tabs(self, profile: ProfileName | str) -> dict[str, Any]:
        """List all open tabs in the profile's browser."""
        ...

    @abstractmethod
    def screenshot(
        self, profile: ProfileName | str, full_page: bool = True
    ) -> dict[str, Any]:
        """Capture a screenshot of the profile's current browser view."""
        ...

    @abstractmethod
    def bind_page(self, profile: ProfileName | str, page: Any) -> None:
        """Register an active Page handle for a profile's session."""
        ...

    @abstractmethod
    def bind_connection(self, profile: ProfileName | str, conn: Any) -> None:
        """Register a CDP connection for a profile's attach-only session.

        The connection is closed by ``release_page`` so attach-only sessions
        do not leak Playwright/CDP resources.
        """
        ...

    @abstractmethod
    def release_page(self, profile: ProfileName | str) -> None:
        """Remove the Page handle for a profile's session.

        Closes any CDP connection registered via ``bind_connection`` before
        dropping the page handle.
        """
        ...

    @abstractmethod
    def has_page(self, profile: ProfileName | str) -> bool:
        """Return True if a Page handle is bound for the profile's session."""
        ...
