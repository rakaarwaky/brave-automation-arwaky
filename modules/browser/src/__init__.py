"""Browser Feature Module implementation."""

from .agent_browser_orchestrator import BrowserOrchestrator
from .capabilities_browser_connector import BraveConnection, BrowserCdpConnector
from .capabilities_browser_executor import BrowserProcessExecutor
from .capabilities_browser_resolver import BrowserBinaryResolver, detect_browser_bin
from .capabilities_browser_selector import BrowserPortSelector, find_free_port
from .root_browser_container import BraveProcessManager, BrowserContainer

__all__ = [
    "BraveConnection",
    "BraveProcessManager",
    "BrowserBinaryResolver",
    "BrowserCdpConnector",
    "BrowserContainer",
    "BrowserOrchestrator",
    "BrowserPortSelector",
    "BrowserProcessExecutor",
    "detect_browser_bin",
    "find_free_port",
]
