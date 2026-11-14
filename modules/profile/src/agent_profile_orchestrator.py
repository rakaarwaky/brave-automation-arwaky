"""Profile Domain Orchestrator Agent.

Orchestration only: dispatches the single profile aggregate entry point to the
injected lister, importer, exporter, resetter, syncer, renamer, and reconciler
capability protocols.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
from collections.abc import Coroutine
from typing import Any

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileReconcilerProtocol,
    IProfileRenamerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)
from modules.shared.src.common.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import (
    ProfileRequest,
    ProfileResponse,
)
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_discovery import resolve_profile_dir


class ProfileOrchestrator(IProfileAggregate):
    """Orchestrator coordinating profile listing, importing, exporting, resetting, syncing, renaming, and reconciling."""

    def __init__(
        self,
        lister: IProfileListerProtocol,
        importer: IProfileImporterProtocol,
        exporter: IProfileExporterProtocol,
        resetter: IProfileResetterProtocol,
        syncer: IProfileSyncProtocol | None = None,
        renamer: IProfileRenamerProtocol | None = None,
        reconciler: IProfileReconcilerProtocol | None = None,
        browser_aggregate: IBrowserAggregate | None = None,
    ) -> None:
        self._lister = lister
        self._importer = importer
        self._exporter = exporter
        self._resetter = resetter
        self._syncer = syncer
        self._renamer = renamer
        self._reconciler = reconciler
        self._browser = browser_aggregate

    # ─── Block 2: Aggregate Method Implementation ────────
    def execute(self, request: ProfileRequest) -> ProfileResponse:
        """Single entry point: dispatch the requested profile operation to its capability."""
        try:
            if request.op == "list_profiles":
                payload = self._lister.discover_profiles(request.user_data_dir)
                return ProfileResponse(op="list_profiles", ok=True, payload=payload)
            if request.op == "ensure_profiles":
                payload = self._importer.import_profiles(
                    names=list(request.names) if request.names is not None else None,
                    user_data_dir=request.user_data_dir,
                    dry_run=request.dry_run,
                    assume_not_running=request.force,
                    csv_path=request.csv_path,
                )
                return ProfileResponse(op="ensure_profiles", ok=True, payload=payload)
            if request.op == "import_profiles":
                payload = self._importer.import_profiles(
                    names=list(request.names) if request.names is not None else None,
                    user_data_dir=request.user_data_dir,
                    dry_run=request.dry_run,
                    assume_not_running=request.force,
                    csv_path=request.csv_path,
                )
                return ProfileResponse(op="import_profiles", ok=True, payload=payload)
            if request.op == "export_profiles":
                payload = self._exporter.export_profiles(
                    output_path=request.output_path,
                    user_data_dir=request.user_data_dir,
                    browser_type=request.browser_type,
                )
                return ProfileResponse(op="export_profiles", ok=True, payload=payload)
            if request.op == "reset_profiles":
                payload = self._resetter.reset_profiles(
                    names=list(request.names) if request.names is not None else None,
                    user_data_dir=request.user_data_dir,
                    browser_type=request.browser_type,
                    assume_not_running=request.force,
                )
                return ProfileResponse(op="reset_profiles", ok=True, payload=payload)
            if request.op == "rename_profiles":
                if (
                    request.names is None
                    or len(request.names) != 2
                    or not request.names[0]
                    or not request.names[1]
                ):
                    return ProfileResponse(
                        op="rename_profiles",
                        ok=False,
                        payload=None,
                        error="rename_profiles requires names=[old_name, new_name]",
                    )
                if self._renamer is None:
                    raise ConfigurationError(
                        "Profile renamer capability not configured on ProfileOrchestrator."
                    )
                payload = self._renamer.rename_profile(
                    old_name=request.names[0],
                    new_name=request.names[1],
                    user_data_dir=request.user_data_dir,
                    assume_not_running=request.force,
                )
                return ProfileResponse(op="rename_profiles", ok=True, payload=payload)
            if request.op == "reconcile_profiles":
                if self._reconciler is None:
                    raise ConfigurationError(
                        "Profile reconciler capability not configured on ProfileOrchestrator."
                    )
                payload = self._reconciler.reconcile_profiles(
                    csv_path=request.csv_path,
                    user_data_dir=request.user_data_dir,
                    browser_type=request.browser_type,
                    dry_run=request.dry_run,
                    prune=request.prune,
                    auto_fix=request.auto_fix,
                    assume_not_running=request.force,
                )
                return ProfileResponse(op="reconcile_profiles", ok=True, payload=payload)
            if request.op == "get_sync_code":
                payload = self._run_blocking(self._get_sync_code(request))
                return ProfileResponse(op="get_sync_code", ok=True, payload=payload)
            if request.op == "sync_profiles":
                payload = self._run_blocking(self._sync_profiles(request))
                return ProfileResponse(op="sync_profiles", ok=True, payload=payload)
        except (
            BraveAutomationError,
            ConfigurationError,
            OSError,
            TimeoutError,
            ValueError,
            KeyError,
            RuntimeError,
        ) as exc:
            logger.error(
                "Profile aggregate operation failed", op=request.op, error=str(exc)
            )
            return ProfileResponse(
                op=request.op, ok=False, payload=None, error=str(exc)
            )
        return ProfileResponse(
            op=request.op,
            ok=False,
            payload=None,
            error=f"Unsupported operation {request.op}",
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ────
    async def _get_sync_code(self, request: ProfileRequest) -> str:
        """Retrieve or create 24-word Brave Sync Chain code for a profile."""
        if self._syncer is None:
            raise ConfigurationError(
                "Profile syncer capability not configured on ProfileOrchestrator."
            )
        if self._browser is None:
            raise ConfigurationError(
                "Browser aggregate not configured on ProfileOrchestrator."
            )

        dir_name = resolve_profile_dir(request.profile or "Default")
        async with self._browser.execute(
            profile=dir_name,
            headless=request.headless,
            browser_type=request.browser_type,
        ) as page:
            return await self._syncer.get_or_create_sync_code(page)

    async def _sync_profiles(self, request: ProfileRequest) -> dict[str, Any]:
        """Synchronize multiple Brave profiles to a shared Brave Sync Chain."""
        if self._syncer is None:
            raise ConfigurationError(
                "Profile syncer capability not configured on ProfileOrchestrator."
            )
        if self._browser is None:
            raise ConfigurationError(
                "Browser aggregate not configured on ProfileOrchestrator."
            )

        discovered = await asyncio.to_thread(self._lister.discover_profiles)
        all_dirs = list(discovered.keys())
        if not all_dirs:
            all_dirs = ["Default"]

        src = request.source_profile or "Default"
        resolved_src = resolve_profile_dir(src)

        code = request.sync_code
        if not code:
            logger.info(
                "Retrieving or generating Sync Chain code from source profile",
                source=src,
            )
            dir_name = resolve_profile_dir(src)
            async with self._browser.execute(
                profile=dir_name,
                headless=request.headless,
                browser_type=request.browser_type,
            ) as page:
                code = await self._syncer.get_or_create_sync_code(page)

        targets: list[str]
        if request.target_profiles is None:
            # Default to all discovered profiles except source
            targets = [p for p in all_dirs if p != resolved_src]
        else:
            targets = [
                p
                for p in request.target_profiles
                if resolve_profile_dir(p) != resolved_src
            ]

        outcomes: list[dict[str, Any]] = []
        for target in targets:
            target_dir = resolve_profile_dir(target)
            logger.info(
                "Joining profile to Brave Sync Chain",
                target=target,
                target_dir=target_dir,
            )
            try:
                async with self._browser.execute(
                    profile=target_dir,
                    headless=request.headless,
                    browser_type=request.browser_type,
                ) as page:
                    success = await self._syncer.join_sync_chain(
                        page=page,
                        sync_code=code,
                        sync_everything=request.sync_everything,
                        custom_categories=request.custom_categories,
                    )
                    outcomes.append(
                        {
                            "profile": target,
                            "dir_name": target_dir,
                            "status": "joined" if success else "failed",
                            "error": None,
                        }
                    )
            except (
                BraveAutomationError,
                OSError,
                RuntimeError,
                TimeoutError,
                ValueError,
            ) as exc:
                logger.error("Failed to sync profile", profile=target, error=str(exc))
                outcomes.append(
                    {
                        "profile": target,
                        "dir_name": target_dir,
                        "status": "failed",
                        "error": str(exc),
                    }
                )

        return {
            "source_profile": src,
            "sync_code": code,
            "total_targets": len(targets),
            "joined_count": self._syncer.count_joined_profiles(outcomes),
            "outcomes": outcomes,
        }

    @staticmethod
    def _run_blocking(
        coro: Coroutine[Any, Any, Any],
    ) -> list[dict[str, Any]] | dict[str, Any] | str:
        """Run an async coroutine to completion on this thread."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    def __repr__(self) -> str:
        return "ProfileOrchestrator()"
