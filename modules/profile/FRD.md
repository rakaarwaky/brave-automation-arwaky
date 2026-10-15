# FRD — Brave Profile Management Module (`modules/profile`)

## Reference

- PRD: [PRD.md](../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The Profile module handles automatic detection of Brave and Chromium user-data installations, running-state safety detection, safe registration of profile metadata into Chromium's `Local State` JSON, creation of profile `Preferences`, and Brave Sync Chain automation across profiles.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                    modules/profile                     │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: Profile Orchestrator              │
│  DI Container:       Profile Container                 │
├────────────────────────────────────────────────────────┤
│  FR-PROFILE-001: Profile Lister Capability             │
│  FR-PROFILE-002: Profile Importer & Provisioning       │
│  FR-PROFILE-003: Profile Exporter Capability           │
│  FR-PROFILE-004: Profile Reset Capability              │
│  FR-PROFILE-005: Profile Sync Automation Capability    │
└────────────────────────────────────────────────────────┘
```

*Note: Browser process safety detection (`brave_is_running`, `socket_live`, `pid_alive`) is provided as a shared technical adaptation utility called directly by capabilities when mutation safety is required.*

## Functional Requirements

### FR-PROFILE-001: Discover user-data directory and list profiles

- **Description**: Probes standard system locations across Linux (Native, Flatpak, Snap) to locate the browser user-data directory and lists registered profile directories and metadata.
- **Input**:
  - `user_data_dir`: Optional manual override path (`Path | str | None`).
  - `browser`: Browser engine name (`str`, default: `"brave"`, supports `"brave"`, `"chrome"`, `"chromium"`, `"edge"`).
- **Output**:
  - `brave_user_data_dir`: Absolute `Path` to verified user-data directory containing `Local State`.
  - `discover_profiles`: Dictionary mapping directory names (e.g. `"Default"`, `"Profile 1"`) to profile metadata (`name`, `shortcut_name`, `is_using_default_name`).
- **Business Rules**:
  - Prioritizes `BAA_BRAVE_USER_DATA_DIR` environment override if configured.
  - Probes candidate OS paths in order and selects the first containing `Local State`.
  - If no candidate contains `Local State`, falls back to the default OS installation path for initial bootstrap.
  - Scans `profile.info_cache` inside `Local State` to identify registered profiles and display names.
- **Edge Cases**:
  - Unexpanded `~` home directory paths are expanded using `Path.expanduser()`.
  - Missing `Local State` during initial setup returns empty discovery dictionary without raising errors.
- **Error Handling**:
  - Raises `ConfigurationError` if the override path is relative, points to a non-directory file, or cannot be resolved.

### FR-PROFILE-002: Import and provision profiles safely

- **Description**: Safely imports profile definitions from `profile.csv` or explicit names, registers new profile entries into Chromium's `Local State` JSON, seeds initial profile `Preferences`, and provisions physical profile directory trees with atomic backups, process guards, and advisory locking.
- **Input**:
  - `names`: Optional explicit list of profile names to provision (`list[ProfileName | str] | None`).
  - `user_data_dir`: Optional user-data directory path (`Path | None`).
  - `dry_run`: Preview flag (`bool`, default: `False`).
  - `assume_not_running`: Force override flag (`bool`, default: `False`).
  - `csv_path`: Optional source CSV path (`Path | str | None`).
- **Output**:
  - List of `ProfileOutcome` records, one per processed profile, each carrying the profile name, status, and detail message.
- **Business Rules**:
  - Reads names from `profile.csv` when no explicit `names` argument is given.
  - Refuses to mutate state while a live browser process owns the user-data directory, unless `assume_not_running` is set.
  - Acquires an advisory file lock so concurrent `baa` runs serialize on the same user-data directory.
  - Writes a timestamped mode-`0600` backup of `Local State` before any mutation.
  - Inserts each new profile into `profile.info_cache` and appends to `profile.profiles_order` atomically via `os.replace`.
  - Creates each new profile directory tree with mode `0700` and seeds a minimal `Preferences` file.
  - Honours `dry_run` by reporting intended changes without touching the filesystem.
- **Edge Cases**:
  - Duplicate display names are rejected case-insensitively to prevent shadow profiles.
  - Invalid profile names containing path traversal or reserved names are rejected.
  - Bootstrap on a fresh user-data directory creates the missing `Local State` structure before registration.
- **Error Handling**:
  - Raises `ConfigurationError` for malformed profile names or missing CSV file.
  - Aborts safely with backup preserved if JSON writing or file operations fail.

### FR-PROFILE-003: Export profiles to credential CSV

- **Description**: Reads all registered and existing browser profiles from `Local State` and filesystem, merges them with existing credentials in `profile.csv` (preserving passwords and usernames), and writes an updated `profile.csv` (`no,profile,username,password`) with mode `0600`.
- **Input**:
  - `output_path`: Target CSV file path (`Path | str | None`, default: `"profile.csv"`).
  - `user_data_dir`: Optional user-data directory path (`Path | str | None`).
  - `browser_type`: Target browser engine (`str`, default: `"brave"`).
- **Output**:
  - Dictionary containing `status`, `target_file`, `total_profiles`, and `profiles` list.
- **Business Rules**:
  - Preserves any usernames and passwords already configured in the destination CSV.
  - Extracts user email from `user_name` in `profile.info_cache` if available.
  - Writes CSV with private file permissions (`0600`).
- **Edge Cases**:
  - A missing destination CSV is created from scratch on first export.
  - Profiles without a `user_name` entry export with an empty username.
- **Error Handling**:
  - Raises `ConfigurationError` when the user-data directory cannot be resolved.
  - Surfaces the underlying `OSError` when the destination directory is not writable.

### FR-PROFILE-004: Reset and clean up profiles

- **Description**: Safely removes specified or all non-Default profiles from Brave's `Local State` (`info_cache`, `profiles_order`) and cleans up profile directory trees on disk.
- **Input**:
  - `names`: Optional list of specific profile names to delete (`list[str] | None`). If empty/omitted, targets all non-Default profiles.
  - `user_data_dir`: Optional user-data directory path (`Path | str | None`).
  - `browser_type`: Target browser engine (`str`, default: `"brave"`).
  - `assume_not_running`: Force override flag (`bool`, default: `False`).
- **Output**:
  - Dictionary containing `status`, `deleted_profiles`, and `total_deleted`.
- **Business Rules**:
  - Guards against browser running state: raises `BraveBrowserError` if browser is active and `assume_not_running=False`.
  - Never deletes `Default` profile or user-data directory root.
  - Removes the profile entry from `info_cache` and `profiles_order` atomically.
  - Deletes the physical profile directory tree after registry cleanup.
- **Edge Cases**:
  - Already-missing profile directories are reported and skipped without failing the run.
  - Read-only filesystems surface the underlying `OSError` with the profile name for diagnosis.
- **Error Handling**:
  - Raises `ConfigurationError` for a missing user-data directory.

### FR-PROFILE-005: Automate Brave Sync Chain enrollment

- **Description**: Automates Brave's native Sync Chain (Sync v2) via Playwright/CDP across multiple local profiles. Enables creating or extracting a 24-word sync code from a source profile and enrolling target profiles into the same sync chain with configurable sync categories.
- **Input**:
  - `source_profile`: Name of source profile to create or read Sync Chain code from (`str`, default: `"Default"`).
  - `target_profiles`: Optional list of target profile names to join to the Sync Chain (`list[str] | None`). If omitted, targets all non-source discovered profiles.
  - `sync_code`: Optional 24-word Sync Chain passphrase (`str | None`).
  - `sync_everything`: Whether to enable full sync (`bool`, default: `True`).
  - `custom_categories`: Optional mapping of specific sync categories to enable/disable (`Mapping[str, bool] | None`).
  - `headless`: Whether to launch browser in headless mode (`bool`, default: `False`).
  - `browser_type`: Target browser engine (`str`, default: `"brave"`).
- **Output**:
  - Dictionary containing `source_profile`, `sync_code`, `total_targets`, `joined_count`, and `outcomes` list.
- **Business Rules**:
  - Navigates to `brave://settings/braveSync` (with fallback to `/setup`).
  - If source profile is not yet in a Sync Chain, creates one and selects device type "Computer" to obtain 24-word code.
  - If source profile is already enrolled, extracts existing 24-word code via "View Sync Code".
  - Enrolls each target profile via "I have a sync code", populates the passphrase, and confirms.
  - Configures "Sync everything" or individual toggles (History, Bookmarks, Passwords, Extensions, Settings, Open tabs, Saved tab groups, Autofill, Themes).
- **Edge Cases**:
  - Profiles already enrolled in a sync chain are preserved and skip re-enrollment.
  - Gracefully handles modal popups and shadow DOM elements inside Brave WebUI settings.
- **Error Handling**:
  - Raises a sync automation error when `brave://settings/braveSync` fails to load within the timeout.
  - Raises a sync automation error when the 24-word code is missing, malformed, or rejected during enrollment.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|---|---|---|---|---|---|
| `discover_profiles` | `user_data_dir: Path \| str \| None = None` | `dict[str, dict[str, Any]]` | `ConfigurationError` when the environment override is relative, is a non-directory, or is unresolvable | `profile.list.discovered` | Discover profile directories and `Local State` metadata for a browser installation. |
| `get_existing_brave_profiles` | `user_data_dir: Path \| str \| None = None`, `browser_type: str = "brave"` | `list[str]` | `ConfigurationError` when no resolvable user-data directory exists | `profile.list.existing` | Return the list of existing profile directory names. |
| `import_profiles` | `names: list[ProfileName \| str] \| None = None`, `user_data_dir: Path \| None = None`, `dry_run: bool = False`, `assume_not_running: bool = False`, `csv_path: Path \| str \| None = None` | `list[ProfileOutcome]` | `BraveBrowserError` when the browser is running unforced; `ConfigurationError` for malformed names or a missing CSV | `profile.import.completed` | Provision designated profiles into `Local State` and the filesystem. |
| `export_profiles` | `output_path: Path \| str \| None = None`, `user_data_dir: Path \| str \| None = None`, `browser_type: str = "brave"` | `dict[str, Any]` | `ConfigurationError` when the user-data directory cannot be resolved | `profile.export.completed` | Export discovered browser profiles to CSV format. |
| `reset_profiles` | `names: list[str] \| None = None`, `user_data_dir: Path \| str \| None = None`, `browser_type: str = "brave"`, `assume_not_running: bool = False` | `dict[str, Any]` | `BraveBrowserError` when the browser is running unforced; `ConfigurationError` for a missing user-data directory | `profile.reset.completed` | Wipe non-default or specified profiles from browser `Local State` and filesystem. |
| `get_or_create_sync_code` | `page: Any`, `timeout_ms: int = 15000` | `str` | Timeout or WebUI navigation failure surfaces a sync automation error | `profile.sync.code` | Retrieve the existing 24-word sync code or start a new sync chain and return the code. |
| `join_sync_chain` | `page: Any`, `sync_code: str`, `sync_everything: bool = True`, `custom_categories: Mapping[str, bool] \| None = None`, `timeout_ms: int = 15000` | `bool` | Timeout or WebUI confirmation failure surfaces a sync automation error | `profile.sync.joined` | Join the target profile to the sync chain identified by `sync_code`. |
| `get_sync_status` | `page: Any`, `timeout_ms: int = 15000` | `dict[str, Any]` | Timeout or WebUI element failure surfaces a sync automation error | `profile.sync.status` | Report whether a profile is currently enrolled in a sync chain. |
| `count_joined_profiles` | `outcomes: list[dict[str, Any]]` | `ProfileCount` | Never raises; counts joined entries in the given outcomes | `profile.sync.counted` | Count how many target profiles joined the sync chain. |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|---|---|---|---|---|---|
| `execute` | `ProfileRequest` with `op` one of `list_profiles`, `ensure_profiles`, `import_profiles`, `export_profiles`, `reset_profiles`, `sync_profiles`, `get_sync_code`, plus optional `names`, `source_profile`, `target_profiles`, `sync_code`, `csv_path`, `output_path`, `user_data_dir`, `browser_type`, `dry_run`, `force`, `headless`, `sync_everything`, `custom_categories` | `ProfileResponse` carrying `op`, `ok`, `payload`, and `error` | Returns `ok=False` with the `error` string when the requested operation raises; never raises to the caller | `profile.aggregate.executed` | Single entry point over the profile feature: run the requested profile operation and return its response. |

## Integration Points

| System | Direction | Purpose | Failure mode |
|---|---|---|---|
| `modules/shared` value objects | Inbound (consumed) | Carry `ProfileName`, `ProfileOutcome`, `ProfileCount`, `ProfileRequest`, and `ProfileResponse` types across the protocol and aggregate seams. | Malformed request values surface as `ConfigurationError` before any mutation. |
| Shared validation and atomic I/O utilities | Inbound (consumed) | Validate profile names and credentials, and perform atomic `Local State` writes with advisory locking. | Lock contention or a failed write aborts the operation with the timestamped backup preserved. |
| Browser process safety guard | Inbound (consumed) | Detect a running Brave process via `Singleton*` files, live sockets, and PID checks before any mutation. | A live browser blocks mutation unless the caller passes the force flag, raising `BraveBrowserError`. |
| `modules/browser` | Outbound (called) | Locate the browser executable and drive CDP/Playwright sessions for Sync Chain WebUI automation. | Browser launch or CDP attach failure surfaces a browser connection error. |
| `modules/google` | Outbound (called) | Resolve profile directories so Google login/logout automation launches sessions against the right profile. | An unknown profile name surfaces as a resolution error before the browser session starts. |
| `modules/cli` | Outbound (exposed) | Expose `baa profile list`, `baa profile import`, `baa profile export`, `baa profile reset`, and `baa profile sync` commands. | Argument or CSV errors print diagnostics and exit non-zero without mutating state. |
| Chromium filesystem state | Outbound (written) | Own `Local State`, per-profile `Preferences`, and `SingletonLock` / `SingletonSocket` artefacts. |Torn writes are prevented by atomic replace; stale lock files are detected by the safety guard. |

## Non-functional Requirements

| Metric | Target | Measurement method |
|---|---|---|
| Profile discovery latency | `< 50 ms` per scan of a user-data directory | Time a discovery run over a fixture user-data directory with 10 registered profiles. |
| Batch provisioning throughput | 20+ profiles registered in a single atomic write | Time one batched import over a 20-row `profile.csv` fixture and count `Local State` writes. |
| `Local State` integrity | Zero torn or corrupted JSON files across mutations | Round-trip parse `Local State` after every mutation in the suite and compare with the pre-write backup. |
| Backup confidentiality | Backup files created with mode `0600` | Assert file mode of every backup written by import and reset tests. |
| Profile directory privacy | New profile directories created with mode `0700` | Assert directory mode of every provisioned profile in import fixtures. |
| Credential redaction | No plaintext credentials in log output | Scan captured structured log events for password fields during provisioning runs. |
| Mutation safety | No mutation while a live browser owns the user-data directory, unless forced | Run import/reset against a fixture with a live `SingletonLock` and assert rejection. |
| Concurrency | Concurrent `baa` runs serialize without corrupting `Local State` | Launch two concurrent imports against one fixture and assert the advisory lock serializes them. |

## Test Scenarios

- Correctly detects Brave user-data directory and honors environment override.
- Blocks mutation when browser process is running unless `--yes` is specified.
- Handles dead PID and unlinked sockets cleanly.
- Updates `profile.info_cache` and `profile.profiles_order` without corrupting JSON.
- Prevents duplicate profiles via case-insensitive display name matching.
- Rejects invalid profile names containing path traversal or reserved names.
- Writes backup file with restricted mode `0600` before mutation.
- Creates each provisioned profile directory with mode `0700`.
- Round-trips an exported `profile.csv` back through import without losing usernames or passwords.
- Restricts reset to non-Default profiles and leaves the user-data directory root intact.
- Preserves profiles already enrolled in a sync chain and skips re-enrollment.
- Interacts with Brave WebUI shadow DOM and modal popups during sync enrollment.

## Assumptions & Constraints

- Linux-only: probe paths cover Native, Flatpak, and Snap installations.
- Brave and Chromium-family browsers share the same `Local State` schema; `browser_type` selects the installation.
- The browser must not be running for any mutation unless the caller forces it.
- Sync Chain automation requires an accessible browser binary and WebUI screens at `brave://settings/braveSync`.
- Provisioning state is driven entirely by CSV input; no interactive prompts during a run.

## Glossary

- **User-data directory**: The browser profile root containing `Local State` and per-profile directories such as `Default` and `Profile 1`.
- **`Local State`**: Chromium-level JSON registry holding `profile.info_cache` and `profile.profiles_order`.
- **`Preferences`**: Per-profile JSON file seeded on provisioning to make a directory a usable profile.
- **`ProfileOutcome`**: Value object reporting the name, status, and detail for one processed profile.
- **Sync Chain**: Brave's native Sync v2 mesh identified by a 24-word code.
- **Advisory lock**: File lock serializing concurrent `baa` mutations on one user-data directory.
- **Safety guard**: Shared utility detecting a running browser through `Singleton*` files, live sockets, and PID checks.
