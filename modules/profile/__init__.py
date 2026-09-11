"""
Brave Profile Module.

Re-exports public API from the internal src/ implementation.
"""
from __future__ import annotations

import sys

from .src import discovery, guard, manager

# Aliases for submodule backwards-compatibility and mock patching
sys.modules["modules.profile.discovery"] = discovery
sys.modules["modules.profile.guard"] = guard
sys.modules["modules.profile.manager"] = manager

sys.modules["modules.profile.src.discovery"] = discovery
sys.modules["modules.profile.src.guard"] = guard
sys.modules["modules.profile.src.manager"] = manager

from .src import (
    SUPPORTED_BROWSERS,
    USER_DATA_DIR_ENV,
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
    "guard",
    "local_state_path",
    "manager",
    "parse_profile_credentials",
    "read_local_state",
    "validate_profile_name",
]
