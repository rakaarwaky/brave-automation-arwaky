"""Browser Feature Orchestrator Agent.

Orchestration only: coordinates binary resolution, port allocation,
process lifecycle execution, and CDP connection without direct I/O.
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecutorProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import (
    BrowserKind,
    PortNumber,
    ProfileName,
)
from modules.shared.src.common.utility_profile_port_registry import (
    clear_port_entry,
    read_port_entry,
    write_port_entry,
)


# ─── Block 1: Module Declaration ─────────────────────────────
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
        session_flusher: IBrowserSessionFlushProtocol | None = None,
        kind_selector: IBrowserKindSelectorProtocol | None = None,
    ) -> None:
        self._resolver = resolver
        self._selector = selector
        self._executor = executor
        self._connector = connector
        self._session_flusher = session_flusher
        self._kind_selector = kind_selector

    # ─── Block 2: Module Contract ─────────────────────────────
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
        return self._create_session_context(
            profile=profile,
            headless=headless,
            browser_type=browser_type,
            attach_only=attach_only,
            cdp_port=cdp_port,
        )

    # ─── Block 3: Module Helpers ──────────────────────────
    @contextlib.asynccontextmanager
    async def _create_session_context(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
        attach_only: bool = False,
        cdp_port: PortNumber | None = None,
    ) -> AsyncIterator[Any]:
        """Context manager orchestrating full process launch, CDP attach, and teardown."""
        if attach_only:
            async with self._attach_only_context(
                profile=profile, cdp_port=cdp_port
            ) as page:
                yield page
            return

        kind = (
            self._kind_selector.select_browser_kind(browser_type)
            if self._kind_selector is not None
            else self._normalize_kind(browser_type)
        )
        bin_path, prefix_args = self._resolver.resolve_binary(kind)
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
            except (
                BraveBrowserError,
                OSError,
                ConnectionError,
                RuntimeError,
                TimeoutError,
            ) as exc:
                self._executor.terminate_process(proc)
                last_error = exc
                continue

            if profile is not None:
                write_port_entry(profile, port)
            try:
                yield page
            finally:
                if profile is not None:
                    clear_port_entry(profile)
                await conn.__aexit__(None, None, None)
                self._flush_cookies_blocking(proc)
                self._executor.terminate_process(proc)
            return

        raise BraveBrowserError(
            f"Browser session failed after retries: {last_error}"
        ) from last_error

    @contextlib.asynccontextmanager
    async def _attach_only_context(
        self,
        profile: ProfileName | str | None = None,
        cdp_port: PortNumber | int | None = None,
    ) -> AsyncIterator[Any]:
        """Connect CDP to an already-running browser without spawning a process.

        Resolves the port from ``cdp_port`` or the profile's port-registry
        entry. On teardown only disconnects CDP; the external process owns its
        lifecycle and the port registry entry is left intact.
        """
        port: int | None
        if cdp_port is not None:
            port = int(cdp_port)
        elif profile is not None:
            port = read_port_entry(profile)
        else:
            port = None

        if port is None:
            raise BraveBrowserError(
                "attach_only requires a resolvable CDP port "
                "(pass cdp_port or ensure the profile has a port registry entry)"
            )

        conn = self._connector.connect_cdp(PortNumber(port))
        page = await conn.__aenter__()
        try:
            yield page
        finally:
            await conn.__aexit__(None, None, None)

    @staticmethod
    def _normalize_kind(browser_type: BrowserKind | str) -> BrowserKind:
        """Fallback validation when no dedicated kind selector is wired in."""
        from typing import cast

        kind = str(browser_type).strip().lower()
        if kind in {"brave", "chrome", "chromium", "edge"}:
            return cast(BrowserKind, kind)
        raise BraveBrowserError(f"Unknown browser kind {kind!r}")

    def _flush_cookies_blocking(self, proc: object) -> None:
        """Hold teardown so Chromium flushes injected session cookies to SQLite."""
        if self._session_flusher is not None:
            self._session_flusher.flush_cookies(proc)
            return
        time.sleep(self._COOKIE_FLUSH_WAIT_SECONDS)

    def __repr__(self) -> str:
        return "BrowserOrchestrator()"
