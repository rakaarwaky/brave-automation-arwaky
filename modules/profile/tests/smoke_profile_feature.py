"""Smoke: profile feature module imports and exposes its public classes."""

from __future__ import annotations

from modules.profile.src import capabilities_profile_lister


class TestProfileSmoke:
    def test_lister_module_exposes_class(self) -> None:
        assert hasattr(capabilities_profile_lister, "ProfileLister")
