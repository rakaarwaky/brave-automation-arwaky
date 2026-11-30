"""Container wiring for the 9router feature.

9router clone of ``modules.omniroute.src.root_omniroute_container``.

AES406: one root container per feature module that resolves dependencies
through the DI graph instead of importing concrete classes at runtime.
"""

from __future__ import annotations

import logging
from functools import cached_property

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)
from modules.shared.src.ninerouter.contract_9router_aggregate import (
    INineRouterAggregate,
)
from modules.shared.src.ninerouter.contract_9router_protocol import (
    INineRouterAgyProtocol,
    INineRouterClineProtocol,
    INineRouterKilocodeProtocol,
)
from modules.shared.src.ninerouter.taxonomy_9router_constant import (
    NINE_ROUTER_DEFAULT_BASE_URL,
)

from .agent_9router_orchestrator import NineRouterOrchestrator
from .capabilities_agy_9router import AgyNineRouterAutomation
from .capabilities_cline_9router import ClineNineRouterAutomation
from .capabilities_kilocode_9router import KilocodeNineRouterAutomation

logger = logging.getLogger(__name__)


class NineRouterContainer(INineRouterAggregate):
    """Single entry-point for 9router provider-connection orchestration."""

    DEFAULT_BASE_URL: str = NINE_ROUTER_DEFAULT_BASE_URL

    def __init__(
        self,
        browser_agg: IBrowserAggregate | None = None,
        capability: INineRouterAgyProtocol | None = None,
        kilocode_capability: INineRouterKilocodeProtocol | None = None,
        cline_capability: INineRouterClineProtocol | None = None,
    ):
        self._browser = browser_agg
        self._capability = capability
        self._kilocode_capability = kilocode_capability
        self._cline_capability = cline_capability

    @cached_property
    def capability(self) -> INineRouterAgyProtocol:
        if self._capability is not None:
            return self._capability
        return AgyNineRouterAutomation()

    @cached_property
    def kilocode(self) -> INineRouterKilocodeProtocol:
        if self._kilocode_capability is not None:
            return self._kilocode_capability
        return KilocodeNineRouterAutomation()

    @cached_property
    def cline(self) -> INineRouterClineProtocol:
        if self._cline_capability is not None:
            return self._cline_capability
        return ClineNineRouterAutomation()

    @cached_property
    def orchestrator(self) -> NineRouterOrchestrator:
        return NineRouterOrchestrator(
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

    def get_aggregate(self) -> INineRouterAggregate:
        """Return this container as an aggregate handle (for DI)."""
        return self
