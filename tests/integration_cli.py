"""
Integration tests for CLI module (modules/cli).
Validates DI wiring between CliContainer, CliCommandSurface, and domain aggregates.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommandSurface
from modules.shared.src.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_workspace_aggregate import IWorkspaceAggregate
from modules.shared.src.taxonomy_common_vo import GoogleRequest, GoogleResponse


@pytest.fixture
def mock_profile_aggregate() -> MagicMock:
    mock = MagicMock(spec=IProfileAggregate)
    mock.ensure_profiles.return_value = [
        {"profile": "p1", "status": "created", "dir_name": "Profile 1"}
    ]
    return mock


@pytest.fixture
def mock_password_aggregate() -> MagicMock:
    mock = MagicMock(spec=IPasswordAggregate)
    mock.export_passwords.return_value = {
        "passwords_csv": Path("/fake/passwords.csv"),
        "total_accounts": 1,
    }
    mock.list_credentials.return_value = {
        "p1": {"username": "user1@gmail.com", "password": "pass", "url": "https://accounts.google.com"}
    }
    mock.import_password_csv.return_value = {
        "p1": {"username": "user1@gmail.com", "password": "pass", "url": "https://accounts.google.com"}
    }
    return mock


@pytest.fixture
def mock_workspace_aggregate() -> MagicMock:
    mock = MagicMock(spec=IWorkspaceAggregate)
    mock.initialize_workspace.return_value = {
        "target_dir": Path("/fake/workspace"),
        "xdg": {"data": "/fake/data", "config": "/fake/config", "state": "/fake/state"},
        "symlinks": {"output": Path("/fake/data/output")},
    }
    return mock


@pytest.fixture
def mock_google_aggregate() -> MagicMock:
    mock = MagicMock(spec=IGoogleAggregate)
    mock.execute.side_effect = lambda req: GoogleResponse(
        op=req.op,
        ok=True,
        payload={
            "login": [{"profile": "p1", "status": "success", "message": "OK"}],
            "logout": {"profile": "p1", "status": "success", "message": "OK"},
            "list_sessions": [{"profile": "p1", "cookie_count": 5, "path": "/fake/p1.json"}],
            "clear_session": True,
        }[req.op],
    )
    return mock


@pytest.fixture
def cli_container(
    mock_profile_aggregate: MagicMock,
    mock_password_aggregate: MagicMock,
    mock_workspace_aggregate: MagicMock,
    mock_google_aggregate: MagicMock,
) -> CliContainer:
    return CliContainer(
        profile_aggregate=mock_profile_aggregate,
        password_aggregate=mock_password_aggregate,
        workspace_aggregate=mock_workspace_aggregate,
        google_aggregate=mock_google_aggregate,
    )


class TestCliIntegration:
    """Validate DI wiring and invocation delegation across CLI container and surface."""

    def test_container_provides_surface_instance(self, cli_container: CliContainer) -> None:
        surface = cli_container.get_surface()
        assert isinstance(surface, CliCommandSurface)

    def test_cmd_init_delegates_to_workspace_aggregate(
        self, cli_container: CliContainer, mock_workspace_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(target_dir=Path("/tmp/target"))
        surface.cmd_init(args)
        mock_workspace_aggregate.initialize_workspace.assert_called_once_with(Path("/tmp/target"))

    def test_cmd_profile_ensure_delegates_to_profile_aggregate(
        self, cli_container: CliContainer, mock_profile_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(
            csv=None, browser="brave", names=["p1"], dry_run=False, yes=True
        )
        surface.cmd_profile_ensure(args)
        mock_profile_aggregate.ensure_profiles.assert_called_once()

    def test_cmd_password_generate_delegates_to_password_aggregate(
        self, cli_container: CliContainer, mock_password_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(
            csv="profile.csv", all_dir="all_dir"
        )
        surface.cmd_password_generate(args)
        mock_password_aggregate.export_passwords.assert_called_once_with(
            csv_path="profile.csv",
            output_all_dir="all_dir",
        )

    def test_cmd_password_list_delegates_to_password_aggregate(
        self, cli_container: CliContainer, mock_password_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(csv="profile.csv")
        surface.cmd_password_list(args)
        mock_password_aggregate.list_credentials.assert_called_once_with(csv_path="profile.csv")

    def test_cmd_password_import_delegates_to_password_aggregate(
        self, cli_container: CliContainer, mock_password_aggregate: MagicMock, tmp_path: Path
    ) -> None:
        surface = cli_container.get_surface()
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text("dummy")
        args = argparse.Namespace(csv=str(csv_file))
        surface.cmd_password_import(args)
        mock_password_aggregate.import_password_csv.assert_called_once_with(csv_file)

    def test_cmd_google_login_delegates_to_google_aggregate(
        self, cli_container: CliContainer, mock_google_aggregate: MagicMock, tmp_path: Path
    ) -> None:
        surface = cli_container.get_surface()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u@gmail.com,p\n")
        args = argparse.Namespace(
            csv=str(csv_file),
            profile_name="p1",
            headless=True,
            delay=1.5,
            no_session=False,
        )
        surface.cmd_google_login(args)
        mock_google_aggregate.execute.assert_called_once_with(GoogleRequest(
            op="login",
            csv_path=str(csv_file),
            profile_name="p1",
            headless=True,
            delay_between=1.5,
            persist_session=True,
        ))

    def test_cmd_google_logout_delegates_to_google_aggregate(
        self, cli_container: CliContainer, mock_google_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(profile_name="p1", profile_name_pos=None, headless=False)
        surface.cmd_google_logout(args)
        mock_google_aggregate.execute.assert_called_once_with(GoogleRequest(
            op="logout",
            profile_name="p1",
            headless=False,
        ))

    def test_cmd_google_session_list_delegates_to_google_aggregate(
        self, cli_container: CliContainer, mock_google_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace()
        surface.cmd_google_session_list(args)
        mock_google_aggregate.execute.assert_called_once_with(GoogleRequest(op="list_sessions"))

    def test_cmd_google_session_clear_single_profile(
        self, cli_container: CliContainer, mock_google_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(profile_name="p1", profile_name_pos=None, yes=True)
        surface.cmd_google_session_clear(args)
        mock_google_aggregate.execute.assert_called_once_with(GoogleRequest(
            op="clear_session",
            profile_name="p1",
        ))

    def test_cmd_google_session_clear_all_profiles(
        self, cli_container: CliContainer, mock_google_aggregate: MagicMock
    ) -> None:
        surface = cli_container.get_surface()
        args = argparse.Namespace(profile_name=None, profile_name_pos=None, yes=True)
        surface.cmd_google_session_clear(args)
        mock_google_aggregate.execute.assert_any_call(GoogleRequest(op="list_sessions"))
        mock_google_aggregate.execute.assert_any_call(GoogleRequest(
            op="clear_session",
            profile_name="p1",
        ))
