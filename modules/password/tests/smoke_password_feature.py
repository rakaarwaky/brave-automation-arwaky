"""Smoke: password feature module imports and exposes its public classes."""

from __future__ import annotations

from modules.password.src import capabilities_password_lister


class TestPasswordSmoke:
    def test_lister_module_exposes_class(self) -> None:
        assert hasattr(capabilities_password_lister, "PasswordLister")
