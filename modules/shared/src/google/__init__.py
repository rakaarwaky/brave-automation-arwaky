"""Google feature shared kernel subpackage."""

from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.google.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)

__all__ = [
    "IGoogleAggregate",
    "IGoogleLoginProtocol",
    "IGoogleLogoutProtocol",
    "IGoogleSessionProtocol",
]
