"""Browser Exec Capability (FR-BAA-009).

Implements IBrowserExecProtocol primitives over a Playwright Page handle
acquired per-profile via BrowserOrchestrator. Calls outside an active
session raise BraveBrowserError rather than auto-launching a browser.

Each primitive is a synchronous call that dispatches to the async Playwright
Page API through the module-level event-loop helper `_run()`.
"""

from __future__ import annotations

import asyncio
import dataclasses
from collections.abc import Mapping
from typing import Any

from modules.shared.src.browser.contract_browser_protocol import IBrowserExecProtocol
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import (
    PageInfo,
    ProfileName,
    TabInfo,
)


# ─── Block 1: Module Declaration ─────────────────────────
class BrowserExecCapability(IBrowserExecProtocol):
    """Capability implementing multi-profile browser execution primitives."""

    def __init__(self) -> None:
        self._active_pages: dict[str, Any] = {}
        self._active_connections: dict[str, Any] = {}

    # ─── Block 2: Module Contract ─────────────────────────
    def new_tab(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Open a new tab in the profile's browser and navigate to url.

        The newly opened tab is registered as the profile's active page, so
        subsequent primitives (goto_url, page_info, etc.) operate on it.
        The ``title`` field is read from the freshly loaded tab.
        """
        page = self._require_page(profile)
        context = page.context

        async def _op() -> dict[str, Any]:
            tab = await context.new_page()
            await tab.goto(url, wait_until="domcontentloaded")
            self._active_pages[str(profile)] = tab
            return {
                "page_id": str(id(tab)),
                "url": url,
                "title": await tab.title(),
            }

        return _run(_op())

    def goto_url(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Navigate the current tab of the profile's browser to url."""
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            await page.goto(url, wait_until="domcontentloaded")
            return {"url": url}

        return _run(_op())

    def page_info(self, profile: ProfileName | str) -> dict[str, Any]:
        """Return current page info: url, title, width, height, etc.

        ``viewport_size`` is ``None`` for headless pages launched with
        ``no_viewport=True``; in that case ``width`` and ``height`` are
        reported as 0.
        """
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            viewport = page.viewport_size or {}
            info = PageInfo(
                url=page.url,
                title=await page.title(),
                width=viewport.get("width", 0),
                height=viewport.get("height", 0),
            )
            return dataclasses.asdict(info)

        return _run(_op())

    def click_at_xy(
        self,
        profile: ProfileName | str,
        x: int,
        y: int,
    ) -> dict[str, Any]:
        """Click at screen coordinates in the profile's browser."""
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            await page.mouse.click(x, y)
            return {"x": x, "y": y}

        return _run(_op())

    def type_text(
        self,
        profile: ProfileName | str,
        text: str,
    ) -> dict[str, Any]:
        """Type text into the focused element of the profile's browser."""
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            await page.keyboard.type(text)
            return {"length": len(text)}

        return _run(_op())

    def js(
        self,
        profile: ProfileName | str,
        code: str,
    ) -> dict[str, Any]:
        """Run JavaScript in the profile's current page."""
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            result = await page.evaluate(code)
            return {"result": result}

        return _run(_op())

    def cdp(
        self,
        profile: ProfileName | str,
        method: str,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a raw Chrome DevTools Protocol command.

        Raises ``BraveBrowserError`` if the page has no associated browser
        context (e.g. a non-browser page) or if the CDP round-trip fails.
        """
        page = self._require_page(profile)
        browser = page.context.browser

        async def _op() -> dict[str, Any]:
            if browser is None:
                raise BraveBrowserError(
                    "Page has no associated browser context for CDP"
                )
            session = await browser.new_browser_cdp_session(page)
            try:
                result = await session.send(
                    method, dict(params) if params is not None else {}
                )
            finally:
                await session.detach()
            return {"method": method, "result": result}

        return _run(_op())

    def wait_for_load(self, profile: ProfileName | str) -> dict[str, Any]:
        """Wait for the profile's current page to finish loading."""
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            await page.wait_for_load_state("load")
            return {"url": page.url}

        return _run(_op())

    def list_tabs(self, profile: ProfileName | str) -> dict[str, Any]:
        """List all open tabs in the profile's browser."""
        page = self._require_page(profile)
        context = page.context

        async def _op() -> dict[str, Any]:
            tabs = [
                dataclasses.asdict(
                    TabInfo(page_id=str(id(p)), url=p.url, title=await p.title())
                )
                for p in context.pages
            ]
            return {"tabs": tabs}

        return _run(_op())

    def screenshot(
        self, profile: ProfileName | str, full_page: bool = True
    ) -> dict[str, Any]:
        """Capture a screenshot of the profile's current browser view.

        Returns ``{"data": <raw png bytes>, "bytes": N, "full_page": bool}``
        so callers can persist or transmit the image.
        """
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            data = await page.screenshot(full_page=full_page)
            return {
                "data": data,
                "bytes": len(data),
                "full_page": full_page,
            }

        return _run(_op())

    # ─── Block 3: Module Helpers ─────────────────────────
    def bind_page(self, profile: ProfileName | str, page: Any) -> None:
        """Register an active Page handle for a profile's session."""
        self._active_pages.update({str(profile): page})

    def bind_connection(self, profile: ProfileName | str, conn: Any) -> None:
        """Register the CDP connection for a profile's attach-only session.

        The connection is closed by ``release_page`` so attach-only sessions
        do not leak Playwright/CDP resources.
        """
        self._active_connections.update({str(profile): conn})

    def release_page(self, profile: ProfileName | str) -> None:
        """Remove the Page handle for a profile's session.

        If a CDP connection was registered via ``bind_connection``, close it
        first so attach-only sessions release their Playwright/CDP resources.
        """
        key = str(profile)
        conn = self._active_connections.pop(key, None)
        if conn is not None:
            try:
                asyncio.run(conn.__aexit__(None, None, None))
            except (OSError, RuntimeError):
                pass
        self._active_pages.pop(key, None)

    def has_page(self, profile: ProfileName | str) -> bool:
        """Return True if a Page handle is bound for the profile's session."""
        return str(profile) in self._active_pages

    def __repr__(self) -> str:
        return "BrowserExecCapability()"

    def _require_page(self, profile: ProfileName | str) -> Any:
        """Return the Page handle for an active session; raise outside one."""
        key = str(profile)
        page = self._active_pages.get(key)
        if page is None:
            raise BraveBrowserError(
                f"No active browser session for profile {key!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )
        return page


def _run(coro: Any) -> Any:
    """Await an async Playwright operation synchronously.

    Raises ``BraveBrowserError`` if called from inside a running event loop,
    or wraps any non-``BraveBrowserError`` exception raised by the awaited
    operation (e.g. ``playwright.Error``, ``TimeoutError``, ``OSError``) so
    callers only see ``BraveBrowserError``.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        try:
            return asyncio.run(coro)
        except BraveBrowserError:
            raise
        except Exception as exc:
            raise BraveBrowserError(str(exc)) from exc
    raise BraveBrowserError(
        "BrowserExecCapability primitives are synchronous and must not be "
        "called from inside a running event loop; use the async orchestrator "
        "flow instead."
    )
