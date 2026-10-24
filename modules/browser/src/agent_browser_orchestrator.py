"""Browser Feature Orchestrator Agent.

Orchestration only: coordinates binary resolution, port allocation,
process lifecycle execution, and CDP connection without direct I/O.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecutorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import BrowserKind, ProfileName


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserOrchestrator(IBrowserAggregate):
    """Orchestrator coordinating browser lifecycle and CDP session workflows."""

    # Seconds to wait after CDP disconnect before terminating browser process,
    # giving Chromium time to flush injected cookies to the profile SQLite DB.
    _COOKIE_FLUSH_WAIT_SECONDS: float = 1.5

    def __init__(
        self,
        resolver: IBrowserResolverProtocol,
        selector: IBrowserSelectorProtocol,
        executor: IBrowserExecutorProtocol,
        connector: IBrowserConnectorProtocol,
    ) -> None:
        self._resolver = resolver
        self._selector = selector
        self._executor = executor
        self._connector = connector

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def execute(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> AbstractAsyncContextManager[Any]:
        """Single entry point: launches browser, connects CDP, yields Page, and ensures teardown."""
        return self._create_session_context(
            profile=profile, headless=headless, browser_type=browser_type
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    @contextlib.asynccontextmanager
    async def _create_session_context(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> AsyncIterator[Any]:
        """Context manager orchestrating full process launch, CDP attach, and teardown."""
        bin_path, prefix_args = self._resolver.resolve_binary(browser_type)
        last_error: Exception | None = None
        for _attempt in range(2):
            port = self._selector.select_free_port()
            proc = self._executor.execute_process(
                binary=bin_path,
                args=prefix_args,
                port=port,
                profile=profile,
                headless=headless,
            )
            conn = self._connector.connect_cdp(port)
            try:
                page = await conn.__aenter__()
            except (BraveBrowserError, OSError, ConnectionError, RuntimeError) as exc:
                self._executor.terminate_process(proc)
                last_error = exc
                continue

            try:
                yield page
            finally:
                await conn.__aexit__(None, None, None)
                await asyncio.sleep(self._COOKIE_FLUSH_WAIT_SECONDS)
                self._executor.terminate_process(proc)
            return

        raise BraveBrowserError(
            f"Browser session failed after retries: {last_error}"
        ) from last_error

    def __repr__(self) -> str:
        return "BrowserOrchestrator()"
