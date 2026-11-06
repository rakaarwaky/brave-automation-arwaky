"""Contract: profile protocol ABCs are abstract."""
from __future__ import annotations

import inspect

from modules.shared.src.profile.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)


class TestProfileContract:
    def test_lister_is_abstract(self) -> None:
        assert inspect.isabstract(IProfileListerProtocol)

    def test_importer_is_abstract(self) -> None:
        assert inspect.isabstract(IProfileImporterProtocol)

    def test_exporter_is_abstract(self) -> None:
        assert inspect.isabstract(IProfileExporterProtocol)

    def test_resetter_is_abstract(self) -> None:
        assert inspect.isabstract(IProfileResetterProtocol)

    def test_syncer_is_abstract(self) -> None:
        assert inspect.isabstract(IProfileSyncProtocol)
