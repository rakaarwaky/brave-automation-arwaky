"""
Unit tests for RFC 6238 TOTP token generator.
"""

from __future__ import annotations

import pytest

from modules.shared import ConfigurationError, generate_totp, validate_totp_secret


class TestRFC6238Totp:
    """Validate RFC 6238 standard compliance, edge cases, and formatting."""

    RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # 12345678901234567890 in base32

    def test_rfc_6238_standard_vectors(self) -> None:
        """Test against official RFC 6238 Appendix B test vectors for SHA-1."""
        vectors = [
            (59, "287082"),
            (1111111109, "081804"),
            (1111111111, "050471"),
            (1234567890, "005924"),
            (2000000000, "279037"),
        ]
        for t, expected_code in vectors:
            actual = generate_totp(self.RFC_SECRET, digits=6, interval=30, for_time=t)
            assert actual == expected_code, (
                f"Failed at timestamp {t}: expected {expected_code}, got {actual}"
            )

    def test_totp_formatting_and_cleanup(self) -> None:
        """Test handling of lowercase, spaces, and hyphens in secret key."""
        formatted_secret = "gez dgn bvg y3t qoj q-gez dgn bvg y3t qoj q"
        code = generate_totp(
            formatted_secret, digits=6, interval=30, for_time=1234567890
        )
        assert code == "005924"

    def test_totp_custom_digits(self) -> None:
        """Test generating 8-digit tokens."""
        code_8 = generate_totp(self.RFC_SECRET, digits=8, interval=30, for_time=59)
        assert len(code_8) == 8
        assert code_8.endswith("287082")

    def test_validate_totp_secret_invalid(self) -> None:
        """Test error handling for empty or invalid base32 secrets."""
        with pytest.raises(ConfigurationError, match="cannot be empty"):
            validate_totp_secret("   ")

        with pytest.raises(ConfigurationError, match="Invalid base32"):
            validate_totp_secret("189!invalid_base32$#")

    def test_invalid_digits_and_intervals(self) -> None:
        with pytest.raises(ConfigurationError, match="digits must be positive"):
            generate_totp(self.RFC_SECRET, digits=0)

        with pytest.raises(ConfigurationError, match="interval must be positive"):
            generate_totp(self.RFC_SECRET, interval=-1)
