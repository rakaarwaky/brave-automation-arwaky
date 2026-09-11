"""
Contract tests for Profile feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_discovery import ProfileDiscoverer
from modules.profile.src.capabilities_profile_guard import ProfileGuard
from modules.profile.src.capabilities_profile_manager import ProfileManager
from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_profile_protocol import (
    IProfileDiscoveryProtocol,
    IProfileGuardProtocol,
    IProfileManagerProtocol,
)


class TestProfileContract:
    """Validate profile capabilities and orchestrators against contract ABCs."""

    def test_profile_discoverer_implements_protocol(self) -> None:
        assert issubclass(ProfileDiscoverer, IProfileDiscoveryProtocol)
        discoverer = ProfileDiscoverer()
        assert isinstance(discoverer, IProfileDiscoveryProtocol)
        assert hasattr(discoverer, "discover_profiles")
        assert hasattr(discoverer, "get_existing_brave_profiles")
        assert callable(discoverer.discover_profiles)
        assert callable(discoverer.get_existing_brave_profiles)

    def test_profile_guard_implements_protocol(self) -> None:
        assert issubclass(ProfileGuard, IProfileGuardProtocol)
        guard = ProfileGuard()
        assert isinstance(guard, IProfileGuardProtocol)
        assert hasattr(guard, "brave_is_running")
        assert callable(guard.brave_is_running)

    def test_profile_manager_implements_protocol(self) -> None:
        assert issubclass(ProfileManager, IProfileManagerProtocol)
        manager = ProfileManager()
        assert isinstance(manager, IProfileManagerProtocol)
        assert hasattr(manager, "ensure_profiles")
        assert callable(manager.ensure_profiles)

    def test_profile_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(ProfileOrchestrator, IProfileAggregate)
        orchestrator = ProfileOrchestrator(
            discovery=ProfileDiscoverer(),
            guard=ProfileGuard(),
            manager=ProfileManager(),
        )
        assert isinstance(orchestrator, IProfileAggregate)
        assert hasattr(orchestrator, "list_profiles")
        assert hasattr(orchestrator, "ensure_profiles")
        assert callable(orchestrator.list_profiles)
        assert callable(orchestrator.ensure_profiles)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(ProfileDiscoverer)
        assert not inspect.isabstract(ProfileGuard)
        assert not inspect.isabstract(ProfileManager)
        assert not inspect.isabstract(ProfileOrchestrator)
