"""
Password Feature Module.

Re-exports public API from the internal src/ implementation.
"""
import sys

from .src import exporter, importer

sys.modules["modules.password.exporter"] = exporter
sys.modules["modules.password.importer"] = importer
sys.modules["modules.password.src.exporter"] = exporter
sys.modules["modules.password.src.importer"] = importer

from .src import (
    export_password_csvs,
    generate_password_csvs,
    import_password_csv,
)

__all__ = [
    "export_password_csvs",
    "exporter",
    "generate_password_csvs",
    "import_password_csv",
    "importer",
]
