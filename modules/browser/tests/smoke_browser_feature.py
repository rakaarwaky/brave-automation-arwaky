"""Smoke: the browser feature module imports and exposes its public capability classes."""

from __future__ import annotations

from modules.browser.src import capabilities_browser_connector


class TestBrowserSmoke:
    def test_connector_module_exposes_protocol(self) -> None:
        assert hasattr(capabilities_browser_connector, "BrowserCdpConnector")
