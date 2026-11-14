"""End-to-end smoke check for the password feature aggregate."""

from __future__ import annotations

from pathlib import Path

from modules.password.src.agent_password_orchestrator import PasswordOrchestrator
from modules.password.src.capabilities_password_exporter import PasswordExporter
from modules.password.src.capabilities_password_importer import PasswordImporter
from modules.password.src.capabilities_password_lister import PasswordLister
from modules.password.src.capabilities_password_reset import PasswordResetter
from modules.password.src.root_password_container import PasswordContainer
from modules.shared.src.password.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.password.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
)

from modules.shared.src.common.taxonomy_common_vo import (
    PasswordRequest,
    PasswordResponse,
)


def test_container_returns_password_aggregate() -> None:
    aggregate = PasswordContainer().get_aggregate()

    assert isinstance(aggregate, IPasswordAggregate)
    assert isinstance(aggregate, PasswordOrchestrator)


def test_capabilities_implement_password_protocols() -> None:
    assert isinstance(PasswordExporter(), IPasswordExporterProtocol)
    assert isinstance(PasswordImporter(), IPasswordImporterProtocol)
    assert isinstance(PasswordLister(), IPasswordListerProtocol)
    assert isinstance(PasswordResetter(), IPasswordResetterProtocol)


def test_aggregate_rejects_import_without_csv_path() -> None:
    aggregate = PasswordContainer().get_aggregate()

    response = aggregate.execute(PasswordRequest(op="import_password_csv"))

    assert isinstance(response, PasswordResponse)
    assert response.op == "import_password_csv"
    assert response.ok is False
    assert response.error


def test_aggregate_lists_credentials_from_csv(tmp_path: Path) -> None:
    aggregate = PasswordContainer().get_aggregate()
    csv_file = tmp_path / "passwords.csv"
    csv_file.write_text(
        "username,password,sites,note\nuser1,pass1,https://example.com,\n",
        encoding="utf-8",
    )

    response = aggregate.execute(
        PasswordRequest(op="list_credentials", csv_path=str(csv_file))
    )

    assert response.ok is True
    assert response.payload
