"""Browser feature shared kernel subpackage."""

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserDriverProtocol,
    IBrowserExecutorProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
)

__all__ = [
    "IBrowserAggregate",
    "IBrowserConnectorProtocol",
    "IBrowserDriverProtocol",
    "IBrowserExecutorProtocol",
    "IBrowserResolverProtocol",
    "IBrowserSelectorProtocol",
]
