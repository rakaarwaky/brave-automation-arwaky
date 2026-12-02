"""Smoke tests verifying the 9router module boots and responds."""

from __future__ import annotations

import importlib

from modules.shared.src.taxonomy_common_vo import OmniRouteRequest

_nr_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)


class TestNineRouterSmoke:
    """App boots + responds: the container instantiates and dispatches a probe."""

    def test_boot_and_respond(self) -> None:
        container = _nr_container_mod.NineRouterContainer()
        response = container.execute(OmniRouteRequest(op="invalid_probe"))  # type: ignore[arg-type]
        assert response.ok is False
