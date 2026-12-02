"""Acceptance: FR-PROFILE-001 — list_profiles returns a mapping of discovered profiles."""

from __future__ import annotations

from modules.profile.src.capabilities_profile_lister import ProfileLister


class TestProfileListerAcceptance:
    def test_list_profiles_returns_mapping(self) -> None:
        result = ProfileLister().discover_profiles(user_data_dir=None)
        assert isinstance(result, dict)
