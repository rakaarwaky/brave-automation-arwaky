# FRD — Google Automation
## Feature Overview
The Google module provides automated authentication, session management, and
signout workflows for Google accounts in Brave browser profiles using Chrome
DevTools Protocol (CDP) and native session cookie persistence.

## Functional Requirements

### FR-GOOGLE-001: Google Login Automation

**Description:** This capability provides google login automation for the google automation feature.

#### Business Logic
- The capability executes its core google login automation logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | page, creds, timeout_ms |
| **Output** | dict[str, Any] with profile, dir_name, username, status, message |
| **Protocol** | IGoogleLoginProtocol.login_google |
| **Method** | login_google(page: Page, creds: Mapping[str, str], timeout_ms: int = 30000) -> dict[str, Any] |
| **Event** | Emits structured log lines for each login phase |
| **Error** | BraveAutomationError on navigation failure; status="failed" on timeout; status="challenge_required" for manual resolution |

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

### FR-GOOGLE-002: Google Logout Automation

**Description:** This capability provides google logout automation for the google automation feature.

#### Business Logic
- The capability executes its core google logout automation logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | page, timeout_ms |
| **Output** | dict[str, Any] |
| **Protocol** | IGoogleLogoutProtocol.logout_google |
| **Method** | logout_google(page: Page, timeout_ms: int = 20000) -> dict[str, Any] |
| **Event** | Emits structured log lines for sign-out navigation and cookie purge |
| **Error** | BraveAutomationError on navigation failure; status="failed" on timeout |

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

### FR-GOOGLE-003: Google Session Storage

**Description:** This capability provides google session storage for the google automation feature.

#### Business Logic
- The capability executes its core google session storage logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | page, profile_name, session_dir |
| **Output** | Path \ |
| **Protocol** | IGoogleSessionProtocol |
| **Method** | Input |
| **Event** | Log event naming the target profile / session directory |
| **Error** | BraveAutomationError; returns False / empty list / None on missing or malformed data |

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
| Agent | GoogleAutomationOrchestrator |
| Aggregate | IGoogleAutomationAggregate.execute |
| Method | execute |
| Request | GoogleAutomationRequest |
| Response | GoogleAutomationResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the google automation feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All three FR-GOOGLE capabilities are implemented in `modules/google/src`; the CLI exposes `baa google {login,logout,session list|clear}` (`baa --help`).
- Evidence: 5 passed test; 15 passed test (2026-12-04).
- One skip in the corresponding unit test file is a live-session dogfood guard that skips when no Google session is available.
