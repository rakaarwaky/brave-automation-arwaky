"""E2E: full request/response lifecycle for a password aggregate operation."""
from __future__ import annotations

from modules.password.src.root_password_container import PasswordContainer

from modules.shared.src.common.taxonomy_common_vo import (
    PasswordRequest,
    PasswordResponse,
)


class TestPasswordAggregateLifecycle:
    def test_execute_list_returns_typed_response(self) -> None:
        orchestrator = PasswordContainer().get_aggregate()
        result = orchestrator.execute(PasswordRequest(op="list_credentials"))
        assert isinstance(result, PasswordResponse)
