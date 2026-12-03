"""
Google Authentication implementation package.

All google layers live flat in this directory (AES701): agent_*,
capabilities_*, its own contract_* files, and root_*.
"""

from . import capabilities_google_login as login
from . import capabilities_google_logout as logout
from . import capabilities_google_session as session
from .agent_google_orchestrator import GoogleOrchestrator
from .capabilities_google_login import (
    GOOGLE_SIGNIN_URL,
    load_profiles_from_csv,
    login_all_profiles_from_csv,
    login_google,
    login_profile,
    login_profile_async,
    resolve_profile_dir,
)
from .capabilities_google_logout import (
    GOOGLE_SIGNOUT_URL,
    logout_google,
    logout_profile,
    logout_profile_async,
)
from .capabilities_google_session import (
    clear_session_cookies,
    get_session_path,
    list_saved_sessions,
    load_session_cookies,
    save_session_cookies,
)
from .contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)
from .root_google_container import GoogleContainer

__all__ = [
    "GOOGLE_SIGNIN_URL",
    "GOOGLE_SIGNOUT_URL",
    "GoogleContainer",
    "GoogleOrchestrator",
    "IGoogleLoginProtocol",
    "IGoogleLogoutProtocol",
    "IGoogleSessionProtocol",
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
