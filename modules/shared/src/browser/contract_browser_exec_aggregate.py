"""Orchestrator-level browser exec protocol (contract aggregate seam).

Declares the three methods that ``BrowserOrchestrator`` exposes on top of
the leaf ``IBrowserExecProtocol`` primitives: a single-request executor
that returns a ``BrowserExecResponse`` VO, and cross-feature page queries.
Consumed by CLI surface and other features; ``BrowserOrchestrator``
satisfies this structurally (duck-typed), no inheritance required.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecRequest,
    BrowserExecResponse,
    ProfileName,
)


class IBrowserExecOrchestrator(ABC):
    """Orchestrator-level browser exec request/response aggregate."""

    @abstractmethod
    def execute_exec_request(
        self, request: BrowserExecRequest
    ) -> BrowserExecResponse:
        """Execute a single browser_exec primitive on the request's profile.

        Any exception raised by the capability is captured and returned as
        ``BrowserExecResponse(ok=False, error=...)``.
        """
        ...

    @abstractmethod
    def get_page(self, profile: ProfileName | str) -> object:
        """Return a read-only summary of the profile's active browser session."""
        ...

    @abstractmethod
    def get_page_for_profile(self, profile: ProfileName | str) -> object:
        """Cross-feature entry: return a summary of the profile's session."""
        ...
