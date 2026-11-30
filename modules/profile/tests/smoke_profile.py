"""Smoke tests for the profile feature's public surface."""

from __future__ import annotations

from pathlib import Path

from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)

from modules.shared.src.common.taxonomy_common_vo import ProfileRequest, ProfileResponse


def test_profile_protocols_are_public() -> None:
    """Every profile capability protocol is a public abstract contract."""
    for protocol in (
        IProfileListerProtocol,
        IProfileImporterProtocol,
        IProfileExporterProtocol,
        IProfileResetterProtocol,
        IProfileSyncProtocol,
    ):
        assert protocol.__name__.startswith("IProfile")
        abstract_methods = getattr(protocol, "__abstractmethods__", frozenset())
        assert len(abstract_methods) > 0


def test_profile_aggregate_contract_is_public() -> None:
    """The profile aggregate exposes a single execute entry point."""
    assert IProfileAggregate.__name__ == "IProfileAggregate"
    assert "execute" in IProfileAggregate.__abstractmethods__


def test_profile_request_ops_are_public() -> None:
    """ProfileRequest carries the documented operation vocabulary."""
    request = ProfileRequest(op="list_profiles")
    assert request.op == "list_profiles"
    response = ProfileResponse(op="list_profiles", ok=True, payload={})
    assert response.error is None


def test_profile_capability_classes_exist() -> None:
    """Capability classes are importable from the feature package."""
    from modules.profile.src.capabilities_profile_exporter import ProfileExporter
    from modules.profile.src.capabilities_profile_importer import ProfileImporter
    from modules.profile.src.capabilities_profile_lister import ProfileLister
    from modules.profile.src.capabilities_profile_reset import ProfileResetter
    from modules.profile.src.capabilities_profile_sync import ProfileSyncAutomation

    for capability in (
        ProfileLister,
        ProfileImporter,
        ProfileExporter,
        ProfileResetter,
        ProfileSyncAutomation,
    ):
        assert isinstance(capability.__name__, str)


def test_profile_orchestrator_and_container_exist() -> None:
    """The orchestrator and DI container are importable public classes."""
    from modules.profile.src.root_profile_container import ProfileContainer

    assert callable(ProfileContainer().get_aggregate)
    assert Path is not None
