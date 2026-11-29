"""Browser feature shared kernel subpackage."""

from modules.shared.src.browser.contract_browser_aggregate import (
    IBrowserAggregate,
)
from modules.shared.src.browser.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserExecProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserLifecycleProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)

__all__ = [
    "IBrowserAggregate",
    "IBrowserConnectorProtocol",
    "IBrowserDriverProtocol",
    "IBrowserExecOrchestrator",
    "IBrowserExecProtocol",
    "IBrowserKindSelectorProtocol",
    "IBrowserLifecycleProtocol",
    "IBrowserResolverProtocol",
    "IBrowserSelectorProtocol",
    "IBrowserSessionFlushProtocol",
]
