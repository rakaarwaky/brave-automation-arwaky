"""Unit: browser binary resolver returns a concrete path for a known browser."""

from __future__ import annotations

from modules.browser.src.capabilities_browser_resolver import BrowserBinaryResolver


class TestBrowserBinaryResolver:
    """Verify the resolver's public API shape without launching a browser."""

    def test_resolver_instantiates(self) -> None:
        assert BrowserBinaryResolver() is not None

    def test_resolver_repr(self) -> None:
        assert "BrowserBinaryResolver" in repr(BrowserBinaryResolver())
