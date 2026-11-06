"""
Google Login Feature Module for Brave Automation.
"""

from __future__ import annotations

import sys

from .src import login, logout, session

sys.modules["modules.google.login"] = login
sys.modules["modules.google.logout"] = logout
sys.modules["modules.google.session"] = session

sys.modules["modules.google.src.login"] = login
sys.modules["modules.google.src.logout"] = logout
sys.modules["modules.google.src.session"] = session

from .src import (
    GOOGLE_SIGNIN_URL,
    GOOGLE_SIGNOUT_URL,
    clear_session_cookies,
    get_session_path,
    list_saved_sessions,
    load_profiles_from_csv,
    load_session_cookies,
    login_all_profiles_from_csv,
    login_google,
    login_profile,
    login_profile_async,
    logout_google,
    logout_profile,
    logout_profile_async,
    resolve_profile_dir,
    save_session_cookies,
)

__all__ = [
    "GOOGLE_SIGNIN_URL",
    "GOOGLE_SIGNOUT_URL",
    "clear_session_cookies",
    "get_session_path",
    "list_saved_sessions",
    "load_profiles_from_csv",
    "load_session_cookies",
    "login",
    "login_all_profiles_from_csv",
    "login_google",
    "login_profile",
    "login_profile_async",
    "logout",
    "logout_google",
    "logout_profile",
    "logout_profile_async",
    "resolve_profile_dir",
    "save_session_cookies",
    "session",
]
