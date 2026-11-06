"""Browser feature shared kernel subpackage."""

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserExecutorProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)

__all__ = [
    "IBrowserAggregate",
    "IBrowserConnectorProtocol",
    "IBrowserDriverProtocol",
    "IBrowserExecutorProtocol",
    "IBrowserKindSelectorProtocol",
    "IBrowserResolverProtocol",
    "IBrowserSelectorProtocol",
    "IBrowserSessionFlushProtocol",
]
