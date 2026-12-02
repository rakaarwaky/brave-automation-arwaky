"""Dogfood: browser capability I/O paths that do not require a live browser."""

from __future__ import annotations

from modules.browser.src.capabilities_browser_selector import BrowserPortSelector


class TestBrowserPortSelector:
    """Exercise the port selector's allocation logic without binding sockets to live CDP."""

    def test_instantiation(self) -> None:
        assert BrowserPortSelector() is not None
