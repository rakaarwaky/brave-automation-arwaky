"""
Shared Module for Brave Automation.

Re-exports public API from the internal src/ implementation.
"""
import sys

from .src import (
    constants,
    errors,
    fsutil,
    logger_module,
    taxonomy_common_constant,
    taxonomy_common_error,
    taxonomy_common_vo,
    totp,
    types,
    utility_common_fs,
    utility_common_logger,
    utility_common_totp,
)

# Register submodule aliases in sys.modules so legacy and new import paths work
sys.modules["modules.shared.constants"] = constants
sys.modules["modules.shared.errors"] = errors
sys.modules["modules.shared.fsutil"] = fsutil
sys.modules["modules.shared.logger"] = logger_module
sys.modules["modules.shared.totp"] = totp
sys.modules["modules.shared.types"] = types

sys.modules["modules.shared.src.constants"] = constants
sys.modules["modules.shared.src.errors"] = errors
sys.modules["modules.shared.src.fsutil"] = fsutil
sys.modules["modules.shared.src.logger"] = logger_module
sys.modules["modules.shared.src.totp"] = totp
sys.modules["modules.shared.src.types"] = types

from .src import (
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
    BraveAutomationError,
    BraveBrowserError,
    ConfigurationError,
    PasswordManagerError,
    ProfileCreds,
    ProfileError,
    ProfileOutcome,
    ProfileStatus,
    configure_logger,
    copy_private_file,
    ensure_private_dir,
    ensure_private_file,
    generate_totp,
    get_logger,
    load_profile_credentials_from_csv,
    parse_profile_credentials,
    platform_default,
    resolve_base_dir,
    sort_credentials_by_site,
    sort_password_rows,
    sort_profile_names,
    sort_profile_records,
    validate_profile_name,
    validate_totp_secret,
    write_private_text,
)
from .src import (
    logger as log,
)

logger = log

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
    "parse_profile_credentials",
    "platform_default",
    "resolve_base_dir",
    "sort_credentials_by_site",
    "sort_password_rows",
    "sort_profile_names",
    "sort_profile_records",
    "types",
    "validate_profile_name",
    "validate_totp_secret",
    "write_private_text",
]
