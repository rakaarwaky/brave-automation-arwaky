"""Browser CDP Connection and Session Connector Capability (FR-004).

Manages remote DevTools Protocol (CDP) connections via Playwright.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncContextManager

if TYPE_CHECKING:
    from playwright.async_api import Browser, Page, Playwright, async_playwright
else:
    try:
        from playwright.async_api import Browser, Page, Playwright, async_playwright
    except ImportError:
        async_playwright = None
        Browser = object
        Page = object
        Playwright = object

from modules.shared.src.contract_browser_protocol import IBrowserConnectorProtocol
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import PortNumber


class BraveConnection:
    """Async context manager managing connection lifecycle to a running browser via CDP."""

    def __init__(self, port: PortNumber) -> None:
        self.port = port
        self.pw: Any = None
        self.browser: Any = None

    async def __aenter__(self) -> Page:
        """Connect over CDP and return primary Page object."""
        if async_playwright is None:
            raise BraveBrowserError("Playwright is not installed or available in this environment.")
        try:
            self.pw = await async_playwright().start()
            self.browser = await self.pw.chromium.connect_over_cdp(f"http://127.0.0.1:{self.port}")
            context = self.browser.contexts[0]
            page = context.pages[0] if context.pages else await context.new_page()
            await page.set_viewport_size({"width": 1280, "height": 800})
            return page
        except Exception as exc:
            await self._cleanup()
            raise BraveBrowserError(f"Failed to connect to browser CDP on port {self.port}: {exc}") from exc

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Ensure resources are cleanly released upon context exit."""
        await self._cleanup()

    async def _cleanup(self) -> None:
        """Internal helper releasing browser and playwright handles."""
        if self.browser:
            try:
                await self.browser.close()
            except Exception:
                pass
            self.browser = None
        if self.pw:
            try:
                await self.pw.stop()
            except Exception:
                pass
            self.pw = None

    def __repr__(self) -> str:
        return f"BraveConnection(port={self.port})"


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserCdpConnector(IBrowserConnectorProtocol):
    """Capability implementing Playwright CDP connection management."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def connect_cdp(self, port: PortNumber) -> AsyncContextManager[Page]:
        """Establish CDP connection context yielding active Page."""
        return BraveConnection(port)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "BrowserCdpConnector()"
