"""
Native Password Manager Package for Brave Browser.

All password layers live flat in this directory (AES701): agent_*,
capabilities_*, its own contract_* files, and root_*.
"""

from . import capabilities_password_exporter as exporter
from . import capabilities_password_importer as importer
from . import capabilities_password_lister as lister
from . import capabilities_password_reset as resetter
from .agent_password_orchestrator import PasswordOrchestrator
from .capabilities_password_exporter import export_password_csvs
from .capabilities_password_importer import import_password_csv
from .capabilities_password_lister import list_credentials
from .capabilities_password_reset import reset_all_passwords
from .contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
)
from .root_password_container import PasswordContainer
from .utility_password_crypto import (
    current_chrome_timestamp,
    decrypt_brave_password,
    encrypt_brave_password,
    get_brave_encryption_key,
    init_login_data_db,
    reset_profile_logins,
    sync_credentials_to_profile_logins,
)

__all__ = [
    "IPasswordExporterProtocol",
    "IPasswordImporterProtocol",
    "IPasswordListerProtocol",
    "IPasswordResetterProtocol",
    "PasswordContainer",
    "PasswordOrchestrator",
    "current_chrome_timestamp",
    "decrypt_brave_password",
    "encrypt_brave_password",
    "export_password_csvs",
    "exporter",
    "get_brave_encryption_key",
    "import_password_csv",
    "importer",
    "init_login_data_db",
    "list_credentials",
    "lister",
    "reset_all_passwords",
    "reset_profile_logins",
    "resetter",
    "sync_credentials_to_profile_logins",
]
