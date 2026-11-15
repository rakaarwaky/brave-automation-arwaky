"""Profile Domain Orchestrator Agent.

Orchestration only: dispatches the single profile aggregate entry point to the
injected lister, importer, exporter, resetter, syncer, renamer, and reconciler
capability protocols.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
from collections.abc import Coroutine
from pathlib import Path
from typing import Any

from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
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
        """Synchronize multiple Brave profiles to a shared Brave Sync Chain.

        The source profile is first enrolled in a Brave Sync Chain (creating a
        new chain if needed). Targets are then joined to that chain.

        The on-disk ``brave_sync.chain_id`` is the ground truth for enrollment.
        The in-page check (``is_enrolled``) can mis-report when no chain
        actually exists, so every join is followed by a disk-level
        persistence check.
        """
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

        outcomes: list[dict[str, Any]] = []

        # 1. Enroll the source profile in a Brave Sync Chain first (create a new
        #    chain or reuse an existing one) and persist the code. The source is
        #    the anchor of the chain; it must itself be joined so every target
        #    has a real chain_id to join against.
        logger.info("Enrolling source profile in Brave Sync Chain", source=src)
        src_persisted = False
        code = request.sync_code
        src_ok = False
        try:
            async with self._browser.execute(
                profile=resolved_src,
                headless=request.headless,
                browser_type=request.browser_type,
            ) as src_page:
                if not code:
                    code = await self._syncer.get_or_create_sync_code(src_page)
                src_ok = await self._syncer.join_sync_chain(
                    page=src_page,
                    sync_code=code,
                    sync_everything=request.sync_everything,
                    custom_categories=request.custom_categories,
                )
            src_persisted = self._profile_enrolled_on_disk(resolved_src)
            outcomes.append({
                "profile": src,
                "dir_name": resolved_src,
                "status": "joined" if (src_ok and src_persisted) else "failed",
                "error": None if (src_ok and src_persisted)
                         else "source join not persisted (chain_id empty on disk)",
            })
        except (
            BraveAutomationError,
            OSError,
            RuntimeError,
            TimeoutError,
            ValueError,
        ) as exc:
            logger.error("Failed to enroll source profile", profile=src, error=str(exc))
            outcomes.append({
                "profile": src,
                "dir_name": resolved_src,
                "status": "failed",
                "error": f"source enrollment failed: {exc}",
            })
            code = None  # cannot join targets without a valid source code

        # 2. Targets: all discovered profiles except the source, or an explicit
        #    list from the request. Only join when the source enrollment
        #    produced a usable code.
        if not code:
            target_list = (
                list(request.target_profiles) if request.target_profiles is not None
                else [p for p in all_dirs if p != resolved_src]
            )
            for t in target_list:
                outcomes.append({
                    "profile": t,
                    "dir_name": resolve_profile_dir(t),
                    "status": "skipped",
                    "error": "source enrollment failed (no chain code)",
                })
            return {
                "source_profile": src,
                "sync_code": None,
                "total_targets": len(outcomes),
                "joined_count": self._syncer.count_joined_profiles(outcomes),
                "outcomes": outcomes,
            }

        targets: list[str]
        if request.target_profiles is None:
            targets = [p for p in all_dirs if p != resolved_src]
        else:
            targets = [
                p
                for p in request.target_profiles
                if resolve_profile_dir(p) != resolved_src
            ]

        for target in targets:
            target_dir = resolve_profile_dir(target)
            logger.info(
                "Joining profile to Brave Sync Chain",
                target=target,
                target_dir=target_dir,
            )
            # Pre-check: if the target already has a chain_id on disk, we can
            # trust the in-page short-circuit; otherwise force the join so the
            # in-page UI is kept in sync with the on-disk state.
            need_force = not self._profile_enrolled_on_disk(target_dir)
            if need_force:
                logger.info(
                    "Profile chain_id empty on disk; forcing join to source chain",
                    profile=target,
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
                        force=need_force,
                    )
            except (
                BraveAutomationError,
                OSError,
                RuntimeError,
                TimeoutError,
                ValueError,
            ) as exc:
                logger.error("Failed to sync profile", profile=target, error=str(exc))
                outcomes.append({
                    "profile": target,
                    "dir_name": target_dir,
                    "status": "failed",
                    "error": str(exc),
                })
                continue

            # The join may report in-memory enrollment but fail to persist the
            # chain_id to disk (Brave only writes Preferences on clean exit).
            # The browser is now closed and flushed, so verify from disk.
            persisted = self._profile_enrolled_on_disk(target_dir)
            outcomes.append({
                "profile": target,
                "dir_name": target_dir,
                "status": "joined" if (success and persisted) else "failed",
                "error": (
                    None
                    if (success and persisted)
                    else "join not persisted (chain_id empty on disk)"
                ),
            })

        return {
            "source_profile": src,
            "sync_code": code,
            "total_targets": len(outcomes),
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

    def _profile_enrolled_on_disk(
        self,
        dir_name: str,
    ) -> bool:
        """Return True if the profile's on-disk Preferences show an active chain.

        Brave writes ``brave_sync`` enrollment to the profile ``Preferences``
        JSON only on a clean browser exit. An empty/absent ``chain_id`` means
        the join did not actually register, even if the in-page status looked
        enrolled.

        If the profile directory or its Preferences file cannot be located on
        disk (e.g. a mocked profile, or a directory that was just created),
        the on-disk check cannot confirm enrollment, so the in-page answer is
        trusted and True is returned.
        """
        base = self._user_data_dir()
        if base is None:
            # Cannot verify from disk; fall back to the in-page answer only.
            return True
        pref = base / dir_name / "Preferences"
        if not pref.is_file():
            # Profile not present on disk (mock/test); trust the in-page result.
            return True
        try:
            data = json.loads(pref.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            logger.debug(
                "Could not read profile Preferences for enrollment check",
                profile=dir_name,
                error=str(exc),
            )
            return True
        sync = data.get("brave_sync", {})
        if not isinstance(sync, dict) or not sync:
            return False
        return bool(sync.get("chain_id", ""))

    def _user_data_dir(self) -> Path | None:
        """Resolve the Brave user data directory from discovery, or None."""
        from modules.shared.src.common.utility_profile_discovery import (
            brave_user_data_dir,
        )

        try:
            return brave_user_data_dir()
        except Exception as exc:  # noqa: BLE001 - discovery may raise on no dir
            logger.debug("brave_user_data_dir resolution failed", error=str(exc))
            return None

    def __repr__(self) -> str:
        return "ProfileOrchestrator()"
