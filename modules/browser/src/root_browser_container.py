"""Browser Feature DI Container.

Wires browser capabilities (Resolver, Selector, Executor, Connector, Exec)
to BrowserOrchestrator and provides driver access.
"""

from __future__ import annotations

from typing import Any, cast

from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.browser.src.capabilities_browser_connector import BrowserCdpConnector
from modules.browser.src.capabilities_browser_exec import BrowserExecCapability
from modules.browser.src.capabilities_browser_executor import BrowserProcessExecutor
from modules.browser.src.capabilities_browser_kind_selector import BrowserKindSelector
from modules.browser.src.capabilities_browser_resolver import BrowserBinaryResolver
from modules.browser.src.capabilities_browser_screenshot import (
    BrowserScreenshotCapability,
)
from modules.browser.src.capabilities_browser_selector import BrowserPortSelector
from modules.browser.src.capabilities_browser_session_flush import BrowserSessionFlusher
from modules.shared.src.browser.contract_browser_aggregate import (
    IBrowserAggregate,
)
from modules.shared.src.browser.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserExecutorProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import PortNumber, ProfileName


class BraveProcessManager(IBrowserDriverProtocol):
    """Backward-compatible driver adapter delegating to modular capabilities."""

    def __init__(self, port: PortNumber | int = 0) -> None:
        self.port: PortNumber = PortNumber(port)
        self._resolver: IBrowserResolverProtocol = BrowserBinaryResolver()
        self._selector: IBrowserSelectorProtocol = BrowserPortSelector()
        self._executor: IBrowserExecutorProtocol = BrowserProcessExecutor()
        self._connector: IBrowserConnectorProtocol = BrowserCdpConnector()
        self.proc: Any = None

    def start(
        self, profile: ProfileName | str | None = None, headless: bool = False
    ) -> Any:
        bin_path, args = self._resolver.resolve_binary("brave")
        if self.port <= 0:
            self.port = self._selector.select_free_port()
        self.proc = self._executor.execute_process(
            bin_path, args, self.port, profile, headless
        )
        return self.proc

    def stop(self) -> None:
        if self.proc is not None:
            self._executor.terminate_process(self.proc)
            self.proc = None

    def connect(self) -> Any:
        return self._connector.connect_cdp(self.port)

    def is_running(self) -> bool:
        return self._executor.is_process_running(self.proc)


class BrowserContainer:
    """DI container wiring browser capabilities to orchestrators."""

    def __init__(self, port: int = 0) -> None:
        self.resolver: IBrowserResolverProtocol = BrowserBinaryResolver()
        self.selector: IBrowserSelectorProtocol = BrowserPortSelector()
        self.executor: IBrowserExecutorProtocol = BrowserProcessExecutor()
        self.connector: IBrowserConnectorProtocol = BrowserCdpConnector()
        self.session_flusher: IBrowserSessionFlushProtocol = BrowserSessionFlusher()
        self.kind_selector: IBrowserKindSelectorProtocol = BrowserKindSelector()
        self.exec_capability: BrowserExecCapability = BrowserExecCapability()
        self.screenshot_capability: BrowserScreenshotCapability = (
            BrowserScreenshotCapability()
        )
        self.orchestrator: BrowserOrchestrator = BrowserOrchestrator(
            resolver=self.resolver,
            selector=self.selector,
            executor=self.executor,
            connector=self.connector,
            session_flusher=self.session_flusher,
            kind_selector=self.kind_selector,
            exec_capability=self.exec_capability,
        )
        self.driver: IBrowserDriverProtocol = BraveProcessManager(port=port)

    def get_orchestrator(self) -> IBrowserAggregate:
        """Return initialized browser domain aggregate."""
        return self.orchestrator

    def get_browser_exec(self) -> IBrowserExecOrchestrator:
        """Return initialized browser execution domain aggregate.

        Browser execution primitives are absorbed into ``BrowserOrchestrator``
        behind the single aggregate, so this returns the same orchestrator.
        """
        return cast(IBrowserExecOrchestrator, self.orchestrator)

    def get_exec_capability(self) -> BrowserExecCapability:
        """Return browser execution capability."""
        return self.exec_capability

    def get_screenshot_capability(self) -> BrowserScreenshotCapability:
        """Return browser screenshot capability."""
        return self.screenshot_capability

    def get_driver(self) -> IBrowserDriverProtocol:
        """Return backward-compatible browser driver."""
        return self.driver

    def get_session_flusher(self) -> IBrowserSessionFlushProtocol:
        """Return the CDP session cookie flush capability."""
        return self.session_flusher

    def get_kind_selector(self) -> IBrowserKindSelectorProtocol:
        """Return the browser kind selection capability."""
        return self.kind_selector
