"""Container wiring for the OmniRoute feature.

AES406: one root container per feature module that resolves dependencies
through the DI graph instead of importing concrete classes at runtime.
"""

from __future__ import annotations

import logging
from functools import cached_property

from modules.omniroute.src.agent_omniroute_orchestrator import OmniRouteOrchestrator
from modules.omniroute.src.capabilities_agy_omniroute import AgyOmnirouteAutomation
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)

logger = logging.getLogger(__name__)


class OmniRouteContainer(IOmniRouteAggregate):
    """Single entry-point for agy-connection orchestration."""

    def __init__(self, browser_agg: IBrowserAggregate | None = None):
        self._browser = browser_agg

    @cached_property
    def capability(self) -> AgyOmnirouteAutomation:
        return AgyOmnirouteAutomation()

    @cached_property
    def orchestrator(self) -> OmniRouteOrchestrator:
        return OmniRouteOrchestrator(capability=self.capability, browser_agg=self._browser)

    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse:
        if not isinstance(request, OmniRouteRequest):
            return OmniRouteResponse(op=getattr(request, "op", ""), ok=False, payload=None,
                                     error=f"Expected OmniRouteRequest, got {type(request).__name__}")
        return self.orchestrator.execute(request)

    def get_aggregate(self) -> IOmniRouteAggregate:
        """Return this container as an aggregate handle (for DI)."""
        return self
