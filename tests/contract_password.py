"""
Contract tests for Password feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect
from pathlib import Path
from unittest.mock import MagicMock

from modules.password.src.agent_password_orchestrator import PasswordOrchestrator
from modules.password.src.capabilities_password_exporter import PasswordExporter
from modules.password.src.capabilities_password_importer import PasswordImporter
from modules.password.src.capabilities_password_lister import PasswordLister
from modules.password.src.capabilities_password_reset import PasswordResetter
from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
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

    def test_password_lister_implements_protocol(self) -> None:
        assert issubclass(PasswordLister, IPasswordListerProtocol)
        lister = PasswordLister()
        assert isinstance(lister, IPasswordListerProtocol)
        assert hasattr(lister, "list_credentials")
        assert callable(lister.list_credentials)

    def test_password_lister_reads_explicit_csv(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text(
            "username,password,sites\n"
            "user@example.com,secret,https://example.com\n",
            encoding="utf-8",
        )

        creds = PasswordLister().list_credentials(csv_path=csv_file)

        assert creds == {
            "user": {
                "username": "user@example.com",
                "password": "secret",
                "url": "https://example.com",
            }
        }

    def test_password_lister_falls_back_to_profile_csv(
        self,
        tmp_path: Path,
        monkeypatch,
    ) -> None:
        monkeypatch.chdir(tmp_path)
        profile_file = tmp_path / "profile.csv"
        profile_file.write_text(
            "profile,username,password\n"
            "work,user@example.com,secret\n",
            encoding="utf-8",
        )

        creds = PasswordLister().list_credentials()

        assert creds == {
            "work": {
                "username": "user@example.com",
                "password": "secret",
                "url": "https://accounts.google.com",
            }
        }

    def test_password_orchestrator_delegates_listing(self) -> None:
        lister = MagicMock(spec=IPasswordListerProtocol)
        expected = {
            "user": {
                "username": "user@example.com",
                "password": "secret",
                "url": "https://example.com",
            }
        }
        lister.list_credentials.return_value = expected
        orchestrator = PasswordOrchestrator(
            exporter=MagicMock(spec=IPasswordExporterProtocol),
            importer=MagicMock(spec=IPasswordImporterProtocol),
            lister=lister,
            resetter=MagicMock(spec=IPasswordResetterProtocol),
        )

        result = orchestrator.list_credentials(
            csv_path="profile.csv",
            environ={"BAA_PROFILE_TEST": "user|secret|https://example.com"},
        )

        assert result is expected
        lister.list_credentials.assert_called_once_with(
            csv_path="profile.csv",
            environ={"BAA_PROFILE_TEST": "user|secret|https://example.com"},
        )

    def test_password_resetter_implements_protocol(self) -> None:
        assert issubclass(PasswordResetter, IPasswordResetterProtocol)
        resetter = PasswordResetter()
        assert isinstance(resetter, IPasswordResetterProtocol)
        assert hasattr(resetter, "reset_all_passwords")
        assert callable(resetter.reset_all_passwords)

    def test_password_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(PasswordOrchestrator, IPasswordAggregate)
        orchestrator = PasswordOrchestrator(
            exporter=PasswordExporter(),
            importer=PasswordImporter(),
            lister=PasswordLister(),
            resetter=PasswordResetter(),
        )
        assert isinstance(orchestrator, IPasswordAggregate)
        assert hasattr(orchestrator, "export_passwords")
        assert hasattr(orchestrator, "import_password_csv")
        assert hasattr(orchestrator, "list_credentials")
        assert hasattr(orchestrator, "reset_passwords")
        assert callable(orchestrator.export_passwords)
        assert callable(orchestrator.import_password_csv)
        assert callable(orchestrator.list_credentials)
        assert callable(orchestrator.reset_passwords)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(PasswordExporter)
        assert not inspect.isabstract(PasswordImporter)
        assert not inspect.isabstract(PasswordLister)
        assert not inspect.isabstract(PasswordResetter)
        assert not inspect.isabstract(PasswordOrchestrator)
