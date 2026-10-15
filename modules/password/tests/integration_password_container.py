"""Integration: password DI container wires the orchestrator behind the aggregate."""
from __future__ import annotations

from modules.password.src.root_password_container import PasswordContainer
from modules.shared.src.password.contract_password_aggregate import IPasswordAggregate


class TestPasswordContainer:
    def test_container_provides_aggregate(self) -> None:
        assert isinstance(PasswordContainer().get_aggregate(), IPasswordAggregate)
