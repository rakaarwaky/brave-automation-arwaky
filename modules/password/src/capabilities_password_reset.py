"""Password Resetter Capability for Brave browser profiles."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_password_crypto import reset_profile_logins
from modules.shared.src.common.utility_profile_discovery import (
    brave_user_data_dir,
    get_existing_brave_profiles,
)
from modules.shared.src.password.contract_password_protocol import (
    IPasswordResetterProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class PasswordResetter(IPasswordResetterProtocol):
    """Capability implementing browser password database reset."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def reset_all_passwords(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        """Wipe all saved passwords across all browser profiles."""
        return reset_all_passwords(user_data_dir=user_data_dir)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "PasswordResetter()"


def reset_all_passwords(
    user_data_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Wipe all saved passwords from Login Data across all Brave profiles."""
    base = Path(user_data_dir).expanduser() if user_data_dir else brave_user_data_dir()
    if not base.is_dir():
        logger.warning("Brave user data directory does not exist", path=str(base))
        return {"profiles_reset": 0, "total_deleted": 0, "details": {}}

    profile_names = get_existing_brave_profiles(base)
    for child in base.iterdir():
        if (
            child.is_dir()
            and (child / "Login Data").is_file()
            and child.name not in profile_names
        ):
            profile_names.append(child.name)

    profile_dirs: list[Path] = []
    for name in profile_names:
        try:
            dir_name = ProfileDirectory(name).value
        except (ValueError, TypeError):
            dir_name = name
        profile_dirs.append(base / dir_name)
    results = reset_profile_logins(profile_dirs)

    total_deleted = sum(results.values())
    profiles_reset = sum(1 for cnt in results.values() if cnt > 0)

    logger.info(
        "Reset passwords across Brave profiles",
        profiles_count=len(profile_dirs),
        profiles_reset=profiles_reset,
        total_deleted=total_deleted,
    )

    return {
        "profiles_reset": profiles_reset,
        "total_deleted": total_deleted,
        "details": results,
    }
