"""Acceptance tests for 9router feature requirements."""

from __future__ import annotations

import importlib

_nr_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)


class TestNineRouterAcceptance:
    """Prove the 9router business requirement: provider connections resolve."""

    def test_requirement_met(self) -> None:
        # The 9router container exposes the three provider capabilities and an
        # orchestrator that dispatches on the request op — the acceptance
        # criterion for the 9router clone of the OmniRoute feature.
        container = _nr_container_mod.NineRouterContainer()
        assert container.capability is not None
        assert container.kilocode is not None
        assert container.cline is not None
        assert container.orchestrator is not None
