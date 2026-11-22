"""Browser Screenshot Capability (FR-BAA-009).

Implements screenshot capture primitive of IBrowserExecProtocol.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

from modules.shared.src.browser.contract_browser_protocol import IBrowserExecProtocol
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import ProfileName


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserScreenshotCapability(IBrowserExecProtocol):
    """Capability capturing screenshots for the profile's current view."""

    def __init__(self) -> None:
        self._active_pages: dict[str, Any] = {}
        self._active_connections: dict[str, Any] = {}

    # ─── Block 2: Module Contract ─────────────────────────────
    def new_tab(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError("new_tab not supported on BrowserScreenshotCapability")

    def goto_url(
        self,
        profile: ProfileName | str,
        url: str,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError("goto_url not supported on BrowserScreenshotCapability")

    def page_info(self, profile: ProfileName | str) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError(
            "page_info not supported on BrowserScreenshotCapability"
        )

    def click_at_xy(
        self,
        profile: ProfileName | str,
        x: int,
        y: int,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError(
            "click_at_xy not supported on BrowserScreenshotCapability"
        )

    def type_text(
        self,
        profile: ProfileName | str,
        text: str,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError(
            "type_text not supported on BrowserScreenshotCapability"
        )

    def js(
        self,
        profile: ProfileName | str,
        code: str,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError("js not supported on BrowserScreenshotCapability")

    def cdp(
        self,
        profile: ProfileName | str,
        method: str,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError("cdp not supported on BrowserScreenshotCapability")

    def wait_for_load(self, profile: ProfileName | str) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError(
            "wait_for_load not supported on BrowserScreenshotCapability"
        )

    def list_tabs(self, profile: ProfileName | str) -> dict[str, Any]:
        """Not supported on screenshot capability."""
        raise BraveBrowserError(
            "list_tabs not supported on BrowserScreenshotCapability"
        )

    def screenshot(
        self, profile: ProfileName | str, full_page: bool = True
    ) -> dict[str, Any]:
        """Capture a screenshot of the profile's current browser view.

        Returns ``{"data": <raw png bytes>, "bytes": N, "full_page": bool}``.
        The ``bytes`` field counts PNG bytes (kept for parity with the legacy
        shape); ``data`` carries the actual image for callers that save or
        transmit it.
        """
        page = self._require_page(profile)

        async def _op() -> dict[str, Any]:
            data = await page.screenshot(full_page=full_page)
            return {
                "data": data,
                "bytes": len(data),
                "full_page": full_page,
            }

        return _run_sync(_op())

    # ─── Block 3: Module Helpers ─────────────────────────
    def bind_page(self, profile: ProfileName | str, page: Any) -> None:
        """Register an active Page handle for a profile's session."""
        self._active_pages.update({str(profile): page})

    def bind_connection(self, profile: ProfileName | str, conn: Any) -> None:
        """Register a CDP connection for a profile's attach-only session.

        The connection is closed by ``release_page`` so attach-only sessions
        do not leak Playwright/CDP resources.
        """
        self._active_connections.update({str(profile): conn})

    def release_page(self, profile: ProfileName | str) -> None:
        """Remove the Page handle for a profile's session.

        Closes any CDP connection registered via ``bind_connection`` before
        dropping the page handle.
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

    def __repr__(self) -> str:
        return "BrowserScreenshotCapability()"


def _run_sync(coro: Any) -> Any:
    """Await an async Playwright operation synchronously.

    Raises ``BraveBrowserError`` if called from inside a running event loop
    or if the awaited operation raises a non-``BraveBrowserError`` exception.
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
        "BrowserScreenshotCapability primitives are synchronous and must not be "
        "called from inside a running event loop; use the async orchestrator "
        "flow instead."
    )
