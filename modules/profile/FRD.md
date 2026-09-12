# FRD — Brave Profile Management Module (`modules/profile`)

## System Overview

The Profile module handles automatic detection of Brave and Chromium user-data installations, running-state safety detection, safe registration of profile metadata into Chromium's `Local State` JSON, and creation of profile `Preferences`.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                    modules/profile                     │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_profile_orchestrator.py     │
│  DI Container:       root_profile_container.py         │
├────────────────────────────────────────────────────────┤
│  FR-001: Profile Lister Capability                     │
│          (capabilities_profile_lister.py)              │
├────────────────────────────────────────────────────────┤
│  FR-002: Profile Importer & Provisioning Capability    │
│          (capabilities_profile_importer.py)            │
├────────────────────────────────────────────────────────┤
│  FR-003: Profile Exporter Capability                   │
│          (capabilities_profile_exporter.py)            │
├────────────────────────────────────────────────────────┤
│  FR-004: Profile Reset Capability                      │
│          (capabilities_profile_reset.py)               │
├────────────────────────────────────────────────────────┤
│  FR-005: Profile Sync Automation Capability            │
│          (capabilities_profile_sync.py)                │
└────────────────────────────────────────────────────────┘
```
*Note: Browser process safety guard (`brave_is_running`, `socket_live`, `pid_alive`) is implemented as a technical adaptation utility (`modules/shared/src/utility_profile_guard.py`) called directly by capabilities when mutation safety is required.*

## Functional Requirements

### FR-001: Profile Lister & User-Data Directory Discovery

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

### FR-002: Safe Profile Importing & Provisioning

- **Description**: Safely imports profile definitions from `profile.csv` or explicit names, registers new profile entries into Chromium's `Local State` JSON, seeds initial profile `Preferences`, and provisions physical profile directory trees with atomic backups, process guards, and advisory locking.
- **Input**:
  - `names`: Optional explicit list of profile names to provision (`list[ProfileName | str] | None`).
  - `csv_path`: Path to master identity CSV (`Path | str | None`, default: `"profile.csv"`).
  - `user_data_dir`: User data path (`Path | None`).
  - `dry_run`: Preview mode flag (`bool`, default: `False`).
  - `assume_not_running`: Force override flag (`bool`, default: `False`).
- **Output**:
  - List of `ProfileOutcome` typed dictionaries (`name`, `dir_name`, `status` with values `created`, `exists`, `skipped`).
- **Business Rules**:
  - If `names` is `None`, profile names are loaded directly from `profile.csv` (column `profile`).
  - Eliminates reliance on `.env` `BAA_PROFILE_*` environment variables for profile identity.
  - Validates profile names with `validate_profile_name` (rejects path traversal, reserved names, leading dots/hyphens).
  - Inspects browser process safety via `brave_is_running` utility; raises `BraveBrowserError` unless browser is closed or `assume_not_running=True` is provided.
  - Deduplicates case-insensitively against existing directory names and display names to prevent profile duplication.
  - Acquires non-blocking advisory file lock (`.baa-profile.lock`) during mutations to prevent concurrent process conflicts.
  - Creates a timestamped private backup (`Local State.baa-backup-<timestamp>-<nonce>`) with mode `0600` before writing.
  - Provisions physical directory (`0700`) and minimal `Preferences` JSON (`0600`).
  - Updates `profile.info_cache` and `profile.profiles_order`, committing the updated `Local State` via atomic write.
- **Edge Cases**:
  - Running in `dry_run` mode calculates exact directory assignments without mutating disk or `Local State`.
  - Empty or missing `profile.csv` when no explicit names are passed raises a structured `ConfigurationError`.
- **Error Handling**:
  - Raises `ConfigurationError` for malformed profile names or missing CSV file.
  - Aborts safely with backup preserved if JSON writing or file operations fail.

### FR-003: Browser Profile Exporter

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

### FR-004: Browser Profile Reset & Cleanup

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
  - Never deletes `Default` profile or user-data root directory.
  - Creates a timestamped backup of `Local State` before modifying.
  - Removes profiles from `info_cache` and `profiles_order` before deleting directories.

### FR-005: Browser Profile Sync Automation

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

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `brave_user_data_dir()` | None | `Path` | Resolve active Brave user-data directory |
| `discover_profiles(user_data_dir)` | `Path \| None` | `dict[str, dict]` | Get dictionary of existing registered profiles |
| `brave_is_running(user_data_dir)` | `Path` | `Optional[bool]` | Check if browser process is actively running (guard utility) |
| `import_profiles(...)` | `list[str] \| None`, `Path \| str \| None`, `Path \| None`, `bool`, `bool` | `list[ProfileOutcome]` | Import and provision profiles from `profile.csv` |
| `ensure_profiles(...)` | `list[str] \| None`, `Path \| str \| None`, `Path \| None`, `bool`, `bool` | `list[ProfileOutcome]` | Alias / core method for profile import & provisioning |
| `export_profiles(...)` | `Path \| str \| None`, `Path \| str \| None`, `str` | `dict[str, Any]` | Export discovered browser profiles into `profile.csv` |
| `reset_profiles(...)` | `list[str] \| None`, `Path \| str \| None`, `str`, `bool` | `dict[str, Any]` | Wipe non-Default profiles from `Local State` and filesystem |
| `sync_profiles(...)` | `str \| None`, `list[str] \| None`, `str \| None`, `bool`, `str`, `bool` | `dict[str, Any]` | Synchronize multiple Brave profiles using Brave Sync Chain |
| `get_sync_code(...)` | `str`, `bool`, `str` | `str` | Retrieve or create 24-word Brave Sync Chain code |
| `resolve_profile_dir(profile_name, ...)` | `str`, `Path \| None` | `str` | Map profile name to physical directory |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_profile_credential` for validation, `utility_common_fs` for atomic I/O, and `taxonomy_common_vo` for `ProfileName` and `ProfileOutcome`.
  - `modules/cli`: Exposes `baa profile list`, `baa profile import`, `baa profile export`, `baa profile reset`, and `baa profile sync` commands.

  - `modules/google`: Uses `resolve_profile_dir` to launch browser sessions with appropriate profile directories.
