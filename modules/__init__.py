"""
Brave Automation Feature Modules.

Architecture:
- modules/browser: Browser process management & CDP connection
- modules/cli: Unified command-line interface
- modules/google: Google login workflows
- modules/password: Native password manager CSV export and management
- modules/profile: Brave profile provisioning and discovery
- modules/shared: Constants, errors, fsutil, logger, types
- modules/workspace: Workspace provisioning and XDG symlinks
"""

from . import browser, cli, google, profile, shared, workspace
from .password import src

__all__ = [
    "browser",
    "cli",
    "google",
    "profile",
    "shared",
    "src",
    "workspace",
]
