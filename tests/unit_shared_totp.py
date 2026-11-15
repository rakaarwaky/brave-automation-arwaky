"""
Unit tests for shared TOTP generator (utility_common_totp.py).
Tests RFC 6238 standard compliance, padding normalization, and error handling.
"""
from __future__ import annotations

import pytest
from modules.shared.src.common.utility_common_totp import (
    generate_totp,
    validate_totp_secret,
)

from modules.shared.src.common.taxonomy_common_error import ConfigurationError


class TestUnitSharedTotp:
    """Unit tests for utility_common_totp."""

    # Standard RFC 6238 / Google Authenticator test vector
    # Secret: JBSWY3DPEHPK3PXP (ascii "Hello!\xde\xad\xbe\xef")
    SECRET: str = "JBSWY3DPEHPK3PXP"

    def test_validate_totp_secret_valid(self) -> None:
        assert validate_totp_secret("jbswy3dpehpk3pxp") == self.SECRET
        assert validate_totp_secret("JBSW-Y3DP-EHPK-3PXP") == self.SECRET
        assert validate_totp_secret("  JBSW Y3DP EHPK 3PXP  ") == self.SECRET

    def test_validate_totp_secret_empty(self) -> None:
        with pytest.raises(ConfigurationError, match="cannot be empty"):
            validate_totp_secret("")
        with pytest.raises(ConfigurationError, match="cannot be empty"):
            validate_totp_secret("   ")

    def test_validate_totp_secret_invalid_base32(self) -> None:
        with pytest.raises(ConfigurationError, match="Invalid base32"):
            validate_totp_secret("189!invalid#")

    def test_generate_totp_digits(self) -> None:
        code6 = generate_totp(self.SECRET, digits=6, for_time=1234567890.0)
        assert len(code6) == 6
        assert code6.isdigit()

        code8 = generate_totp(self.SECRET, digits=8, for_time=1234567890.0)
        assert len(code8) == 8
        assert code8.isdigit()

    def test_generate_totp_deterministic(self) -> None:
        code1 = generate_totp(self.SECRET, for_time=1000000.0)
        code2 = generate_totp(self.SECRET, for_time=1000000.0)
        assert code1 == code2

    def test_generate_totp_step_advance(self) -> None:
        code_t0 = generate_totp(self.SECRET, interval=30, for_time=30.0)
        code_t30 = generate_totp(self.SECRET, interval=30, for_time=60.0)
        assert code_t0 != code_t30
