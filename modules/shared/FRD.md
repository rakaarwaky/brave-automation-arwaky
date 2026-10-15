# FRD — Shared Foundation Module (`modules/shared`)

## Reference

- PRD: [PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The Shared Foundation module provides foundational domain abstractions, value objects, error hierarchies, domain contracts (protocols and aggregate ABCs), XDG directory resolution, structured logging with secret redaction, browser process guards, Chromium password cryptography, and permission-hardened filesystem helpers required across all `baa` feature modules.

It is the innermost layer of the codebase: every feature module imports from it, and it imports nothing from any feature module.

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

### FR-SHARED-001: Resolve XDG Base Directories And Enforce Atomic Private I/O

- **Description**: Resolves application base directories strictly adhering to the Linux XDG Base Directory Specification (v0.8) and enforces umask-independent private permissions (`0700` for directories, `0600` for secret files) with crash-safe atomic operations.
- **Input**: Environment variable name (`XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME`), optional environment mapping, target paths and contents.
- **Output**: Canonicalized `pathlib.Path` pointing to vendor subdirectories (`baa/`), verified private permissions.
- **Business Rules**:
  - Unset or empty environment variable falls back to platform default (`~/.local/share`, `~/.config`, `~/.local/state`, `~/.cache`).
  - Relative paths emit a `RuntimeWarning` and fall back to platform default.
  - Absolute paths are canonicalized via `Path.resolve()` to prevent directory traversal (`..`).
  - Created directories and new parent directories are created with `mode=0700` and tightened.
  - Secret files created via `write_private_text` use a temporary file created with mode `0600` and committed atomically via `os.replace` to prevent torn reads/writes.
  - File copying via `copy_private_file` streams in 64KB chunks and applies `O_NOFOLLOW` to prevent symlink traversal attacks.
- **Edge Cases**:
  - Unset, empty, or relative `XDG_*` values all fall back to platform defaults under `RuntimeWarning`; resolution never raises for a bad environment value.
  - A pre-existing ancestor outside the vendor subtree (e.g. `~/.cache`) is never tightened, only directories this module creates.
  - An existing directory that is already private is left untouched; one with looser permissions is tightened to `0700` non-fatally.
  - `O_NOFOLLOW` is resolved via `getattr` so the copy path still works on filesystems lacking the flag.
- **Error Handling**:
  - Directory creation and permission tightening failures are logged as warnings and never propagated, so a read-only subtree degrades instead of aborting a run.
  - A relative environment value is reported through `RuntimeWarning` and the fallback path is returned, keeping resolution total.

### FR-SHARED-002: Provide Structured Observability With Sensitive Data Redaction

- **Description**: Enterprise structlog pipeline with dual output: formatted console output and persistent rotating file logging with automatic credential scrubbing.
- **Input**: Logger name (`str`, default `baa`), plus the `BAA_LOG_LEVEL`, `BAA_NO_FILE_LOG`, `NO_COLOR`, and `FORCE_COLOR` environment variables.
- **Output**: An initialised structlog bound logger emitting to console and, unless disabled, to a rotating private file.
- **Business Rules**:
  - Console renderer respects `NO_COLOR` / `FORCE_COLOR` environment variables.
  - File logging writes to `$XDG_STATE_HOME/baa/log/app.log` using a rotating handler (max 5MB, 3 backups) opened with mode `0600`.
  - Sensitive key-value pairs (`password`, `token`, `secret`, `key`) are automatically redacted in structured event logs.
  - File logging can be completely disabled via `BAA_NO_FILE_LOG=1`.
  - Log level is configurable via `BAA_LOG_LEVEL` (default: `INFO`).
- **Edge Cases**:
  - An unrecognized `BAA_LOG_LEVEL` value falls back to `INFO` rather than raising.
  - With `BAA_NO_FILE_LOG=1` no file handler is created and no log file is touched.
  - Colour is forced on or off only when the corresponding environment variable is set; otherwise the terminal capability is detected.
- **Error Handling**:
  - The rotating file handler is created lazily, so a filesystem that cannot accept the log path does not break logger initialisation at import time.
  - Redaction is applied before any sink, so an unredactable value never reaches console or file.

### FR-SHARED-003: Guard Profile Mutations Against Running Browsers

- **Description**: A stateless liveness guard that inspects browser socket files (`SingletonSocket`) and lock files (`SingletonLock`) to determine if the browser is currently running and holding the profile directory before mutations occur.
- **Input**: Target browser user-data directory (`Path`).
- **Output**: `bool | None`: `True` if browser is active, `False` if confirmed closed, `None` if unverified.
- **Business Rules**:
  - Probes `SingletonSocket` connection first; if a socket connection succeeds, the browser is running.
  - Inspects `SingletonLock` symlink target; verifies host matches local machine and probes PID liveness (`kill(pid, 0)`).
  - If the socket connection is refused and the PID is confirmed dead, considers the browser safe to mutate.
  - Used directly by `modules/profile` capabilities to guard against profile corruption.
- **Edge Cases**:
  - `None` (unverified) is returned when the lock file's host does not match the local machine or the PID cannot be confirmed dead or alive.
  - A missing user-data directory yields a non-running verdict rather than raising.
  - `close_running_brave` reports failure when no live process can be found to terminate.
- **Error Handling**:
  - All probes (`socket_live`, `pid_alive`, `brave_is_running`) return `bool | None` and swallow `OSError`, so a permissions or filesystem failure surfaces as "unverified", never as an exception.
  - A `None` result must be treated by callers as "do not mutate", i.e. fail safe.

### FR-SHARED-004: Provide Chromium Password Cryptography And SQLite Sync

- **Description**: A technical crypto utility that interfaces with Linux Secret Service (via D-Bus) to retrieve the Chrome Safe Storage master key, performs AES OSCrypt `v11` encryption and decryption, and manages direct injection and wiping of credentials in Chromium `Login Data` SQLite databases.
- **Input**: Passwords, ciphertext bytes, credential mappings, profile directories.
- **Output**: Encrypted `v11` ciphertext bytes, decrypted plaintext strings, and per-profile write/wipe counts as `dict[str, int]`.
- **Business Rules**:
  - Interrogates `org.freedesktop.secrets` / `secretstorage` collection for `"Brave Safe Storage"` or `"Chrome Safe Storage"`.
  - Derives AES-128-CBC key using PBKDF2 HMAC-SHA1 with salt `"saltysalt"` and 1 iteration.
  - Prepends `v11` signature to encrypted ciphertext with PKCS#7 padding.
  - Directly executes atomic SQLite queries (`DELETE FROM logins`, `INSERT INTO logins`) on profile `Login Data` databases without GUI interaction.
- **Edge Cases**:
  - When the Secret Service key is unavailable, a hardcoded fallback password (`peanuts`) derives the key so encryption still produces a decryptable payload.
  - A missing `Login Data` database is initialised with the required `logins` and `meta` schemas before any write.
  - An empty sync mapping is a no-op returning zero counts per profile.
  - Decryption of an empty ciphertext returns an empty string rather than raising.
- **Error Handling**:
  - Key retrieval failure raises `BraveBrowserError` describing the unavailable D-Bus interface.
  - A malformed ciphertext that cannot be unpadded or decrypted surfaces as a `PasswordManagerError`, never as corrupted database state.
  - Per-profile sync failures are aggregated into the returned count mapping instead of aborting the whole batch.

### FR-SHARED-005: Validate And Parse Profile Credentials And CSV Files

- **Description**: Robust validation and parsing utilities for profile names, master identity CSVs (`profile.csv`), and Chromium native password CSVs (`passwords.csv`).
- **Input**: CSV file paths, profile names, dictionary mappings.
- **Output**: `ProfileCreds` value objects, validated profile strings.
- **Business Rules**:
  - Validates profile names against directory traversal (`..`), path separators (`/`, `\`), leading dots/hyphens, and reserved filenames.
  - Parses `profile.csv` (`no,profile,username,password`, optional `totp`/`2fa`).
  - Parses Chromium native `passwords.csv` (`username,password,sites,note`).
  - Supports UTF-8 and UTF-8-BOM encodings transparently.
- **Edge Cases**:
  - A UTF-8-BOM file is detected and decoded identically to a plain UTF-8 file.
  - A missing CSV file yields an empty credential mapping rather than raising.
  - An optional `totp`/`2fa` column that is absent or blank leaves the credential record without a TOTP secret.
  - Control characters and over-long names (beyond 255 bytes) are rejected by validation.
  - Sorting helpers accept unsorted or partially keyed records and return a deterministic order.
- **Error Handling**:
  - An invalid profile name raises `ProfileError` with the specific violation (traversal, separator, reserved name).
  - An unreadable or non-CSV file raises `ConfigurationError`, naming the offending path.

### FR-SHARED-006: Compute RFC 6238 TOTP Two-Factor Codes

- **Description**: A lightweight RFC 6238 compliant Time-based One-Time Password computation utility.
- **Input**: Base32 secret string, optional timestamp.
- **Output**: 6-digit numeric TOTP code string.
- **Business Rules**:
  - Validates Base32 formatting and sanitizes padding characters.
  - Generates standard HMAC-SHA1 30-second time-step codes with dynamic truncation.
- **Edge Cases**:
  - Whitespace, hyphens, and missing `=` padding inside the secret are stripped or repaired before decoding.
  - A timestamp in the past or future still yields a deterministic code for that counter, so tests can pin time.
  - An all-whitespace secret is rejected rather than producing a degenerate code.
- **Error Handling**:
  - An empty or non-base32 secret raises `ConfigurationError` with a message distinguishing the two causes.

### FR-SHARED-007: Publish Domain Contracts And Shared Taxonomy

- **Description**: Defines formal Protocol ABCs and Aggregate ABCs establishing strict boundaries across all modules, along with immutable domain Value Objects (`ProfileName`, `ProfileCreds`, `BrowserKind`, `PortNumber`, `ProfileOutcome`) and custom exception hierarchies.
- **Input**: Nothing at runtime; the module is imported for its types. Callers construct `XxxRequest` envelopes with an `op` discriminant and operation-specific fields.
- **Output**: Imported ABCs, value objects, error classes, and `XxxResponse` envelopes carrying `op`, `ok`, `payload`, and `error`.
- **Business Rules**:
  - The feature prefix is `SHARED`. Requirement IDs are unique within the module and stable.
  - What other modules may call is limited to the Protocols and Aggregates published here; feature modules must not reach past them into each other's internals.
  - Value objects are immutable; aggregate request/response envelopes are the only shapes that cross an aggregate boundary.
- **Edge Cases**:
  - A negative `ProfileCount` or an out-of-range `PortNumber` is rejected at construction by `ValueError`, so no invalid VO can exist.
  - Instantiating any Protocol or Aggregate ABC directly raises `TypeError`.
  - A `SyncOutcome` record may carry a `None` error when the sync step succeeded.
  - Unrecognised `op` values on a request envelope are the caller's bug, not a runtime check here; the contract only declares the literal set.
- **Error Handling**:
  - Every error class derives from `BraveAutomationError`, which accepts a message plus optional machine-readable `code` and user-facing `hint`, defaulting to `None` when omitted.
  - The hierarchy partitions failure domains into `BraveBrowserError`, `ConfigurationError`, `ProfileError`, and `PasswordManagerError` so callers can catch by domain.

## API Contract

### Protocol API

Capacity contracts published as pure ABCs. Each row is one capability method the module exposes to a feature module; feature modules supply the concrete classes.

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `IProfileListerProtocol.discover_profiles()` | `user_data_dir: Path \| str \| None` | `dict[str, dict[str, Any]]` | `BraveBrowserError` | `profile.discover` | Discover profile directories and Local State metadata |
| `IProfileListerProtocol.get_existing_brave_profiles()` | `user_data_dir`, `browser_type: str` | `list[str]` | `BraveBrowserError` | `profile.list` | Return list of existing profile directory names |
| `IProfileImporterProtocol.import_profiles()` | `names: list[ProfileName \| str] \| None`, `user_data_dir`, `dry_run`, `assume_not_running`, `csv_path` | `list[ProfileOutcome]` | `BraveBrowserError`, `ProfileError` | `profile.import` | Import/provision designated profiles into Local State and filesystem |
| `IProfileExporterProtocol.export_profiles()` | `output_path`, `user_data_dir`, `browser_type: str` | `dict[str, Any]` | `BraveBrowserError` | `profile.export` | Export discovered browser profiles to CSV format |
| `IProfileResetterProtocol.reset_profiles()` | `names: list[str] \| None`, `user_data_dir`, `browser_type`, `assume_not_running` | `dict[str, Any]` | `BraveBrowserError`, `ProfileError` | `profile.reset` | Wipe non-default or specified profiles from browser Local State and filesystem |
| `IProfileSyncProtocol.get_or_create_sync_code()` | `page: Any`, `timeout_ms: int` | `str` | `BraveBrowserError` | `profile.sync_code` | Retrieve existing 24-word sync code or start a new sync chain and return the code |
| `IProfileSyncProtocol.join_sync_chain()` | `page`, `sync_code: str`, `sync_everything: bool`, `custom_categories`, `timeout_ms` | `bool` | `BraveBrowserError` | `profile.sync_join` | Join an existing sync chain with the provided 24-word code and configure sync categories |
| `IProfileSyncProtocol.get_sync_status()` | `page`, `timeout_ms: int` | `dict[str, Any]` | `BraveBrowserError` | `profile.sync_status` | Check sync enrollment status and configured sync types on page |
| `IProfileSyncProtocol.count_joined_profiles()` | `outcomes: list[dict[str, Any]]` | `ProfileCount` | `ValueError` on negative count | `profile.sync_count` | Count how many profile sync outcomes report a joined status |
| `IPasswordExporterProtocol.export_password_csvs()` | `creds: Mapping[str, ProfileCreds] \| None`, `output_all_dir`, `csv_path`, `output_file` | `dict[str, Any]` | `PasswordManagerError` | `password.export` | Generate and export password CSV |
| `IPasswordImporterProtocol.import_password_csv()` | `csv_path: Path \| str`, `sync_profiles: bool`, `user_data_dir` | `dict[str, ProfileCreds]` | `PasswordManagerError`, `ConfigurationError` | `password.import` | Import and parse a Chromium password CSV file |
| `IPasswordListerProtocol.list_credentials()` | `csv_path`, `environ: Mapping[str, str] \| None` | `dict[str, ProfileCreds]` | `ConfigurationError` | `password.list` | List configured credentials from CSV or environment |
| `IPasswordResetterProtocol.reset_all_passwords()` | `user_data_dir: Path \| str \| None` | `dict[str, Any]` | `PasswordManagerError` | `password.reset` | Wipe all saved passwords across all browser profiles |
| `IBrowserResolverProtocol.resolve_binary()` | `browser_type: BrowserKind \| str` | `tuple[str, list[str]]` | `BraveBrowserError` | `browser.resolve` | Detect and resolve browser executable binary and prefix arguments |
| `IBrowserSelectorProtocol.select_free_port()` | `base_port: PortNumber \| None` | `PortNumber` | `ValueError` on out-of-range port | `browser.port` | Scan and allocate an available TCP port for remote debugging |
| `IBrowserExecutorProtocol.execute_process()` | `binary: str`, `args: list[str]`, `port: PortNumber`, `profile`, `headless: bool` | `Any` | `BraveBrowserError` | `browser.start` | Spawn and monitor browser subprocess until debugging endpoint responds |
| `IBrowserExecutorProtocol.terminate_process()` | `proc: Any` | `None` | `BraveBrowserError` | `browser.stop` | Gracefully terminate or force-kill browser subprocess |
| `IBrowserExecutorProtocol.is_process_running()` | `proc: Any` | `bool` | none | `browser.liveness` | Check if browser process is currently active |
| `IBrowserConnectorProtocol.connect_cdp()` | `port: PortNumber` | `AbstractAsyncContextManager[Any]` | `BraveBrowserError` | `browser.cdp` | Establish CDP connection context yielding active Page |
| `IBrowserDriverProtocol.start()` | `profile: ProfileName \| str \| None`, `headless: bool` | `Any` | `BraveBrowserError` | `browser.start` | Start the browser process |
| `IBrowserDriverProtocol.stop()` | none | `None` | `BraveBrowserError` | `browser.stop` | Terminate the browser process |
| `IBrowserDriverProtocol.connect()` | none | `AbstractAsyncContextManager[Any]` | `BraveBrowserError` | `browser.cdp` | Establish CDP connection to running browser |
| `IGoogleLoginProtocol.login_google()` | `page: Any`, `creds: Mapping[str, str]`, `timeout_ms: int` | `dict[str, Any]` | `BraveAutomationError` | `google.login` | Execute Google sign-in workflow on a Playwright Page instance |
| `IGoogleLoginProtocol.load_profiles_from_csv()` | `csv_path: Path \| str` | `list[dict[str, str]]` | `ConfigurationError` | `google.load` | Load and validate profile login credentials from a CSV file |
| `IGoogleLogoutProtocol.logout_google()` | `page: Any`, `timeout_ms: int` | `dict[str, Any]` | `BraveAutomationError` | `google.logout` | Execute Google signout on a Playwright Page instance |
| `IGoogleSessionProtocol.save_session_cookies()` | `page`, `profile_name: str \| ProfileName`, `session_dir: Path \| None` | `Path \| None` | `BraveAutomationError` | `google.session_save` | Persist session cookies from the browser context |
| `IGoogleSessionProtocol.load_session_cookies()` | `page`, `profile_name`, `session_dir` | `bool` | `BraveAutomationError` | `google.session_load` | Restore persisted session cookies into the browser context |
| `IGoogleSessionProtocol.list_saved_sessions()` | `session_dir: Path \| None` | `list[dict[str, Any]]` | `BraveAutomationError` | `google.session_list` | List all profiles that currently have saved session cookies |
| `IGoogleSessionProtocol.clear_session_cookies()` | `profile_name: str \| ProfileName`, `session_dir: Path \| None` | `bool` | `BraveAutomationError` | `google.session_clear` | Delete saved session cookies for a given profile |
| `IWorkspaceProvisionerProtocol.initialize_workspace()` | `target_dir: Path \| str \| ProfileDirectory` | `dict[str, Any]` | `ConfigurationError`, `ProfileError` | `workspace.init` | Bootstrap workspace directory, symlinks, profile.csv, and .gitignore |

### Aggregate API

The single `execute` entry point each feature aggregate exposes to its CLI surface. The shared module publishes the ABCs and the request/response envelopes; feature modules supply the concrete aggregates.

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `IProfileAggregate.execute()` | `ProfileRequest` (op + names, csv_path, browser_type, dry_run, force, source_profile, target_profiles, sync_code, environ) | `ProfileResponse` (op, ok, payload, error) | `error` field set on `ok=False` | `aggregate.profile.execute` | Run the requested profile operation; return its response |
| `IPasswordAggregate.execute()` | `PasswordRequest` (op + csv_path, sync_profiles, user_data_dir, output_all_dir, output_file, environ) | `PasswordResponse` (op, ok, payload, error) | `error` field set on `ok=False` | `aggregate.password.execute` | Run the requested password operation; return its response |
| `IBrowserAggregate.execute()` | `profile: ProfileName \| str \| None`, `headless: bool`, `browser_type: BrowserKind \| str` | `AbstractAsyncContextManager[Any]` yielding a Page | `BraveBrowserError` | `aggregate.browser.execute` | Launches browser, connects CDP, yields Page, and ensures teardown |
| `IGoogleAggregate.execute()` | `GoogleRequest` (op + profile_name, csv_path, timeout_ms, headless, delay_between, persist_session) | `GoogleResponse` (op, ok, payload, error) | `error` field set on `ok=False` | `aggregate.google.execute` | Run the requested Google operation; return its response |
| `IWorkspaceAggregate.initialize_workspace()` | `target_dir: Path \| str \| ProfileDirectory` | `dict[str, Any]` | `ConfigurationError`, `ProfileError` | `aggregate.workspace.execute` | Bootstrap workspace structure and configuration |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| `modules/profile` | Outbound (consumed by) | Supplies profile discovery, guarding, provisioning, reset, and sync protocol ABCs plus `ProfileRequest`/`ProfileResponse` envelopes | Feature module fails to compile against the ABCs if the contract changes |
| `modules/password` | Outbound (consumed by) | Supplies password export/import/list/reset protocol ABCs plus `PasswordRequest`/`PasswordResponse` envelopes | Feature module fails to compile against the ABCs if the contract changes |
| `modules/browser` | Outbound (consumed by) | Supplies browser resolver, port selector, executor, connector, and driver protocol ABCs plus `BrowserKind`/`PortNumber` VOs | Feature module fails to compile against the ABCs if the contract changes |
| `modules/google` | Outbound (consumed by) | Supplies Google login, logout, and session protocol ABCs plus `GoogleRequest`/`GoogleResponse` envelopes | Feature module failing import surfaces as a `ConfigurationError` at CLI startup |
| `modules/workspace` and `modules/cli` | Outbound (consumed by) | Supplies workspace provisioner ABC, XDG constants, filesystem helpers, redacting logger, error hierarchy, and TOTP utility | Missing XDG directories fall back to platform defaults with a `RuntimeWarning` |
| Linux Secret Service (`org.freedesktop.secrets`) | Inbound (called by) | Retrieve the Chrome/Brave Safe Storage master key used for OSCrypt `v11` encryption | `BraveBrowserError` when the D-Bus interface or the keyring entry is unavailable |
| Chromium profile filesystem state | Inbound (called by) | Read/write `Local State`, `Login Data` SQLite databases, and profile directories | `ProfileError` or `BraveBrowserError` on locked, missing, or corrupt profile state |
| XDG environment variables | Inbound (read by) | Resolve `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME` | Unset/empty/relative values fall back to platform defaults under a `RuntimeWarning` |
| `BAA_*` environment variables | Inbound (read by) | `BAA_BRAVE_USER_DATA_DIR` overrides the browser user-data dir; `BAA_LOG_LEVEL` and `BAA_NO_FILE_LOG` shape logging | Unset values fall back to defaults; invalid log levels fall back to `INFO` |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| Platform support | Linux only; importing the constants on any other platform raises `RuntimeError` | Unit test asserting a non-Linux platform guard raises before any path is resolved |
| Directory privacy | Every directory this module creates is mode `0700`, independent of process umask | Automated check of `stat().st_mode & 0o777` on freshly created directories |
| Secret file privacy | Every secret file this module writes is mode `0600` | Automated check of `stat().st_mode & 0o777` on freshly written secret files |
| Write atomicity | No reader ever observes a partially written secret file | Test that an interrupted write leaves the previous content intact and no temp artifact behind |
| Log redaction coverage | No `password`, `token`, `secret`, or `key` value ever reaches a log sink | Test that emitted structured records show redacted placeholders for sensitive keys |
| Dependency footprint | Uses only the Python standard library plus declared key dependencies (`structlog`, `pydantic`) | CI type-check (`mypy modules tests`) and unit test run (`pytest`) with no undeclared imports |
| Type safety | Fully typed public surface (`from __future__ import annotations` everywhere) | `mypy modules tests` reports zero errors |
| TOTP correctness | Generated codes match the RFC 6238 / RFC 6238 appendix-B test vectors | Unit test against published RFC test vectors |
| Crypto round-trip | Every password encrypted then decrypted returns the original plaintext | Unit test encrypt/decrypt round-trip over a corpus of plaintexts |
| Guard accuracy | Liveness probes never report a live browser as closed | Unit test socket and PID probes over running and closed browser states |

## Test Scenarios

- Resolving absolute custom XDG paths returns the custom path with the `baa` suffix appended.
- Resolving relative or unset XDG paths falls back to platform defaults.
- Directory creation sets `0700` mode and file writes set `0600` mode regardless of umask.
- Atomic write replaces the destination without leaving temporary artifacts.
- Copying a file forces the destination to `0600` and refuses to follow symlinks.
- Socket and PID probes detect running vs closed browser state accurately.
- Chromium v11 OSCrypt encrypts and decrypts passwords reliably.
- Direct SQLite injection and wipe operations succeed without database corruption.
- RFC 6238 TOTP generation matches standard RFC test vectors.
- Profile name validation rejects traversal, separators, and reserved names.
- Credential parsing handles UTF-8 and UTF-8-BOM CSV encodings transparently.
- Sensitive keys are redacted from both console and file log output.
- Protocol ABCs cannot be instantiated directly and reject feature modules that omit a method.
- Aggregate envelopes round-trip their op, ok, payload, and error fields.

## Assumptions & Constraints

- **Linux-only.** The constants layer aborts import with a `RuntimeError` on any non-Linux platform; nothing in this module is portable to macOS or Windows.
- **No UI.** Everything here is a library layer. Errors flow back to the caller as exceptions or an aggregate `error` field, never as dialogs.
- **Secret Service availability is only assumed by the crypto utility.** The rest of the module degrades to safe behaviour without D-Bus.
- **Filesystem trust boundary.** Directory traversal and symlink attacks are mitigated by validation and `O_NOFOLLOW`, not by sandboxing.
- **Python `>=3.10`** with `structlog` and `pydantic` as declared dependencies; no other runtime dependency is permitted.

## Glossary

- **Aggregate ABC** — A pure abstract base class publishing a single `execute` entry point for one feature, insulating callers from its internals.
- **Aggregate envelope** — The frozen request/response dataclass pair (`XxxRequest` / `XxxResponse`) that crosses an aggregate boundary.
- **BrowserKind** — A `Literal` type enumerating supported Chromium-family browsers: `brave`, `chrome`, `chromium`, `edge`.
- **Brave Safe Storage** — The keyring entry (`org.freedesktop.secrets`) holding the master key for Chromium OSCrypt `v11` payloads.
- **Error taxonomy** — The exception hierarchy rooted at `BraveAutomationError` (`BraveBrowserError`, `ConfigurationError`, `ProfileError`, `PasswordManagerError`), each carrying machine-readable `code` and user-facing `hint` attributes.
- **Local State** — Brave's per-installation JSON database registering every profile directory name.
- **OSCrypt v11** — Chromium's password storage format: AES-128-CBC with PBKDF2/HMAC-SHA1 over the `saltysalt` salt, prefixed with a `v11` version tag.
- **PortNumber** — An `int` newtype restricted to `0..65535`.
- **ProfileCreds** — A `TypedDict` of the credential triple `username`, `password`, `url`, plus an optional `totp_secret`.
- **ProfileOutcome** — A `TypedDict` reporting the result of ensuring one profile name: `name`, `dir_name`, `status`.
- **Protocol ABC** — A pure abstract base class declaring one capability family (lister, importer, exporter, resetter, connector, ...) without any behaviour.
- **SingletonSocket / SingletonLock** — Chromium's per-profile liveness files under the user-data directory; the guard probes them to decide whether mutation is safe.
- **TypedDict** — A `typing` construct describing a dict with a fixed key set; used for credential and outcome records.
- **Value object (VO)** — An immutable, equality-by-value domain object such as `ProfileName`, `ProfileDirectory`, or `ProfileCount`.
- **XDG Base Directory Specification v0.8** — The freedesktop standard governing where application state, data, config, and cache live.
