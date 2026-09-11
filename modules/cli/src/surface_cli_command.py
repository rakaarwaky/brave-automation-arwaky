"""Main CLI Command Surface for Brave Automation.

Coordinates user-facing commands by delegating to domain aggregate contracts.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import os
import signal
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from modules.shared.src.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_workspace_aggregate import IWorkspaceAggregate
from modules.shared.src.taxonomy_common_constant import SUPPORTED_BROWSERS
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    validate_profile_name,
)
from modules.shared.src.utility_profile_discovery import (
    browser_user_data_dir,
    discover_profiles,
    get_existing_brave_profiles,
)

_shutdown_hooks: list[Callable[[], None]] = []


def register_shutdown_hook(cb: Callable[[], None]) -> None:
    """Register a teardown callback executed on SIGINT/SIGTERM before exit."""
    _shutdown_hooks.append(cb)


def handle_sigint(signum: Any, frame: Any) -> None:
    """Gracefully handle OS interrupt signals."""
    print("\nInterrupted. Cleaning up managed resources...", file=sys.stderr)
    for cb in reversed(_shutdown_hooks):
        with contextlib.suppress(Exception):
            cb()
    sys.exit(130 if signum == signal.SIGINT else 143)


class CliCommandSurface:
    """Smart surface handling CLI command parsing and dispatch to aggregates."""

    def __init__(
        self,
        profile_aggregate: IProfileAggregate,
        password_aggregate: IPasswordAggregate,
        workspace_aggregate: IWorkspaceAggregate,
        google_aggregate: IGoogleAggregate,
    ) -> None:
        self._profile = profile_aggregate
        self._password = password_aggregate
        self._workspace = workspace_aggregate
        self._google = google_aggregate

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name in domain ProfileName VO."""
        return ProfileName(name)

    def cmd_list(self, args: argparse.Namespace) -> None:
        """Print discovered local Brave profiles."""
        logger.info("Detecting Brave Profiles from System:")
        profiles = get_existing_brave_profiles()
        for folder in profiles:
            logger.info("Mapping", folder=folder)

    def cmd_profile_list(self, args: argparse.Namespace) -> None:
        """Show Brave profiles and configured credentials from profile.csv."""
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        logger.info(f"{browser.title()} user data directory", path=str(base))
        info = discover_profiles(base)
        for folder in sorted(info):
            display = info[folder].get("name", folder)
            logger.info("Mapping", folder=folder, display_name=display)

        csv_path = getattr(args, "csv", None)
        csv_file = Path(csv_path).expanduser() if csv_path else Path("profile.csv")
        if not csv_file.is_file():
            logger.info("No profile variables defined in CSV.", path=str(csv_file))
            return

        wanted = load_profile_credentials_from_csv(csv_file)
        if not wanted:
            logger.info("No profile variables defined in CSV.", path=str(csv_file))
            return

        known = {f.lower() for f in info} | {
            str(a.get("name", "")).strip().lower() for a in info.values()
        }
        missing = [name for name in wanted if validate_profile_name(name).lower() not in known]
        for name in wanted:
            hit = name if name.lower() in {f.lower() for f in info} else next(
                (f for f, a in info.items() if str(a.get("name", "")).strip().lower() == name.lower()),
                "MISSING",
            )
            logger.info("Configured profile", name=name, brave_profile=hit)
        if missing:
            logger.warning(f"{len(missing)} profile(s) not created yet: {', '.join(missing)}")
            logger.info(f"Run: baa profile ensure --csv {csv_path or 'profile.csv'}")

    def cmd_profile_ensure(self, args: argparse.Namespace) -> None:
        """Create any Brave profile that profile.csv lacks."""
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        names = list(args.names) if args.names else None
        csv_path = getattr(args, "csv", None)
        if names is None:
            csv_file = Path(csv_path).expanduser() if csv_path else Path("profile.csv")
            if not csv_file.is_file():
                raise ConfigurationError(
                    f"No profile entries found. File {csv_file} does not exist."
                )
            names = list(load_profile_credentials_from_csv(csv_file).keys())
        if not names:
            raise ConfigurationError(
                f"No profile entries found. Provide {csv_path or 'profile.csv'} or pass names explicitly."
            )
        logger.info(f"Ensuring {browser.title()} profiles", user_data_dir=str(base), requested=len(names))
        outcomes = self._profile.ensure_profiles(
            names=names,
            user_data_dir=base,
            dry_run=args.dry_run,
            force=args.yes,
            csv_path=csv_path,
        )
        created = [o["dir_name"] for o in outcomes if o["status"] == "created"]
        would = [o["dir_name"] for o in outcomes if o["status"] == "would-create"]
        existing = [o["dir_name"] for o in outcomes if o["status"] == "exists"]
        logger.info(
            "Profile ensure complete",
            created=len(created),
            would_create=len(would),
            existing=len(existing),
        )
        if created:
            logger.info("New profiles created: " + ", ".join(created))

    def cmd_password_generate(self, args: argparse.Namespace) -> None:
        """Generate CSV files for Brave Password Manager from profile.csv."""
        csv_path = getattr(args, "csv", None)
        res = self._password.export_passwords(
            csv_path=csv_path,
            output_all_dir=args.all_dir,
            output_profile_dir=args.profile_dir,
        )
        logger.info("Password CSV generation successful!")
        logger.info(f"Consolidated CSV: {res['consolidated_csv']}")
        logger.info(f"Per-profile directory: {args.profile_dir} ({len(res['profile_csvs'])} files)")

    def cmd_password_list(self, args: argparse.Namespace) -> None:
        """List all configured profile passwords from profile.csv or passwords.csv."""
        csv_path = getattr(args, "csv", None)
        creds = self._password.list_credentials(csv_path=csv_path)
        if not creds:
            logger.info("No profile credentials found in CSV.")
            return
        logger.info(f"Configured Credentials ({len(creds)}):")
        for name, c in creds.items():
            logger.info("Account", profile=name, username=c["username"], password="********", url=c["url"])

    def cmd_password_import(self, args: argparse.Namespace) -> None:
        """Validate and inspect Chromium password CSV file (e.g. passwords.csv)."""
        csv_file = Path(args.csv).expanduser()
        creds = self._password.import_password_csv(csv_file)
        logger.info(f"Successfully validated password CSV: {csv_file} ({len(creds)} entries)")
        for name, c in creds.items():
            logger.info("Account", name=name, username=c["username"], password="********", url=c["url"])

    def cmd_init(self, args: argparse.Namespace) -> None:
        """CLI command handler for workspace initialization with XDG symlinks."""
        target_dir = getattr(args, "target_dir", None) or Path.cwd()
        res = self._workspace.initialize_workspace(target_dir)
        logger.info("Workspace initialized successfully", target_dir=res["target_dir"])
        logger.info("XDG Locations:", **res["xdg"])
        for name, target in res["symlinks"].items():
            if name.startswith("."):
                logger.info(f"  Linked {name} -> {target}")
            else:
                logger.info(f"  Linked .baa/{name} -> {target}")

    def cmd_google_login(self, args: argparse.Namespace) -> None:
        """Execute automated Google login using credentials from profile.csv."""
        csv_file = Path(args.csv).expanduser()
        if not csv_file.is_file():
            raise ConfigurationError(f"CSV file not found: {csv_file}")

        profiles_filter = [args.profile_name] if args.profile_name else None
        logger.info("Executing Google login automation", csv=str(csv_file), filter=profiles_filter)

        outcomes = self._google.login(
            csv_path=csv_file,
            profile_name=args.profile_name,
            headless=args.headless,
        )

        logger.info("=" * 40)
        logger.info("Google Login Automation Summary:")
        for o in outcomes:
            status = o.get("status", "unknown").upper()
            logger.info(f"  {o.get('profile')}: {status} - {o.get('message')}")
        logger.info("=" * 40)

    def cmd_google_logout(self, args: argparse.Namespace) -> None:
        """Execute automated Google logout for a specified profile."""
        prof_name = getattr(args, "profile_name", None) or getattr(args, "profile_name_pos", None)
        if not prof_name:
            raise ConfigurationError("Profile name is required for logout. Usage: baa google logout --profile <NAME>")

        logger.info("Executing Google logout", profile=prof_name)
        res = self._google.logout(profile_name=prof_name, headless=args.headless)
        status = res.get("status", "unknown").upper()
        logger.info(f"Logout result for '{prof_name}': {status} - {res.get('message')}")

    def cmd_google_session_list(self, args: argparse.Namespace) -> None:
        """List saved Google session cookies across profiles."""
        sessions = self._google.list_sessions()
        if not sessions:
            logger.info("No saved Google session cookies found.")
            return

        logger.info(f"Saved Google Sessions ({len(sessions)}):")
        for s in sessions:
            logger.info(
                "Session",
                profile=s["profile"],
                cookies=s["cookie_count"],
                path=s["path"],
            )

    def cmd_google_session_clear(self, args: argparse.Namespace) -> None:
        """Clear saved Google session cookies."""
        prof_name = getattr(args, "profile_name", None) or getattr(args, "profile_name_pos", None)
        if prof_name:
            cleared = self._google.clear_session(prof_name)
            if cleared:
                logger.info(f"Cleared session cookies for '{prof_name}'.")
            else:
                logger.info(f"No saved session cookies found for '{prof_name}'.")
        else:
            sessions = self._google.list_sessions()
            if not sessions:
                logger.info("No saved Google session cookies found.")
                return

            assume_yes = getattr(args, "yes", False)
            if not assume_yes:
                try:
                    answer = input(f"Clear {len(sessions)} saved session(s)? [y/N] ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    logger.info("Aborted. No sessions were cleared.")
                    return
                if answer not in ("y", "yes"):
                    logger.info("Aborted. No sessions were cleared.")
                    return

            count = 0
            for s in sessions:
                if self._google.clear_session(s["profile"]):
                    count += 1
            logger.info(f"Cleared {count} saved session(s).")


_active_surface: CliCommandSurface | None = None


def get_default_surface() -> CliCommandSurface:
    """Build or retrieve default CliCommandSurface wired with root containers."""
    global _active_surface
    if _active_surface is None:
        root_mod = importlib.import_module("modules.root_baa_entry")
        _active_surface = root_mod.create_cli_surface()
    return _active_surface


def set_active_surface(surface: CliCommandSurface) -> None:
    """Set global active surface."""
    global _active_surface
    _active_surface = surface


def main(argv: list[str] | None = None) -> None:
    """Main CLI router entry point."""
    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    surface = get_default_surface()

    try:
        from importlib.metadata import version as pkg_version
        __version__ = pkg_version("brave-automation-arwaky")
    except Exception:
        __version__ = "0.3.0"

    parser = argparse.ArgumentParser(
        prog="baa",
        description="Brave Profile & Native Password Manager Automation",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--list", action="store_true", help="List all detected Brave profiles")
    sub = parser.add_subparsers(dest="command")

    init_cmd = sub.add_parser(
        "init", help="Initialize workspace (.baa symlinks to XDG paths, profile.csv, .gitignore)"
    )
    init_cmd.add_argument(
        "--dir", dest="target_dir", default=None, help="Target directory (default: cwd)"
    )

    prof = sub.add_parser("profile", help="Manage browser profiles")
    prof_sub = prof.add_subparsers(dest="profile_action")
    list_cmd = prof_sub.add_parser("list", help="Show browser profiles and which profile.csv entries are missing")
    list_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv (default: profile.csv)",
    )
    list_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )
    ensure_cmd = prof_sub.add_parser("ensure", help="Create missing Brave profiles from profile.csv")
    ensure_cmd.add_argument(
        "names",
        nargs="*",
        default=[],
        help="Profile names to ensure (defaults to profile.csv entries)",
    )
    ensure_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv (default: profile.csv)",
    )
    ensure_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )
    ensure_cmd.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be created without touching Local State",
    )
    ensure_cmd.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without safety prompt even if Brave appears to be running",
    )

    pwd = sub.add_parser("password", help="Manage browser passwords")
    pwd_sub = pwd.add_subparsers(dest="password_action")
    pwd_list = pwd_sub.add_parser("list", help="List configured credentials from profile.csv or passwords.csv")
    pwd_list.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv or passwords.csv (default: profile.csv)",
    )
    gen_cmd = pwd_sub.add_parser("generate", help="Export native Chromium password CSV files from profile.csv")
    gen_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv (default: profile.csv)",
    )
    gen_cmd.add_argument(
        "--all-dir",
        default="password_manager",
        help="Directory for all_passwords.csv (default: password_manager)",
    )
    gen_cmd.add_argument(
        "--profile-dir",
        default="profile_passwords",
        help="Directory for per-profile CSVs (default: profile_passwords)",
    )
    import_cmd = pwd_sub.add_parser("import", help="Validate and inspect Chromium password CSV file")
    import_cmd.add_argument(
        "--csv",
        default="passwords.csv",
        help="Path to passwords.csv (default: passwords.csv)",
    )

    google_p = sub.add_parser("google", help="Google login & logout automation")
    google_sub = google_p.add_subparsers(dest="google_action")
    g_login = google_sub.add_parser("login", help="Automate Google login from profile.csv")
    g_login.add_argument("--csv", default="profile.csv", help="Path to profile.csv")
    g_login.add_argument("--profile", dest="profile_name", default=None, help="Target a single profile")
    g_login.add_argument("--headless", action="store_true", help="Run in headless browser mode")
    g_login.add_argument("--delay", type=float, default=2.0, help="Delay between profiles in seconds")
    g_login.add_argument("--no-session", action="store_true", help="Do not save session cookies")

    g_logout = google_sub.add_parser("logout", help="Automate Google logout for a profile")
    g_logout.add_argument("--profile", dest="profile_name", default=None, help="Profile name to logout")
    g_logout.add_argument("profile_name_pos", nargs="?", default=None, help="Profile name to logout")
    g_logout.add_argument("--headless", action="store_true", help="Run in headless browser mode")

    g_sess = google_sub.add_parser("session", help="Manage saved Google session cookies")
    g_sess_sub = g_sess.add_subparsers(dest="session_action")
    g_sess_sub.add_parser("list", help="List saved session cookies")
    g_clear = g_sess_sub.add_parser("clear", help="Clear saved session cookies")
    g_clear.add_argument("--profile", dest="profile_name", default=None, help="Specific profile session to clear (default: all)")
    g_clear.add_argument("profile_name_pos", nargs="?", default=None, help="Profile to clear (default: all)")
    g_clear.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without confirmation prompt when clearing all sessions",
    )

    args = parser.parse_args(argv)

    if args.list:
        surface.cmd_list(args)
        return

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == "init":
            surface.cmd_init(args)
        elif args.command == "profile":
            if args.profile_action == "list":
                surface.cmd_profile_list(args)
            elif args.profile_action == "ensure":
                surface.cmd_profile_ensure(args)
            else:
                prof.print_help()
        elif args.command == "password":
            if args.password_action == "generate":
                surface.cmd_password_generate(args)
            elif args.password_action == "list":
                surface.cmd_password_list(args)
            elif args.password_action == "import":
                surface.cmd_password_import(args)
            else:
                pwd.print_help()
        elif args.command == "google":
            if args.google_action == "login":
                surface.cmd_google_login(args)
            elif args.google_action == "logout":
                surface.cmd_google_logout(args)
            elif args.google_action == "session":
                if args.session_action == "list":
                    surface.cmd_google_session_list(args)
                elif args.session_action == "clear":
                    surface.cmd_google_session_clear(args)
                else:
                    g_sess.print_help()
            else:
                google_p.print_help()
    except (ConfigurationError, BraveAutomationError) as exc:
        logger.error(str(exc))
        sys.exit(1)
    except Exception as exc:
        logger.error(f"Unexpected fatal error: {exc}")
        if os.environ.get("BAA_LOG_LEVEL", "").upper() == "DEBUG":
            traceback.print_exc()
        else:
            logger.info("Run with BAA_LOG_LEVEL=DEBUG for full traceback.")
        sys.exit(2)
