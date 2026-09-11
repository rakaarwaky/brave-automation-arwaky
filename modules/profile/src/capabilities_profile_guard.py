"""Brave Browser Safety Guard & Process Running Detection Capability."""
from __future__ import annotations

from pathlib import Path

from modules.shared.src.contract_profile_protocol import IProfileGuardProtocol
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_profile_guard import (
    brave_is_running as _util_brave_is_running,
)
from modules.shared.src.utility_profile_guard import (
    pid_alive,
    socket_live,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileGuard(IProfileGuardProtocol):
    """Capability implementing browser running state inspection."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def brave_is_running(self, user_data_dir: Path | str | None = None) -> bool | None:
        """Return True if any browser process is currently running."""
        return _util_brave_is_running(user_data_dir)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileGuard()"

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name in domain ProfileName VO."""
        return ProfileName(name)



def brave_is_running(user_data_dir: Path | str | None = None) -> bool | None:
    """Check if Brave browser is currently holding user_data_dir."""
    return _util_brave_is_running(user_data_dir)


def _socket_live(path: Path) -> bool | None:
    """Probe an AF_UNIX listener."""
    return socket_live(path)


def _pid_alive(pid_text: str) -> bool | None:
    """Check if process ID is alive and valid."""
    return pid_alive(pid_text)
