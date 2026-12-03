"""End-to-end tests for the 9router feature flow.

Exercises the full request lifecycle (dispatch → capability → response) without
a live gateway, using the aggregate entry point.
"""

from __future__ import annotations

import importlib

from modules.shared.src.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)

_nr_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)


class TestNineRouterE2E:
    """Run the 9router request lifecycle end to end through the aggregate."""

    def test_request_lifecycle(self) -> None:
        container = _nr_container_mod.NineRouterContainer()
        # An unknown op must return a structured failure, not raise.
        response = container.execute(OmniRouteRequest(op="bogus"))  # type: ignore[arg-type]
        assert isinstance(response, OmniRouteResponse)
        assert response.ok is False
        assert "Unsupported op" in (response.error or "")

    def test_agy_op_shape(self) -> None:
        container = _nr_container_mod.NineRouterContainer()
        response = container.execute(
            OmniRouteRequest(
                op="agy_connect",
                profile_name=None,
                csv_path="/nonexistent/9router_profiles.csv",
                base_url="http://127.0.0.1:20128",
                dash_password="bad",
            )
        )
        assert isinstance(response, OmniRouteResponse)
        assert response.op == "agy_connect"
