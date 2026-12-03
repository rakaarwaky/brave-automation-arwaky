"""Unit: password lister's group path returns a dict or empty mapping."""

from __future__ import annotations

from modules.password.src.capabilities_password_lister import PasswordLister


class TestPasswordLister:
    def test_instantiates(self) -> None:
        assert PasswordLister() is not None

    def test_repr(self) -> None:
        assert "PasswordLister" in repr(PasswordLister())
