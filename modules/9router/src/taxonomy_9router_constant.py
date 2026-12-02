"""9router-specific constants for provider-connection automation.

AES taxonomy `_constant`: pure literals only, no I/O, no computed values.

9router (port 20128) is the second supported gateway vendor alongside
OmniRoute. It is a Next.js app whose runtime data lives in SQLite at
``~/.9router/db/data.sqlite`` (see omniroute skill ``references/sync.md``).
Unlike OmniRoute's ``provider_connections`` table (``payload`` JSON), 9router
uses a camelCase ``providerConnections`` table with a first-class ``email``
column. The dashboard is served at ``/dashboard/`` and login at ``/login``.
"""

# ─── Dashboard ──────────────────────────────────────────────────────────
# Default 9router base URL (port 20128); dashboard at /dashboard/, login at /login.
NINE_ROUTER_DEFAULT_BASE_URL: str = "http://localhost:20128"
NINE_ROUTER_DASHBOARD_PATH: str = "/dashboard/"
NINE_ROUTER_DASHBOARD_URL: str = "http://localhost:20128/dashboard/"
NINE_ROUTER_LOGIN_PATH: str = "/login"

# ─── Provider pages (9router reuses the OmniRoute provider-dialog flow) ──
# Antigravity provider page in 9router.
NINE_ROUTER_AGY_PROVIDER_PAGE: str = "/dashboard/providers/antigravity"
# Cline provider page in 9router.
NINE_ROUTER_CLINE_PROVIDER_PAGE: str = "/dashboard/providers/cline"
# Kilo Code provider page in 9router.
NINE_ROUTER_KILOCODE_PROVIDER_PAGE: str = "/dashboard/providers/kilocode"

# ─── Provider keys in the providerConnections table ─────────────────────
# 9router names the Antigravity provider ``antigravity`` (OmniRoute uses ``agy``).
NINE_ROUTER_AGY_PROVIDER: str = "antigravity"
# Cline provider key.
NINE_ROUTER_CLINE_PROVIDER: str = "cline"
# Kilo Code provider key.
NINE_ROUTER_KILOCODE_PROVIDER: str = "kilocode"

# ─── Local storage ──────────────────────────────────────────────────────
# 9router runtime SQLite database (not the JSON exports under config/).
NINE_ROUTER_STORAGE_DB_PATH: str = "~/.9router/db/data.sqlite"
# Provider-connection table name (camelCase in 9router).
NINE_ROUTER_PROVIDER_TABLE: str = "providerConnections"

# ─── OAuth callback (mirrors the OmniRoute provider-dialog flow) ────────
# Local OAuth callback port used by the provider dialogs.
NINE_ROUTER_CALLBACK_PORT: int = 7777
# Host fragments that indicate an OAuth callback landed.
NINE_ROUTER_CALLBACK_HOSTS: tuple[str, ...] = (
    "127.0.0.1:7777/callback",
    "localhost:7777/callback",
)
