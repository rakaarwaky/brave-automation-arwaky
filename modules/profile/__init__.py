"""
Brave Profile Module.

Re-exports public API from the internal src/ implementation.
"""

from __future__ import annotations

from .src import (
    SUPPORTED_BROWSERS,
    USER_DATA_DIR_ENV,
    ProfileExporter,
    ProfileImporter,
    ProfileLister,
    ProfileResetter,
    brave_is_running,
    brave_user_data_dir,
    browser_user_data_dir,
    candidate_user_data_dirs,
    candidate_user_data_dirs_for_browser,
    discover_profiles,
    display_name_index,
    ensure_profiles,
    get_existing_brave_profiles,
    local_state_path,
    parse_profile_credentials,
    read_local_state,
    validate_profile_name,
)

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
    "display_name_index",
    "ensure_profiles",
    "get_existing_brave_profiles",
    "local_state_path",
    "parse_profile_credentials",
    "read_local_state",
    "validate_profile_name",
]
