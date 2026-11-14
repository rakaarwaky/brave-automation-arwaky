"""Aggregate contract for browser automation orchestration."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import BrowserKind, ProfileName


class IBrowserAggregate(ABC):
    """Aggregate facade coordinating browser resolution, port allocation, process execution, and CDP."""

    @abstractmethod
    def execute(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> AbstractAsyncContextManager[Any]:
        """Single entry point: launches browser, connects CDP, yields Page, and ensures teardown."""
        ...
