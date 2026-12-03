"""Unit: profile lister instantiates without I/O."""

from __future__ import annotations

from modules.profile.src.capabilities_profile_lister import ProfileLister


class TestProfileLister:
    def test_instantiates(self) -> None:
        assert ProfileLister() is not None

    def test_repr(self) -> None:
        assert "ProfileLister" in repr(ProfileLister())
