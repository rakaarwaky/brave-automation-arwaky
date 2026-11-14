"""Custom exceptions and error hierarchy for Brave Automation."""

from __future__ import annotations

from modules.shared.src.common.taxonomy_common_vo import (
    ErrorCode,
    ErrorHint,
    ErrorMessage,
)


class BraveAutomationError(Exception):
    """Base exception for all Brave Automation errors.

    Attributes:
        code: Machine-readable error code.
        hint: User-friendly remediation message for CLI presentation.
    """

    def __init__(
        self,
        message: ErrorMessage | str,
        *,
        code: ErrorCode | str = "",
        hint: ErrorHint | str = "",
    ) -> None:
        msg_str = str(message)
        super().__init__(msg_str)
        self.code = str(code) if str(code) else None
        self.hint = str(hint) if str(hint) else None


class BraveBrowserError(BraveAutomationError):
    """Raised when Brave browser process management or path resolution fails."""


class ConfigurationError(BraveAutomationError):
    """Raised when required environment variables or configuration files are missing."""


class ProfileError(BraveAutomationError):
    """Raised when profile operations fail."""


class PasswordManagerError(BraveAutomationError):
    """Raised when password generation or management fails."""


__all__ = [
    "BraveAutomationError",
    "BraveBrowserError",
    "ConfigurationError",
    "PasswordManagerError",
    "ProfileError",
]
