"""
Unit tests for CLI interactive wizard (surface_cli_controller.py).
Validates prompt helpers, error handling, menu dispatch, and graceful termination.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from modules.cli.src.surface_cli_controller import (
    CliInteractiveWizard,
    _MenuExit,
    run_interactive_wizard,
)
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)


class TestCliInteractiveWizardPrompts:
    """Unit tests for individual prompt methods of CliInteractiveWizard."""

    def test_prompt_custom_value(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value="custom_input"):
            result = wizard._prompt("Enter value", default="default_val")
        assert result == "custom_input"

    def test_prompt_empty_input_uses_default(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value="   "):
            result = wizard._prompt("Enter value", default="default_val")
        assert result == "default_val"

    def test_prompt_eof_raises_menu_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", side_effect=EOFError), pytest.raises(_MenuExit):
            wizard._prompt("Enter value")

    def test_prompt_keyboard_interrupt_raises_menu_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=KeyboardInterrupt),
            pytest.raises(_MenuExit),
        ):
            wizard._prompt("Enter value")

    @pytest.mark.parametrize(
        ("raw_input", "default", "expected"),
        [
            ("", True, True),
            ("", False, False),
            ("y", False, True),
            ("yes", False, True),
            ("1", False, True),
            ("true", False, True),
            ("YES", False, True),
            ("n", True, False),
            ("no", True, False),
            ("0", True, False),
            ("false", True, False),
            ("random", True, False),
        ],
    )
    def test_prompt_bool_variations(
        self, raw_input: str, default: bool, expected: bool
    ) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value=raw_input):
            result = wizard._prompt_bool("Confirm action", default=default)
        assert result is expected

    def test_prompt_bool_interrupt_raises_menu_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=KeyboardInterrupt),
            pytest.raises(_MenuExit),
        ):
            wizard._prompt_bool("Confirm")

    def test_prompt_browser_valid(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value="chrome"):
            result = wizard._prompt_browser("Browser")
        assert result == "chrome"

    def test_prompt_browser_invalid_falls_back(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", return_value="opera"),
            patch("modules.cli.src.surface_cli_controller.logger.warning") as mock_warn,
        ):
            result = wizard._prompt_browser("Browser", default="brave")
        assert result == "brave"
        mock_warn.assert_called_once()

    def test_prompt_float_valid(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value="3.14"):
            result = wizard._prompt_float("Delay", default=1.0)
        assert result == 3.14

    def test_prompt_float_invalid_falls_back(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", return_value="not-a-number"),
            patch("modules.cli.src.surface_cli_controller.logger.warning") as mock_warn,
        ):
            result = wizard._prompt_float("Delay", default=2.5)
        assert result == 2.5
        mock_warn.assert_called_once()

    def test_pause_normal(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", return_value=""):
            wizard._pause()

    def test_pause_interrupted(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            wizard._pause()  # Should silently pass


class TestCliInteractiveWizardActionRunner:
    """Unit tests for action execution wrapper and error catching."""

    def test_run_action_success(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        mock_action = MagicMock()
        with patch.object(wizard, "_pause") as mock_pause:
            wizard._run_action(mock_action)
        mock_action.assert_called_once()
        mock_pause.assert_called_once()

    def test_run_action_catches_configuration_error(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        exc = ConfigurationError(
            "Config missing", code="ERR_CONFIG", hint="Check profile.csv"
        )
        mock_action = MagicMock(side_effect=exc)

        with (
            patch.object(wizard, "_pause"),
            patch("modules.cli.src.surface_cli_controller.logger.error") as mock_err,
        ):
            wizard._run_action(mock_action)

        mock_err.assert_called_once_with(
            "Action failed",
            error="Config missing",
            code="ERR_CONFIG",
            hint="Check profile.csv",
        )

    def test_run_action_catches_brave_automation_error(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        exc = BraveAutomationError("Automation failed")
        mock_action = MagicMock(side_effect=exc)

        with (
            patch.object(wizard, "_pause"),
            patch("modules.cli.src.surface_cli_controller.logger.error") as mock_err,
        ):
            wizard._run_action(mock_action)

        mock_err.assert_called_once_with(
            "Action failed", error="Automation failed", code=None, hint=None
        )

    def test_run_action_catches_generic_exception(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        mock_action = MagicMock(side_effect=RuntimeError("Unexpected blowup"))

        with (
            patch.object(wizard, "_pause"),
            patch("modules.cli.src.surface_cli_controller.logger.error") as mock_err,
        ):
            wizard._run_action(mock_action)

        mock_err.assert_called_once()


class TestCliInteractiveWizardMenus:
    """Unit tests for submenus navigation."""

    def test_interactive_profile_menu_list(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["1", "custom.csv", "chrome", "0"]),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_profile_list.assert_called_once()
        args = surface.cmd_profile_list.call_args[0][0]
        assert args.csv == "custom.csv"
        assert args.browser == "chrome"

    def test_interactive_profile_menu_ensure(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch(
                "builtins.input",
                side_effect=["2", "prof.csv", "brave", "p1 p2", "y", "y", "0"],
            ),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_profile_ensure.assert_called_once()
        args = surface.cmd_profile_ensure.call_args[0][0]
        assert args.csv == "prof.csv"
        assert args.browser == "brave"
        assert args.names == ["p1", "p2"]
        assert args.dry_run is True
        assert args.yes is True

    def test_interactive_profile_menu_export(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["3", "exported.csv", "brave", "0"]),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_profile_export.assert_called_once()
        args = surface.cmd_profile_export.call_args[0][0]
        assert args.csv == "exported.csv"
        assert args.browser == "brave"

    def test_interactive_profile_menu_reset(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["4", "brave", "p1 p2", "y", "0"]),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_profile_reset.assert_called_once()
        args = surface.cmd_profile_reset.call_args[0][0]
        assert args.browser == "brave"
        assert args.names == ["p1", "p2"]
        assert args.yes is True

    def test_interactive_profile_menu_sync(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch(
                "builtins.input",
                side_effect=["5", "brave", "Default", "p1 p2", "code24", "y", "0"],
            ),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_profile_sync.assert_called_once()
        args = surface.cmd_profile_sync.call_args[0][0]
        assert args.browser == "brave"
        assert args.source == "Default"
        assert args.names == ["p1", "p2"]
        assert args.code == "code24"
        assert args.headless is True

    def test_interactive_profile_menu_detect_system(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["6", "0"]),
        ):
            wizard._interactive_profile_menu()

        surface.cmd_list.assert_called_once()

    def test_interactive_profile_menu_invalid_then_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=["99", "0"]),
            patch("builtins.print") as mock_print,
        ):
            wizard._interactive_profile_menu()
        mock_print.assert_any_call("Invalid choice.")

    def test_interactive_password_menu_list(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["1", "passwords.csv", "0"]),
        ):
            wizard._interactive_password_menu()

        surface.cmd_password_list.assert_called_once()
        args = surface.cmd_password_list.call_args[0][0]
        assert args.csv == "passwords.csv"

    def test_interactive_password_menu_import(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["2", "passwords.csv", "y", "0"]),
        ):
            wizard._interactive_password_menu()

        surface.cmd_password_import.assert_called_once()
        args = surface.cmd_password_import.call_args[0][0]
        assert args.csv == "passwords.csv"
        assert args.no_sync is True

    def test_interactive_password_menu_export(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch(
                "builtins.input", side_effect=["3", "my_pwd.csv", "prof.csv", "", "0"]
            ),
        ):
            wizard._interactive_password_menu()

        surface.cmd_password_export.assert_called_once()
        args = surface.cmd_password_export.call_args[0][0]
        assert args.output_file == "my_pwd.csv"
        assert args.csv == "prof.csv"
        assert args.all_dir is None

    def test_interactive_password_menu_reset(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["4", "y", "0"]),
        ):
            wizard._interactive_password_menu()

        surface.cmd_password_reset.assert_called_once()
        args = surface.cmd_password_reset.call_args[0][0]
        assert args.yes is True

    def test_interactive_password_menu_invalid_then_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=["invalid", "0"]),
            patch("builtins.print") as mock_print,
        ):
            wizard._interactive_password_menu()
        mock_print.assert_any_call("Invalid choice.")

    def test_interactive_google_menu_login(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch(
                "builtins.input",
                side_effect=["1", "prof.csv", "prof1", "y", "3.5", "y", "0"],
            ),
        ):
            wizard._interactive_google_menu()

        surface.cmd_google_login.assert_called_once()
        args = surface.cmd_google_login.call_args[0][0]
        assert args.csv == "prof.csv"
        assert args.profile_name == "prof1"
        assert args.headless is True
        assert args.delay == 3.5
        assert args.no_session is False

    def test_interactive_google_menu_logout(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["2", "prof1", "y", "0"]),
        ):
            wizard._interactive_google_menu()

        surface.cmd_google_logout.assert_called_once()
        args = surface.cmd_google_logout.call_args[0][0]
        assert args.profile_name == "prof1"
        assert args.headless is True

    def test_interactive_google_menu_logout_missing_profile(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=["2", "", "0"]),
            patch("builtins.print") as mock_print,
        ):
            wizard._interactive_google_menu()
        mock_print.assert_any_call("Profile name is required for logout.")
        surface.cmd_google_logout.assert_not_called()

    def test_interactive_google_menu_session_list(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["3", "0"]),
        ):
            wizard._interactive_google_menu()

        surface.cmd_google_session_list.assert_called_once()

    def test_interactive_google_menu_session_clear(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", side_effect=["4", "prof1", "y", "0"]),
        ):
            wizard._interactive_google_menu()

        surface.cmd_google_session_clear.assert_called_once()
        args = surface.cmd_google_session_clear.call_args[0][0]
        assert args.profile_name == "prof1"
        assert args.yes is True

    def test_interactive_google_menu_invalid_then_exit(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=["99", "0"]),
            patch("builtins.print") as mock_print,
        ):
            wizard._interactive_google_menu()
        mock_print.assert_any_call("Invalid choice.")

    def test_interactive_workspace_menu(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_pause"),
            patch("builtins.input", return_value="/tmp/test_ws"),
        ):
            wizard._interactive_workspace_menu()

        surface.cmd_init.assert_called_once()
        args = surface.cmd_init.call_args[0][0]
        assert args.target_dir == Path("/tmp/test_ws")


class TestCliInteractiveWizardRunLoop:
    """Unit tests for CliInteractiveWizard main run loop and dispatch."""

    @pytest.mark.parametrize("exit_command", ["0", "q", "exit"])
    def test_run_direct_exits(self, exit_command: str) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", return_value=exit_command),
            patch("builtins.print") as mock_print,
        ):
            wizard.run()
        mock_print.assert_any_call("Thank you for using baa!")

    def test_run_menu_exit_at_top_level(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch("builtins.input", side_effect=KeyboardInterrupt),
            patch("builtins.print") as mock_print,
        ):
            wizard.run()
        mock_print.assert_any_call("\nExiting interactive mode.")

    def test_run_routes_submenus(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        with (
            patch.object(wizard, "_interactive_profile_menu") as mock_prof,
            patch.object(wizard, "_interactive_password_menu") as mock_pass,
            patch.object(wizard, "_interactive_google_menu") as mock_goog,
            patch.object(wizard, "_interactive_workspace_menu") as mock_ws,
            patch.object(wizard, "_interactive_9router_menu") as mock_nr,
            patch.object(wizard, "_pause") as mock_pause,
            patch(
                "builtins.input",
                side_effect=["1", "2", "3", "4", "5", "6", "invalid", "0"],
            ),
        ):
            wizard.run()

        mock_prof.assert_called_once()
        mock_pass.assert_called_once()
        mock_goog.assert_called_once()
        mock_ws.assert_called_once()
        mock_nr.assert_called_once()
        mock_pause.assert_called_once()  # For option 6 (Help)

    def test_run_catches_menu_exit_from_submenu(self) -> None:
        surface = MagicMock()
        wizard = CliInteractiveWizard(surface)
        # First choice 1 raises _MenuExit from submenu, second choice exits wizard
        with (
            patch.object(wizard, "_interactive_profile_menu", side_effect=_MenuExit),
            patch("builtins.input", side_effect=["1", "0"]),
            patch("builtins.print") as mock_print,
        ):
            wizard.run()
        mock_print.assert_any_call("\nReturning to the main menu.")

    def test_run_interactive_wizard_factory(self) -> None:
        surface = MagicMock()
        with patch(
            "modules.cli.src.surface_cli_controller.CliInteractiveWizard"
        ) as mock_cls:
            mock_inst = MagicMock()
            mock_cls.return_value = mock_inst
            run_interactive_wizard(surface)
            mock_cls.assert_called_once_with(surface)
            mock_inst.run.assert_called_once()
