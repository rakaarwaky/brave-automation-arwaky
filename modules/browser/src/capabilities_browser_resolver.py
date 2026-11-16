"""Browser Binary Resolution Capability (FR-001).

Detects browser executable binary paths and prefix arguments across
native PATH, Snap, and Flatpak packaging.
"""

from __future__ import annotations

import shutil
import subprocess  # nosec B404
from typing import Final

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserResolverProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import BrowserKind
from modules.shared.src.common.utility_common_logger import logger

_FLATPAK_APP_IDS: Final[dict[str, str]] = {
    "brave": "com.brave.Browser",
    "chrome": "com.google.Chrome",
    "chromium": "org.chromium.Chromium",
    "edge": "com.microsoft.Edge",
}

_SNAP_PATHS: Final[dict[str, list[str]]] = {
    "brave": ["/snap/bin/brave", "/var/lib/snapd/snap/bin/brave"],
    "chromium": ["/snap/bin/chromium", "/var/lib/snapd/snap/bin/chromium"],
    "chrome": ["/snap/bin/google-chrome"],
    "edge": ["/snap/bin/microsoft-edge"],
}

_NATIVE_CANDIDATES: Final[dict[str, list[str]]] = {
    "brave": ["brave-browser", "brave", "brave-origin", "brave-origin-stable"],
    "chrome": ["google-chrome-stable", "google-chrome", "chrome"],
    "chromium": ["chromium-browser", "chromium"],
    "edge": ["microsoft-edge-stable", "microsoft-edge"],
}


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserBinaryResolver(IBrowserResolverProtocol):
    """Capability implementing browser executable resolution."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def resolve_binary(
        self,
        browser_type: BrowserKind | str = "brave",
    ) -> tuple[str, list[str]]:
        """Detect and resolve browser executable binary and prefix arguments."""
        cmd, args = detect_browser_bin(browser_type)
        logger.info(
            "Resolved browser executable",
            browser=str(browser_type),
            binary=cmd,
            prefix=args,
        )
        return cmd, args

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "BrowserBinaryResolver()"


def detect_browser_bin(
    browser_type: BrowserKind | str = "brave",
) -> tuple[str, list[str]]:
    """Resolve browser binary and arguments across Native, Snap, and Flatpak."""
    b_key = str(browser_type).lower()

    # 1. Native packages via PATH
    for cand in _NATIVE_CANDIDATES.get(b_key, [b_key]):
        path = shutil.which(cand)
        if path:
            return path, []

    # 2. Snap installations
    for snap_cand in _SNAP_PATHS.get(b_key, []):
        if shutil.which(snap_cand):
            return snap_cand, []

    # 3. Flatpak packages
    flatpak_bin = shutil.which("flatpak")
    app_id = _FLATPAK_APP_IDS.get(b_key)
    if flatpak_bin and app_id:
        res = subprocess.run(  # nosec
            [flatpak_bin, "info", app_id],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode == 0:
            return flatpak_bin, ["run", app_id]

    raise BraveBrowserError(
        f"No executable found for browser '{browser_type}' across Native, Snap, or Flatpak."
    )
