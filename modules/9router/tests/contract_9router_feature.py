"""Contract tests for 9router protocols.

The 9router feature package is named ``modules/9router`` (leading digit, not
importable with ordinary ``from ... import`` syntax), so these tests load the
classes through the digit-safe ``modules.feature_9router`` alias (registered
in ``modules/shared/src/__init__.py``) and verify the concrete capabilities
implement the 9router protocol/aggregate ABCs.
"""

from __future__ import annotations

import importlib
import inspect

from modules.feature_9router.src.contract_9router_protocol import (
    INineRouterAgyProtocol,
    INineRouterClineProtocol,
    INineRouterKilocodeProtocol,
)


class TestNineRouterContract:
    """Validate 9router capabilities and orchestrator against contract ABCs."""

    def test_protocols_are_abstract(self) -> None:
        assert inspect.isabstract(INineRouterAgyProtocol)
        assert inspect.isabstract(INineRouterKilocodeProtocol)
        assert inspect.isabstract(INineRouterClineProtocol)

    def test_agy_capability_implements_protocol(self) -> None:
        mod = importlib.import_module(
            "modules.feature_9router.src.capabilities_agy_9router"
        )
        cap_cls = mod.AgyNineRouterAutomation
        assert issubclass(cap_cls, INineRouterAgyProtocol)
        cap = cap_cls()
        assert isinstance(cap, INineRouterAgyProtocol)
        assert not inspect.isabstract(cap_cls)
        for name in (
            "open_dashboard_session",
            "dashboard_auth_url",
            "dashboard_submit_callback",
            "close_dashboard_session",
            "connect_agy_oauth",
            "existing_agy_emails",
            "summarize_connect_results",
            "load_connect_targets",
            "normalize_email",
        ):
            assert callable(getattr(cap, name)), name

    def test_kilocode_capability_implements_protocol(self) -> None:
        mod = importlib.import_module(
            "modules.feature_9router.src.capabilities_kilocode_9router"
        )
        cap_cls = mod.KilocodeNineRouterAutomation
        assert issubclass(cap_cls, INineRouterKilocodeProtocol)
        cap = cap_cls()
        assert isinstance(cap, INineRouterKilocodeProtocol)
        assert not inspect.isabstract(cap_cls)

    def test_cline_capability_implements_protocol(self) -> None:
        mod = importlib.import_module(
            "modules.feature_9router.src.capabilities_cline_9router"
        )
        cap_cls = mod.ClineNineRouterAutomation
        assert issubclass(cap_cls, INineRouterClineProtocol)
        cap = cap_cls()
        assert isinstance(cap, INineRouterClineProtocol)
        assert not inspect.isabstract(cap_cls)

    def test_orchestrator_implements_aggregate(self) -> None:
        _agg = importlib.import_module(
            "modules.feature_9router.src.contract_9router_aggregate"
        )
        INineRouterAggregate = _agg.INineRouterAggregate

        mod = importlib.import_module(
            "modules.feature_9router.src.agent_9router_orchestrator"
        )
        orch_cls = mod.NineRouterOrchestrator
        assert issubclass(orch_cls, INineRouterAggregate)
        cap_mod = importlib.import_module(
            "modules.feature_9router.src.capabilities_agy_9router"
        )
        orch = orch_cls(capability=cap_mod.AgyNineRouterAutomation())
        assert isinstance(orch, INineRouterAggregate)
        assert hasattr(orch, "execute")
        assert callable(orch.execute)

    def test_container_implements_aggregate(self) -> None:
        _agg = importlib.import_module(
            "modules.feature_9router.src.contract_9router_aggregate"
        )
        INineRouterAggregate = _agg.INineRouterAggregate

        mod = importlib.import_module(
            "modules.feature_9router.src.root_9router_container"
        )
        container_cls = mod.NineRouterContainer
        assert issubclass(container_cls, INineRouterAggregate)
        container = container_cls()
        assert isinstance(container, INineRouterAggregate)
        assert container.get_aggregate() is container
