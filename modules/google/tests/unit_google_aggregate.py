"""
Unit tests for the Google aggregate dispatch behaviour.

Covers the single `execute` entry point's dispatch and error paths without
launching a browser.
"""

from __future__ import annotations

from modules.google.src.root_google_container import GoogleContainer

from modules.shared.src.common.taxonomy_common_vo import GoogleRequest, GoogleResponse


class TestGoogleAggregateDispatch:
    """Exercise the aggregate dispatch and error-handling paths."""

    def test_list_sessions_returns_a_list(self) -> None:
        orchestrator = GoogleContainer(browser_aggregate=None).orchestrator
        result = orchestrator.execute(GoogleRequest(op="list_sessions"))
        assert isinstance(result, GoogleResponse)
        assert result.ok is True
        assert isinstance(result.payload, list)

    def test_clear_session_requires_profile_name(self) -> None:
        orchestrator = GoogleContainer(browser_aggregate=None).orchestrator
        result = orchestrator.execute(GoogleRequest(op="clear_session"))
        assert isinstance(result, GoogleResponse)
        assert result.ok is False
        assert "Profile name is required" in (result.error or "")

    def test_unknown_operation_is_reported_not_raised(self) -> None:
        orchestrator = GoogleContainer(browser_aggregate=None).orchestrator
        result = orchestrator.execute(GoogleRequest(op="bogus"))  # type: ignore[arg-type]
        assert result.ok is False
        assert result.error is not None
