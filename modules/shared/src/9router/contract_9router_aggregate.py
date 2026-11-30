"""9router-domain aggregate contract (AES `_aggregate`).

9router clone of ``modules.shared.src.omniroute.contract_omniroute_aggregate``.

The single entry point over the 9router feature. Consumers pass a
``OmniRouteRequest`` (shared VO; ``base_url`` defaults to the 9router dashboard
URL when targeting 9router); the agent behind the aggregate dispatches to the
rich protocol classes in ``contract_9router_protocol.py``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)


class INineRouterAggregate(ABC):
    """Single entry point over the 9router provider-connection feature."""

    @abstractmethod
    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse:
        """Run the requested operation; return its response."""
        ...


__all__ = ["INineRouterAggregate"]

_layer_symbols = {"INineRouterAggregate": INineRouterAggregate}
