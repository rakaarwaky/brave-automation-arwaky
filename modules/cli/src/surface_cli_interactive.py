"""Interactive CLI Wizard and Menu Surface for Brave Automation (baa).

Manages interactive terminal menus, dynamic input prompts, and action dispatch.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_constant import SUPPORTED_BROWSERS
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.utility_common_logger import logger


class _MenuExit(Exception):
    """Internal sentinel exception for exiting interactive menu."""


class CliInteractiveWizard:
    """Controller for the interactive terminal menu and prompts."""

    def __init__(self, surface: Any) -> None:
        self._surface = surface

    def _prompt(self, message: str, default: str = "") -> str:
        """Prompt user for a string value with optional default."""
        suffix = f" [{default}]" if default else ""
        try:
            val = input(f"{message}{suffix}: ").strip()
            return val if val else default
        except (EOFError, KeyboardInterrupt):
            raise _MenuExit from None

    def _prompt_bool(self, message: str, default: bool = False) -> bool:
        """Prompt user for a boolean (yes/no) value."""
        default_str = "Y/n" if default else "y/N"
        try:
            val = input(f"{message} [{default_str}]: ").strip().lower()
            if not val:
                return default
            return val in ("y", "yes", "1", "true")
        except (EOFError, KeyboardInterrupt):
            raise _MenuExit from None

    def _prompt_browser(self, message: str, default: str = "brave") -> str:
        """Prompt for a supported browser and warn on invalid input."""
        raw = self._prompt(message, default).strip().lower()
        if raw not in SUPPORTED_BROWSERS:
            logger.warning(
                "Unsupported browser selection; falling back to default",
                provided=raw,
                default=default,
            )
            return default
        return raw

    def _prompt_float(self, message: str, default: float) -> float:
        """Prompt for a numeric value and warn on invalid input."""
        raw = self._prompt(message, str(default)).strip()
        try:
            return float(raw)
        except ValueError:
            logger.warning(
                "Invalid numeric input; falling back to default",
                provided=raw,
                default=default,
            )
            return default

    def _pause(self) -> None:
        """Pause until user presses Enter."""
        try:
            input("\nPress [Enter] to continue...")
        except (EOFError, KeyboardInterrupt):
            pass

    def _run_action(self, action: Callable[[], None]) -> None:
        """Execute an action and display user-friendly error details."""
        try:
            action()
        except (ConfigurationError, BraveAutomationError) as exc:
            code = getattr(exc, "code", None)
            hint = getattr(exc, "hint", None)
            logger.error("Action failed", error=str(exc), code=code, hint=hint)
        except Exception as exc:  # noqa: BLE001 - Interactive top-level runner catches all unexpected errors to prevent shell crash
            logger.error(f"Unexpected error: {exc}")
        self._pause()

    def _interactive_profile_menu(self) -> None:
        """Submenu for profile management."""
        while True:
            print("\n--- Profile Management ---")
            print("  1. List Profiles (Compare Local State & profile.csv)")
            print("  2. Ensure / Create Profiles (Create profiles from profile.csv)")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                browser = self._prompt_browser(
                    "Target browser (brave/chrome/edge/chromium)", "brave"
                )
                args = argparse.Namespace(csv=csv_path, browser=browser)
                self._run_action(partial(self._surface.cmd_profile_list, args))
            elif choice == "2":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                browser = self._prompt_browser(
                    "Target browser (brave/chrome/edge/chromium)", "brave"
                )
                names_raw = self._prompt(
                    "Specific profile names (leave empty for all CSV entries)", ""
                )
                names = names_raw.split() if names_raw else []
                dry_run = self._prompt_bool("Dry run (simulation)?", False)
                force_yes = self._prompt_bool("Force / Skip safety prompt?", False)
                args = argparse.Namespace(
                    csv=csv_path,
                    browser=browser,
                    names=names,
                    dry_run=dry_run,
                    yes=force_yes,
                )
                self._run_action(partial(self._surface.cmd_profile_ensure, args))
            else:
                print("Invalid choice.")

    def _interactive_password_menu(self) -> None:
        """Submenu for password management."""
        while True:
            print("\n--- Password Management ---")
            print("  1. Generate Password CSVs (Chromium native format)")
            print("  2. List Credentials (Show credentials from profile.csv)")
            print("  3. Import & Inspect Password CSV (Validate passwords.csv)")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                all_dir = self._prompt("Directory for all_passwords.csv", "password_manager")
                prof_dir = self._prompt("Directory for per-profile CSVs", "profile_passwords")
                args = argparse.Namespace(csv=csv_path, all_dir=all_dir, profile_dir=prof_dir)
                self._run_action(partial(self._surface.cmd_password_generate, args))
            elif choice == "2":
                csv_path = self._prompt("Path to profile.csv or passwords.csv", "profile.csv")
                args = argparse.Namespace(csv=csv_path)
                self._run_action(partial(self._surface.cmd_password_list, args))
            elif choice == "3":
                csv_path = self._prompt("Path to passwords.csv", "passwords.csv")
                args = argparse.Namespace(csv=csv_path)
                self._run_action(partial(self._surface.cmd_password_import, args))
            else:
                print("Invalid choice.")

    def _interactive_google_menu(self) -> None:
        """Submenu for Google automation."""
        while True:
            print("\n--- Google Automation ---")
            print("  1. Google Login (Automate login from profile.csv)")
            print("  2. Google Logout (Log out a specific profile)")
            print("  3. List Saved Sessions (Show saved sessions)")
            print("  4. Clear Saved Sessions (Delete session cookies)")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                prof_name = self._prompt("Specific target profile (leave empty for all)", "")
                headless = self._prompt_bool("Headless mode (without browser GUI)?", False)
                delay = self._prompt_float("Delay between profiles in seconds", 2.0)
                no_session = self._prompt_bool("Do not save session cookies?", False)
                args = argparse.Namespace(
                    csv=csv_path,
                    profile_name=prof_name or None,
                    headless=headless,
                    delay=delay,
                    no_session=no_session,
                )
                self._run_action(partial(self._surface.cmd_google_login, args))
            elif choice == "2":
                prof_name = self._prompt("Profile name to log out", "")
                if not prof_name:
                    print("Profile name is required for logout.")
                    continue
                headless = self._prompt_bool("Headless mode (without browser GUI)?", False)
                args = argparse.Namespace(profile_name=prof_name, headless=headless)
                self._run_action(partial(self._surface.cmd_google_logout, args))
            elif choice == "3":
                args = argparse.Namespace()
                self._run_action(partial(self._surface.cmd_google_session_list, args))
            elif choice == "4":
                prof_name = self._prompt("Specific profile to clear (leave empty for all)", "")
                yes = self._prompt_bool("Confirm session deletion?", False)
                args = argparse.Namespace(profile_name=prof_name or None, yes=yes)
                self._run_action(partial(self._surface.cmd_google_session_clear, args))
            else:
                print("Invalid choice.")

    def _interactive_workspace_menu(self) -> None:
        """Submenu for workspace initialization."""
        target_dir = self._prompt("Target workspace directory", ".")
        args = argparse.Namespace(target_dir=Path(target_dir).expanduser())
        self._run_action(partial(self._surface.cmd_init, args))

    def run(self) -> None:
        """Run interactive loop."""
        print("=" * 60)
        print("  Brave Profile & Password Manager Automation (baa)")
        print("  Interactive Mode")
        print("=" * 60)

        while True:
            print("\n[Main Menu]")
            print("  1. Profile Management (List & Ensure Profiles)")
            print("  2. Password Management (Generate & Validate CSV)")
            print("  3. Google Automation (Login, Logout & Sessions)")
            print("  4. Workspace Initialization (baa init)")
            print("  5. Quick Browser Profile Detection (baa --list)")
            print("  6. CLI Instructions / Help")
            print("  0. Exit")

            try:
                choice = self._prompt("Choose menu [0-6]", "1")
            except _MenuExit:
                print("\nExiting interactive mode.")
                break

            try:
                if choice in ("0", "q", "exit"):
                    print("Thank you for using baa!")
                    break
                if choice == "1":
                    self._interactive_profile_menu()
                elif choice == "2":
                    self._interactive_password_menu()
                elif choice == "3":
                    self._interactive_google_menu()
                elif choice == "4":
                    self._interactive_workspace_menu()
                elif choice == "5":
                    self._run_action(lambda: self._surface.cmd_list(argparse.Namespace()))
                elif choice == "6":
                    print("\nbaa CLI Command Instructions:")
                    print("  baa --list                         : Detect Brave profiles on the system")
                    print("  baa init [--dir PATH]              : Initialize workspace & XDG symlinks")
                    print("  baa profile list [--csv PATH]      : Compare system profiles & profile.csv")
                    print("  baa profile ensure [--csv PATH]    : Create profiles from profile.csv")
                    print("  baa password generate [--csv PATH] : Export Chromium-format password CSVs")
                    print("  baa password list [--csv PATH]     : Show registered credentials")
                    print("  baa password import [--csv PATH]   : Validate Chromium password CSV files")
                    print("  baa google login [--csv PATH]      : Automate Google login")
                    print("  baa google logout --profile NAME   : Automate Google logout")
                    print("  baa google session list|clear      : Manage Google session cookies")
                    print("  baa interactive (or baa -i)        : Open this interactive menu")
                    self._pause()
                else:
                    print("Invalid choice. Enter a number from 0 to 6.")
            except _MenuExit:
                print("\nReturning to the main menu.")


def run_interactive_wizard(surface: Any) -> None:
    """Instantiate and run the interactive CLI wizard."""
    wizard = CliInteractiveWizard(surface)
    wizard.run()
