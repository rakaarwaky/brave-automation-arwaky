"""Source package for the 9router feature.

All 9router layers live flat in this directory (AES701): agent_*,
capabilities_*, its own contract_* and taxonomy_* and utility_* files, and
root_*. The 9router aggregate contract lives in the shared kernel because it
is consumed by the CLI and other features.
"""

from .agent_9router_orchestrator import NineRouterOrchestrator
from .capabilities_agy_9router import AgyNineRouterAutomation
from .capabilities_cline_9router import ClineNineRouterAutomation
from .capabilities_kilocode_9router import KilocodeNineRouterAutomation

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Use a relative import instead.
from .contract_9router_aggregate import INineRouterAggregate
from .contract_9router_protocol import (
    BraveProcess,
    INineRouterAgyProtocol,
    INineRouterClineProtocol,
    INineRouterKilocodeProtocol,
    NineRouterDashboardSession,
)
from .root_9router_container import NineRouterContainer
from .taxonomy_9router_constant import (
    NINE_ROUTER_AGY_PROVIDER,
    NINE_ROUTER_AGY_PROVIDER_PAGE,
    NINE_ROUTER_CALLBACK_HOSTS,
    NINE_ROUTER_CALLBACK_PORT,
    NINE_ROUTER_CLINE_PROVIDER,
    NINE_ROUTER_CLINE_PROVIDER_PAGE,
    NINE_ROUTER_DASHBOARD_PATH,
    NINE_ROUTER_DASHBOARD_URL,
    NINE_ROUTER_DEFAULT_BASE_URL,
    NINE_ROUTER_KILOCODE_PROVIDER,
    NINE_ROUTER_KILOCODE_PROVIDER_PAGE,
    NINE_ROUTER_LOGIN_PATH,
    NINE_ROUTER_PROVIDER_TABLE,
    NINE_ROUTER_STORAGE_DB_PATH,
)
from .utility_9router_sqlite import existing_provider_emails, resolve_db_path
from .utility_profile_credential import (
    load_profile_credentials_from_csv,
    parse_profile_credentials,
    sort_credentials_by_site,
    sort_password_rows,
    sort_profile_names,
    sort_profile_records,
    validate_profile_name,
)
from .utility_profile_guard import (
    brave_is_running,
    close_running_brave,
)

__all__ = [
    "NINE_ROUTER_AGY_PROVIDER",
    "NINE_ROUTER_AGY_PROVIDER_PAGE",
    "NINE_ROUTER_CALLBACK_HOSTS",
    "NINE_ROUTER_CALLBACK_PORT",
    "NINE_ROUTER_CLINE_PROVIDER",
    "NINE_ROUTER_CLINE_PROVIDER_PAGE",
    "NINE_ROUTER_DASHBOARD_PATH",
    "NINE_ROUTER_DASHBOARD_URL",
    "NINE_ROUTER_DEFAULT_BASE_URL",
    "NINE_ROUTER_KILOCODE_PROVIDER",
    "NINE_ROUTER_KILOCODE_PROVIDER_PAGE",
    "NINE_ROUTER_LOGIN_PATH",
    "NINE_ROUTER_PROVIDER_TABLE",
    "NINE_ROUTER_STORAGE_DB_PATH",
    "AgyNineRouterAutomation",
    "BraveProcess",
    "ClineNineRouterAutomation",
    "INineRouterAggregate",
    "INineRouterAgyProtocol",
    "INineRouterClineProtocol",
    "INineRouterKilocodeProtocol",
    "KilocodeNineRouterAutomation",
    "NineRouterContainer",
    "NineRouterDashboardSession",
    "NineRouterOrchestrator",
    "brave_is_running",
    "close_running_brave",
    "existing_provider_emails",
    "load_profile_credentials_from_csv",
    "parse_profile_credentials",
    "resolve_db_path",
    "sort_credentials_by_site",
    "sort_password_rows",
    "sort_profile_names",
    "sort_profile_records",
    "validate_profile_name",
]
