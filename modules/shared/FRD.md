# FRD — Shared Foundation
## Feature Overview
The Shared Foundation module provides foundational domain abstractions, value
objects, error hierarchies, domain contracts (protocols and aggregate ABCs),
XDG directory resolution, structured logging with secret redaction, browser

## Functional Requirements

### FR-SHARED-001: Resolve XDG Base Directories And Enforce Atomic Private I/O

**Description:** This capability provides resolve xdg base directories and enforce atomic private i/o for the shared foundation feature.

#### Business Logic
- The capability executes its core resolve xdg base directories and enforce atomic private i/o logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | XDG base directory paths |
| **Output** | Resolved XDG directory paths |
| **Protocol** | Shared utility contract |
| **Method** | Resolve XDG base directories and write private files |
| **Event** | N/A |
| **Error** | Directory creation and permission tightening failures logged as warnings, never propagated |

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

### FR-SHARED-002: Provide Structured Observability With Sensitive Data Redaction

**Description:** This capability provides provide structured observability with sensitive data redaction for the shared foundation feature.

#### Business Logic
- The capability executes its core provide structured observability with sensitive data redaction logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | Log level, output targets |
| **Output** | Bound logger instance |
| **Protocol** | Shared logging contract |
| **Method** | Initialise structlog bound logger emitting to console and rotating private file |
| **Event** | N/A |
| **Error** | Rotating file handler created lazily; a filesystem failure does not break logger initialisation |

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

### FR-SHARED-003: Guard Profile Mutations Against Running Browsers

**Description:** This capability provides guard profile mutations against running browsers for the shared foundation feature.

#### Business Logic
- The capability executes its core guard profile mutations against running browsers logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | user_data_dir path |
| **Output** | bool \ |
| **Protocol** | Shared guard contract |
| **Method** | Inspect SingletonSocket and SingletonLock to determine if the browser is running |
| **Event** | N/A |
| **Error** | All probes return `bool \ |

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

### FR-SHARED-004: Provide Chromium Password Cryptography And SQLite Sync

**Description:** This capability provides provide chromium password cryptography and sqlite sync for the shared foundation feature.

#### Business Logic
- The capability executes its core provide chromium password cryptography and sqlite sync logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | plaintext/ciphertext password, key |
| **Output** | ciphertext / plaintext |
| **Protocol** | Shared crypto contract |
| **Method** | Encrypt/decrypt OSCrypt v11 ciphertext and inject/wipe credentials in `Login Data` SQLite |
| **Event** | N/A |
| **Error** | Key retrieval failure raises `BraveBrowserError`; malformed ciphertext surfaces as `PasswordManagerError` |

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

### FR-SHARED-005: Validate And Parse Profile Credentials And CSV Files

**Description:** This capability provides validate and parse profile credentials and csv files for the shared foundation feature.

#### Business Logic
- The capability executes its core validate and parse profile credentials and csv files logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | profile names, CSV file paths |
| **Output** | `ProfileCreds` entries |
| **Protocol** | Shared validation contract |
| **Method** | Validate profile names and parse `profile.csv` / `passwords.csv` into `ProfileCreds` |
| **Event** | N/A |
| **Error** | Invalid profile name raises `ProfileError`; unreadable file raises `ConfigurationError` |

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

### FR-SHARED-006: Compute RFC 6238 TOTP Two-Factor Codes

**Description:** This capability provides compute rfc 6238 totp two-factor codes for the shared foundation feature.

#### Business Logic
- The capability executes its core compute rfc 6238 totp two-factor codes logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | base32 secret |
| **Output** | 6-digit numeric TOTP code |
| **Protocol** | Shared TOTP contract |
| **Method** | Compute a 6-digit numeric TOTP code from a base32 secret |
| **Event** | N/A |
| **Error** | Empty or non-base32 secret raises `ConfigurationError` |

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

### FR-SHARED-007: Publish Domain Contracts And Shared Taxonomy

**Description:** This capability provides publish domain contracts and shared taxonomy for the shared foundation feature.

#### Business Logic
- The capability executes its core publish domain contracts and shared taxonomy logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | Domain type definitions |
| **Output** | Protocol/Aggregate ABC contracts |
| **Protocol** | Protocol ABCs and Aggregate ABCs |
| **Method** | Input |
| **Event** | N/A |
| **Error** | Instantiating any Protocol or Aggregate ABC directly raises `TypeError` |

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
| Agent | SharedFoundationOrchestrator |
| Aggregate | ISharedFoundationAggregate.execute |
| Method | execute |
| Request | SharedFoundationRequest |
| Response | SharedFoundationResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the shared foundation feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All seven FR-SHARED capabilities are implemented in `modules/shared/src`; every feature module imports its VOs, contracts, and utilities from the shared layer (`lint-arwaky-cli scan modules` → 0 violations).
- Evidence: TOTP unit tests (6 passed) and filesystem tests pass in the full suite (262 passed, 1 skipped, 2026-12-04).
- The shared 9router kernel lives under `modules/shared/src/9router` and is imported through the `modules.shared.src.ninerouter` alias.
