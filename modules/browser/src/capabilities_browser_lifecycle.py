"""Browser Subprocess Process Executor Capability (FR-003).

Launches, monitors, and terminates isolated Chromium browser processes.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess  # nosec B404
import time
import urllib.error
import urllib.request
from typing import Any, Final

from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import PortNumber, ProfileName
from modules.shared.src.utility_common_logger import logger

from .contract_browser_protocol import (
    IBrowserLifecycleProtocol,
)

_STANDARD_BROWSER_FLAGS: Final[list[str]] = [
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-blink-features=AutomationControlled",
    "--lang=en-US",
]


# ─── Block 1: Module Declaration ──────────────────────────
class BrowserProcessExecutor(IBrowserLifecycleProtocol):
    """Capability implementing browser process lifecycle execution."""

    def __init__(
        self,
        readiness_timeout_seconds: int = 60,
        poll_interval_seconds: float = 0.2,
    ) -> None:
        self._timeout_seconds = readiness_timeout_seconds
        self._poll_interval = poll_interval_seconds

    # ─── Block 2: Module Contract ──────────────────────────
    def execute_process(
        self,
        binary: str,
        args: list[str],
        port: PortNumber,
        profile: ProfileName | str | None = None,
        headless: bool = False,
    ) -> subprocess.Popen[Any]:
        """Spawn and monitor browser subprocess until debugging endpoint responds."""
        prof_name = str(profile) if profile is not None else "Default"
        cmd = [
            binary,
            *args,
            f"--remote-debugging-port={port}",
            f"--profile-directory={prof_name}",
            *_STANDARD_BROWSER_FLAGS,
            *_resolve_password_store_flags(),
        ]
        if headless:
            cmd.append("--headless=new")
        cmd.append("about:blank")

        import importlib as _il
        _guard = _il.import_module("modules.feature_9router.src.utility_profile_guard")
        brave_is_running = _guard.brave_is_running
        close_running_brave = _guard.close_running_brave

        if brave_is_running():
            logger.info(
                "Closing active Brave instance to acquire CDP remote debugging lock"
            )
            close_running_brave()

        logger.info(
            "Executing browser process",
            binary=binary,
            port=port,
            profile=prof_name,
            headless=headless,
        )
        try:
            proc = subprocess.Popen(  # nosec
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except FileNotFoundError as exc:
            raise BraveBrowserError(f"Browser executable not found: {binary}") from exc
        except Exception as exc:
            raise BraveBrowserError(f"Failed to spawn browser process: {exc}") from exc

        # Poll endpoint for readiness (200ms per attempt)
        attempts = max(1, int(self._timeout_seconds / self._poll_interval))
        endpoint = f"http://127.0.0.1:{port}/json/version"
        last_exc: Exception | None = None

        for i in range(attempts):
            if proc.poll() is not None:
                raise BraveBrowserError(
                    f"Browser process exited prematurely with code {proc.returncode} "
                    f"before CDP became ready (port {port})."
                )

            time.sleep(self._poll_interval)
            try:
                with urllib.request.urlopen(endpoint, timeout=2) as resp:  # nosec B310
                    if resp.status == 200:
                        logger.info(
                            "Browser CDP endpoint ready",
                            port=port,
                            seconds=round((i + 1) * self._poll_interval, 2),
                        )
                        return proc
            except (urllib.error.URLError, OSError, TimeoutError) as exc:
                last_exc = exc
                logger.debug(
                    "CDP readiness probe failed",
                    port=port,
                    attempt=i + 1,
                    error=str(exc),
                )

        self.terminate_process(proc)
        detail = f" Last error: {last_exc}" if last_exc else ""
        raise BraveBrowserError(
            f"Browser CDP did not respond at {endpoint} within {self._timeout_seconds}s.{detail}"
        )

    def terminate_process(self, proc: Any) -> None:
        """Gracefully terminate or force-kill browser subprocess and its process tree."""
        if proc is None:
            return
        if not isinstance(proc, subprocess.Popen):
            return

        pid = proc.pid

        # Wait for the process to exit naturally (e.g. after CDP Browser.close).
        # Chromium under Flatpak needs time to flush SQLite databases
        # (Cookies, Web Data, Local Storage) to the profile directory on disk
        # before it exits. Waiting here avoids interrupting that flush.
        try:
            proc.wait(timeout=60)
            logger.info(
                "Browser process exited naturally", pid=pid, code=proc.returncode
            )
            return
        except subprocess.TimeoutExpired:
            pass

        # Graceful termination: send SIGTERM so Chromium can shut down cleanly.
        try:
            pgid = os.getpgid(pid)
            os.killpg(pgid, signal.SIGTERM)
        except (ProcessLookupError, OSError):
            pass

        proc.terminate()
        try:
            proc.wait(timeout=5)
            logger.info("Browser process terminated gracefully", pid=pid)
            return
        except subprocess.TimeoutExpired:
            logger.warning(
                "Browser process did not exit within timeout, force killing", pid=pid
            )

        # Flatpak sandbox kill as last resort only (sends SIGKILL to whole sandbox).
        if shutil.which("flatpak"):
            subprocess.run(  # nosec
                ["flatpak", "kill", "com.brave.Browser"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )

        try:
            pgid = os.getpgid(pid)
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, OSError):
            pass

        try:
            proc.kill()
        except (subprocess.SubprocessError, OSError) as exc:
            logger.error(
                "Error while terminating browser process", pid=pid, error=str(exc)
            )
        finally:
            time.sleep(0.8)

    def is_process_running(self, proc: Any) -> bool:
        """Check if browser process is currently active."""
        if proc is None:
            return False
        if isinstance(proc, subprocess.Popen):
            return proc.poll() is None
        return False

    # ─── Block 3: Module Helpers ──────────────────────────
    def __repr__(self) -> str:
        return f"BrowserProcessExecutor(readiness_timeout={self._timeout_seconds})"


def _resolve_password_store_flags() -> list[str]:
    """Auto-detect OS keyring by default; allow explicit opt-in to basic store."""
    if os.environ.get("BAA_INSECURE_PASSWORD_STORE") == "1":
        logger.warning(
            "Using basic (plaintext SQLite) password store via BAA_INSECURE_PASSWORD_STORE=1"
        )
        return ["--password-store=basic"]
    return []
