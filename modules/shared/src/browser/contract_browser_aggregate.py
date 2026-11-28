"""Aggregate contract for browser automation orchestration."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecRequest,
    BrowserExecResponse,
    BrowserKind,
    PortNumber,
    ProfileName,
)


class IBrowserAggregate(ABC):
    """Aggregate facade coordinating browser resolution, port allocation, process
    execution, CDP, and multi-profile browser execution primitives.
    """

    @abstractmethod
    def execute(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
        attach_only: bool = False,
        cdp_port: PortNumber | None = None,
    ) -> AbstractAsyncContextManager[Any]:
        """Single entry point: launches browser, connects CDP, yields Page, and ensures teardown.

        When ``attach_only`` is True, skips launching a browser process and
        instead connects CDP to an already-running browser on ``cdp_port``
        (or a port resolved from the profile's port-registry entry). Teardown
        only disconnects CDP — it does not terminate a process we did not
        spawn.
        """
        ...

    @abstractmethod
    def execute_exec_request(
        self, request: BrowserExecRequest
    ) -> BrowserExecResponse:
        """Execute a single browser_exec primitive on the request's profile.

        Returns a ``BrowserExecResponse`` envelope; failures are captured as
        ``ok=False`` rather than propagating.
        """
        ...

    @abstractmethod
    def get_page(self, profile: ProfileName | str) -> Any:
        """Return a read-only summary of the profile's active browser session.

        Raises ``BraveBrowserError`` outside an active session.
        """
        ...

    @abstractmethod
    def get_page_for_profile(self, profile: ProfileName | str) -> Any:
        """Cross-feature entry point: return a summary of the profile's session,
        delegating to get_page.
        """
        ...
