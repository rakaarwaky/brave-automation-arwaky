"""
Structured logging configuration using structlog (Enterprise Standard).

Configures a high-performance logging pipeline with ISO timestamps,
context variable merging, console rendering for local terminal, and
file output to the standard XDG state log path (DEFAULT_LOG / app.log).

The file handler is resolved lazily (at first emitted record) so that
importing this module never creates or writes to the real XDG state
directory — this keeps the test suite able to redirect paths first.
"""

from __future__ import annotations

import contextlib
import logging
import logging.handlers
import os
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

from . import taxonomy_common_constant as constants

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "token",
        "key",
        "authorization",
        "auth",
        "passwd",
        "username",
        "email",
        "totp_secret",
        "totp",
        "2fa",
        "otp",
    }
)


def _redact_sensitive_data(
    logger: Any,
    method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Scrub potential sensitive values from the log event dictionary."""
    for k in list(event_dict.keys()):
        k_lower = k.lower()
        if k_lower in _SENSITIVE_KEYS or any(
            sens in k_lower for sens in _SENSITIVE_KEYS
        ):
            event_dict[k] = "[REDACTED]"
    return event_dict


def _create_lazy_file_handler(formatter: logging.Formatter) -> logging.Handler:
    """Create a file handler that opens its target on first emit, resolving path late."""

    class LazyFileHandler(logging.Handler):
        _baa_owned: bool = True

        def __init__(self, fmt: logging.Formatter) -> None:
            super().__init__()
            self.setFormatter(fmt)
            self._inner: logging.Handler | None = None

        def _resolve(self) -> logging.Handler:
            if self._inner is None:
                if os.environ.get("BAA_NO_FILE_LOG"):
                    self._inner = logging.NullHandler()
                else:
                    try:
                        log_file = constants.LOG_FILE
                        parent = log_file.parent
                        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                        try:
                            os.chmod(parent, 0o700)
                        except OSError:
                            pass

                        if not log_file.exists():
                            fd = os.open(
                                log_file, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600
                            )
                            os.close(fd)

                        handler = logging.handlers.RotatingFileHandler(
                            str(log_file),
                            maxBytes=5 * 1024 * 1024,
                            backupCount=3,
                            encoding="utf-8",
                        )
                        active_fmt = self.formatter
                        if active_fmt is not None:
                            handler.setFormatter(active_fmt)
                        try:
                            os.chmod(log_file, 0o600)
                        except OSError:
                            pass
                        self._inner = handler
                    except OSError:
                        self._inner = logging.NullHandler()
            return self._inner

        def emit(self, record: logging.LogRecord) -> None:
            self._resolve().emit(record)

        def close(self) -> None:
            if self._inner is not None:
                with contextlib.suppress(Exception):
                    self._inner.close()
            super().close()

    return LazyFileHandler(formatter)


def setup_logger(name: str = "baa") -> Any:
    """
    Initialize and configure the baa structlog logger.

    Sets up dual logging output:
    - Console (stdout) with colored rendering (respecting NO_COLOR)
    - Persistent rotating log file in XDG state path (~/.local/state/baa/log/app.log)
      created 0700 / 0600, recording browser profile and password management operations.

    Args:
        name: The name identifier for the logger instance.

    Returns:
        A configured structlog bound logger instance.
    """
    # Accessibility and terminal color support
    if os.environ.get("NO_COLOR"):
        use_colors = False
    elif os.environ.get("FORCE_COLOR"):
        use_colors = True
    else:
        use_colors = sys.stdout.isatty()

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        _redact_sensitive_data,
    ]

    console_formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.dev.ConsoleRenderer(colors=use_colors),
        ],
    )

    file_formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )

    # Resolve log level from environment
    env_level = os.environ.get("BAA_LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, env_level, logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear pre-existing handlers owned by baa
    for handler in list(root_logger.handlers):
        if getattr(handler, "_baa_owned", False):
            root_logger.removeHandler(handler)

    # Console handler
    class _BaaConsoleHandler(logging.StreamHandler):
        _baa_owned: bool = True

    console_handler = _BaaConsoleHandler(sys.stdout)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # XDG State File handler (opens lazily, owner-only permissions, rotating)
    file_handler = _create_lazy_file_handler(file_formatter)
    root_logger.addHandler(file_handler)

    structlog.configure(
        processors=shared_processors
        + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    return structlog.get_logger(name)


logger = setup_logger()
configure_logger = setup_logger
get_logger = structlog.get_logger
