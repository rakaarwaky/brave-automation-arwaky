"""Brave Profile Management implementation package.

All profile layers live flat in this directory (AES701): agent_*,
capabilities_*, its own contract_* and utility_* files, and root_*.
Shared multi-consumer utilities (discovery, credential, guard) are
consumed through the shared kernel at ``modules.shared.src``.
"""

from modules.feature_9router.src.utility_profile_credential import (
    parse_profile_credentials,
    validate_profile_name,
)
from modules.feature_9router.src.utility_profile_guard import brave_is_running
from modules.shared.src import utility_profile_discovery as discovery
from modules.shared.src.taxonomy_common_constant import (
    SUPPORTED_BROWSERS,
    USER_DATA_DIR_ENV,
)
from modules.shared.src.utility_profile_discovery import (
    brave_user_data_dir,
    browser_user_data_dir,
    candidate_user_data_dirs,
    candidate_user_data_dirs_for_browser,
    discover_profiles,
    display_name_index,
    get_existing_brave_profiles,
    local_state_path,
    read_local_state,
)

from . import capabilities_profile_exporter as exporter
from . import capabilities_profile_importer as importer
from . import capabilities_profile_lister as lister
from . import capabilities_profile_reconciler as reconciler
from . import capabilities_profile_renamer as renamer
from . import capabilities_profile_reset as resetter
from . import capabilities_profile_sync as sync
from . import utility_profile_mutation as mutation
from . import utility_profile_sync as sync_util
from .agent_profile_orchestrator import ProfileOrchestrator
from .capabilities_profile_exporter import ProfileExporter
from .capabilities_profile_importer import (
    ProfileImporter,
    ensure_profiles,
)
from .capabilities_profile_lister import ProfileLister
from .capabilities_profile_reset import ProfileResetter
from .contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileReconcilerProtocol,
    IProfileRenamerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)
from .root_profile_container import ProfileContainer
from .utility_profile_mutation import (
    is_profile_data_dir,
    rename_profile_dir,
    safe_prune_unknown,
)

__all__ = [
    "SUPPORTED_BROWSERS",
    "USER_DATA_DIR_ENV",
    "IProfileExporterProtocol",
    "IProfileImporterProtocol",
    "IProfileListerProtocol",
    "IProfileReconcilerProtocol",
    "IProfileRenamerProtocol",
    "IProfileResetterProtocol",
    "IProfileSyncProtocol",
    "ProfileContainer",
    "ProfileExporter",
    "ProfileImporter",
    "ProfileLister",
    "ProfileOrchestrator",
    "ProfileResetter",
    "brave_is_running",
    "brave_user_data_dir",
    "browser_user_data_dir",
    "candidate_user_data_dirs",
    "candidate_user_data_dirs_for_browser",
    "discover_profiles",
    "discovery",
    "display_name_index",
    "ensure_profiles",
    "exporter",
    "get_existing_brave_profiles",
    "importer",
    "is_profile_data_dir",
    "lister",
    "local_state_path",
    "mutation",
    "parse_profile_credentials",
    "read_local_state",
    "reconciler",
    "rename_profile_dir",
    "renamer",
    "resetter",
    "safe_prune_unknown",
    "sync",
    "sync_util",
    "validate_profile_name",
]
