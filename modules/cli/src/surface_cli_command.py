"""Main CLI Command Surface for Brave Automation.

Coordinates user-facing commands by delegating to domain aggregate contracts.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import os
import signal
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from modules.cli.src.surface_cli_controller import run_interactive_wizard
from modules.cli.src.surface_cli_router import build_cli_parser
from modules.cli.src.surface_profile_command import cmd_profile_ensure
from modules.shared.src.browser.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.shared.src.common.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecOp,
    BrowserExecRequest,
    GoogleRequest,
    OmniRouteRequest,
    PasswordRequest,
    ProfileName,
    ProfileRequest,
)
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_credential import (
    load_profile_credentials_from_csv,
)
from modules.shared.src.common.utility_profile_discovery import (
    browser_user_data_dir,
    discover_profiles,
    get_existing_brave_profiles,
)

_active_surface: CliCommandSurface | None = None
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.ninerouter.contract_9router_aggregate import (
    INineRouterAggregate,
)
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)
from modules.shared.src.password.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.workspace.contract_workspace_aggregate import (
    IWorkspaceAggregate,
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
        omni_aggregate: IOmniRouteAggregate,
        ninerouter_aggregate: INineRouterAggregate,
        browser_aggregate: IBrowserExecOrchestrator,
    ) -> None:
        self._profile = profile_aggregate
        self._password = password_aggregate
        self._workspace = workspace_aggregate
        self._google = google_aggregate
        self._omni = omni_aggregate
        self._ninerouter = ninerouter_aggregate
        self._browser = browser_aggregate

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
        folder_by_name = {
            str(attrs.get("name", "")).strip().lower(): folder
            for folder, attrs in info.items()
        }
        folder_by_key = {f.lower(): f for f in info}

        csv_path = getattr(args, "csv", None)
        csv_file = Path(csv_path).expanduser() if csv_path else Path("profile.csv")
        wanted: dict[str, Any] = {}
        if csv_file.is_file():
            wanted = load_profile_credentials_from_csv(csv_file)

        rows: list[dict[str, str]] = []
        seen_names: set[str] = set()

        for folder in sorted(info):
            display = str(info[folder].get("name", folder))
            state = "disk"
            if wanted and (
                display.lower() in folder_by_name
                or folder.lower() in {n.lower() for n in wanted}
            ):
                state = "configured"
                seen_names.add(display.lower())
                seen_names.add(folder.lower())
            rows.append({"name": display, "folder": folder, "state": state})

        for name in wanted:
            key = name.lower()
            if key in seen_names:
                continue
            hit = (
                name
                if key in folder_by_key
                else next(
                    (
                        f
                        for f, a in info.items()
                        if str(a.get("name", "")).strip().lower() == key
                    ),
                    "MISSING",
                )
            )
            if hit == "MISSING":
                state = "missing"
            elif wanted.get(name):
                state = "configured"
            else:
                state = "disk"
            rows.append({"name": name, "folder": hit, "state": state})

        header = f"{'name':<12} {'folder':<10} state"
        logger.info(f"{browser.title()} profiles")
        logger.info(header.rstrip())
        for row in rows:
            logger.info(f"{row['name']:<12} {row['folder']:<10} {row['state']}")

        missing = [r for r in rows if r["state"] == "missing"]
        if missing:
            logger.warning(
                f"{len(missing)} profile(s) not created yet: "
                f"{', '.join(r['name'] for r in missing)}"
            )
            logger.info(f"Run: baa profile ensure --csv {csv_path or 'profile.csv'}")

    def cmd_profile_ensure(self, args: argparse.Namespace) -> None:
        """Create any Brave profile that profile.csv lacks."""
        cmd_profile_ensure(self._profile, args)

    def cmd_profile_import(self, args: argparse.Namespace) -> None:
        """Import/ensure browser profiles from profile.csv."""
        self.cmd_profile_ensure(args)

    def cmd_profile_export(self, args: argparse.Namespace) -> None:
        """Export browser profiles into profile.csv."""
        csv_path = getattr(args, "csv", None)
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        res = self._profile.execute(
            ProfileRequest(
                op="export_profiles",
                output_path=csv_path,
                user_data_dir=base,
                browser_type=browser,
            )
        ).payload
        logger.info(
            "Profile export complete",
            target=res["target_file"],
            total_profiles=res["total_profiles"],
        )

    def cmd_profile_reconcile(self, args: argparse.Namespace) -> None:
        """Detect and optionally remediate profile drift vs. profile.csv."""
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        csv_path = getattr(args, "csv", None)
        prune = getattr(args, "prune", False)
        auto_fix = getattr(args, "auto_fix", False)
        dry_run = getattr(args, "dry_run", False)
        yes = getattr(args, "yes", False)

        res = self._profile.execute(
            ProfileRequest(
                op="reconcile_profiles",
                csv_path=csv_path,
                user_data_dir=str(base),
                browser_type=browser,
                dry_run=dry_run,
                prune=prune,
                auto_fix=auto_fix,
                force=yes,
            )
        ).payload
        status = res["status"]
        total = res["total_drift"]
        logger.info(
            "Profile reconcile complete",
            status=status,
            total_drift=total,
            unknown=len(res["unknown"]),
            missing=len(res["missing"]),
            mismatched=len(res["mismatched"]),
        )
        if total:
            for u in res["unknown"]:
                logger.warning("Unknown profile", dir=u["dir_name"])
            for m in res["missing"]:
                logger.warning("Missing profile", name=m["name"])
            for mm in res["mismatched"]:
                logger.warning(
                    "Mismatched profile",
                    dir=mm["dir_name"],
                    csv_name=mm["csv_name"],
                )
        if not dry_run and total:
            logger.info(
                "Remediation applied: prune=%s auto_fix=%s dry_run=%s",
                prune,
                auto_fix,
                dry_run,
            )

    def cmd_profile_rename(self, args: argparse.Namespace) -> None:
        """Rename a profile folder and atomically update Local State."""
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        old_name = getattr(args, "old_name", "")
        new_name = getattr(args, "new_name", "")
        yes = getattr(args, "yes", False)

        if not old_name or not new_name:
            raise ConfigurationError(
                "rename requires OLD_NAME NEW_NAME: baa profile rename OLD NEW"
            )

        res = self._profile.execute(
            ProfileRequest(
                op="rename_profiles",
                names=(old_name, new_name),
                user_data_dir=str(base),
                browser_type=browser,
                force=yes,
            )
        ).payload
        logger.info(
            "Profile rename complete",
            old=res["old"],
            new=res["new"],
            user_data_dir=res["user_data_dir"],
        )

    def cmd_profile_reset(self, args: argparse.Namespace) -> None:
        """Wipe non-default browser profiles from Local State and disk."""
        yes = getattr(args, "yes", False)
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        names = list(getattr(args, "names", []))

        if not yes:
            if sys.stdin.isatty():
                prompt_msg = (
                    f"⚠️  Are you sure you want to delete profile(s) {names}? [y/N]: "
                    if names
                    else "⚠️  Are you sure you want to delete ALL non-Default profiles from Brave? [y/N]: "
                )
                ans = input(prompt_msg).strip().lower()
                if ans not in {"y", "yes"}:
                    logger.info("Profile reset cancelled.")
                    return
            else:
                raise ConfigurationError(
                    "Profile reset requires --yes confirmation in non-interactive mode."
                )

        res = self._profile.execute(
            ProfileRequest(
                op="reset_profiles",
                names=tuple(names) if names else None,
                user_data_dir=base,
                browser_type=browser,
                force=yes,
            )
        ).payload
        logger.info(
            "Profile reset complete",
            total_deleted=res["total_deleted"],
            deleted_profiles=res["deleted_profiles"],
        )

    def cmd_profile_sync(self, args: argparse.Namespace) -> None:
        """Synchronize Brave profiles to a shared Brave Sync Chain."""
        source = getattr(args, "source", "Default")
        targets = list(getattr(args, "names", [])) or None
        code = getattr(args, "code", None)
        browser = getattr(args, "browser", "brave")
        headless = getattr(args, "headless", False)

        logger.info(
            "Starting Brave Profile Sync Chain",
            source=source,
            targets=targets or "all",
            browser=browser,
            headless=headless,
        )

        res = self._profile.execute(
            ProfileRequest(
                op="sync_profiles",
                source_profile=source,
                target_profiles=tuple(targets) if targets else None,
                sync_code=code,
                headless=headless,
                browser_type=browser,
            )
        ).payload

        raw_code = res.get("sync_code") or ""
        code_words = len(raw_code.split())
        code_preview = " ".join(raw_code.split()[:2])
        # The 24-word Sync Chain code is a secret: anyone holding it gains full
        # access to the synced data. Log only the word count and a short prefix
        # so it stays recoverable in logs without exfiltrating the whole code.
        logger.info(
            "Sync Chain completed",
            source=res.get("source_profile"),
            sync_code_words=code_words,
            sync_code_prefix=code_preview,
            joined=res.get("joined_count"),
            total=res.get("total_targets"),
        )
        if code_words:
            logger.info(
                "Sync Chain code: %d words, prefix %r. Keep it secret; the full "
                "code is not logged for safety.",
                code_words,
                code_preview,
            )
        for outcome in res.get("outcomes", []):
            logger.info(
                "Profile sync status",
                profile=outcome.get("profile"),
                status=outcome.get("status"),
                error=outcome.get("error"),
            )

    def cmd_password_generate(self, args: argparse.Namespace) -> None:
        """Generate passwords.csv for Brave Password Manager."""
        csv_path = getattr(args, "csv", None)
        output_file = getattr(args, "output_file", None)
        request = PasswordRequest(
            op="export_passwords",
            csv_path=csv_path,
            output_all_dir=getattr(args, "all_dir", None),
            output_file=output_file,
        )
        response = self._password.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "Password CSV export failed.")
        res = response.payload
        logger.info("Password CSV export successful!")
        logger.info(f"Passwords CSV: {res['passwords_csv']}")
        logger.info(f"Total accounts: {res['total_accounts']}")

    def cmd_password_export(self, args: argparse.Namespace) -> None:
        """Export all Brave and configured passwords into passwords.csv."""
        self.cmd_password_generate(args)

    def cmd_password_list(self, args: argparse.Namespace) -> None:
        """List all configured profile passwords from profile.csv or passwords.csv."""
        csv_path = getattr(args, "csv", None)
        creds = self._password.execute(
            PasswordRequest(
                op="list_credentials",
                csv_path=csv_path,
            )
        ).payload
        if not creds:
            logger.info("No profile credentials found in CSV.")
            return
        logger.info(f"Configured Credentials ({len(creds)}):")
        for name, c in creds.items():
            logger.info(
                "Account",
                profile=name,
                username=c["username"],
                password="********",  # nosec B106
                url=c["url"],
            )

    def cmd_password_import(self, args: argparse.Namespace) -> None:
        """Import Chromium password CSV file into all Brave profiles."""
        csv_file = Path(args.csv).expanduser()
        no_sync = getattr(args, "no_sync", False)
        creds = self._password.execute(
            PasswordRequest(
                op="import_password_csv",
                csv_path=str(csv_file),
                sync_profiles=not no_sync,
            )
        ).payload
        logger.info(
            f"Successfully processed password CSV: {csv_file} ({len(creds)} entries)"
        )
        for name, c in creds.items():
            logger.info(
                "Account",
                name=name,
                username=c["username"],
                password="********",  # nosec B106
                sites=c["url"],
            )

    def cmd_password_reset(self, args: argparse.Namespace) -> None:
        """Wipe all saved passwords from all Brave profiles."""
        yes = getattr(args, "yes", False)
        if not yes:
            if sys.stdin.isatty():
                ans = (
                    input(
                        "⚠️  Are you sure you want to delete ALL passwords across all Brave profiles? [y/N]: "
                    )
                    .strip()
                    .lower()
                )
                if ans not in {"y", "yes"}:
                    logger.info("Password reset cancelled.")
                    return
            else:
                raise ConfigurationError(
                    "Password reset requires --yes confirmation in non-interactive mode."
                )

        res = self._password.execute(PasswordRequest(op="reset_passwords")).payload
        logger.info(
            "Password reset complete",
            profiles_reset=res["profiles_reset"],
            total_deleted=res["total_deleted"],
        )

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
        logger.info(
            "Executing Google login automation",
            csv=str(csv_file),
            filter=profiles_filter,
        )

        # --strict: run reconcile as a pre-flight before login.
        browser = getattr(args, "browser", "brave")
        base = browser_user_data_dir(browser)
        strict = getattr(args, "strict", False)
        prune = getattr(args, "prune", False)
        auto_fix = getattr(args, "auto_fix", False)
        if strict:
            res = self._profile.execute(
                ProfileRequest(
                    op="reconcile_profiles",
                    csv_path=str(csv_file),
                    user_data_dir=str(base),
                    browser_type=browser,
                    dry_run=True,
                    prune=False,
                    auto_fix=False,
                    force=False,
                )
            ).payload
            drift = res["total_drift"]
            if drift:
                logger.warning(
                    f"Drift detected ({drift} profile(s)): "
                    f"unknown={len(res['unknown'])} "
                    f"missing={len(res['missing'])} "
                    f"mismatched={len(res['mismatched'])}"
                )
                if prune or auto_fix:
                    logger.info("Remediating drift before login")
                    self._profile.execute(
                        ProfileRequest(
                            op="reconcile_profiles",
                            csv_path=str(csv_file),
                            user_data_dir=str(base),
                            browser_type=browser,
                            dry_run=False,
                            prune=prune,
                            auto_fix=auto_fix,
                            force=args.yes,
                        )
                    )
                else:
                    raise ConfigurationError(
                        "Drift detected and --strict is set. "
                        "Run 'baa profile reconcile --prune --auto-fix' to remediate, "
                        "or re-run with --strict --prune/--auto-fix."
                    )

        response = self._google.execute(
            GoogleRequest(
                op="login",
                csv_path=str(csv_file),
                profile_name=args.profile_name,
                headless=args.headless,
                delay_between=getattr(args, "delay", 2.0),
                persist_session=not getattr(args, "no_session", False),
            )
        )
        outcomes = response.payload if response.ok else []

        logger.info("=" * 40)
        logger.info("Google Login Automation Summary:")
        for o in outcomes:
            status = o.get("status", "unknown").upper()
            logger.info(f"  {o.get('profile')}: {status} - {o.get('message')}")
        logger.info("=" * 40)

    def cmd_google_logout(self, args: argparse.Namespace) -> None:
        """Execute automated Google logout for a specified profile."""
        prof_name = getattr(args, "profile_name", None) or getattr(
            args, "profile_name_pos", None
        )
        if not prof_name:
            raise ConfigurationError(
                "Profile name is required for logout. Usage: baa google logout --profile <NAME>"
            )

        logger.info("Executing Google logout", profile=prof_name)
        response = self._google.execute(
            GoogleRequest(
                op="logout",
                profile_name=prof_name,
                headless=args.headless,
            )
        )
        res = (
            response.payload
            if response.ok
            else {"status": "failed", "message": response.error}
        )
        status = res.get("status", "unknown").upper()
        logger.info(f"Logout result for '{prof_name}': {status} - {res.get('message')}")

    def cmd_google_session_list(self, args: argparse.Namespace) -> None:
        """List saved Google session cookies across profiles."""
        sessions = self._google.execute(GoogleRequest(op="list_sessions")).payload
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
        prof_name = getattr(args, "profile_name", None) or getattr(
            args, "profile_name_pos", None
        )
        if prof_name:
            cleared = self._google.execute(
                GoogleRequest(
                    op="clear_session",
                    profile_name=prof_name,
                )
            ).payload
            if cleared:
                logger.info(f"Cleared session cookies for '{prof_name}'.")
            else:
                logger.info(f"No saved session cookies found for '{prof_name}'.")
        else:
            sessions = self._google.execute(GoogleRequest(op="list_sessions")).payload
            if not sessions:
                logger.info("No saved Google session cookies found.")
                return

            assume_yes = getattr(args, "yes", False)
            if not assume_yes:
                try:
                    answer = (
                        input(f"Clear {len(sessions)} saved session(s)? [y/N] ")
                        .strip()
                        .lower()
                    )
                except (EOFError, KeyboardInterrupt):
                    logger.info("Aborted. No sessions were cleared.")
                    return
                if answer not in ("y", "yes"):
                    logger.info("Aborted. No sessions were cleared.")
                    return

            count = 0
            for s in sessions:
                if self._google.execute(
                    GoogleRequest(
                        op="clear_session",
                        profile_name=s["profile"],
                    )
                ).payload:
                    count += 1
            logger.info(f"Cleared {count} saved session(s).")

    def cmd_interactive(self, args: argparse.Namespace | None = None) -> None:
        """Launch interactive menu loop for brave-automation-arwaky."""
        if not sys.stdin.isatty():
            logger.warning(
                "Interactive mode requires a TTY. Use 'baa --help' for non-interactive commands."
            )
            return
        run_interactive_wizard(self)

    def cmd_omni_agy(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the Antigravity (agy) provider via Google OAuth."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://127.0.0.1:7777")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="agy_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._omni.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "Agy connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "agy connection batch complete — %d/%d succeeded.", ok_count, total
            )
            print(f"\n✅ Done: {ok_count}/{total} agy accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("agy connection %s.", status)
            print(f"\n{status.title()} — agy connection complete.\n")

    def cmd_omni_kilocode(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the Kilo Code provider via device-auth + Google session."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://127.0.0.1:7777")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="kilocode_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._omni.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "Kilo Code connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "kilocode connection batch complete — %d/%d succeeded.", ok_count, total
            )
            print(f"\nDone: {ok_count}/{total} kilocode accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("kilocode connection %s.", status)
            print(f"\n{status.title()} — kilocode connection complete.\n")

    def cmd_omni_cline(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the Cline provider via OAuth + Google session."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://127.0.0.1:7777")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="cline_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._omni.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "Cline connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "cline connection batch complete — %d/%d succeeded.", ok_count, total
            )
            print(f"\nDone: {ok_count}/{total} cline accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("cline connection %s.", status)
            print(f"\n{status.title()} — cline connection complete.\n")

    def cmd_nr_agy(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the 9router antigravity provider via Google OAuth."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://localhost:20128")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="agy_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._ninerouter.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "9router agy connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "9router agy connection batch complete — %d/%d succeeded.",
                ok_count,
                total,
            )
            print(f"\n✅ Done: {ok_count}/{total} 9router agy accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("9router agy connection %s.", status)
            print(f"\n{status.title()} — 9router agy connection complete.\n")

    def cmd_nr_kilocode(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the 9router Kilo Code provider via device-auth."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://localhost:20128")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="kilocode_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._ninerouter.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "9router kilocode connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "9router kilocode connection batch complete — %d/%d succeeded.",
                ok_count,
                total,
            )
            print(f"\nDone: {ok_count}/{total} 9router kilocode accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("9router kilocode connection %s.", status)
            print(f"\n{status.title()} — 9router kilocode connection complete.\n")

    def cmd_nr_cline(self, args: argparse.Namespace) -> None:
        """Connect profile(s) to the 9router Cline provider via OAuth + Google session."""
        csv_path = getattr(args, "csv", None) or os.environ.get("BAA_CSV_PATH")
        base_url = getattr(args, "base_url", "http://localhost:20128")
        dash_password = getattr(args, "dash_password", "CHANGEME")
        headless = getattr(args, "headless", False)
        skip_existing = getattr(args, "skip_existing", False)
        delay = getattr(args, "delay", 2.0)
        challenge_wait = getattr(args, "challenge_wait_seconds", 900)
        profile_name = getattr(args, "profile_name", None)
        request = OmniRouteRequest(
            op="cline_connect",
            profile_name=profile_name,
            csv_path=csv_path,
            base_url=base_url,
            dash_password=dash_password,
            headless=headless,
            skip_existing=skip_existing,
            delay_between=delay,
            challenge_wait_seconds=challenge_wait,
        )
        response = self._ninerouter.execute(request)
        if not response.ok:
            raise ConfigurationError(response.error or "9router cline connection failed.")
        payload = response.payload
        if isinstance(payload, list):
            ok_count = sum(1 for r in payload if r.get("ok"))
            total = len(payload)
            logger.info(
                "9router cline connection batch complete — %d/%d succeeded.",
                ok_count,
                total,
            )
            print(f"\nDone: {ok_count}/{total} 9router cline accounts connected.\n")
        else:
            status = "connected" if response.ok else "failed"
            logger.info("9router cline connection %s.", status)
            print(f"\n{status.title()} — 9router cline connection complete.\n")

    def cmd_browser_exec(self, args: argparse.Namespace) -> None:
        """Execute a single browser_exec primitive."""
        params_raw = getattr(args, "params", None)
        params: dict[str, Any] | None = None
        if params_raw:
            try:
                params = json.loads(params_raw)
            except (json.JSONDecodeError, TypeError) as exc:
                raise ConfigurationError(f"Invalid JSON for --params: {exc}") from exc
            if not isinstance(params, dict):
                raise ConfigurationError(
                    f"Invalid JSON for --params: expected object, got {type(params).__name__}"
                )

        request = BrowserExecRequest(
            op=cast(BrowserExecOp, args.op),
            profile=str(getattr(args, "profile_name", "")),
            url=getattr(args, "url", None),
            x=getattr(args, "x", None),
            y=getattr(args, "y", None),
            text=getattr(args, "text", None),
            code=getattr(args, "code", None),
            method=getattr(args, "method", None),
            params=params,
            full_page=getattr(args, "full_page", True),
            attach_only=getattr(args, "attach_only", False),
            cdp_port=getattr(args, "cdp_port", None),
            headless=getattr(args, "headless", False),
        )
        response = self._browser.execute_exec_request(request)
        if not response.ok:
            raise ConfigurationError(
                f"Browser exec failed: {response.error or 'unknown error'}"
            )
        res = response.payload
        logger.info(
            "Browser exec result",
            profile=getattr(args, "profile_name", None),
            op=args.op,
            payload=res,
        )
        if isinstance(res, dict):
            file_path = res.get("file") or res.get("path")
            if file_path:
                print(f"\nScreenshot saved: {file_path}\n")

    def cmd_browser_screenshot(self, args: argparse.Namespace) -> None:
        """Capture a screenshot of the profile's current browser view."""
        args.op = "screenshot"
        self.cmd_browser_exec(args)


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


