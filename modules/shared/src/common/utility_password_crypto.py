"""Password cryptography and Chromium Login Data database utilities for Brave Automation.

Stateless standalone functions only.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import logging
import os
import sqlite3
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Final

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from modules.shared.src.common.taxonomy_common_vo import ProfileCreds

_log = logging.getLogger(__name__)

_SALT: Final[bytes] = b"saltysalt"
_FALLBACK_PASSWORD: Final[bytes] = b"peanuts"
_IV: Final[bytes] = b" " * 16
_WINDOWS_EPOCH_DELTA_MICROSECONDS: Final[int] = 11644473600 * 1_000_000

_CREATE_LOGINS_TABLE_SQL: Final[str] = """
CREATE TABLE IF NOT EXISTS logins (
    origin_url VARCHAR NOT NULL,
    action_url VARCHAR,
    username_element VARCHAR,
    username_value VARCHAR,
    password_element VARCHAR,
    password_value BLOB,
    submit_element VARCHAR,
    signon_realm VARCHAR NOT NULL,
    date_created INTEGER NOT NULL,
    blacklisted_by_user INTEGER NOT NULL,
    scheme INTEGER NOT NULL,
    password_type INTEGER,
    times_used INTEGER,
    form_data BLOB,
    display_name VARCHAR,
    icon_url VARCHAR,
    federation_url VARCHAR,
    skip_zero_click INTEGER,
    generation_upload_status INTEGER,
    possible_username_pairs BLOB,
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_last_used INTEGER NOT NULL DEFAULT 0,
    moving_blocked_for BLOB,
    date_password_modified INTEGER NOT NULL DEFAULT 0,
    sender_email VARCHAR,
    sender_name VARCHAR,
    date_received INTEGER,
    sharing_notification_displayed INTEGER NOT NULL DEFAULT 0,
    keychain_identifier BLOB,
    sender_profile_image_url VARCHAR,
    date_last_filled INTEGER NOT NULL DEFAULT 0,
    actor_login_approved INTEGER NOT NULL DEFAULT 0,
    UNIQUE (origin_url, username_element, username_value, password_element, signon_realm)
)
"""

_CREATE_META_TABLE_SQL: Final[str] = """
CREATE TABLE IF NOT EXISTS meta (
    key VARCHAR NOT NULL UNIQUE PRIMARY KEY,
    value LONGVARCHAR
)
"""


def _get_key_from_system_dbus() -> bytes | None:
    """Query Secret Service via system python if dbus is not in current virtualenv."""
    import subprocess  # nosec B404

    try:
        res = subprocess.run(  # nosec
            [
                "/usr/bin/python3",
                "-c",
                (
                    "import dbus\n"
                    "bus = dbus.SessionBus()\n"
                    "service = bus.get_object('org.freedesktop.secrets', '/org/freedesktop/secrets')\n"
                    "secrets_iface = dbus.Interface(service, 'org.freedesktop.Secret.Service')\n"
                    "unlocked, _ = secrets_iface.SearchItems({'application': 'brave'})\n"
                    "if not unlocked:\n"
                    "    unlocked, _ = secrets_iface.SearchItems({'application': 'chromium'})\n"
                    "if unlocked:\n"
                    "    session_path = secrets_iface.OpenSession('plain', dbus.String('', variant_level=1))[1]\n"
                    "    item = bus.get_object('org.freedesktop.secrets', unlocked[0])\n"
                    "    item_iface = dbus.Interface(item, 'org.freedesktop.Secret.Item')\n"
                    "    secret_tuple = item_iface.GetSecret(session_path)\n"
                    "    import sys\n"
                    "    sys.stdout.buffer.write(bytes(secret_tuple[2]))\n"
                ),
            ],
            capture_output=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout:
            return res.stdout
    except (subprocess.SubprocessError, OSError, TimeoutError) as exc:
        _log.debug("System dbus query failed: %s", exc)
    return None


def get_brave_encryption_key() -> bytes:
    """Retrieve Brave Safe Storage encryption key via D-Bus or fallback password."""
    # 1. Attempt retrieval from Secret Service via D-Bus (Brave on Linux)
    try:
        dbus = importlib.import_module("dbus")

        bus = dbus.SessionBus()
        service = bus.get_object("org.freedesktop.secrets", "/org/freedesktop/secrets")
        secrets_iface = dbus.Interface(service, "org.freedesktop.Secret.Service")
        unlocked, _ = secrets_iface.SearchItems({"application": "brave"})
        if not unlocked:
            unlocked, _ = secrets_iface.SearchItems({"application": "chromium"})
        if unlocked:
            session_path = secrets_iface.OpenSession(
                "plain", dbus.String("", variant_level=1)
            )[1]
            item = bus.get_object("org.freedesktop.secrets", unlocked[0])
            item_iface = dbus.Interface(item, "org.freedesktop.Secret.Item")
            secret_tuple = item_iface.GetSecret(session_path)
            raw_key = bytes(secret_tuple[2])
            if raw_key:
                return hashlib.pbkdf2_hmac("sha1", raw_key, _SALT, 1, 16)
    except (ImportError, OSError, RuntimeError, AttributeError, KeyError) as exc:
        _log.debug("Direct dbus secret retrieval failed: %s", exc)

    # 2. Attempt retrieval via system python if virtualenv lacks dbus
    sys_key = _get_key_from_system_dbus()
    if sys_key:
        return hashlib.pbkdf2_hmac("sha1", sys_key, _SALT, 1, 16)

    # 3. Chromium Linux standard fallback password
    return hashlib.pbkdf2_hmac("sha1", _FALLBACK_PASSWORD, _SALT, 1, 16)


def encrypt_brave_password(plain_password: str, key: bytes | None = None) -> bytes:
    """Encrypt a plaintext password using Chromium AES-128-CBC with v11 prefix."""
    enc_key = key if key is not None else get_brave_encryption_key()
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(plain_password.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(enc_key), modes.CBC(_IV))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()
    return b"v11" + ciphertext


def decrypt_brave_password(enc_password: bytes, key: bytes | None = None) -> str:
    """Decrypt a Chromium AES-128-CBC password."""
    if not (enc_password.startswith((b"v11", b"v10"))):
        return enc_password.decode("utf-8", errors="replace")

    enc_key = key if key is not None else get_brave_encryption_key()
    raw_cipher = enc_password[3:]
    cipher = Cipher(algorithms.AES(enc_key), modes.CBC(_IV))
    decryptor = cipher.decryptor()
    padded = decryptor.update(raw_cipher) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    plaintext = unpadder.update(padded) + unpadder.finalize()
    return plaintext.decode("utf-8")


def current_chrome_timestamp() -> int:
    """Return microseconds since January 1, 1601 (Windows/Chromium epoch)."""
    return int((time.time() * 1_000_000) + _WINDOWS_EPOCH_DELTA_MICROSECONDS)


def init_login_data_db(db_path: Path) -> None:
    """Initialize SQLite database with required logins and meta tables if not present."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        with conn:
            conn.execute(_CREATE_LOGINS_TABLE_SQL)
            conn.execute(_CREATE_META_TABLE_SQL)
            conn.execute(
                "INSERT OR IGNORE INTO meta (key, value) VALUES ('version', '43'), ('last_compatible_version', '40')"
            )
    finally:
        conn.close()


