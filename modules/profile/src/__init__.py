"""Brave Profile Management implementation package."""

from modules.shared.src.common import utility_profile_discovery as discovery
from modules.shared.src.common.taxonomy_common_constant import (
    SUPPORTED_BROWSERS,
    USER_DATA_DIR_ENV,
)
from modules.shared.src.common.utility_profile_credential import (
    parse_profile_credentials,
    validate_profile_name,
)
from modules.shared.src.common.utility_profile_discovery import (
    brave_user_data_dir,
    browser_user_data_dir,
    candidate_user_data_dirs,
    candidate_user_data_dirs_for_browser,
    discover_profiles,
    display_name_index,
    get_existing_brave_profiles,
    local_state_path,
    read_local_state,
)
from modules.shared.src.common.utility_profile_guard import brave_is_running

from .capabilities_profile_exporter import ProfileExporter
from .capabilities_profile_importer import (
    ProfileImporter,
    ensure_profiles,
)
from .capabilities_profile_lister import ProfileLister
from .capabilities_profile_reset import ProfileResetter

__all__ = [
    "SUPPORTED_BROWSERS",
    "USER_DATA_DIR_ENV",
    "ProfileExporter",
    "ProfileImporter",
    "ProfileLister",
    "ProfileResetter",
    "brave_is_running",
    "brave_user_data_dir",
    "browser_user_data_dir",
    "candidate_user_data_dirs",
    "candidate_user_data_dirs_for_browser",
    "discover_profiles",
    "discovery",
    "display_name_index",
    "ensure_profiles",
    "get_existing_brave_profiles",
    "local_state_path",
    "parse_profile_credentials",
    "read_local_state",
    "validate_profile_name",
]
