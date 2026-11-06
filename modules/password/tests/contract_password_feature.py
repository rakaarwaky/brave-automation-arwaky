"""Contract: password protocol ABCs are abstract and not instantiable directly."""
from __future__ import annotations

import inspect

from modules.shared.src.password.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
)


class TestPasswordContract:
    def test_exporter_is_abstract(self) -> None:
        assert inspect.isabstract(IPasswordExporterProtocol)

    def test_importer_is_abstract(self) -> None:
        assert inspect.isabstract(IPasswordImporterProtocol)

    def test_lister_is_abstract(self) -> None:
        assert inspect.isabstract(IPasswordListerProtocol)

    def test_resetter_is_abstract(self) -> None:
        assert inspect.isabstract(IPasswordResetterProtocol)
