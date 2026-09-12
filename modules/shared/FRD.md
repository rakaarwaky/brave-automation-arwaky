# FRD — Shared Foundation Module (`modules/shared`)

## System Overview

The Shared Foundation module provides foundational domain abstractions, value objects, error hierarchies, domain contracts (protocols and aggregate ABCs), XDG directory resolution, structured logging with secret redaction, browser process guards, Chromium password cryptography, and permission-hardened filesystem helpers required across all `baa` feature modules.

```text
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                 modules/shared                                  │
├───────────────────────┬─────────────────────────┬───────────────────────────────┤
│      Taxonomies       │        Contracts        │           Utilities           │
├───────────────────────┼─────────────────────────┼───────────────────────────────┤
│ constants, VOs,       │ Pure ABC Protocols &    │ fs (0700/0600), structlog,    │
│ error hierarchies     │ Aggregate interfaces    │ guard, crypto, discovery,     │
│ (XDG, Chromium, D-Bus)│ (profile, pwd, browser) │ credential, totp, path        │
└───────────────────────┴─────────────────────────┴───────────────────────────────┘
```

## Functional Requirements

### FR-001: Strict XDG Base Directory Resolution & Atomic I/O

- **Description**: Resolves application base directories strictly adhering to the Linux XDG Base Directory Specification (v0.8) and enforces umask-independent private permissions (`0700` for directories, `0600` for secret files) with crash-safe atomic operations.
- **Input**: Environment variable name (`XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME`), optional environment mapping, target paths and contents.
- **Output**: Canonicalized `pathlib.Path` pointing to vendor subdirectories (`baa/`), verified private permissions.
- **Business Rules**:
  - Unset or empty environment variable falls back to platform default.
  - Relative paths emit a `RuntimeWarning` and fall back to platform default.
  - Absolute paths are canonicalized via `Path.resolve()` to prevent directory traversal (`..`).
  - Created directories and new parent directories are created with `mode=0700` and tightened.
  - Secret files created via `write_private_text` use a temporary file created with mode `0600` and committed atomically via `os.replace` to prevent torn reads/writes.
  - File copying via `copy_private_file` streams in 64KB chunks and applies `O_NOFOLLOW` to prevent symlink traversal attacks.

### FR-002: Structured Observability & Sensitive Data Redaction

- **Description**: Enterprise structlog pipeline with dual output: formatted console output and persistent rotating file logging with automatic credential scrubbing.
- **Business Rules**:
  - Console renderer respects `NO_COLOR` / `FORCE_COLOR` environment variables.
  - File logging writes to `$XDG_STATE_HOME/baa/log/app.log` using a rotating handler (max 5MB, 3 backups) opened with mode `0600`.
  - Sensitive key-value pairs (`password`, `token`, `secret`, `key`) are automatically redacted in structured event logs.
  - File logging can be completely disabled via `BAA_NO_FILE_LOG=1`.
  - Log level is configurable via `BAA_LOG_LEVEL` (default: `INFO`).

### FR-003: Browser Process Safety & Liveness Guard Utility

- **Description**: Stateless technical utility (`utility_profile_guard.py`) that inspects browser socket files (`SingletonSocket`) and lock files (`SingletonLock`) to determine if the browser is currently running and holding the profile directory before mutations occur.
- **Input**: Target browser user-data directory (`Path`).
- **Output**: `bool | None`: `True` if browser is active, `False` if confirmed closed, `None` if unverified.
- **Business Rules**:
  - Probes `SingletonSocket` connection first; if a socket connection succeeds, the browser is running.
  - Inspects `SingletonLock` symlink target; verifies host matches local machine and probes PID liveness (`kill(pid, 0)`).
  - If the socket connection is refused and the PID is confirmed dead, considers the browser safe to mutate.
  - Used directly by `modules/profile` capabilities to guard against profile corruption.

### FR-004: Chromium Password Cryptography & SQLite Sync Utility

- **Description**: Technical crypto utility (`utility_password_crypto.py`) that interfaces with Linux Secret Service (via D-Bus) to retrieve the Chrome Safe Storage master key, performs AES OSCrypt `v11` encryption and decryption, and manages direct injection and wiping of credentials in Chromium `Login Data` SQLite databases.
- **Input**: Passwords, ciphertext bytes, credential mappings, profile directories.
- **Output**: Safe storage key (`bytes`), encrypted/decrypted passwords, sync/reset statistics.
- **Business Rules**:
  - Interrogates `org.freedesktop.secrets` / `secretstorage` collection for `"Brave Safe Storage"` or `"Chrome Safe Storage"`.
  - Derives AES-128-CBC key using PBKDF2 HMAC-SHA1 with salt `"saltysalt"` and 1 iteration.
  - Prepends `v11` signature to encrypted ciphertext with PKCS#7 padding.
  - Directly executes atomic SQLite queries (`DELETE FROM logins`, `INSERT INTO logins`) on profile `Login Data` databases without GUI interaction.

### FR-005: Profile Credential & CSV Parsing Utilities

