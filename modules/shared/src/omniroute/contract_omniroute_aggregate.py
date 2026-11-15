"""Aggregate contract for OmniRoute provider connection orchestration."""

from __future__ import annotations

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import (
    OmniRouteRequest,
    OmniRouteResponse,
)


class IOmniRouteAggregate(ABC):
    """Aggregate facade coordinating browser resolution, dashboard session, and agy OAuth flow."""

    @abstractmethod
    def execute(self, request: OmniRouteRequest) -> OmniRouteResponse: ...
