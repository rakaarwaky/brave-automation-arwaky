"""Interactive CLI Wizard and Menu Surface for Brave Automation (baa).

Manages interactive terminal menus, dynamic input prompts, and action dispatch.
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_constant import SUPPORTED_BROWSERS
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import OmniRouteRequest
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
        except (
            OSError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ) as exc:
            logger.error(f"Unexpected error: {exc}")
        self._pause()

    def _interactive_profile_menu(self) -> None:
        """Submenu for profile management."""
        while True:
            print("\n--- Profile Management ---")
            print("  1. List Profile")
            print("  2. Import Profile")
            print("  3. Export Profile")
            print("  4. Reset Profile")
            print("  5. Sync Profiles (Brave Sync Chain)")
            print("  6. Detect System Profiles (baa --list)")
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
            elif choice == "3":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                browser = self._prompt_browser(
                    "Target browser (brave/chrome/edge/chromium)", "brave"
                )
                args = argparse.Namespace(csv=csv_path, browser=browser)
                self._run_action(partial(self._surface.cmd_profile_export, args))
            elif choice == "4":
                browser = self._prompt_browser(
                    "Target browser (brave/chrome/edge/chromium)", "brave"
                )
                names_raw = self._prompt(
                    "Specific profile names to reset (leave empty for all non-Default profiles)",
                    "",
                )
                names = names_raw.split() if names_raw else []
                force_yes = self._prompt_bool(
                    "Confirm reset / skip safety prompt?", False
                )
                args = argparse.Namespace(
                    browser=browser,
                    names=names,
                    yes=force_yes,
                )
                self._run_action(partial(self._surface.cmd_profile_reset, args))
            elif choice == "5":
                browser = self._prompt_browser(
                    "Target browser (brave/chrome/edge/chromium)", "brave"
                )
                source = self._prompt(
                    "Source profile name (to get/create sync chain)", "Default"
                )
                targets_raw = self._prompt(
                    "Target profile names to join (leave empty for all other profiles)",
                    "",
                )
                targets = targets_raw.split() if targets_raw else []
                code_raw = self._prompt(
                    "Existing 24-word sync code (leave empty to generate from source profile)",
                    "",
                )
                code = code_raw.strip() or None
                headless = self._prompt_bool("Run in background (headless)?", False)
                args = argparse.Namespace(
                    browser=browser,
                    source=source,
                    names=targets,
                    code=code,
                    headless=headless,
                )
                self._run_action(partial(self._surface.cmd_profile_sync, args))
            elif choice == "6":
                args = argparse.Namespace()
                self._run_action(partial(self._surface.cmd_list, args))
            else:
                print("Invalid choice.")

    def _interactive_password_menu(self) -> None:
        """Submenu for password management."""
        while True:
            print("\n--- Password Management ---")
            print("  1. List Password")
            print("  2. Import Password")
            print("  3. Export Password")
            print("  4. Reset Password")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt(
                    "Path to passwords.csv or profile.csv", "passwords.csv"
                )
                args = argparse.Namespace(csv=csv_path)
                self._run_action(partial(self._surface.cmd_password_list, args))
            elif choice == "2":
                csv_path = self._prompt("Path to passwords.csv", "passwords.csv")
                no_sync = self._prompt_bool(
                    "Validate only without syncing into browser databases?", False
                )
                args = argparse.Namespace(csv=csv_path, no_sync=no_sync)
                self._run_action(partial(self._surface.cmd_password_import, args))
            elif choice == "3":
                output_file = self._prompt(
                    "Destination passwords.csv path", "passwords.csv"
                )
                csv_path = self._prompt(
                    "Path to input profile.csv (leave empty if none)", ""
                )
                all_dir = self._prompt(
                    "Optional output directory for consolidated CSV (leave empty if none)",
                    "",
                )
                args = argparse.Namespace(
                    csv=csv_path or None,
                    output_file=output_file,
                    all_dir=all_dir or None,
                )
                self._run_action(partial(self._surface.cmd_password_export, args))
            elif choice == "4":
                force_yes = self._prompt_bool(
                    "Confirm deletion of ALL passwords across all profiles?", False
                )
                args = argparse.Namespace(yes=force_yes)
                self._run_action(partial(self._surface.cmd_password_reset, args))
            else:
                print("Invalid choice.")

    def _interactive_google_menu(self) -> None:
        """Submenu for Google automation."""
        while True:
            print("\n--- Google Automation ---")
            print("  1. Login")
            print("  2. Logout")
            print("  3. List Saved Sessions")
            print("  4. Clear Saved Sessions")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path to profile.csv", "profile.csv")
                prof_name = self._prompt(
                    "Specific target profile (leave empty for all)", ""
                )
                headless = self._prompt_bool(
                    "Headless mode (without browser GUI)?", False
                )
                delay = self._prompt_float("Delay between profiles in seconds", 2.0)
                save_session = self._prompt_bool("Save session cookies?", True)
                args = argparse.Namespace(
                    csv=csv_path,
                    profile_name=prof_name or None,
                    headless=headless,
                    delay=delay,
                    no_session=not save_session,
                )
                self._run_action(partial(self._surface.cmd_google_login, args))
            elif choice == "2":
                prof_name = self._prompt("Profile name to log out", "")
                if not prof_name:
                    print("Profile name is required for logout.")
                    continue
                headless = self._prompt_bool(
                    "Headless mode (without browser GUI)?", False
                )
                args = argparse.Namespace(profile_name=prof_name, headless=headless)
                self._run_action(partial(self._surface.cmd_google_logout, args))
            elif choice == "3":
                args = argparse.Namespace()
                self._run_action(partial(self._surface.cmd_google_session_list, args))
            elif choice == "4":
                prof_name = self._prompt(
                    "Specific profile session to clear (leave empty for all)", ""
                )
                force_yes = self._prompt_bool(
                    "Confirm clearing session cookies?", False
                )
                args = argparse.Namespace(
                    profile_name=prof_name or None,
                    profile_name_pos=None,
                    yes=force_yes,
                )
                self._run_action(partial(self._surface.cmd_google_session_clear, args))
            else:
                print("Invalid choice.")

    def _interactive_9router_menu(self) -> None:
        """Submenu for 9router provider connection management."""
        while True:
            print("\n--- 9router Provider Connections ---")
            print("  1. Antigravity (AGY)")
            print("  2. Kilo Code")
            print("  3. Cline")
            print("  0. Back to Main Menu")
            choice = self._prompt("Choose action", "1")
            if choice == "0":
                break
            if choice in ("1", "2", "3"):
                op_map = {
                    "1": "agy_connect",
                    "2": "kilocode_connect",
                    "3": "cline_connect",
                }
                op = op_map[choice]
                provider_name = {"1": "antigravity", "2": "kilocode", "3": "cline"}[
                    choice
                ]
                print(f"\n--- {provider_name.title()} Provider Connection ---")
                csv_path = self._prompt(
                    "Path to profile.csv",
                    os.environ.get("BAA_CSV_PATH") or "profile.csv",
                )
                base_url = self._prompt(
                    "9router dashboard URL", "http://localhost:20128"
                )
                dash_password = self._prompt("Dashboard password", "CHANGEME")
                headless = self._prompt_bool(
                    "Headless mode (without browser GUI)?", False
                )
                skip_existing = self._prompt_bool(
                    "Skip already-connected profiles?", True
                )
                delay = self._prompt_float("Delay between profiles in seconds", 2.0)
                challenge_wait = self._prompt_float(
                    "Max seconds to wait for CAPTCHA/2FA per profile", 900.0
                )
                profile_name = self._prompt(
                    "Specific target profile (leave empty for all)", ""
                )
                args = argparse.Namespace(
                    op=op,
                    csv=csv_path,
                    base_url=base_url,
                    dash_password=dash_password,
                    headless=headless,
                    skip_existing=skip_existing,
                    delay=delay,
                    challenge_wait_seconds=int(challenge_wait),
                    profile_name=profile_name or None,
                )
                self._run_action(partial(self._run_9router_connect, args))
            else:
                print("Invalid choice.")

    def _run_9router_connect(self, args: argparse.Namespace) -> None:
        """Dispatch a 9router provider connection from interactive input."""
        op = args.op
        request = OmniRouteRequest(
            op=op,
            profile_name=getattr(args, "profile_name", None),
            csv_path=args.csv,
            base_url=args.base_url,
            dash_password=args.dash_password,
            headless=args.headless,
            skip_existing=args.skip_existing,
            delay_between=args.delay,
            challenge_wait_seconds=args.challenge_wait_seconds,
        )
        response = self._surface._ninerouter.execute(request)
        if not response.ok:
            raise ConfigurationError(
                response.error or f"9router {op} connection failed."
            )
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            print(f"\nDone: {ok_count}/{total} 9router {op} accounts connected.")
        else:
            status = "connected" if response.ok else "failed"
            print(f"\n{status.title()} — 9router {op} connection complete.")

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
            print("  1. Profile Management (List, Import, Export, Reset, Sync)")
            print("  2. Password Management (List, Import, Export, Reset)")
            print("  3. Google Automation (Login, Logout)")
            print("  4. Workspace Initialization")
            print("  5. 9router Provider Connections (Antigravity, Kilo Code, Cline)")
            print("  6. CLI Help")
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
                    self._interactive_9router_menu()
                elif choice == "6":
                    print("\nbaa CLI Command Instructions:")
                    print(
                        "  baa --list                         : Detect Brave profiles on the system"
                    )
                    print(
                        "  baa init [--dir PATH]              : Initialize workspace & XDG symlinks"
                    )
                    print(
                        "  baa profile list [--csv PATH]      : Compare system profiles & profile.csv"
                    )
                    print(
                        "  baa profile import [--csv PATH]    : Import/create profiles from profile.csv"
                    )
                    print(
                        "  baa profile export [-o PATH]       : Export registered profiles into profile.csv"
                    )
                    print(
                        "  baa profile reset [-y]             : Wipe non-Default profiles from Brave"
                    )
                    print(
                        "  baa profile sync [names]           : Synchronize Brave profiles using Sync Chain"
                    )
                    print(
                        "  baa password list [--csv PATH]     : Show registered credentials"
                    )
                    print(
                        "  baa password import [--csv PATH]   : Import & sync passwords into Brave profiles"
                    )
                    print(
                        "  baa password export [-o PATH]      : Export all Brave passwords into passwords.csv"
                    )
                    print(
                        "  baa password reset [-y]            : Wipe all passwords from all Brave profiles"
                    )
                    print(
                        "  baa google login [--csv PATH]      : Automate Google login from profile.csv"
                    )
                    print(
                        "  baa google logout --profile NAME   : Automate Google logout"
                    )
                    print(
                        "  baa interactive (or baa -i)        : Open this interactive menu"
                    )
                    self._pause()
                else:
                    print("Invalid choice. Enter a number from 0 to 6.")
            except _MenuExit:
                print("\nReturning to the main menu.")


def run_interactive_wizard(surface: Any) -> None:
    """Instantiate and run the interactive CLI wizard."""
    wizard = CliInteractiveWizard(surface)
    wizard.run()
