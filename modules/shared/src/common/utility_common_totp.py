"""
RFC 6238 Time-Based One-Time Password (TOTP) Generator.

Provides pure-Python standard-library TOTP token generation for 2FA-enabled
Google account logins and credential automation without external dependencies.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import struct
import time

from modules.shared.src.common.taxonomy_common_error import ConfigurationError


def validate_totp_secret(secret: str) -> str:
    """
    Validate and normalize a base32 TOTP secret.

    Strips whitespace, hyphens, and padding, then checks base32 decodability.

    Args:
        secret: Base32 encoded secret key string.

    Returns:
        Cleaned, uppercase base32 secret string.

    Raises:
        ConfigurationError: If the secret is empty or not valid base32.
    """
    cleaned = secret.strip().replace(" ", "").replace("-", "").upper()
    if not cleaned:
        raise ConfigurationError("TOTP secret cannot be empty.")

    # Calculate padding required for base64.b32decode
    missing_padding = len(cleaned) % 8
    padded = cleaned + ("=" * (8 - missing_padding)) if missing_padding else cleaned

    try:
        base64.b32decode(padded, casefold=True)
    except (binascii.Error, ValueError) as exc:
        raise ConfigurationError(f"Invalid base32 TOTP secret: {exc}") from exc

    return cleaned


def generate_totp(
    secret: str,
    digits: int = 6,
    interval: int = 30,
    for_time: float | None = None,
) -> str:
    """
    Generate an RFC 6238 Time-Based One-Time Password (TOTP) token.

    Args:
        secret: Base32 encoded secret key.
        digits: Number of digits in the output token (default: 6).
        interval: Time-step window in seconds (default: 30).
        for_time: Optional timestamp to generate token for (defaults to current time).

    Returns:
        Zero-padded numeric TOTP token string of length ``digits``.

    Raises:
        ConfigurationError: If the secret is invalid or digits <= 0.
    """
    if digits <= 0:
        raise ConfigurationError(f"TOTP digits must be positive, got {digits}")
    if interval <= 0:
        raise ConfigurationError(f"TOTP interval must be positive, got {interval}")

    cleaned = validate_totp_secret(secret)
    missing_padding = len(cleaned) % 8
    padded = cleaned + ("=" * (8 - missing_padding)) if missing_padding else cleaned
    key = base64.b32decode(padded, casefold=True)

    timestamp = time.time() if for_time is None else for_time
    counter = int(timestamp) // interval

    # Pack 64-bit big-endian integer
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()

    # Dynamic truncation (RFC 4226 §5.3)
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (
        10**digits
    )

    return str(code).zfill(digits)
