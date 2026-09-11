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
│  FR-001: Directory & Profile Discovery Capability       │
│          (capabilities_profile_discovery.py)           │
├────────────────────────────────────────────────────────┤
│  FR-002: Browser Process Safety Guard Capability       │
│          (capabilities_profile_guard.py)               │
├────────────────────────────────────────────────────────┤
│  FR-003: Safe Profile Provisioning Capability          │
│          (capabilities_profile_manager.py)             │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Browser User-Data Directory Discovery

- **Description**: Probes standard system locations across Linux (Native, Flatpak, Snap), macOS, and Windows to locate the browser user-data directory and inspect existing registered profile directories.
- **Input**:
  - `user_data_dir`: Optional manual override path (`Path | str | None`).
  - `browser`: Browser engine name (`str`, default: `"brave"`, supports `"brave"`, `"chrome"`, `"chromium"`, `"edge"`).
- **Output**:
  - `brave_user_data_dir`: Absolute `Path` to verified user-data directory containing `Local State`.
  - `discover_profiles`: Dictionary mapping directory names (e.g. `"Default"`, `"Profile 1"`) to profile metadata (`name`, `shortcut_name`, `is_using_default_name`).
- **Business Rules**:
  - Prioritizes `BWC_BRAVE_USER_DATA_DIR` environment override if configured.
  - Probes candidate OS paths in order and selects the first containing `Local State`.
  - If no candidate contains `Local State`, falls back to the default OS installation path for initial bootstrap.
  - Scans `profile.info_cache` inside `Local State` to identify registered profiles and display names.
- **Edge Cases**:
  - Unexpanded `~` home directory paths are expanded using `Path.expanduser()`.
  - Missing `Local State` during initial setup returns empty discovery dictionary without raising errors.
- **Error Handling**:
  - Raises `ConfigurationError` if the override path is relative, points to a non-directory file, or cannot be resolved.

### FR-002: Browser Process Safety Guard

- **Description**: Inspects browser socket files (`SingletonSocket`) and lock files (`SingletonLock`) to determine if the browser is currently running and holding the profile directory before mutations occur.
- **Input**:
  - `user_data_dir`: Target browser user-data directory (`Path`).
- **Output**:
  - `Optional[bool]`: `True` if browser is active, `False` if confirmed closed, `None` if unverified/foreign host.
- **Business Rules**:
  - Probes `SingletonSocket` connection first; if a socket connection succeeds, the browser is running.
  - Inspects `SingletonLock` symlink target; verifies host matches local machine and probes PID liveness (`kill(pid, 0)`).
  - If the socket connection is refused and the PID is confirmed dead, considers the browser safe to mutate.
  - Blocks profile modifications unless browser is closed or explicit override (`assume_not_running=True` / `--yes`) is provided.
- **Edge Cases**:
  - Flatpak containers where PIDs reside in separate namespaces rely primarily on `SingletonSocket` connection probing.
  - Stale lock symlinks pointing to non-existent PIDs on localhost are detected as dead.
- **Error Handling**:
  - Raises `BraveBrowserError` when attempting mutations while the browser is running without explicit override.

### FR-003: Safe Profile Provisioning & Local State Registration

- **Description**: Safely registers new profile entries into Chromium's `Local State` JSON, seeds initial profile `Preferences`, and creates directory trees from `profile.csv` with atomic backups and advisory locking.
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
  - Eliminates reliance on `.env` `BWC_PROFILE_*` environment variables for profile identity.
  - Validates profile names with `validate_profile_name` (rejects path traversal, reserved names, leading dots/hyphens).
  - Deduplicates case-insensitively against existing directory names and display names to prevent profile duplication.
  - Acquires non-blocking advisory file lock (`.bwc-profile.lock`) during mutations to prevent concurrent process conflicts.
  - Creates a timestamped private backup (`Local State.bwc-backup-<timestamp>-<nonce>`) with mode `0600` before writing.
  - Provisions physical directory (`0700`) and minimal `Preferences` JSON (`0600`).
  - Updates `profile.info_cache` and `profile.profiles_order`, committing the updated `Local State` via atomic write.
- **Edge Cases**:
  - Running in `dry_run` mode calculates exact directory assignments without mutating disk or `Local State`.
  - Empty or missing `profile.csv` when no explicit names are passed raises a structured `ConfigurationError`.
- **Error Handling**:
  - Raises `ConfigurationError` for malformed profile names or missing CSV file.
  - Aborts safely with backup preserved if JSON writing or file operations fail.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `brave_user_data_dir()` | None | `Path` | Resolve active Brave user-data directory |
| `discover_profiles(user_data_dir)` | `Path \| None` | `dict[str, dict]` | Get dictionary of existing registered profiles |
| `brave_is_running(user_data_dir)` | `Path` | `Optional[bool]` | Check if browser process is actively running |
| `ensure_profiles(...)` | `list[str] \| None`, `Path \| str \| None`, `Path \| None`, `bool`, `bool` | `list[ProfileOutcome]` | Register and provision profiles safely from `profile.csv` |
| `resolve_profile_dir(profile_name, ...)` | `str`, `Path \| None` | `str` | Map profile name to physical directory |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_profile_credential` for validation, `utility_common_fs` for atomic I/O, and `taxonomy_common_vo` for `ProfileName` and `ProfileOutcome`.
  - `modules/cli`: Exposes `bwc profile list` and `bwc profile ensure` commands.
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
