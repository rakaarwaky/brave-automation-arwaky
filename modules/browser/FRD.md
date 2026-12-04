# FRD — Browser Automation & CDP
## Feature Overview
The Browser module controls the lifecycle of Chromium-based browser binaries
(Brave, Chrome, Chromium, Edge), allocates dynamic Chrome DevTools Protocol
(CDP) debugging ports, spawns isolated browser subprocesses, and manages CDP
connections through Playwright.

## Functional Requirements

### FR-BROWSER-001: Browser Executable Resolution

**Description:** This capability provides browser executable resolution for the browser automation & cdp feature.

#### Business Logic
- The capability executes its core browser executable resolution logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | browser_type: BrowserKind |
| **Output** | tuple[str, list[str]] |
| **Protocol** | IBrowserDriverProtocol.resolve_binary |
| **Method** | resolve_binary(browser_type: BrowserKind | str = "brave") -> tuple[str, list[str]] |
| **Event** | Resolved browser executable |
| **Error** | BraveBrowserError when no executable or package is found |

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

### FR-BROWSER-002: Dynamic Remote Debugging Port Allocation

**Description:** This capability provides dynamic remote debugging port allocation for the browser automation & cdp feature.

#### Business Logic
- The capability executes its core dynamic remote debugging port allocation logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | base_port: PortNumber |
| **Output** | PortNumber |
| **Protocol** | IBrowserDriverProtocol.select_free_port |
| **Method** | select_free_port(base_port: PortNumber | None = None) -> PortNumber |
| **Event** | Allocated remote debugging port |
| **Error** | BraveBrowserError when the port range is exhausted |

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

### FR-BROWSER-003: Subprocess Process Lifecycle Execution

**Description:** This capability provides subprocess process lifecycle execution for the browser automation & cdp feature.

#### Business Logic
- The capability executes its core subprocess process lifecycle execution logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | binary, args, port, profile, headless |
| **Output** | process handle |
| **Protocol** | IBrowserDriverProtocol.execute_process / terminate_process / is_process_running |
| **Method** | execute_process(binary, args, port, profile, headless) -> process handle |
| **Event** | Browser process launched, Browser process terminated gracefully |
| **Error** | BraveBrowserError on spawn failure or readiness timeout |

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

### FR-BROWSER-004: Playwright CDP Connection Management

**Description:** This capability provides playwright cdp connection management for the browser automation & cdp feature.

#### Business Logic
- The capability executes its core playwright cdp connection management logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | port: PortNumber |
| **Output** | async context manager yielding Page |
| **Protocol** | IBrowserDriverProtocol.connect_cdp |
| **Method** | connect_cdp(port: PortNumber) -> async context manager yielding Page |
| **Event** | Browser CDP connection established |
| **Error** | BraveBrowserError when the endpoint is unreachable |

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

### FR-BROWSER-005: Composite Browser Driver Facade

**Description:** The composite browser driver facade is the single entry point over the browser feature. It wires the resolver, port selector, process executor, and CDP connector behind one aggregate `execute` call, so callers can launch a fully connected Chromium/Brave debugging session and tear it down cleanly without touching the individual seams.

#### Business Logic
- The facade resolves the browser binary and prefix arguments for the target browser kind.
- It allocates a free remote debugging port from the base port window.
- It spawns the browser subprocess with the resolved binary and allocated port.
- It opens the Playwright CDP connection against the spawned process.
- It yields the live CDP `Page` handle to the caller.
- It tears down the CDP connection and terminates the subprocess on scope exit.

#### Edge Cases
- When the browser binary is unresolvable, the facade raises `BraveBrowserError` and logs a warning.
- When no free port is available in the base port window, the facade raises `BraveBrowserError` after the retry budget is exhausted.
- When the CDP endpoint does not respond within the connection window, the facade raises `BraveBrowserError` and tears down the subprocess.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | profile, headless |
| **Output** | process handle / None / async context manager |
| **Protocol** | IBrowserDriverProtocol |
| **Method** | start(profile, headless) -> process handle; stop() -> None; connect() -> async context manager |
| **Event** | Browser process launched, Browser process terminated |
| **Error** | BraveBrowserError from underlying process and CDP capabilities |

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

### FR-BROWSER-006: CDP Session Cookie Flushing

**Description:** After a CDP session closes, the orchestrator holds the teardown for a bounded window so Chromium can flush injected session cookies into the profile's SQLite storage before the process is terminated.