def sync_credentials_to_profile_logins(
    profile_dirs: list[Path],
    creds: Mapping[str, ProfileCreds],
    key: bytes | None = None,
) -> list[str]:
    """Synchronize credentials into Login Data SQLite database for all specified profiles."""
    if not creds:
        return []

    enc_key = key if key is not None else get_brave_encryption_key()
    updated_profiles: list[str] = []
    now_ts = current_chrome_timestamp()

    # Pre-encrypt credentials for efficiency across profiles
    precomputed: list[tuple[str, str, str, bytes]] = []
    for c in creds.values():
        username = (c.get("username") or "").strip()
        password = c.get("password") or ""
        raw_url = (c.get("url") or "").strip()
        if not username or not password:
            continue
        origin = (
            raw_url
            if raw_url.startswith(("http://", "https://"))
            else "https://accounts.google.com"
        )
        if not origin.endswith("/"):
            origin = f"{origin}/"
        realm = origin
        enc_blob = encrypt_brave_password(password, enc_key)
        precomputed.append((origin, realm, username, enc_blob))

    if not precomputed:
        return []

    for p_dir in profile_dirs:
        db_file = p_dir / "Login Data"
        try:
            if not db_file.is_file():
                init_login_data_db(db_file)
                os.chmod(str(db_file), 0o600)

            conn = sqlite3.connect(str(db_file), timeout=3.0)
            try:
                with conn:
                    for origin, realm, username, enc_blob in precomputed:
                        conn.execute(
                            """
                            INSERT INTO logins (
                                origin_url, action_url, username_element, username_value,
                                password_element, password_value, submit_element, signon_realm,
                                date_created, blacklisted_by_user, scheme, password_type,
                                times_used, form_data, display_name, icon_url, federation_url,
                                skip_zero_click, generation_upload_status, possible_username_pairs,
                                date_last_used, moving_blocked_for, date_password_modified,
                                sender_email, sender_name, date_received,
                                sharing_notification_displayed, keychain_identifier,
                                sender_profile_image_url, date_last_filled, actor_login_approved
                            ) VALUES (
                                ?, '', '', ?, '', ?, '', ?, ?, 0, 0, 0, 0, x'', '', '', '', 0, 0, x'00000000', 0, x'00000000', ?, '', '', 0, 0, x'', '', 0, 0
                            )
                            ON CONFLICT(origin_url, username_element, username_value, password_element, signon_realm)
                            DO UPDATE SET
                                password_value = excluded.password_value,
                                date_password_modified = excluded.date_password_modified,
                                possible_username_pairs = excluded.possible_username_pairs,
                                moving_blocked_for = excluded.moving_blocked_for
                            """,
                            (origin, username, enc_blob, realm, now_ts, now_ts),
                        )
                updated_profiles.append(p_dir.name)
            finally:
                conn.close()
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower():
                _log.debug("Database locked for profile %s: %s", p_dir.name, exc)
        except (sqlite3.Error, OSError, ValueError) as exc:
            _log.debug("Sync failed for profile %s: %s", p_dir.name, exc)

    return updated_profiles


def reset_profile_logins(profile_dirs: list[Path]) -> dict[str, int]:
    """Delete all logins across the specified profile directories.

    Returns a mapping of profile_name -> count of logins deleted.
    """
    results: dict[str, int] = {}
    for p_dir in profile_dirs:
        total_deleted = 0
        for db_name in ("Login Data", "Login Data For Account"):
            db_file = p_dir / db_name
            if not db_file.is_file():
                continue
            try:
                conn = sqlite3.connect(str(db_file), timeout=3.0)
                try:
                    cur = conn.cursor()
                    cur.execute("SELECT count(*) FROM logins")
                    count = cur.fetchone()[0]
                    if count > 0:
                        cur.execute("DELETE FROM logins")
                        conn.commit()
                        total_deleted += count
                        with contextlib.suppress(sqlite3.Error, OSError):
                            conn.execute("VACUUM")
                finally:
                    conn.close()
            except (sqlite3.Error, OSError) as exc:
                _log.debug("Reset failed for db %s: %s", db_file, exc)
        results[p_dir.name] = total_deleted
    return results
