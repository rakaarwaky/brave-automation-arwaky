"""CLI Argument Parser Definition for Brave Automation (baa).

Declares all commands, options, and subparsers.
"""

from __future__ import annotations

import argparse

from modules.shared.src.common.taxonomy_common_constant import SUPPORTED_BROWSERS


def build_cli_parser(version: str = "0.3.0") -> argparse.ArgumentParser:
    """Construct and configure the argparse router for the baa CLI."""
    parser = argparse.ArgumentParser(
        prog="baa",
        description="Brave Profile & Native Password Manager Automation",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Launch interactive menu mode",
    )
    parser.add_argument(
        "--list", action="store_true", help="List all detected Brave profiles"
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("interactive", help="Launch interactive menu mode")

    init_cmd = sub.add_parser(
        "init",
        help="Initialize workspace (.baa symlinks to XDG paths, profile.csv, .gitignore)",
    )
    init_cmd.add_argument(
        "--dir", dest="target_dir", default=None, help="Target directory (default: cwd)"
    )

    prof = sub.add_parser("profile", help="Manage browser profiles")
    prof_sub = prof.add_subparsers(dest="profile_action")
    list_cmd = prof_sub.add_parser(
        "list", help="Show browser profiles and which profile.csv entries are missing"
    )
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
    ensure_cmd = prof_sub.add_parser(
        "ensure", help="Create missing Brave profiles from profile.csv"
    )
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
    ensure_cmd.add_argument(
        "--strict",
        action="store_true",
        help="Fail the run if reconcile detects drift between Local State/disk and profile.csv",
    )
    ensure_cmd.add_argument(
        "--prune",
        action="store_true",
        help="With --strict: remove unknown profiles before ensuring missing ones",
    )
    ensure_cmd.add_argument(
        "--auto-fix",
        action="store_true",
        help="With --strict: create missing profiles and rename mismatched folders before ensuring",
    )

    import_cmd = prof_sub.add_parser(
        "import", help="Import profiles from profile.csv into browser"
    )
    import_cmd.add_argument(
        "names",
        nargs="*",
        default=[],
        help="Profile names to import (defaults to profile.csv entries)",
    )
    import_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv (default: profile.csv)",
    )
    import_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )
    import_cmd.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be created without touching Local State",
    )
    import_cmd.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without safety prompt even if Brave appears to be running",
    )
    import_cmd.add_argument(
        "--strict",
        action="store_true",
        help="Run reconcile pre-flight before importing; fail on drift unless --prune/--auto-fix also given",
    )
    import_cmd.add_argument(
        "--prune",
        action="store_true",
        help="With --strict: remove unknown profiles before importing missing ones",
    )
    import_cmd.add_argument(
        "--auto-fix",
        action="store_true",
        help="With --strict: create missing profiles and rename mismatched folders before importing",
    )

    export_cmd = prof_sub.add_parser(
        "export", help="Export browser profiles into profile.csv"
    )
    export_cmd.add_argument(
        "--csv",
        "-o",
        dest="csv",
        default="profile.csv",
        help="Output CSV path (default: profile.csv)",
    )
    export_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )

    reset_prof_cmd = prof_sub.add_parser(
        "reset", help="Wipe browser profiles from Local State and disk"
    )
    reset_prof_cmd.add_argument(
        "names",
        nargs="*",
        default=[],
        help="Specific profile names to reset (defaults to all non-Default profiles)",
    )
    reset_prof_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )
    reset_prof_cmd.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without interactive confirmation",
    )

    rename_cmd = prof_sub.add_parser(
        "rename", help="Rename a profile folder and update Local State"
    )
    rename_cmd.add_argument(
        "old_name", help="Current profile name or folder name to rename"
    )
    rename_cmd.add_argument("new_name", help="New profile name / folder name to use")
    rename_cmd.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without safety prompt even if Brave appears to be running",
    )
    rename_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )

    reconcile_cmd = prof_sub.add_parser(
        "reconcile",
        help="Detect and optionally remediate profile drift vs. profile.csv",
    )
    reconcile_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to profile.csv (default: profile.csv)",
    )
    reconcile_cmd.add_argument(
        "--prune",
        action="store_true",
        help="Remove profiles not listed in profile.csv (Default is never pruned)",
    )
    reconcile_cmd.add_argument(
        "--auto-fix",
        action="store_true",
        help="Create missing profiles and rename mismatched folders",
    )
    reconcile_cmd.add_argument(
        "--dry-run",
        action="store_true",
        help="Report drift without mutating Local State or disk",
    )
    reconcile_cmd.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without safety prompt even if Brave appears to be running",
    )
    reconcile_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )

    sync_cmd = prof_sub.add_parser(
        "sync", help="Synchronize Brave profiles using Brave Sync Chain"
    )
    sync_cmd.add_argument(
        "names",
        nargs="*",
        default=[],
        help="Target profile names to join to the Sync Chain (defaults to all other profiles)",
    )
    sync_cmd.add_argument(
        "--source",
        default="Default",
        help="Source profile name to create/retrieve Sync Chain code from (default: Default)",
    )
    sync_cmd.add_argument(
        "--code",
        default=None,
        help="Existing 24-word Sync Chain code to join (bypasses reading from source profile)",
    )
    sync_cmd.add_argument(
        "--browser",
        choices=SUPPORTED_BROWSERS,
        default="brave",
        help=f"Target browser (default: brave; choices: {', '.join(SUPPORTED_BROWSERS)})",
    )
    sync_cmd.add_argument(
        "--headless",
        action="store_true",
        help="Run browser automation in headless mode",
    )

    pwd = sub.add_parser("password", help="Manage browser passwords")
    pwd_sub = pwd.add_subparsers(dest="password_action")
    pwd_list = pwd_sub.add_parser(
        "list", help="List configured credentials from passwords.csv"
    )
    pwd_list.add_argument(
        "--csv",
        default=None,
        help="Path to passwords.csv (default: passwords.csv)",
    )
    gen_cmd = pwd_sub.add_parser(
        "generate", help="Export native Chromium password CSV (passwords.csv)"
    )
    gen_cmd.add_argument(
        "--csv",
        default=None,
        help="Path to credentials CSV (default: passwords.csv)",
    )
    gen_cmd.add_argument(
        "--all-dir",
        default=None,
        help="Optional output directory for passwords.csv",
    )
    export_cmd = pwd_sub.add_parser(
        "export", help="Export all Brave and configured passwords into passwords.csv"
    )
    export_cmd.add_argument(
        "--csv",
        default=None,
        help="Optional input credentials CSV to merge",
    )
    export_cmd.add_argument(
        "--output",
        "-o",
        dest="output_file",
        default="passwords.csv",
        help="Destination CSV path (default: passwords.csv)",
    )
    export_cmd.add_argument(
        "--all-dir",
        default=None,
        help="Optional output directory for passwords.csv",
    )
    import_cmd = pwd_sub.add_parser(
        "import", help="Import Chromium password CSV into all Brave profiles"
    )
    import_cmd.add_argument(
        "--csv",
        default="passwords.csv",
        help="Path to passwords.csv (default: passwords.csv)",
    )
    import_cmd.add_argument(
        "--no-sync",
        action="store_true",
        help="Validate CSV without synchronizing into browser profile databases",
    )
    reset_cmd = pwd_sub.add_parser(
        "reset", help="Wipe all saved passwords from all Brave profiles"
    )
    reset_cmd.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Confirm deletion without interactive prompt",
    )

    google_p = sub.add_parser("google", help="Google login & logout automation")
    google_sub = google_p.add_subparsers(dest="google_action")
    g_login = google_sub.add_parser(
        "login", help="Automate Google login from profile.csv"
    )
    g_login.add_argument("--csv", default="profile.csv", help="Path to profile.csv")
    g_login.add_argument(
        "--profile", dest="profile_name", default=None, help="Target a single profile"
    )
    g_login.add_argument(
        "--headless", action="store_true", help="Run in headless browser mode"
    )
    g_login.add_argument(
        "--delay", type=float, default=2.0, help="Delay between profiles in seconds"
    )
    g_login.add_argument(
        "--no-session", action="store_true", help="Do not save session cookies"
    )
    g_login.add_argument(
        "--strict",
        action="store_true",
        help="Fail the run if reconcile detects drift between Local State/disk and profile.csv",
    )
    g_login.add_argument(
        "--prune",
        action="store_true",
        help="With --strict: remove unknown profiles before login",
    )
    g_login.add_argument(
        "--auto-fix",
        action="store_true",
        help="With --strict: create missing profiles and rename mismatched folders before login",
    )

    g_logout = google_sub.add_parser(
        "logout", help="Automate Google logout for a profile"
    )
    g_logout.add_argument(
        "--profile", dest="profile_name", default=None, help="Profile name to logout"
    )
    g_logout.add_argument(
        "profile_name_pos", nargs="?", default=None, help="Profile name to logout"
    )
    g_logout.add_argument(
        "--headless", action="store_true", help="Run in headless browser mode"
    )

    g_sess = google_sub.add_parser(
        "session", help="Manage saved Google session cookies"
    )
    g_sess_sub = g_sess.add_subparsers(dest="session_action")
    g_sess_sub.add_parser("list", help="List saved session cookies")
    g_clear = g_sess_sub.add_parser("clear", help="Clear saved session cookies")
    g_clear.add_argument(
        "--profile",
        dest="profile_name",
        default=None,
        help="Specific profile session to clear (default: all)",
    )
    g_clear.add_argument(
        "profile_name_pos",
        nargs="?",
        default=None,
        help="Profile to clear (default: all)",
    )
    g_clear.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Proceed without confirmation prompt when clearing all sessions",
    )

    # ─── omni (OmniRoute) ────────────────────────────────────────
    omni_sub = sub.add_parser("omni", help="OmniRoute provider management")
    omni_sub.set_defaults(command="omni")
    omni_sub.add_argument(
        "--base-url",
        default="http://127.0.0.1:7777",
        dest="base_url",
        help="OmniRoute dashboard URL",
    )
    omni_sub.add_argument(
        "--password",
        default="CHANGEME",
        dest="dash_password",
        help="Dashboard password",
    )
    omni_sub.add_argument("--csv", default=None, help="Path to profile.csv")
    omni_sub.add_argument(
        "--headless", action="store_true", help="Run dashboard/browser headlessly"
    )
    omni_sub.add_argument(
        "--skip-existing",
        action="store_true",
        dest="skip_existing",
        help="Skip profiles already connected to agy",
    )
    omni_sub.add_argument(
        "--delay", type=float, default=2.0, help="Delay between profiles in seconds"
    )
    omni_sub.add_argument(
        "--challenge-wait",
        type=int,
        default=900,
        dest="challenge_wait_seconds",
        help="Max seconds to wait for CAPTCHA/2FA",
    )

    omni_agy_cmd = omni_sub.add_subparsers(dest="omni_action")
    agy_parser = omni_agy_cmd.add_parser(
        "agy",
        help="Connect a profile to the Antigravity (agy) CLI provider via Google OAuth",
    )
    agy_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )

    kc_parser = omni_agy_cmd.add_parser(
        "kilocode",
        help="Connect a profile to the Kilo Code provider via device-auth + Google session",
    )
    kc_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )

    cline_parser = omni_agy_cmd.add_parser(
        "cline",
        help="Connect a profile to the Cline provider via OAuth + Google session",
    )
    cline_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )
    cline_parser.add_argument(
        "--skip-existing",
        action="store_true",
        default=False,
        help="Skip profiles already connected",
    )

    # ─── nr (9router) ───────────────────────────────────────────
    nr_sub = sub.add_parser("nr", help="9router provider management")
    nr_sub.set_defaults(command="nr")
    nr_sub.add_argument(
        "--base-url",
        default="http://localhost:20128",
        dest="base_url",
        help="9router dashboard URL",
    )
    nr_sub.add_argument(
        "--password",
        default="CHANGEME",
        dest="dash_password",
        help="Dashboard password",
    )
    nr_sub.add_argument("--csv", default=None, help="Path to profile.csv")
    nr_sub.add_argument(
        "--headless", action="store_true", help="Run dashboard/browser headlessly"
    )
    nr_sub.add_argument(
        "--skip-existing",
        action="store_true",
        dest="skip_existing",
        help="Skip profiles already connected",
    )
    nr_sub.add_argument(
        "--delay", type=float, default=2.0, help="Delay between profiles in seconds"
    )
    nr_sub.add_argument(
        "--challenge-wait",
        type=int,
        default=900,
        dest="challenge_wait_seconds",
        help="Max seconds to wait for CAPTCHA/2FA",
    )

    nr_action_cmd = nr_sub.add_subparsers(dest="nr_action")
    nr_agy_parser = nr_action_cmd.add_parser(
        "agy",
        help="Connect a profile to the 9router antigravity provider via Google OAuth",
    )
    nr_agy_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )

    nr_kc_parser = nr_action_cmd.add_parser(
        "kilocode",
        help="Connect a profile to the 9router Kilo Code provider via device-auth",
    )
    nr_kc_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )

    nr_cline_parser = nr_action_cmd.add_parser(
        "cline",
        help="Connect a profile to the 9router Cline provider via OAuth + Google session",
    )
    nr_cline_parser.add_argument(
        "profile_name",
        nargs="?",
        default=None,
        help="Profile name to connect (omit for batch)",
    )
    nr_cline_parser.add_argument(
        "--skip-existing",
        action="store_true",
        default=False,
        help="Skip profiles already connected",
    )

    # ─── browser (browser_exec primitives) ──────────────────────────
    browser_p = sub.add_parser("browser", help="Drive browser automation primitives")
    browser_sub = browser_p.add_subparsers(dest="browser_action")

    exec_cmd = browser_sub.add_parser(
        "exec", help="Execute a single browser_exec primitive"
    )
    exec_cmd.add_argument(
        "--profile",
        dest="profile_name",
        required=True,
        help="Target browser profile name",
    )
    exec_cmd.add_argument(
        "--op",
        required=True,
        help="Browser op: new_tab, goto_url, page_info, click_at_xy, type_text, js, cdp, wait_for_load, list_tabs, screenshot",
    )
    exec_cmd.add_argument("--url", default=None, help="For goto_url / new_tab")
    exec_cmd.add_argument("--x", type=int, default=None, help="For click_at_xy")
    exec_cmd.add_argument("--y", type=int, default=None, help="For click_at_xy")
    exec_cmd.add_argument("--text", default=None, help="For type_text")
    exec_cmd.add_argument("--code", default=None, help="For js")
    exec_cmd.add_argument("--method", default=None, help="For cdp")
    exec_cmd.add_argument(
        "--params", default=None, help="For cdp, parsed as JSON string"
    )
    exec_cmd.add_argument(
        "--full-page",
        dest="full_page",
        action="store_true",
        default=True,
        help="Screenshot full page",
    )
    exec_cmd.add_argument(
        "--no-full-page",
        dest="full_page",
        action="store_false",
        help="Screenshot viewport only",
    )
    exec_cmd.add_argument(
        "--attach-only",
        action="store_true",
        default=False,
        help="Attach to already-running browser without spawning",
    )
    exec_cmd.add_argument(
        "--cdp-port", type=int, default=None, help="CDP port for attach-only mode"
    )
    exec_cmd.add_argument(
        "--headless",
        action="store_true",
        default=False,
        help="Run browser headless",
    )

    scr_cmd = browser_sub.add_parser(
        "screenshot", help="Capture screenshot of the profile's current browser view"
    )
    scr_cmd.add_argument(
        "--profile",
        dest="profile_name",
        required=True,
        help="Target browser profile name",
    )
    scr_cmd.add_argument(
        "--full-page",
        dest="full_page",
        action="store_true",
        default=True,
        help="Screenshot full page",
    )
    scr_cmd.add_argument(
        "--no-full-page",
        dest="full_page",
        action="store_false",
        help="Screenshot viewport only",
    )
    scr_cmd.add_argument(
        "--attach-only",
        action="store_true",
        default=False,
        help="Attach to already-running browser",
    )
    scr_cmd.add_argument(
        "--cdp-port", type=int, default=None, help="CDP port for attach-only mode"
    )
    scr_cmd.add_argument(
        "--headless",
        action="store_true",
        default=False,
        help="Run browser headless",
    )

    return parser
