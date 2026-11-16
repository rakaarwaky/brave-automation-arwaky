"""Integration tests for OmniRoute container and DI wiring."""
from __future__ import annotations

from modules.omniroute.src.root_omniroute_container import OmniRouteContainer


class TestOmniRouteIntegration:
    def test_container_wires_dependencies(self) -> None:
        container = OmniRouteContainer()
        assert container.capability is not None
        assert container.kilocode is not None
        assert container.orchestrator is not None
