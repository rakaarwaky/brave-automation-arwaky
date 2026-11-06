"""
Password Feature Module.

Re-exports public API from the internal src/ implementation.
"""

import sys

from .src import exporter, importer, lister, resetter

sys.modules["modules.password.exporter"] = exporter
sys.modules["modules.password.importer"] = importer
sys.modules["modules.password.lister"] = lister
sys.modules["modules.password.resetter"] = resetter
sys.modules["modules.password.src.exporter"] = exporter
sys.modules["modules.password.src.importer"] = importer
sys.modules["modules.password.src.lister"] = lister
sys.modules["modules.password.src.resetter"] = resetter

from .src import (
    export_password_csvs,
    import_password_csv,
    list_credentials,
    reset_all_passwords,
)

__all__ = [
    "export_password_csvs",
    "exporter",
    "import_password_csv",
    "importer",
    "list_credentials",
    "lister",
    "reset_all_passwords",
    "resetter",
]
