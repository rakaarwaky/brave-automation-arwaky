"""E2E: full request/response lifecycle for a browser aggregate operation.

The browser aggregate exposes an async context manager, not a typed request/response.
"""
from __future__ import annotations

from modules.browser.src.root_browser_container import BrowserContainer
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate


class TestBrowserAggregateLifecycle:
    def test_container_provides_aggregate(self) -> None:
        assert isinstance(BrowserContainer().get_orchestrator(), IBrowserAggregate)
