"""Integration: browser DI container wires the orchestrator behind the aggregate."""
from __future__ import annotations

from modules.browser.src.root_browser_container import BrowserContainer
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate


class TestBrowserContainer:
    """Verify the container builds a usable orchestrator without launching a browser."""

    def test_container_provides_aggregate(self) -> None:
        container = BrowserContainer()
        assert isinstance(container.get_orchestrator(), IBrowserAggregate)
