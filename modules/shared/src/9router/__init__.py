"""9router feature shared kernel subpackage.

Note: the directory is named ``9router`` but Python package names cannot start
with a digit, so this package is imported as ``modules.shared.src.ninerouter``
(a ``sys.modules`` alias registered in ``modules/shared/src/__init__.py``).
"""

from .contract_9router_aggregate import (
    INineRouterAggregate,
)
from .contract_9router_protocol import (
    INineRouterAgyProtocol,
    INineRouterClineProtocol,
    INineRouterKilocodeProtocol,
    NineRouterDashboardSession,
)
from .taxonomy_9router_constant import (
    NINE_ROUTER_DASHBOARD_URL,
    NINE_ROUTER_DEFAULT_BASE_URL,
)
from .utility_9router_sqlite import (
    existing_provider_emails,
    resolve_db_path,
)

__all__ = [
    "NINE_ROUTER_DASHBOARD_URL",
    "NINE_ROUTER_DEFAULT_BASE_URL",
    "INineRouterAggregate",
    "INineRouterAgyProtocol",
    "INineRouterClineProtocol",
    "INineRouterKilocodeProtocol",
    "NineRouterDashboardSession",
    "existing_provider_emails",
    "resolve_db_path",
]

_layer_symbols = {name: globals()[name] for name in __all__}
