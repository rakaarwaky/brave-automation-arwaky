"""E2E: full request/response lifecycle for a profile aggregate operation."""
from __future__ import annotations

from modules.profile.src.root_profile_container import ProfileContainer
from modules.shared.src.taxonomy_common_vo import ProfileRequest, ProfileResponse


class TestProfileAggregateLifecycle:
    def test_execute_list_returns_typed_response(self) -> None:
        orchestrator = ProfileContainer().get_aggregate()
        result = orchestrator.execute(ProfileRequest(op="list_profiles"))
        assert isinstance(result, ProfileResponse)