def main(
    argv: list[str] | None = None,
    surface: CliCommandSurface | None = None,
) -> None:
    """Main CLI router entry point."""
    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    active_surface = surface or _active_surface
    if active_surface is None:
        active_surface = get_default_surface()

    try:
        from importlib.metadata import PackageNotFoundError
        from importlib.metadata import version as pkg_version

        __version__ = pkg_version("brave-automation-arwaky")
    except PackageNotFoundError:
        __version__ = "0.3.0"

    parser = build_cli_parser(version=__version__)
    args = parser.parse_args(argv)

    if args.list:
        active_surface.cmd_list(args)
        return

    if getattr(args, "interactive", False) or args.command == "interactive":
        active_surface.cmd_interactive(args)
        return

    if not args.command:
        if sys.stdin.isatty():
            active_surface.cmd_interactive(args)
            return
        parser.print_help()
        return

    try:
        if args.command == "init":
            active_surface.cmd_init(args)
        elif args.command == "profile":
            if args.profile_action == "list":
                active_surface.cmd_profile_list(args)
            elif args.profile_action in {"ensure", "import"}:
                active_surface.cmd_profile_ensure(args)
            elif args.profile_action == "export":
                active_surface.cmd_profile_export(args)
            elif args.profile_action == "reset":
                active_surface.cmd_profile_reset(args)
            elif args.profile_action == "sync":
                active_surface.cmd_profile_sync(args)
            elif args.profile_action == "rename":
                active_surface.cmd_profile_rename(args)
            elif args.profile_action == "reconcile":
                active_surface.cmd_profile_reconcile(args)
            else:
                parser.print_help()

        elif args.command == "password":
            if args.password_action in {"generate", "export"}:
                active_surface.cmd_password_export(args)
            elif args.password_action == "list":  # nosec B105
                active_surface.cmd_password_list(args)
            elif args.password_action == "import":  # nosec B105
                active_surface.cmd_password_import(args)
            elif args.password_action == "reset":  # nosec B105
                active_surface.cmd_password_reset(args)
            else:
                parser.print_help()
        elif args.command == "google":
            if args.google_action == "login":
                active_surface.cmd_google_login(args)
            elif args.google_action == "logout":
                active_surface.cmd_google_logout(args)
            elif args.google_action == "session":
                if args.session_action == "list":
                    active_surface.cmd_google_session_list(args)
                elif args.session_action == "clear":
                    active_surface.cmd_google_session_clear(args)
                else:
                    parser.print_help()
            else:
                parser.print_help()
        elif args.command == "omni":
            if getattr(args, "omni_action", None) == "agy":
                active_surface.cmd_omni_agy(args)
            elif getattr(args, "omni_action", None) == "kilocode":
                active_surface.cmd_omni_kilocode(args)
            elif getattr(args, "omni_action", None) == "cline":
                active_surface.cmd_omni_cline(args)
            else:
                parser.print_help()
        elif args.command == "nr":
            if getattr(args, "nr_action", None) == "agy":
                active_surface.cmd_nr_agy(args)
            elif getattr(args, "nr_action", None) == "kilocode":
                active_surface.cmd_nr_kilocode(args)
            elif getattr(args, "nr_action", None) == "cline":
                active_surface.cmd_nr_cline(args)
            else:
                parser.print_help()
        elif args.command == "browser":
            if args.browser_action == "exec":
                active_surface.cmd_browser_exec(args)
            elif args.browser_action == "screenshot":
                active_surface.cmd_browser_screenshot(args)
            else:
                parser.print_help()
    except (ConfigurationError, BraveAutomationError) as exc:
        code = getattr(exc, "code", None)
        hint = getattr(exc, "hint", None)
        logger.error("Command failed", error=str(exc), code=code, hint=hint)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
    except (
        OSError,
        RuntimeError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
    ) as exc:
        logger.error(f"Unexpected fatal error: {exc}")
        if os.environ.get("BAA_LOG_LEVEL", "").upper() == "DEBUG":
            traceback.print_exc()
        else:
            logger.info("Run with BAA_LOG_LEVEL=DEBUG for full traceback.")
        sys.exit(2)
