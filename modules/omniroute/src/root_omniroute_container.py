"""Container wiring for the OmniRoute feature.

AES406: one root container per feature module that resolves dependencies
through the DI graph instead of importing concrete classes at runtime.
"""

from __future__ import annotations

import logging
from functools import cached_property

from modules.omniroute.src.agent_omniroute_orchestrator import OmniRouteOrchestrator
from modules.omniroute.src.capabilities_agy_omniroute import AgyOmnirouteAutomation
from modules.omniroute.src.capabilities_cline_omniroute import ClineOmnirouteAutomation
from modules.omniroute.src.capabilities_kilocode_omniroute import (
    KilocodeOmnirouteAutomation,
)
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)
from modules.shared.src.omniroute.contract_omniroute_protocol import (
    IClineOmnirouteProtocol,
    IKilocodeOmnirouteProtocol,
    IOmniRouteAgyProtocol,
)

logger = logging.getLogger(__name__)


class OmniRouteContainer(IOmniRouteAggregate):
    """Single entry-point for agy-connection orchestration."""

    def __init__(
        self,
        browser_agg: IBrowserAggregate | None = None,
        capability: IOmniRouteAgyProtocol | None = None,
        kilocode_capability: IKilocodeOmnirouteProtocol | None = None,
        cline_capability: IClineOmnirouteProtocol | None = None,
    ):
        self._browser = browser_agg
        self._capability = capability
        self._kilocode_capability = kilocode_capability
        self._cline_capability = cline_capability

    @cached_property
    def capability(self) -> IOmniRouteAgyProtocol:
        if self._capability is not None:
            return self._capability
        return AgyOmnirouteAutomation()

    @cached_property
    def kilocode(self) -> IKilocodeOmnirouteProtocol:
        if self._kilocode_capability is not None:
            return self._kilocode_capability
        return KilocodeOmnirouteAutomation()

    @cached_property
    def cline(self) -> IClineOmnirouteProtocol:
        if self._cline_capability is not None:
            return self._cline_capability
        return ClineOmnirouteAutomation()

    @cached_property
    def orchestrator(self) -> OmniRouteOrchestrator:
        return OmniRouteOrchestrator(
            capability=self.capability,
            browser_agg=self._browser,
            kilocode_capability=self.kilocode,
            cline_capability=self.cline,
        )

    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse:
        if not isinstance(request, OmniRouteRequest):
            return OmniRouteResponse(
                op=getattr(request, "op", ""),
                ok=False,
                payload=None,
                error=f"Expected OmniRouteRequest, got {type(request).__name__}",
            )
        return self.orchestrator.execute(request)

    def get_aggregate(self) -> IOmniRouteAggregate:
        """Return this container as an aggregate handle (for DI)."""
        return self
