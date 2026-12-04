# FRD — Brave Profile Management
## Feature Overview
The Profile module handles automatic detection of Brave and Chromium user-data
installations, running-state safety detection, safe registration of profile
metadata into Chromium's `Local State` JSON, creation of profile `Preferences`,

## Functional Requirements

### FR-PROFILE-001: Discover user-data directory and list profiles

**Description:** This capability provides discover user-data directory and list profiles for the brave profile management feature.

#### Business Logic
- The capability executes its core discover user-data directory and list profiles logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | user_data_dir |
| **Output** | dict[str, dict[str, Any]] |
| **Protocol** | IProfileListerProtocol.discover_profiles / get_existing_brave_profiles |
| **Method** | discover_profiles(user_data_dir: Path \ |
| **Event** | profile.list.discovered |
| **Error** | ConfigurationError when the environment override is relative, is a non-directory, or is unresolvable |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-002: Import and provision profiles safely

**Description:** This capability provides import and provision profiles safely for the brave profile management feature.

#### Business Logic
- The capability executes its core import and provision profiles safely logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | names, user_data_dir, dry_run, assume_not_running, csv_path |
| **Output** | list[ProfileOutcome] |
| **Protocol** | IProfileImporterProtocol.import_profiles |
| **Method** | import_profiles(names, user_data_dir, dry_run, assume_not_running, csv_path) -> list[ProfileOutcome] |
| **Event** | profile.import.completed |
| **Error** | BraveBrowserError when the browser is running unforced; ConfigurationError for malformed names or a missing CSV |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-003: Export profiles to credential CSV

**Description:** This capability provides export profiles to credential csv for the brave profile management feature.

#### Business Logic
- The capability executes its core export profiles to credential csv logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | output_path, user_data_dir, browser_type |
| **Output** | dict[str, Any] |
| **Protocol** | IProfileExporterProtocol.export_profiles |
| **Method** | export_profiles(output_path, user_data_dir, browser_type) -> dict[str, Any] |
| **Event** | profile.export.completed |
| **Error** | ConfigurationError when the user-data directory cannot be resolved |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-004: Reset and clean up profiles

**Description:** This capability provides reset and clean up profiles for the brave profile management feature.

#### Business Logic
- The capability executes its core reset and clean up profiles logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | names, user_data_dir, browser_type, assume_not_running |
| **Output** | dict[str, Any] |
| **Protocol** | IProfileResetterProtocol.reset_profiles |
| **Method** | reset_profiles(names, user_data_dir, browser_type, assume_not_running) -> dict[str, Any] |
| **Event** | profile.reset.completed |
| **Error** | BraveBrowserError when the browser is running unforced; ConfigurationError for a missing user-data directory |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-005: Automate Brave Sync Chain enrollment

**Description:** This capability provides automate brave sync chain enrollment for the brave profile management feature.

#### Business Logic
- The capability executes its core automate brave sync chain enrollment logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | page, sync_code, timeout_ms |
| **Output** | str / bool / dict[str, Any] / ProfileCount |
| **Protocol** | IProfileSyncProtocol.get_or_create_sync_code / join_sync_chain / get_sync_status / count_joined_profiles |
| **Method** | Input |
| **Event** | profile.sync.code, profile.sync.joined |
| **Error** | Sync automation error on WebUI navigation or confirmation failure |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-006: Rename existing browser profiles

**Description:** This capability provides rename existing browser profiles for the brave profile management feature.

#### Business Logic
- The capability executes its core rename existing browser profiles logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | old_name, new_name, user_data_dir, assume_not_running |
| **Output** | dict[str, Any] |
| **Protocol** | IProfileRenamerProtocol.rename_profile |
| **Method** | rename_profile(old_name: str, new_name: str) -> dict[str, Any] |
| **Event** | profile.rename.completed |
| **Error** | Profile rename error when the source profile is missing or the browser is running and assume_not_running is false |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-PROFILE-007: Reconcile profile drift across Local State, directories, and profile.csv

**Description:** This capability provides reconcile profile drift across Local State, directories, and profile.csv for the brave profile management feature.

#### Business Logic
- The capability executes its core reconcile profile drift across Local State, directories, and profile.csv logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | csv_path, user_data_dir, browser_type, dry_run, prune, auto_fix, assume_not_running |
| **Output** | dict[str, Any] |
| **Protocol** | IProfileReconcilerProtocol.reconcile_profiles |
| **Method** | reconcile_profiles(csv_path: Path \| str, prune: bool, auto_fix: bool) -> dict[str, Any] |
| **Event** | profile.reconcile.completed |
| **Error** | Profile reconcile error when a drifted entry cannot be resolved or the browser is running and assume_not_running is false |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | BraveProfileManagementOrchestrator |
| Aggregate | IBraveProfileManagementAggregate.execute |
| Method | execute |
| Request | BraveProfileManagementRequest |
| Response | BraveProfileManagementResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the brave profile management feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All seven FR-PROFILE capabilities are implemented in `modules/profile/src`; the CLI exposes `baa profile {list,ensure,import,export,reset,rename,reconcile,sync}` (`baa --help`).
- Evidence: profile contract tests (9 passed) and provisioning unit tests (37 passed) run green; sync tests pass in the full suite (262 passed, 1 skipped, 2026-12-04).
