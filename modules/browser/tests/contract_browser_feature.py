"""Contract: browser protocol ABCs are abstract and not instantiable directly."""
from __future__ import annotations

import inspect

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserLifecycleProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)


class TestBrowserContract:
    """Verify each browser protocol is an abstract base with at least one abstract method."""

    def test_resolver_is_abstract(self) -> None:
        assert inspect.isabstract(IBrowserResolverProtocol)

    def test_selector_is_abstract(self) -> None:
        assert inspect.isabstract(IBrowserSelectorProtocol)

    def test_executor_is_abstract(self) -> None:
        assert inspect.isabstract(IBrowserLifecycleProtocol)

    def test_connector_is_abstract(self) -> None:
        assert inspect.isabstract(IBrowserConnectorProtocol)

    def test_driver_is_abstract(self) -> None:
        assert inspect.isabstract(IBrowserDriverProtocol)
