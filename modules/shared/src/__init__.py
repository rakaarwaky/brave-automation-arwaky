"""
Shared kernel for the baa feature modules.

The flat ``modules/shared/src`` directory holds only the multi-consumer
kernel items (AES701 purity): the shared ``taxonomy_*`` primitives, the
shared ``utility_*`` helpers, and the ``contract_*`` aggregates whose
implementors live in multiple feature modules. Single-consumer files
(each feature's own contract_/taxonomy_/utility_ layers) live flat in the
owning ``modules/<feature>/src`` directory.

The digit-safe aliases at the bottom keep the old
``modules.shared.src.ninerouter.*`` and ``modules.feature_9router`` import
names resolving: ``9router`` and ``ninerouter`` are both valid directory
names, but neither is a legal Python identifier (leading digit), so the
9router feature package and its surviving kernel files are exposed through
``sys.modules`` aliases registered here.
"""

from . import taxonomy_common_constant as constants
from . import taxonomy_common_error as errors
from . import taxonomy_common_vo as types
from . import utility_common_fs as fsutil
from . import utility_common_logger as logger_module
from . import utility_common_totp as totp
from .taxonomy_common_constant import (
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
from .taxonomy_common_error import (
    BraveAutomationError,
    BraveBrowserError,
    ConfigurationError,
    PasswordManagerError,
    ProfileError,
)
from .taxonomy_common_vo import (
    ProfileCreds,
    ProfileOutcome,
    ProfileStatus,
)
from .utility_common_fs import (
    copy_private_file,
    ensure_private_dir,
    ensure_private_file,
    write_private_text,
)
from .utility_common_logger import configure_logger, get_logger, logger
from .utility_common_path import (
    platform_default,
    resolve_base_dir,
)
from .utility_common_totp import generate_totp, validate_totp_secret
from .utility_profile_credential import (
    load_profile_credentials_from_csv,
    parse_profile_credentials,
    sort_credentials_by_site,
    sort_password_rows,
    sort_profile_names,
    sort_profile_records,
    validate_profile_name,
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
    "resolve_base_dir",
    "sort_credentials_by_site",
    "sort_password_rows",
    "sort_profile_names",
    "sort_profile_records",
    "totp",
    "types",
    "validate_profile_name",
    "validate_totp_secret",
    "write_private_text",
]


# ─── digit-safe aliases for the 9router feature ──────────────────────────────
# The 9router feature package (modules/9router) and its surviving kernel
# contract (modules/shared/src/contract_9router_aggregate.py) are both named
# with a leading digit, which Python import syntax forbids. Register
# digit-safe aliases so the legacy import names keep resolving:
#
#   modules.feature_9router        -> the feature package (modules/9router)
#   modules.shared.src.ninerouter  -> the shared kernel package, which still
#                                     hosts the multi-consumer
#                                     contract_9router_aggregate seam
#
# The 9router protocol/taxonomy/utility layers moved into the feature's own
# src/ (modules/9router/src/), so the ninerouter alias no longer bridges a
# twin directory — it re-points at the flat kernel package itself.
import sys as _sys
from importlib import import_module as _import_module

_ninerouter = _import_module("modules.shared.src")
_sys.modules.setdefault("modules.shared.src.ninerouter", _ninerouter)

_feature_9router = _import_module("modules.9router")
_sys.modules.setdefault("modules.feature_9router", _feature_9router)
