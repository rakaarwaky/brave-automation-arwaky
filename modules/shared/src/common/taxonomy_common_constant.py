"""Constants and XDG base directory definitions for Brave Automation (baa) on Linux."""

from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.platform != "linux":
    raise RuntimeError(f"baa supports Linux only. Current platform: {sys.platform}")

APP_NAME: str = "baa"

_HOME = Path.home()
_RAW_DATA = os.environ.get("XDG_DATA_HOME", "").strip()
_RAW_STATE = os.environ.get("XDG_STATE_HOME", "").strip()
_RAW_CACHE = os.environ.get("XDG_CACHE_HOME", "").strip()
_RAW_CONFIG = os.environ.get("XDG_CONFIG_HOME", "").strip()

_DATA_BASE: Path = (
    Path(_RAW_DATA).resolve()
    if _RAW_DATA and Path(_RAW_DATA).is_absolute()
    else _HOME / ".local" / "share"
)
_STATE_BASE: Path = (
    Path(_RAW_STATE).resolve()
    if _RAW_STATE and Path(_RAW_STATE).is_absolute()
    else _HOME / ".local" / "state"
)
_CACHE_BASE: Path = (
    Path(_RAW_CACHE).resolve()
    if _RAW_CACHE and Path(_RAW_CACHE).is_absolute()
    else _HOME / ".cache"
)
_CONFIG_BASE: Path = (
    Path(_RAW_CONFIG).resolve()
    if _RAW_CONFIG and Path(_RAW_CONFIG).is_absolute()
    else _HOME / ".config"
)

XDG_DATA_ROOT: Path = _DATA_BASE
XDG_CONFIG_ROOT: Path = _CONFIG_BASE

XDG_DATA_HOME: Path = _DATA_BASE / APP_NAME
XDG_STATE_HOME: Path = _STATE_BASE / APP_NAME
XDG_CACHE_HOME: Path = _CACHE_BASE / APP_NAME
XDG_CONFIG_HOME: Path = _CONFIG_BASE / APP_NAME

# Standard application subdirectories
DEFAULT_OUTPUT: Path = XDG_DATA_HOME / "output"
DEFAULT_LOG: Path = XDG_STATE_HOME / "log"
DEFAULT_SESSION: Path = XDG_DATA_HOME / "session"
DEFAULT_CONFIG: Path = XDG_CONFIG_HOME
DEFAULT_CACHE: Path = XDG_CACHE_HOME
DEFAULT_VENV: Path = XDG_DATA_HOME / "venv"

# ─── OmniRoute provider policy constants ───────────────────
BRAVE_BIN: str = "/opt/brave.com/brave-origin/brave"
CDP_PORT: int = 9333

# Standard log file location
LOG_FILE: Path = DEFAULT_LOG / "app.log"

# Supported browser definitions and candidates
SUPPORTED_BROWSERS: tuple[str, ...] = ("brave", "chrome", "chromium", "edge")
BRAVE_USER_DATA_DIR_ENV: str = "BAA_BRAVE_USER_DATA_DIR"
USER_DATA_DIR_ENV: str = "BAA_BRAVE_USER_DATA_DIR"

BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES: tuple[str, ...] = (
    "~/.config/BraveSoftware/Brave-Origin",
    "~/.config/BraveSoftware/Brave-Browser",
    "~/.var/app/com.brave.Browser/config/BraveSoftware/Brave-Browser",
    "~/.var/app/com.brave.Browser/BraveSoftware/Brave-Browser",
    "~/snap/brave/current/.config/BraveSoftware/Brave-Browser",
    "~/.snap/brave/.config/BraveSoftware/Brave-Browser",
)
CHROME_USER_DATA_DIR_CANDIDATES: tuple[str, ...] = (
    "~/.config/google-chrome",
    "~/.config/google-chrome-beta",
    "~/.config/google-chrome-unstable",
    "~/.var/app/com.google.Chrome/config/google-chrome",
)
CHROMIUM_USER_DATA_DIR_CANDIDATES: tuple[str, ...] = (
    "~/.config/chromium",
    "~/.var/app/org.chromium.Chromium/config/chromium",
    "~/snap/chromium/current/.config/chromium",
)
EDGE_USER_DATA_DIR_CANDIDATES: tuple[str, ...] = (
    "~/.config/microsoft-edge",
    "~/.config/microsoft-edge-dev",
    "~/.config/microsoft-edge-beta",
    "~/.var/app/com.microsoft.Edge/config/microsoft-edge",
)

# ─── Password feature policy constants ─────────────────────
PASSWORD_CSV_HEADER: tuple[str, ...] = ("username", "password", "sites", "note")
PASSWORD_DEFAULT_URL: str = "https://accounts.google.com"
PASSWORD_MAX_CSV_SIZE_BYTES: int = 50 * 1024 * 1024

# ─── Workspace feature policy constants ────────────────────
WORKSPACE_PROFILE_CSV_TEMPLATE: str = "no,profile,username,password\n"
