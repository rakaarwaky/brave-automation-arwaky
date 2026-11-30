"""Smoke tests verifying OmniRoute module boots and responds."""
from __future__ import annotations

from modules.omniroute.src.root_omniroute_container import OmniRouteContainer

from modules.shared.src.common.taxonomy_common_vo import OmniRouteRequest


class TestOmniRouteSmoke:
    def test_boot_and_respond(self) -> None:
        container = OmniRouteContainer()
        response = container.execute(OmniRouteRequest(op="invalid_probe"))  # type: ignore[arg-type]
        assert response.ok is False
