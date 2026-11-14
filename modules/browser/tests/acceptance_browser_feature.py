"""Acceptance: FR-BROWSER-001 — browser binary resolution contract."""
from __future__ import annotations

from modules.browser.src.capabilities_browser_resolver import BrowserBinaryResolver


class TestBrowserBinaryAcceptance:
    def test_resolver_returns_a_path_or_raises(self) -> None:
        resolver = BrowserBinaryResolver()
        from modules.shared.src.common.taxonomy_common_error import ConfigurationError
        try:
            result = resolver.resolve_binary("brave")
        except ConfigurationError:
            return  # no browser binary installed in the test environment
        assert result is not None
