"""
Contract tests for Password feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.password.src.agent_password_orchestrator import PasswordOrchestrator
from modules.password.src.capabilities_password_exporter import PasswordExporter
from modules.password.src.capabilities_password_importer import PasswordImporter
from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
)


class TestPasswordContract:
    """Validate password capabilities and orchestrators against contract ABCs."""

    def test_password_exporter_implements_protocol(self) -> None:
        assert issubclass(PasswordExporter, IPasswordExporterProtocol)
        exporter = PasswordExporter()
        assert isinstance(exporter, IPasswordExporterProtocol)
        assert hasattr(exporter, "export_password_csvs")
        assert callable(exporter.export_password_csvs)

    def test_password_importer_implements_protocol(self) -> None:
        assert issubclass(PasswordImporter, IPasswordImporterProtocol)
        importer = PasswordImporter()
        assert isinstance(importer, IPasswordImporterProtocol)
        assert hasattr(importer, "import_password_csv")
        assert callable(importer.import_password_csv)

    def test_password_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(PasswordOrchestrator, IPasswordAggregate)
        orchestrator = PasswordOrchestrator(
            exporter=PasswordExporter(),
            importer=PasswordImporter(),
        )
        assert isinstance(orchestrator, IPasswordAggregate)
        assert hasattr(orchestrator, "export_passwords")
        assert hasattr(orchestrator, "import_password_csv")
        assert hasattr(orchestrator, "list_credentials")
        assert callable(orchestrator.export_passwords)
        assert callable(orchestrator.import_password_csv)
        assert callable(orchestrator.list_credentials)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(PasswordExporter)
        assert not inspect.isabstract(PasswordImporter)
        assert not inspect.isabstract(PasswordOrchestrator)
