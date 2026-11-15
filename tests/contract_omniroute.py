"""Contract tests for OmniRoute feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.omniroute.src.agent_omniroute_orchestrator import OmniRouteOrchestrator
from modules.omniroute.src.capabilities_agy_omniroute import AgyOmnirouteAutomation
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)
from modules.shared.src.omniroute.contract_omniroute_protocol import (
    IOmniRouteAgyProtocol,
)


class TestOmniRouteContract:
    """Validate OmniRoute capabilities and orchestrators against contract ABCs."""

    def test_agy_capability_implements_protocol(self) -> None:
        assert issubclass(AgyOmnirouteAutomation, IOmniRouteAgyProtocol)
        cap = AgyOmnirouteAutomation()
        assert isinstance(cap, IOmniRouteAgyProtocol)
        assert hasattr(cap, "open_dashboard_session")
        assert hasattr(cap, "dashboard_auth_url")
        assert hasattr(cap, "dashboard_submit_callback")
        assert hasattr(cap, "close_dashboard_session")
        assert hasattr(cap, "connect_agy_oauth")
        assert hasattr(cap, "existing_agy_emails")
        assert callable(cap.open_dashboard_session)
        assert callable(cap.dashboard_auth_url)
        assert callable(cap.dashboard_submit_callback)
        assert callable(cap.close_dashboard_session)
        assert callable(cap.connect_agy_oauth)
        assert callable(cap.existing_agy_emails)

    def test_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(OmniRouteOrchestrator, IOmniRouteAggregate)
        orchestrator = OmniRouteOrchestrator(capability=AgyOmnirouteAutomation())
        assert isinstance(orchestrator, IOmniRouteAggregate)
        assert hasattr(orchestrator, "execute")
        assert callable(orchestrator.execute)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(AgyOmnirouteAutomation)
        assert not inspect.isabstract(OmniRouteOrchestrator)
