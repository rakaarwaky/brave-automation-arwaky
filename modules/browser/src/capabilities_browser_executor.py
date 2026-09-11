"""Browser Subprocess Process Executor Capability (FR-003).

Launches, monitors, and terminates isolated Chromium browser processes.
"""
from __future__ import annotations

import subprocess
import time
import urllib.request
from typing import Any, Final

from modules.shared.src.contract_browser_protocol import IBrowserExecutorProtocol
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import PortNumber, ProfileName
from modules.shared.src.utility_common_logger import logger

_STANDARD_BROWSER_FLAGS: Final[list[str]] = [
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-blink-features=AutomationControlled",
    "--password-store=basic",
]


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserProcessExecutor(IBrowserExecutorProtocol):
    """Capability implementing browser process lifecycle execution."""

    def __init__(
        self,
        readiness_timeout_seconds: int = 60,
        poll_interval_seconds: float = 0.2,
    ) -> None:
        self._timeout_seconds = readiness_timeout_seconds
        self._poll_interval = poll_interval_seconds

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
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
        ]
        if headless:
            cmd.append("--headless=new")
        cmd.append("about:blank")

        logger.info("Executing browser process", binary=binary, port=port, profile=prof_name, headless=headless)
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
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
                stderr_out = ""
                if proc.stderr:
                    try:
                        stderr_out = proc.stderr.read().decode(errors="replace")
                    except Exception:
                        pass
                raise BraveBrowserError(
                    f"Browser process exited prematurely with code {proc.returncode} "
                    f"before CDP became ready (port {port}): {stderr_out[:200]}"
                )

            time.sleep(self._poll_interval)
            try:
                with urllib.request.urlopen(endpoint, timeout=2) as resp:
                    if resp.status == 200:
                        logger.info(
                            "Browser CDP endpoint ready",
                            port=port,
                            seconds=round((i + 1) * self._poll_interval, 2),
                        )
                        return proc
            except Exception as exc:
                last_exc = exc
                logger.debug("CDP readiness probe failed", port=port, attempt=i + 1, error=str(exc))

        self.terminate_process(proc)
        detail = f" Last error: {last_exc}" if last_exc else ""
        raise BraveBrowserError(f"Browser CDP did not respond at {endpoint} within {self._timeout_seconds}s.{detail}")

    def terminate_process(self, proc: Any) -> None:
        """Gracefully terminate or force-kill browser subprocess."""
        if proc is None:
            return
        if not isinstance(proc, subprocess.Popen):
            return

        pid = proc.pid
        proc.terminate()
        try:
            proc.wait(timeout=5)
            logger.info("Browser process terminated gracefully", pid=pid)
        except subprocess.TimeoutExpired:
            logger.warning("Browser process did not exit within timeout, force killing", pid=pid)
            proc.kill()
        except Exception as exc:
            logger.error("Error while terminating browser process", pid=pid, error=str(exc))
        finally:
            time.sleep(0.5)

    def is_process_running(self, proc: Any) -> bool:
        """Check if browser process is currently active."""
        if proc is None:
            return False
        if isinstance(proc, subprocess.Popen):
            return proc.poll() is None
        return False

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return f"BrowserProcessExecutor(readiness_timeout={self._timeout_seconds})"
