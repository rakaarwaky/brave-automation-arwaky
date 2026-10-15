"""Integration: profile DI container wires the orchestrator behind the aggregate."""
from __future__ import annotations

from modules.profile.src.root_profile_container import ProfileContainer
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate


class TestProfileContainer:
    def test_container_provides_aggregate(self) -> None:
        assert isinstance(ProfileContainer().get_aggregate(), IProfileAggregate)
