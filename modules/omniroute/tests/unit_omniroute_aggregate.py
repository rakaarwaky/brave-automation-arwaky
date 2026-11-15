"""Unit tests for the OmniRoute aggregate dispatch behaviour.

Covers the single `execute` entry point's dispatch and error paths without
launching a browser.
"""
from __future__ import annotations

from modules.omniroute.src.root_omniroute_container import OmniRouteContainer

from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)


class TestOmniRouteAggregateDispatch:
    """Exercise the aggregate dispatch and error-handling paths."""

    def test_execute_rejects_unknown_op(self) -> None:
        orchestrator = OmniRouteContainer().orchestrator
        result = orchestrator.execute(OmniRouteRequest(op="bogus"))  # type: ignore[arg-type]
        assert isinstance(result, OmniRouteResponse)
        assert result.ok is False
        assert "Unsupported op" in (result.error or "")

    def test_execute_returns_response_for_agy_op_without_profile(self) -> None:
        orchestrator = OmniRouteContainer().orchestrator
        request = OmniRouteRequest(
            op="agy_connect",
            profile_name=None,
            csv_path="/nonexistent/path.csv",
            base_url="http://127.0.0.1:9999",
            dash_password="bad",
        )
        # Will fail at CSV read; verify shape not an exception leak.
        result = orchestrator.execute(request)
        assert isinstance(result, OmniRouteResponse)
        assert result.op == "agy_connect"

    def test_execute_accepts_valid_agy_request_shape(self) -> None:
        orchestrator = OmniRouteContainer().orchestrator
        request = OmniRouteRequest(op="agy_connect", profile_name="arwaky001")
        # Profile won't exist in default CSV; expect failure response, not unhandled exc.
        result = orchestrator.execute(request)
        assert isinstance(result, OmniRouteResponse)
        assert result.op == "agy_connect"
