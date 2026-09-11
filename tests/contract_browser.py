"""
Contract tests for Browser feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.browser.src.capabilities_browser_connector import BrowserCdpConnector
from modules.browser.src.capabilities_browser_executor import BrowserProcessExecutor
from modules.browser.src.capabilities_browser_resolver import BrowserBinaryResolver
from modules.browser.src.capabilities_browser_selector import BrowserPortSelector
from modules.shared.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecutorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)


class TestBrowserContract:
    """Validate browser capabilities and orchestrators against contract ABCs."""

    def test_browser_resolver_implements_protocol(self) -> None:
        assert issubclass(BrowserBinaryResolver, IBrowserResolverProtocol)
        resolver = BrowserBinaryResolver()
        assert isinstance(resolver, IBrowserResolverProtocol)
        assert hasattr(resolver, "resolve_binary")
        assert callable(resolver.resolve_binary)

    def test_browser_selector_implements_protocol(self) -> None:
        assert issubclass(BrowserPortSelector, IBrowserSelectorProtocol)
        selector = BrowserPortSelector()
        assert isinstance(selector, IBrowserSelectorProtocol)
        assert hasattr(selector, "select_free_port")
        assert callable(selector.select_free_port)

    def test_browser_executor_implements_protocol(self) -> None:
        assert issubclass(BrowserProcessExecutor, IBrowserExecutorProtocol)
        executor = BrowserProcessExecutor()
        assert isinstance(executor, IBrowserExecutorProtocol)
        assert hasattr(executor, "execute_process")
        assert hasattr(executor, "terminate_process")
        assert hasattr(executor, "is_process_running")
        assert callable(executor.execute_process)
        assert callable(executor.terminate_process)
        assert callable(executor.is_process_running)

    def test_browser_connector_implements_protocol(self) -> None:
        assert issubclass(BrowserCdpConnector, IBrowserConnectorProtocol)
        connector = BrowserCdpConnector()
        assert isinstance(connector, IBrowserConnectorProtocol)
        assert hasattr(connector, "connect_cdp")
        assert callable(connector.connect_cdp)

    def test_browser_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(BrowserOrchestrator, IBrowserAggregate)
        orchestrator = BrowserOrchestrator(
            resolver=BrowserBinaryResolver(),
            selector=BrowserPortSelector(),
            executor=BrowserProcessExecutor(),
            connector=BrowserCdpConnector(),
        )
        assert isinstance(orchestrator, IBrowserAggregate)
        assert hasattr(orchestrator, "open_session")
        assert hasattr(orchestrator, "start_browser")
        assert hasattr(orchestrator, "stop_browser")
        assert hasattr(orchestrator, "is_running")
        assert callable(orchestrator.open_session)
        assert callable(orchestrator.start_browser)
        assert callable(orchestrator.stop_browser)
        assert callable(orchestrator.is_running)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(BrowserBinaryResolver)
        assert not inspect.isabstract(BrowserPortSelector)
        assert not inspect.isabstract(BrowserProcessExecutor)
        assert not inspect.isabstract(BrowserCdpConnector)
        assert not inspect.isabstract(BrowserOrchestrator)
