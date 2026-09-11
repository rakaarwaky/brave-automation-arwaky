"""
Contract tests for Profile feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_guard import ProfileGuard
from modules.profile.src.capabilities_profile_manager import ProfileManager
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileGuardProtocol,
    IProfileManagerProtocol,
)


class TestProfileContract:
    """Validate profile capabilities and orchestrators against contract ABCs."""

    def test_profile_guard_implements_protocol(self) -> None:
        assert issubclass(ProfileGuard, IProfileGuardProtocol)
        guard = ProfileGuard()
        assert isinstance(guard, IProfileGuardProtocol)
        assert hasattr(guard, "is_running")
        assert callable(guard.is_running)

    def test_profile_manager_implements_protocol(self) -> None:
        assert issubclass(ProfileManager, IProfileManagerProtocol)
        manager = ProfileManager()
        assert isinstance(manager, IProfileManagerProtocol)
        assert hasattr(manager, "ensure_profiles")
        assert callable(manager.ensure_profiles)

    def test_profile_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(ProfileOrchestrator, IProfileAggregate)
        orchestrator = ProfileOrchestrator(
            guard=ProfileGuard(),
            manager=ProfileManager(),
        )
        assert isinstance(orchestrator, IProfileAggregate)
        assert hasattr(orchestrator, "discover")
        assert hasattr(orchestrator, "ensure")
        assert callable(orchestrator.discover)
        assert callable(orchestrator.ensure)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(ProfileGuard)
        assert not inspect.isabstract(ProfileManager)
        assert not inspect.isabstract(ProfileOrchestrator)
