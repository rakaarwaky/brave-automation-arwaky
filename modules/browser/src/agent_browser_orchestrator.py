"""Browser Feature Orchestrator Agent.

Orchestration only: coordinates binary resolution, port allocation,
process lifecycle execution, and CDP connection without direct I/O.
"""
from __future__ import annotations

import contextlib
import subprocess
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecutorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import BrowserKind, PortNumber, ProfileName


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserOrchestrator(IBrowserAggregate):
    """Orchestrator coordinating browser lifecycle and CDP session workflows."""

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
        self._active_proc: subprocess.Popen[bytes] | None = None
        self._active_port: PortNumber = PortNumber(0)

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def open_session(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> AbstractAsyncContextManager[Any]:
        """Orchestrated session: launches browser, connects CDP, yields Page, and ensures teardown."""
        return self._create_session_context(profile=profile, headless=headless, browser_type=browser_type)

    def start_browser(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
    ) -> PortNumber:
        """Start browser subprocess and return allocated CDP port."""
        if self._active_proc is not None and self._executor.is_process_running(self._active_proc):
            return self._active_port

        bin_path, prefix_args = self._resolver.resolve_binary(browser_type)
        port = self._selector.select_free_port()
        self._active_proc = self._executor.execute_process(
            binary=bin_path,
            args=prefix_args,
            port=port,
            profile=profile,
            headless=headless,
        )
        self._active_port = port
        return port

    def stop_browser(self) -> None:
        """Terminate active browser subprocess and cleanup connections."""
        if self._active_proc is not None:
            self._executor.terminate_process(self._active_proc)
            self._active_proc = None
            self._active_port = PortNumber(0)

    def is_running(self) -> bool:
        """Check if browser process is actively running."""
        return self._executor.is_process_running(self._active_proc)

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
                self._executor.terminate_process(proc)
            return

        raise BraveBrowserError(f"Browser session failed after retries: {last_error}") from last_error

    def __repr__(self) -> str:
        return "BrowserOrchestrator()"
