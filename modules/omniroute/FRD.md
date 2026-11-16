# FRD — OmniRoute Provider Automation

## Feature Overview
The OmniRoute module provides automated provider connection workflows for
the OmniRoute dashboard, currently supporting the Antigravity (agy) CLI
provider via Google OAuth with interactive CAPTCHA / 2FA support.

## Functional Requirements

### FR-OMNI-001: Agy Provider Connection

**Description:** This capability connects one or more Brave profiles to the
OmniRoute agy provider through the dashboard's provider-dialog flow.

#### Business Logic
- The capability drives the dashboard login → dialog auth-url retrieval →
  Brave OAuth flow → callback submission chain.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- When Google serves a CAPTCHA or 2FA challenge the browser stays headful
  and the orchestrator polls until the user resolves it (up to
  ``challenge_wait_seconds``).
- All external dependencies (browser, filesystem, network) are accessed
  through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable the capability raises the
  documented error and logs a warning.
- When an input exceeds its documented bound the capability rejects it and
  raises `ConfigurationError` or the feature-specific error.
- When a dependency times out the capability propagates the timeout error
  to the caller.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | request: ``OmniRouteRequest(op="agy_connect", profile_name?, csv_path?, base_url, dash_password, headless, skip_existing, delay_between, challenge_wait_seconds)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``IOmniRouteAgyProtocol.open_dashboard_session``, ``dashboard_auth_url``, ``connect_agy_oauth``, ``dashboard_submit_callback``, ``close_dashboard_session`` |
| **Method** | ``execute(request: OmniRouteRequest) -> OmniRouteResponse`` on the aggregate |
| **Event** | Emits structured log lines for each connection step |
| **Error** | ``BraveAutomationError`` on auth failure; ``ConfigurationError`` on bad CSV; timeout propagated as ``ok=False`` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Batch success rate | See per-profile ``ok`` flag in payload |
| Challenge resolution rate | Tracked in logs |

### FR-OMNI-002: Kilocode Provider Connection

**Description:** This capability connects one or more Brave profiles to the
OmniRoute kilocode provider through the dashboard device-auth flow.

#### Business Logic
- The capability drives the dashboard login → device-auth URL retrieval →
  Brave Google OAuth flow → approval chain.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed
  through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable the capability raises the
  documented error and logs a warning.
- When an input exceeds its documented bound the capability rejects it and
  raises `ConfigurationError` or the feature-specific error.
- When a dependency times out the capability propagates the timeout error
  to the caller.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | request: ``OmniRouteRequest(op="kilocode_connect", profile_name?, csv_path?, base_url, dash_password, headless, skip_existing)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``IKilocodeOmnirouteProtocol.open_dashboard_and_get_device_url_pw``, ``close_dashboard_session``, ``launch_brave_profile``, ``close_brave``, ``drive_device_auth``, ``existing_kilocode_emails``, ``normalize_email``, ``summarize_connect_results`` |
| **Method** | ``execute(request: OmniRouteRequest) -> OmniRouteResponse`` on the aggregate |
| **Event** | Emits structured log lines for each connection step |
| **Error** | ``BraveAutomationError`` on auth failure; ``ConfigurationError`` on bad CSV; timeout propagated as ``ok=False`` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Batch success rate | See per-profile ``ok`` flag in payload |
| Challenge resolution rate | Tracked in logs |

### FR-OMNI-003: Cline Provider Connection

**Description:** This capability connects one or more Brave profiles to the
OmniRoute Cline provider through the dashboard OAuth redirect flow.

#### Business Logic
- The capability drives the dashboard login → auth-URL retrieval → Brave
  Google OAuth flow → callback submission chain.
- When Google serves a CAPTCHA or 2FA challenge the capability reports
  `security_challenge` and stops instead of looping.
- All external dependencies (browser, filesystem, network) are accessed
  through the shared contracts.

#### Edge Cases
- When the dashboard dialog carries no auth URL the capability raises
  `RuntimeError` after closing the browser.
- When a profile lacks a Google password the capability aborts with
  `no_password` instead of looping.
- When the auth flow times out the capability returns `ok=False` with
  `message="timeout"`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | request: ``OmniRouteRequest(op="cline_connect", profile_name?, csv_path?, base_url, dash_password, headless, skip_existing, delay_between, challenge_wait_seconds)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``IClineOmnirouteProtocol.open_dashboard_and_get_auth_url``, ``dashboard_submit_callback``, ``launch_brave_profile``, ``close_brave``, ``drive_cline_auth``, ``existing_cline_emails``, ``summarize_connect_results`` |
| **Method** | ``execute(request: OmniRouteRequest) -> OmniRouteResponse`` on the aggregate |
| **Event** | Emits structured log lines for each connection step |
| **Error** | ``BraveAutomationError`` on auth failure; ``ConfigurationError`` on bad CSV; timeout propagated as ``ok=False`` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Batch success rate | See per-profile ``ok`` flag in payload |
| Challenge resolution rate | Tracked in logs |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | OmniRouteOrchestrator |
| Aggregate | IOmniRouteAggregate.execute |
| Method | execute |
| Request | OmniRouteRequest |
| Response | OmniRouteResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the omniroute provider automation feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
