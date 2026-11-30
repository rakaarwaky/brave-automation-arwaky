"""
Shared primitives, errors, types, constants, fs utilities, and logging.

The implementation lives in the ``common`` subpackage; this module re-exports
the public surface so existing ``modules.shared.src.<name>`` imports keep
working.
"""

from .common import taxonomy_common_constant as constants
from .common import taxonomy_common_error as errors
from .common import taxonomy_common_vo as types
from .common import utility_common_fs as fsutil
from .common import utility_common_logger as logger_module
from .common import utility_common_totp as totp
from .common.taxonomy_common_constant import (
    APP_NAME,
    DEFAULT_CACHE,
    DEFAULT_CONFIG,
    DEFAULT_LOG,
    DEFAULT_OUTPUT,
    DEFAULT_SESSION,
    DEFAULT_VENV,
    LOG_FILE,
    XDG_CACHE_HOME,
    XDG_CONFIG_HOME,
    XDG_CONFIG_ROOT,
    XDG_DATA_HOME,
    XDG_DATA_ROOT,
    XDG_STATE_HOME,
)
from .common.taxonomy_common_error import (
    BraveAutomationError,
    BraveBrowserError,
    ConfigurationError,
    PasswordManagerError,
    ProfileError,
)
from .common.taxonomy_common_vo import (
    ProfileCreds,
    ProfileOutcome,
    ProfileStatus,
)
from .common.utility_common_fs import (
    copy_private_file,
    ensure_private_dir,
    ensure_private_file,
    write_private_text,
)
from .common.utility_common_logger import configure_logger, get_logger, logger
from .common.utility_common_path import (
    platform_default,
    resolve_base_dir,
)
from .common.utility_common_totp import generate_totp, validate_totp_secret
from .common.utility_profile_credential import (
    load_profile_credentials_from_csv,
    parse_profile_credentials,
    sort_credentials_by_site,
    sort_password_rows,
    sort_profile_names,
    sort_profile_records,
    validate_profile_name,
)
from .common.utility_profile_port_registry import (
    clear_port_entry,
    read_port_entry,
    write_port_entry,
)

__all__ = [
    "APP_NAME",
    "DEFAULT_CACHE",
    "DEFAULT_CONFIG",
    "DEFAULT_LOG",
    "DEFAULT_OUTPUT",
    "DEFAULT_SESSION",
    "DEFAULT_VENV",
    "LOG_FILE",
    "XDG_CACHE_HOME",
    "XDG_CONFIG_HOME",
    "XDG_CONFIG_ROOT",
    "XDG_DATA_HOME",
    "XDG_DATA_ROOT",
    "XDG_STATE_HOME",
    "BraveAutomationError",
    "BraveBrowserError",
    "ConfigurationError",
    "PasswordManagerError",
    "ProfileCreds",
    "ProfileError",
    "ProfileOutcome",
    "ProfileStatus",
    "clear_port_entry",
    "configure_logger",
    "constants",
    "copy_private_file",
    "ensure_private_dir",
    "ensure_private_file",
    "errors",
    "fsutil",
    "generate_totp",
    "get_logger",
    "load_profile_credentials_from_csv",
    "logger",
    "logger_module",
    "parse_profile_credentials",
    "platform_default",
    "read_port_entry",
    "resolve_base_dir",
    "sort_credentials_by_site",
    "sort_password_rows",
    "sort_profile_names",
    "sort_profile_records",
    "totp",
    "types",
    "validate_profile_name",
    "validate_totp_secret",
    "write_port_entry",
    "write_private_text",
]


# ─── 9router shared kernel ──────────────────────────────────────────────
# The directory is named ``9router`` but Python package names cannot start
# with a digit. Register a ``ninerouter`` alias so callers can use normal
# ``from modules.shared.src.ninerouter... import`` syntax.
import sys as _sys
from importlib import import_module as _import_module

_ninerouter = _import_module("modules.shared.src.9router")
_sys.modules.setdefault("modules.shared.src.ninerouter", _ninerouter)

# The 9router feature module (modules/9router) is not a valid Python package
# name either. Import it so its submodules resolve, and expose it under a
# digit-safe alias for ``from ... import`` syntax.
_feature_9router = _import_module("modules.9router")
_sys.modules.setdefault("modules.feature_9router", _feature_9router)
