"""Aggregate contract for browser automation orchestration."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import (
    BrowserKind,
    PortNumber,
    ProfileName,
)


class IBrowserAggregate(ABC):
    """Aggregate facade coordinating browser resolution, port allocation, process
    execution, and CDP connection.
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
