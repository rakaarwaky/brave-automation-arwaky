"""Contract tests for OmniRoute protocols."""
from __future__ import annotations

import inspect

from modules.shared.src.omniroute.contract_omniroute_protocol import (
    IKilocodeOmnirouteProtocol,
    IOmniRouteAgyProtocol,
)


class TestOmniRouteContract:
    def test_protocols_are_abstract(self) -> None:
        assert inspect.isabstract(IOmniRouteAgyProtocol)
        assert inspect.isabstract(IKilocodeOmnirouteProtocol)
