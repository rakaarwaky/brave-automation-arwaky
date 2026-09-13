"""Profile Domain Orchestrator Agent.

Orchestration only: delegates domain operations to injected capability protocols.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_discovery import resolve_profile_dir


class ProfileOrchestrator(IProfileAggregate):
    """Orchestrator coordinating profile listing, importing, exporting, resetting, and syncing."""

    def __init__(
        self,
        lister: IProfileListerProtocol,
        importer: IProfileImporterProtocol,
        exporter: IProfileExporterProtocol,
        resetter: IProfileResetterProtocol,
        syncer: IProfileSyncProtocol | None = None,
        browser_aggregate: IBrowserAggregate | None = None,
    ) -> None:
        self._lister = lister
        self._importer = importer
        self._exporter = exporter
        self._resetter = resetter
        self._syncer = syncer
        self._browser = browser_aggregate


    def list_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """List and summarize discovered profiles."""
        return self._lister.discover_profiles(user_data_dir)

    def import_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        csv_path: Path | str | None = None,
        dry_run: bool = False,
        force: bool = False,
        user_data_dir: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> list[ProfileOutcome]:
        """Import designated profiles into browser."""
        clean_names: list[ProfileName | str] | None = list(names) if names is not None else None
        target_dir = Path(user_data_dir) if user_data_dir else None
        return self._importer.import_profiles(
            names=clean_names,
            user_data_dir=target_dir,
            dry_run=dry_run,
            assume_not_running=force,
            csv_path=csv_path,
        )

    def ensure_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        csv_path: Path | str | None = None,
        dry_run: bool = False,
        force: bool = False,
        user_data_dir: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> list[ProfileOutcome]:
        """Ensure designated profiles are created (alias for import_profiles)."""
        return self.import_profiles(
            names=names,
            csv_path=csv_path,
            dry_run=dry_run,
            force=force,
            user_data_dir=user_data_dir,
            environ=environ,
        )


    def export_profiles(
        self,
        output_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> dict[str, Any]:
        """Export discovered browser profiles to CSV format."""
        return self._exporter.export_profiles(
            output_path=output_path,
            user_data_dir=user_data_dir,
            browser_type=browser_type,
        )

    def reset_profiles(
        self,
        names: list[str] | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Wipe non-default or specified profiles from browser Local State and filesystem."""
        return self._resetter.reset_profiles(
            names=names,
            user_data_dir=user_data_dir,
            browser_type=browser_type,
            assume_not_running=assume_not_running,
        )

    def get_sync_code(
        self,
        profile: str = "Default",
        headless: bool = False,
        browser_type: str = "brave",
    ) -> str:
        """Retrieve or create 24-word Brave Sync Chain code for a profile."""
        import asyncio

        async def _run() -> str:
            if self._syncer is None:
                raise ConfigurationError("Profile syncer capability not configured on ProfileOrchestrator.")
            if self._browser is None:
                raise ConfigurationError("Browser aggregate not configured on ProfileOrchestrator.")

            dir_name = resolve_profile_dir(profile)
            async with self._browser.open_session(
                profile=dir_name, headless=headless, browser_type=browser_type
            ) as page:
                return await self._syncer.get_or_create_sync_code(page)

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_run())

        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, _run()).result()

    def sync_profiles(
        self,
        source_profile: str | None = None,
        target_profiles: list[str] | None = None,
        sync_code: str | None = None,
        headless: bool = False,
        browser_type: str = "brave",
        sync_everything: bool = True,
        custom_categories: Mapping[str, bool] | None = None,
    ) -> dict[str, Any]:
        """Synchronize multiple Brave profiles to a shared Brave Sync Chain."""
        import asyncio

        async def _run() -> dict[str, Any]:
            if self._syncer is None:
                raise ConfigurationError("Profile syncer capability not configured on ProfileOrchestrator.")
            if self._browser is None:
                raise ConfigurationError("Browser aggregate not configured on ProfileOrchestrator.")

            discovered = await asyncio.to_thread(self._lister.discover_profiles)
            all_dirs = list(discovered.keys())
            if not all_dirs:
                all_dirs = ["Default"]

            src = source_profile or "Default"
            resolved_src = resolve_profile_dir(src)

            code = sync_code
            if not code:
                logger.info("Retrieving or generating Sync Chain code from source profile", source=src)
                dir_name = resolve_profile_dir(src)
                async with self._browser.open_session(
                    profile=dir_name, headless=headless, browser_type=browser_type
                ) as page:
                    code = await self._syncer.get_or_create_sync_code(page)

            targets = target_profiles
            if targets is None:
                # Default to all discovered profiles except source
                targets = [p for p in all_dirs if p != resolved_src]
            else:
                targets = [p for p in targets if resolve_profile_dir(p) != resolved_src]

            outcomes: list[dict[str, Any]] = []
            for target in targets:
                target_dir = resolve_profile_dir(target)
                logger.info("Joining profile to Brave Sync Chain", target=target, target_dir=target_dir)
                try:
                    async with self._browser.open_session(
                        profile=target_dir, headless=headless, browser_type=browser_type
                    ) as page:
                        success = await self._syncer.join_sync_chain(
                            page=page,
                            sync_code=code,
                            sync_everything=sync_everything,
                            custom_categories=custom_categories,
                        )
                        outcomes.append({
                            "profile": target,
                            "dir_name": target_dir,
                            "status": "joined" if success else "failed",
                            "error": None,
                        })
                except (BraveAutomationError, OSError, RuntimeError, TimeoutError, ValueError) as exc:
                    logger.error("Failed to sync profile", profile=target, error=str(exc))
                    outcomes.append({
                        "profile": target,
                        "dir_name": target_dir,
                        "status": "failed",
                        "error": str(exc),
                    })

            return {
                "source_profile": src,
                "sync_code": code,
                "total_targets": len(targets),
                "joined_count": sum(1 for o in outcomes if o["status"] == "joined"),
                "outcomes": outcomes,
            }

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_run())

        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, _run()).result()


    def __repr__(self) -> str:
        return "ProfileOrchestrator()"


