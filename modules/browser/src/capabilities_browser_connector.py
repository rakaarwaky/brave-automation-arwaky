"""Browser CDP Connection and Session Connector Capability (FR-004).

Manages remote DevTools Protocol (CDP) connections via Playwright.
"""

from __future__ import annotations

import asyncio
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from playwright.async_api import Browser, Page, Playwright, async_playwright
    from playwright.async_api import Error as PlaywrightError
else:
    try:
        from playwright.async_api import Browser, Page, Playwright, async_playwright
        from playwright.async_api import Error as PlaywrightError
    except ImportError:
        async_playwright = None
        Browser = object
        Page = object
        Playwright = object
        PlaywrightError = Exception

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import PortNumber
from modules.shared.src.common.utility_common_logger import logger


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserCdpConnector(IBrowserConnectorProtocol):
    """Capability implementing Playwright CDP connection management."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def connect_cdp(self, port: PortNumber) -> AbstractAsyncContextManager[Page]:
        """Establish CDP connection context yielding active Page."""
        return BraveConnection(port)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "BrowserCdpConnector()"


# ─── Block 3: Implementation Helpers ──────────────────────
class BraveConnection:
    """Async context manager managing connection lifecycle to a running browser via CDP."""

    def __init__(self, port: PortNumber) -> None:
        self.port = port
        self.pw: Any = None
        self.browser: Any = None

    async def __aenter__(self) -> Page:
        """Connect over CDP with bounded retries and return primary Page object."""
        if async_playwright is None:
            raise BraveBrowserError(
                "Playwright is not installed or available in this environment."
            )
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                self.pw = await async_playwright().start()
                self.browser = await self.pw.chromium.connect_over_cdp(
                    f"http://127.0.0.1:{self.port}"
                )
                context = self.browser.contexts[0]
                page = context.pages[0] if context.pages else await context.new_page()
                await page.set_viewport_size({"width": 1280, "height": 800})
                return page
            except (
                PlaywrightError,
                OSError,
                ConnectionError,
                RuntimeError,
                TimeoutError,
            ) as exc:
                last_exc = exc
                await self._cleanup()
                if attempt < 2:
                    await asyncio.sleep(0.5 * (2**attempt))
        raise BraveBrowserError(
            f"Failed to connect to browser CDP on port {self.port} after retries: {last_exc}"
        ) from last_exc

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        """Ensure resources are cleanly released upon context exit."""
        await self._cleanup()

    async def _cleanup(self) -> None:
        """Internal helper releasing browser and playwright handles."""
        if self.browser:
            try:
                # Ask Chromium to shut down gracefully via CDP so cookies,
                # Local Storage, Web Data and other SQLite state are flushed
                # to the profile directory on disk before the process exits.
                session = await self.browser.new_browser_cdp_session()
                try:
                    await session.send("Browser.close")
                except (PlaywrightError, OSError, ConnectionError, RuntimeError):
                    pass
                try:
                    await session.detach()
                except (PlaywrightError, OSError, ConnectionError, RuntimeError):
                    pass
            except (PlaywrightError, OSError, ConnectionError, RuntimeError):
                pass
            self.browser = None
        if self.pw:
            try:
                await self.pw.stop()
            except (PlaywrightError, OSError, ConnectionError, RuntimeError) as exc:
                logger.warning(
                    "Playwright driver stop failed during cleanup",
                    port=self.port,
                    error=str(exc),
                )
            self.pw = None

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return f"BraveConnection(port={self.port})"