- **Description**: Robust validation and parsing utilities for profile names, master identity CSVs (`profile.csv`), and Chromium native password CSVs (`passwords.csv`).
- **Input**: CSV file paths, profile names, dictionary mappings.
- **Output**: `ProfileCreds` value objects, validated profile strings.
- **Business Rules**:
  - Validates profile names against directory traversal (`..`), path separators (`/`, `\`), leading dots/hyphens, and reserved filenames.
  - Parses `profile.csv` (`no,profile,username,password`, optional `totp`/`2fa`).
  - Parses Chromium native `passwords.csv` (`username,password,sites,note`).
  - Supports UTF-8 and UTF-8-BOM encodings transparently.

### FR-006: RFC 6238 TOTP Two-Factor Authentication Utility

- **Description**: Lightweight RFC 6238 compliant Time-based One-Time Password computation utility (`utility_common_totp.py`).
- **Input**: Base32 secret string, optional timestamp.
- **Output**: 6-digit numeric TOTP code string.
- **Business Rules**:
  - Validates Base32 formatting and sanitizes padding characters.
  - Generates standard HMAC-SHA1 30-second time-step codes with dynamic truncation.

### FR-007: Domain Contracts & Taxonomy Foundation

- **Description**: Defines formal Protocol ABCs and Aggregate ABCs establishing strict boundaries across all modules, along with immutable domain Value Objects (`ProfileName`, `ProfileCreds`, `BrowserKind`, `PortNumber`, `ProfileOutcome`) and custom exception hierarchies.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `resolve_base_dir(env_var, environ, vendor)` | `str`, `Mapping[str, str]`, `bool` | `Path` | Resolve XDG base path strictly with canonicalization |
| `ensure_private_dir(path)` | `Path` | `Path` | Ensure directory exists with `0700` mode |
| `write_private_text(path, content)` | `Path`, `str` | `Path` | Atomically write text with `0600` mode (tempfile + `os.replace`) |
| `copy_private_file(src, dst)` | `Path`, `Path` | `Path` | Stream copy with destination forced to `0600` and `O_NOFOLLOW` |
| `setup_logger(name)` | `str` | `BoundLogger` | Initialize structlog with console & lazy rotating file handler |
| `brave_is_running(user_data_dir)` | `Path \| str \| None` | `bool \| None` | Check if browser process is running via socket and lock |
| `socket_live(path)` | `Path` | `bool \| None` | Probe AF_UNIX listener liveness |
| `pid_alive(pid_text)` | `str` | `bool \| None` | Probe PID liveness via `kill(pid, 0)` |
| `get_brave_safe_storage_key()` | None | `bytes` | Retrieve Brave Safe Storage master key via Linux Secret Service |
| `encrypt_password_v11(plaintext, key)` | `str`, `bytes \| None` | `bytes` | Encrypt password to Chromium v11 OSCrypt format |
| `decrypt_password_v11(ciphertext, key)` | `bytes`, `bytes \| None` | `str` | Decrypt Chromium v11 OSCrypt password |
| `sync_credentials_to_profile_logins(...)` | `list[Path]`, `Mapping[str, ProfileCreds]` | `dict[str, int]` | Write encrypted credentials into profile Login Data SQLite DBs |
| `reset_profile_logins(profile_dirs)` | `list[Path]` | `dict[str, int]` | Delete all logins from profile Login Data SQLite DBs |
| `validate_profile_name(name)` | `str` | `ProfileName` | Validate profile name against path traversal and reserved names |
| `load_profile_credentials_from_csv(path)` | `Path` | `dict[str, ProfileCreds]` | Parse credentials from profile.csv or passwords.csv |
| `generate_totp_code(secret, timestamp)` | `str`, `float \| None` | `str` | Compute 6-digit RFC 6238 TOTP code |

## Integration Points

- **Internal**: Imported across all modules (`profile`, `password`, `browser`, `google`, `workspace`, `cli`).
- **External**:
  - Linux Secret Service D-Bus interface (`org.freedesktop.secrets`).
  - Chromium filesystem state (`SingletonSocket`, `SingletonLock`, `Login Data` SQLite).

## Non-functional Requirements (Detailed)

- **Performance**: Base directories resolved in `< 1ms`. AES encryption / decryption of 100 credentials completes in `< 30ms`.
- **Security**: Strict POSIX file mask enforcement (`0700`/`0600`), `O_NOFOLLOW` symlink defense, atomic file replacement, and automatic credential scrubbing in logs.

## Test Scenarios / QA Checklist

- [x] Resolving absolute custom XDG paths returns custom path + `baa` (`tests/acceptance_xdg_compliance.py`).
- [x] Directory creation sets `0700` mode and file writes set `0600` mode (`tests/acceptance_xdg_compliance.py`).
- [x] Atomic write replaces destination without leaving temporary artifacts (`tests/acceptance_xdg_compliance.py`).
- [x] Socket and PID probes detect running vs closed browser state accurately (`tests/unit_profile_provisioning.py`).
- [x] Chromium v11 OSCrypt encrypts and decrypts passwords reliably (`tests/unit_password_manager.py`).
- [x] Direct SQLite injection and wipe operations succeed without database corruption (`tests/unit_password_manager.py`).
- [x] RFC 6238 TOTP generation matches standard RFC test vectors (`tests/unit_totp_rfc.py`).

## Reference

- PRD: [PRD.md](../PRD.md)

