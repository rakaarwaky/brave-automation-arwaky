"""Unit tests for the 9router aggregate dispatch behaviour.

Exercises the single ``execute`` entry point's dispatch and error paths
without launching a browser. The 9router feature package is imported via
``importlib`` because ``modules.9router`` is not a valid Python module name.
"""

from __future__ import annotations

import importlib

from modules.shared.src.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)

_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)


class TestNineRouterAggregateDispatch:
    """Exercise the aggregate dispatch and error-handling paths."""

    def _orchestrator(self):
        return _container_mod.NineRouterContainer().orchestrator

    def test_execute_rejects_unknown_op(self) -> None:
        orchestrator = self._orchestrator()
        result = orchestrator.execute(OmniRouteRequest(op="bogus"))  # type: ignore[arg-type]
        assert isinstance(result, OmniRouteResponse)
        assert result.ok is False
        assert "Unsupported op" in (result.error or "")

    def test_execute_normalizes_omni_base_url_to_9router(self) -> None:
        orchestrator = self._orchestrator()
        request = OmniRouteRequest(op="bogus", base_url="")  # type: ignore[arg-type]
        normalized = orchestrator._normalize_request(request)
        assert normalized.base_url == "http://localhost:20128"

    def test_execute_keeps_explicit_base_url(self) -> None:
        orchestrator = self._orchestrator()
        request = OmniRouteRequest(op="bogus", base_url="http://127.0.0.1:9999")  # type: ignore[arg-type]
        normalized = orchestrator._normalize_request(request)
        assert normalized.base_url == "http://127.0.0.1:9999"

    def test_execute_returns_response_for_agy_op_without_profile(self) -> None:
        orchestrator = self._orchestrator()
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