- **External**:
  - Chromium filesystem state (`Local State`, `Preferences`, `SingletonLock`, `SingletonSocket`).

## Non-functional Requirements (Detailed)

- **Performance**:
  - Profile discovery and inspection completes in `< 50ms`.
  - Batched profile creation processes 20+ profiles in a single atomic write.
- **Reliability & Crash Protection**:
  - Atomic writing via tempfile and `os.replace` prevents torn `Local State` files.
  - Timestamped `0600` backup preserves state before mutation.
- **Security**:
  - Created profile directories use mode `0700`; files use mode `0600`.
  - Credentials in environment variables are redacted in all log messages.

## Test Scenarios / QA Checklist

- [x] Correctly detects Brave user-data directory and honors environment override.
- [x] Blocks mutation when browser process is running unless `--yes` is specified.
- [x] Handles dead PID and unlinked sockets cleanly.
- [x] Updates `profile.info_cache` and `profile.profiles_order` without corrupting JSON.
- [x] Prevents duplicate profiles via case-insensitive display name matching.
- [x] Rejects invalid profile names containing path traversal or reserved names.
- [x] Writes backup file with restricted mode `0600` before mutation.

## Assumptions & Constraints

- Modifying `Local State` while the browser is running may be overwritten by Chromium upon exit unless guarded.
- Requires filesystem permissions to write to browser user-data directory.

## Glossary

- **Local State**: Top-level Chromium JSON file maintaining global settings, profile registry, and UI ordering.
- **Preferences**: Per-profile JSON file maintaining profile-specific browser configurations.
- **SingletonLock**: Symlink created by Chromium to indicate active profile lock and process ID.

## Reference

- PRD: [PRD.md](../PRD.md)
