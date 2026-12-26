"""Process guard utilities to detect running Chromium and Brave browser instances.

Stateless standalone functions only.
"""

from __future__ import annotations

import errno
import os
import socket
from pathlib import Path

from modules.shared.src.taxonomy_common_constant import (
    BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES,
    BRAVE_USER_DATA_DIR_ENV,
)


def socket_live(path: Path) -> bool | None:
    """Probe an AF_UNIX listener."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            s.connect(str(path))
        return True
    except FileNotFoundError:
        return False
    except ConnectionRefusedError:
        return False
    except (
        TimeoutError,
        BlockingIOError,
        InterruptedError,
        PermissionError,
        OSError,
    ) as exc:
        if getattr(exc, "errno", None) == errno.ENOENT:
            return False
        if getattr(exc, "errno", None) == errno.ECONNREFUSED:
            return False
        return None


def pid_alive(pid_text: str) -> bool | None:
    """Check if process ID is alive and valid."""
    try:
        pid = int(pid_text)
    except ValueError:
        return None
    if pid <= 3:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return None
    return True


def _default_brave_user_data_dir() -> Path:
    override = os.environ.get(BRAVE_USER_DATA_DIR_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    for candidate in BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES:
        p = Path(candidate).expanduser()
        if (p / "Local State").exists():
            return p
    return Path(BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES[0]).expanduser()


def brave_is_running(user_data_dir: Path | str | None = None) -> bool | None:
    """Return True if any browser process is currently holding user_data_dir."""
    if user_data_dir is None:
        target_dir = _default_brave_user_data_dir()
    else:
        target_dir = Path(user_data_dir)

    if not target_dir.is_dir():
        return False

    sock_state = socket_live(target_dir / "SingletonSocket")
    lock = target_dir / "SingletonLock"

    try:
        target = os.readlink(lock)
    except FileNotFoundError:
        if sock_state is True:
            return True
        if sock_state is False:
            return False
        # No lock and no socket → no running instance
        return False
    except OSError:
        if sock_state is True:
            return True
        return None

    host, _, pid_text = target.rpartition("-")
    host_ok = host in {socket.gethostname(), socket.getfqdn()}
    pid_state = pid_alive(pid_text) if host_ok else None

    if sock_state is True:
        return True

    if pid_state is True:
        return True

    if sock_state is False:
        if pid_state is False:
            return False
        return None

    if pid_state is not None:
        return pid_state

    return None


def close_running_brave() -> bool:
    """Terminate any active Brave browser instances across Native, Snap, and Flatpak."""
    import shutil
    import subprocess  # nosec B404
    import time

    if shutil.which("flatpak"):
        subprocess.run(  # nosec
            ["flatpak", "kill", "com.brave.Browser"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

    subprocess.run(  # nosec
        ["pkill", "-f", "/app/brave/brave"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    subprocess.run(  # nosec
        ["pkill", "-f", "brave-browser"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    subprocess.run(  # nosec
        ["pkill", "-f", "brave-origin"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    time.sleep(0.5)
    return True
