"""
Contract tests for Browser feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""

from __future__ import annotations

import inspect

from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.browser.src.capabilities_browser_connector import BrowserCdpConnector
from modules.browser.src.capabilities_browser_lifecycle import BrowserProcessExecutor
from modules.browser.src.capabilities_browser_resolver import BrowserBinaryResolver
from modules.browser.src.capabilities_browser_selector import BrowserPortSelector
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserLifecycleProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)

from modules.shared.src.common.taxonomy_common_vo import PortNumber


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
        assert issubclass(BrowserProcessExecutor, IBrowserLifecycleProtocol)
        executor = BrowserProcessExecutor()
        assert isinstance(executor, IBrowserLifecycleProtocol)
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
        assert hasattr(orchestrator, "execute")
        assert callable(orchestrator.execute)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(BrowserBinaryResolver)
        assert not inspect.isabstract(BrowserPortSelector)
        assert not inspect.isabstract(BrowserProcessExecutor)
        assert not inspect.isabstract(BrowserCdpConnector)
        assert not inspect.isabstract(BrowserOrchestrator)

    def test_browser_orchestrator_execute_accepts_attach_only_and_cdp_port(
        self,
    ) -> None:
        """IBrowserAggregate.execute must accept attach_only and cdp_port params."""
        orchestrator = BrowserOrchestrator(
            resolver=BrowserBinaryResolver(),
            selector=BrowserPortSelector(),
            executor=BrowserProcessExecutor(),
            connector=BrowserCdpConnector(),
        )
        # These kwargs must be accepted without TypeError
        ctx = orchestrator.execute(
            profile="profile-1",
            headless=False,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        assert ctx is not None

        # Defaults must still work
        ctx2 = orchestrator.execute(profile="profile-1")
        assert ctx2 is not None

    def test_ibrowser_aggregate_signature_has_attach_only_and_cdp_port(self) -> None:
        """IBrowserAggregate.execute abstract signature includes attach_only and cdp_port."""
        import inspect as _inspect

        sig = _inspect.signature(IBrowserAggregate.execute)
        assert "attach_only" in sig.parameters
        assert "cdp_port" in sig.parameters
        assert sig.parameters["attach_only"].default is False
        assert sig.parameters["cdp_port"].default is None
