"""
Contract tests for Profile feature.
Verifies that concrete capabilities implement protocol ABCs (AES403)
and orchestrator implements aggregate ABCs (AES405).
"""
from __future__ import annotations

import inspect

from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_exporter import ProfileExporter
from modules.profile.src.capabilities_profile_importer import ProfileImporter
from modules.profile.src.capabilities_profile_lister import ProfileLister
from modules.profile.src.capabilities_profile_reconciler import ProfileReconciler
from modules.profile.src.capabilities_profile_renamer import ProfileRenamer
from modules.profile.src.capabilities_profile_reset import ProfileResetter
from modules.profile.src.capabilities_profile_sync import ProfileSyncAutomation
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


class TestProfileContract:
    """Validate profile capabilities and orchestrators against contract ABCs."""

    def test_profile_lister_implements_protocol(self) -> None:
        assert issubclass(ProfileLister, IProfileListerProtocol)
        lister = ProfileLister()
        assert isinstance(lister, IProfileListerProtocol)
        assert hasattr(lister, "discover_profiles")
        assert hasattr(lister, "get_existing_brave_profiles")
        assert callable(lister.discover_profiles)
        assert callable(lister.get_existing_brave_profiles)

    def test_profile_importer_implements_protocol(self) -> None:
        assert issubclass(ProfileImporter, IProfileImporterProtocol)
        importer = ProfileImporter()
        assert isinstance(importer, IProfileImporterProtocol)
        assert hasattr(importer, "import_profiles")
        assert callable(importer.import_profiles)

    def test_profile_exporter_implements_protocol(self) -> None:
        assert issubclass(ProfileExporter, IProfileExporterProtocol)
        exporter = ProfileExporter()
        assert isinstance(exporter, IProfileExporterProtocol)
        assert hasattr(exporter, "export_profiles")
        assert callable(exporter.export_profiles)

    def test_profile_resetter_implements_protocol(self) -> None:
        assert issubclass(ProfileResetter, IProfileResetterProtocol)
        resetter = ProfileResetter()
        assert isinstance(resetter, IProfileResetterProtocol)
        assert hasattr(resetter, "reset_profiles")
        assert callable(resetter.reset_profiles)

    def test_profile_syncer_implements_protocol(self) -> None:
        assert issubclass(ProfileSyncAutomation, IProfileSyncProtocol)
        syncer = ProfileSyncAutomation()
        assert isinstance(syncer, IProfileSyncProtocol)
        assert hasattr(syncer, "get_or_create_sync_code")
        assert hasattr(syncer, "join_sync_chain")
        assert hasattr(syncer, "get_sync_status")
        assert callable(syncer.get_or_create_sync_code)
        assert callable(syncer.join_sync_chain)
        assert callable(syncer.get_sync_status)

    def test_profile_renamer_implements_protocol(self) -> None:
        assert issubclass(ProfileRenamer, IProfileRenamerProtocol)
        renamer = ProfileRenamer()
        assert isinstance(renamer, IProfileRenamerProtocol)
        assert hasattr(renamer, "rename_profile")
        assert callable(renamer.rename_profile)

    def test_profile_reconciler_implements_protocol(self) -> None:
        assert issubclass(ProfileReconciler, IProfileReconcilerProtocol)
        reconciler = ProfileReconciler()
        assert isinstance(reconciler, IProfileReconcilerProtocol)
        assert hasattr(reconciler, "reconcile_profiles")
        assert callable(reconciler.reconcile_profiles)

    def test_profile_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(ProfileOrchestrator, IProfileAggregate)
        orchestrator = ProfileOrchestrator(
            lister=ProfileLister(),
            importer=ProfileImporter(),
            exporter=ProfileExporter(),
            resetter=ProfileResetter(),
            syncer=ProfileSyncAutomation(),
            renamer=ProfileRenamer(),
            reconciler=ProfileReconciler(),
        )
        assert isinstance(orchestrator, IProfileAggregate)
        assert hasattr(orchestrator, "execute")
        assert callable(orchestrator.execute)

    def test_all_abstract_methods_implemented(self) -> None:
        assert not inspect.isabstract(ProfileLister)
        assert not inspect.isabstract(ProfileImporter)
        assert not inspect.isabstract(ProfileExporter)
        assert not inspect.isabstract(ProfileResetter)
        assert not inspect.isabstract(ProfileSyncAutomation)
        assert not inspect.isabstract(ProfileRenamer)
        assert not inspect.isabstract(ProfileReconciler)
        assert not inspect.isabstract(ProfileOrchestrator)



