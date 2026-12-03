"""Browser Feature Module implementation.

All browser layers live flat in this directory (AES701): agent_*,
capabilities_*, its own contract_* and utility_* files, and root_*.
"""

from . import capabilities_browser_connector as connector
from . import capabilities_browser_executor as executor
from . import capabilities_browser_kind_selector as kind_selector
from . import capabilities_browser_lifecycle as lifecycle
from . import capabilities_browser_resolver as resolver
from . import capabilities_browser_selector as selector
from . import capabilities_browser_session_flush as session_flush
from .agent_browser_orchestrator import BrowserOrchestrator
from .capabilities_browser_connector import BraveConnection, BrowserCdpConnector
from .capabilities_browser_executor import BrowserExecCapability
from .capabilities_browser_kind_selector import BrowserKindSelector
from .capabilities_browser_lifecycle import BrowserProcessExecutor
from .capabilities_browser_resolver import BrowserBinaryResolver, detect_browser_bin
from .capabilities_browser_selector import BrowserPortSelector, find_free_port
from .capabilities_browser_session_flush import BrowserSessionFlusher
from .contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserExecProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserLifecycleProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)
from .root_browser_container import BraveProcessManager, BrowserContainer
from .utility_profile_port_registry import (
    clear_port_entry,
    read_port_entry,
    write_port_entry,
)

__all__ = [
    "BraveConnection",
    "BraveProcessManager",
    "BrowserBinaryResolver",
    "BrowserCdpConnector",
    "BrowserContainer",
    "BrowserExecCapability",
    "BrowserKindSelector",
    "BrowserOrchestrator",
    "BrowserPortSelector",
    "BrowserProcessExecutor",
    "BrowserSessionFlusher",
    "IBrowserConnectorProtocol",
    "IBrowserDriverProtocol",
    "IBrowserExecProtocol",
    "IBrowserKindSelectorProtocol",
    "IBrowserLifecycleProtocol",
    "IBrowserResolverProtocol",
    "IBrowserSelectorProtocol",
    "IBrowserSessionFlushProtocol",
    "clear_port_entry",
    "connector",
    "detect_browser_bin",
    "executor",
    "find_free_port",
    "kind_selector",
    "lifecycle",
    "read_port_entry",
    "resolver",
    "selector",
    "session_flush",
    "write_port_entry",
]
