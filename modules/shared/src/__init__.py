"""
Shared primitives, errors, types, constants, fs utilities, and logging.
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
