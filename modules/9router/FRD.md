# FRD — 9router Provider Automation

## Feature Overview
The 9router module provides the same provider-connection automation as the
OmniRoute feature, targeted at the 9router gateway
(``http://localhost:20128``, dashboard at ``/dashboard/``, login at
``/login``). It supports the Antigravity (agy) CLI provider via Google OAuth
with interactive CAPTCHA / 2FA support, plus Kilo Code device-auth and Cline
OAuth-redirect provider connections.

9router differences from OmniRoute:

- provider key for agy is ``antigravity`` (not ``agy``);
- local DB is ``~/.9router/db/data.sqlite`` (not ``~/.omniroute/storage.sqlite``);
- provider table is ``providerConnections`` with a first-class ``email``
  column (not ``provider_connections`` + ``payload`` JSON).

The feature package is named ``modules/9router``; because Python package
names cannot start with a digit it is imported through a digit-safe
``sys.modules`` alias registered in the shared kernel. Production source
and tests import the package as ``modules.feature_9router``; the legacy
``modules.shared.src.ninerouter`` alias now re-points at the flat shared
kernel package itself (the feature's own protocol, taxonomy, and utility
layers live flat in ``modules/9router/src``).

## Functional Requirements

### FR-NR-001: Agy Provider Connection

**Description:** This capability connects one or more Brave profiles to the
9router antigravity provider through the dashboard's provider-dialog flow.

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
| **Input** | request: ``OmniRouteRequest(op="agy_connect", profile_name?, csv_path?, base_url (default 9router), dash_password, headless, skip_existing, delay_between, challenge_wait_seconds)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``INineRouterAgyProtocol.open_dashboard_session``, ``dashboard_auth_url``, ``connect_agy_oauth``, ``dashboard_submit_callback``, ``close_dashboard_session`` |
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

### FR-NR-002: Kilocode Provider Connection

**Description:** This capability connects one or more Brave profiles to the
9router kilocode provider through the dashboard device-auth flow.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | request: ``OmniRouteRequest(op="kilocode_connect", profile_name?, csv_path?, base_url (default 9router), dash_password, headless, skip_existing)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``INineRouterKilocodeProtocol.open_dashboard_and_get_device_url_pw``, ``close_dashboard_session``, ``launch_brave_profile``, ``close_brave``, ``drive_device_auth``, ``existing_kilocode_emails``, ``normalize_email``, ``summarize_connect_results`` |
| **Method** | ``execute(request: OmniRouteRequest) -> OmniRouteResponse`` on the aggregate |
| **Event** | Emits structured log lines for each connection step |
| **Error** | ``BraveAutomationError`` on auth failure; ``ConfigurationError`` on bad CSV; timeout propagated as ``ok=False`` |

### FR-NR-003: Cline Provider Connection

**Description:** This capability connects one or more Brave profiles to the
9router Cline provider through the dashboard OAuth redirect flow.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | request: ``OmniRouteRequest(op="cline_connect", profile_name?, csv_path?, base_url (default 9router), dash_password, headless, skip_existing, delay_between, challenge_wait_seconds)`` |
| **Output** | ``OmniRouteResponse`` with payload list of per-profile results when batched |
| **Protocol** | ``INineRouterClineProtocol.open_dashboard_and_get_auth_url``, ``dashboard_submit_callback``, ``launch_brave_profile``, ``close_brave``, ``drive_cline_auth``, ``existing_cline_emails``, ``summarize_connect_results`` |
| **Method** | ``execute(request: OmniRouteRequest) -> OmniRouteResponse`` on the aggregate |
| **Event** | Emits structured log lines for each connection step |
| **Error** | ``BraveAutomationError`` on auth failure; ``ConfigurationError`` on bad CSV; timeout propagated as ``ok=False`` |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | NineRouterOrchestrator |
| Aggregate | INineRouterAggregate.execute |
| Method | execute |
| Request | OmniRouteRequest (base_url defaults to the 9router dashboard when omitted) |
| Response | OmniRouteResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the 9router provider automation feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
