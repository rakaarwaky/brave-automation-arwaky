# FRD — Native Password Manager
## Feature Overview
The Password module handles the listing, importing, exporting, and resetting of
credentials adhering strictly to the native Chromium Password Manager CSV format
(`username,password,sites,note`) and direct synchronization with Chromium

## Functional Requirements

### FR-PASSWORD-001: Password Credential Listing

**Description:** This capability provides password credential listing for the native password manager feature.

#### Business Logic
- The capability executes its core password credential listing logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | csv_path, environ |
| **Output** | dict[str, ProfileCreds] |
| **Protocol** | IPasswordListerProtocol.list_credentials |
| **Method** | list_credentials(csv_path: Path \ |
| **Event** | credentials_listed |
| **Error** | ConfigurationError on malformed CSV rows |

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

### FR-PASSWORD-002: Chromium Password CSV Import & Profile Synchronization

**Description:** This capability provides chromium password csv import & profile synchronization for the native password manager feature.

#### Business Logic
- The capability executes its core chromium password csv import & profile synchronization logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | csv_path, sync_profiles, user_data_dir |
| **Output** | dict[str, ProfileCreds] |
| **Protocol** | IPasswordImporterProtocol.import_password_csv |
| **Method** | import_password_csv(csv_path: Path \ |
| **Event** | password_csv_imported |
| **Error** | ConfigurationError on missing path, missing required columns, or oversized file |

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

### FR-PASSWORD-003: Chromium Password CSV Export

**Description:** This capability provides chromium password csv export for the native password manager feature.

#### Business Logic
- The capability executes its core chromium password csv export logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | creds, output_all_dir, csv_path, output_file |
| **Output** | dict[str, Any] |
| **Protocol** | IPasswordExporterProtocol.export_password_csvs |
| **Method** | export_password_csvs(creds, output_all_dir, csv_path, output_file) -> dict[str, Any] |
| **Event** | password_csvs_exported |
| **Error** | ConfigurationError on unreadable input CSV or missing output location |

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

### FR-PASSWORD-004: Browser Password Reset

**Description:** This capability provides browser password reset for the native password manager feature.

#### Business Logic
- The capability executes its core browser password reset logic.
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
| **Output** | dict[str, Any] |
| **Protocol** | IPasswordResetterProtocol.reset_all_passwords |
| **Method** | Input |
| **Event** | passwords_reset |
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

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | NativePasswordManagerOrchestrator |
| Aggregate | INativePasswordManagerAggregate.execute |
| Method | execute |
| Request | NativePasswordManagerRequest |
| Response | NativePasswordManagerResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the native password manager feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All four FR-PASSWORD capabilities are implemented in `modules/password/src`; the CLI exposes `baa password {list,generate,export,import,reset}` (`baa --help`).
- Evidence: 9 passed test; 19 passed test (2026-12-04).