#### Business Logic
- On CDP disconnect, the orchestrator waits a fixed flush window before terminating the browser process.
- The wait is bounded so a hung process cannot stall teardown indefinitely.
- After the window elapses, the process is force-terminated and the session is closed.

#### Edge Cases
- When the CDP endpoint is already disconnected, the orchestrator still applies the bounded flush window before termination.
- When the browser process is unresponsive during teardown, the orchestrator force-kills it after the window and logs a warning.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | closed CDP session |
| **Output** | terminated browser process |
| **Protocol** | IBrowserSessionFlushProtocol.flush_cookies |
| **Method** | flush_cookies(proc: Any) -> None |
| **Event** | Browser process terminated |
| **Error** | BraveBrowserError when teardown fails |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| CDP session disconnects | The orchestrator exits the session context | The browser process is terminated after the bounded flush window |
| The process is unresponsive | The orchestrator reaches the flush budget | The process is force-killed and a warning is logged |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Teardown Success Rate | 99.9% |
| p95 Teardown Latency | < 3s |

### FR-BROWSER-007: Browser Kind Selection

**Description:** The orchestrator accepts a browser kind and resolves the matching executable and prefix arguments so callers can drive Chromium-based browsers (Brave, Chrome, Chromium, Edge) through the same CDP session interface.

#### Business Logic
- The browser kind is validated against the known Chromium-based set before resolution.
- The resolver returns the binary path and launcher prefix arguments for the selected kind.
- Unknown kinds raise the documented error without spawning a process.

#### Edge Cases
- When the selected browser kind has no installed binary, the orchestrator raises `BraveBrowserError` and logs a warning.
- When a custom binary path is supplied and missing, the orchestrator rejects it with the documented error.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | browser_type: BrowserKind |
| **Output** | tuple[str, list[str]] |
| **Protocol** | IBrowserKindSelectorProtocol.select_browser_kind |
| **Method** | select_browser_kind(browser_type: BrowserKind | str) -> BrowserKind |
| **Event** | Browser executable resolved |
| **Error** | BraveBrowserError when no executable or package is found |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A known browser kind is selected | The caller invokes resolve_binary | The binary path and prefix arguments are returned |
| No binary is installed for the kind | The caller invokes resolve_binary | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-BROWSER-008: Multi-Profile Browser Execution

**Description:** The orchestrator exposes multi-profile browser execution primitives (tab, navigation, pointer, keyboard, JS, CDP, screenshot, wait, and attach/release) so a caller can drive several isolated Brave sessions through one stable interface.

#### Business Logic
- Every execution primitive is scoped to a profile so two profiles' tabs and CDP connections stay isolated.
- Raw CDP commands are sent through the session's connection, and the connection is released when the profile's attach-only session ends.
- Tab and page handles are bound and released through the same primitives so sessions do not leak Playwright/CDP resources.

#### Edge Cases
- When the profile's session has no bound page, the orchestrator raises the documented error.
- When a raw CDP method is unknown, the orchestrator propagates the CDP error to the caller.
- When a screenshot or wait targets an unloaded page, the orchestrator raises the documented timeout error.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | profile: ProfileName \| str, method: str, params: Mapping \| None |
| **Output** | dict[str, Any] |
| **Protocol** | IBrowserExecProtocol.new_tab |
| **Method** | new_tab(profile: ProfileName \| str, url: str) -> dict[str, Any] |
| **Event** | Multi-profile browser execution primitive dispatched |
| **Error** | BraveBrowserError when the profile session is unavailable or the CDP command fails |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| The profile's session is active | The caller invokes a primitive | The primitive's documented result is returned |
| The profile's session is unavailable | The caller invokes a primitive | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | BrowserAutomation&CDPOrchestrator |
| Aggregate | IBrowserAutomation&CDPAggregate.execute |
| Method | execute |
| Request | BrowserAutomation&CDPRequest |
| Response | BrowserAutomation&CDPResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the browser automation & cdp feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All eight FR-BROWSER capabilities are implemented in `modules/browser/src`; `baa browser exec` and `baa browser screenshot` dispatch through the composite driver facade (`baa --help`).
- Evidence: 8 passed test (2026-12-04); full suite `pytest tests/ -q` → 262 passed, 1 skipped.
- The p95 latency / success-rate metrics are design targets, measured by `modules/browser/benches`.
