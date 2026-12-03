"""Integration tests for the 9router container and DI wiring."""

from __future__ import annotations

import importlib

_nr_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)


class TestNineRouterIntegration:
    """Verify the 9router container wires all provider capabilities + orchestrator."""

    def test_container_wires_dependencies(self) -> None:
        container = _nr_container_mod.NineRouterContainer()
        assert container.capability is not None
        assert container.kilocode is not None
        assert container.cline is not None
        assert container.orchestrator is not None

    def test_aggregate_handle_is_container(self) -> None:
        container = _nr_container_mod.NineRouterContainer()
        assert container.get_aggregate() is container
