# FRD — Browser Automation & CDP Module (`modules/browser`)

## Reference

- PRD: [PRD.md](PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The Browser module controls the lifecycle of Chromium-based browser binaries
(Brave, Chrome, Chromium, Edge), allocates dynamic Chrome DevTools Protocol
(CDP) debugging ports, spawns isolated browser subprocesses, and manages
Playwright CDP connections for automated profile operations.

The module follows the **1 FR = 1 Capability** design, where each Functional
Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────────────────────┐
│                          modules/browser                               │
├────────────────────────────────────────────────────────────────────────┤
│  Agent Orchestrator: browser lifecycle orchestration                    │
│  DI Container:       browser capability wiring                          │
├────────────────────────────────────────────────────────────────────────┤
│  FR-BROWSER-001: Browser Executable Resolution Capability               │
│          Binary resolver capability                                     │
├────────────────────────────────────────────────────────────────────────┤
│  FR-BROWSER-002: Dynamic Port Allocation Capability                     │
│          Port selector capability                                       │
├────────────────────────────────────────────────────────────────────────┤
│  FR-BROWSER-003: Subprocess Process Lifecycle Execution Capability      │
│          Process executor capability                                    │
├────────────────────────────────────────────────────────────────────────┤
│  FR-BROWSER-004: Playwright CDP Connection Management Capability        │
│          CDP connector capability                                       │
└────────────────────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-BROWSER-001: Browser Executable Resolution

- **Description**: Probes and resolves the browser binary executable path and
  prefix arguments across native system packaging formats (APT, DNF, Pacman),
  Snap, and Flatpak.
- **Input**:
  - `browser_type`: Browser variant identifier (`BrowserKind` or `str`,
    default: `"brave"`, supports `"brave"`, `"chrome"`, `"chromium"`,
    `"edge"`).
- **Output**:
  - Tuple of `(command, prefix_args)`: e.g. `("brave-browser", [])` or
    `("flatpak", ["run", "com.brave.Browser"])`.
- **Business Rules**:
  - Checks for native binaries in `$PATH` in prioritized order
    (`brave-browser`, `brave`, `google-chrome-stable`, `google-chrome`,
    `chromium-browser`, `chromium`, `microsoft-edge-stable`, `microsoft-edge`).
  - Probes Snap package locations (`/snap/bin/<browser>`).
  - Probes Flatpak app IDs via `flatpak info <app_id>`.
- **Edge Cases**:
  - When Flatpak is detected, arguments must be prefixed with
    `["run", "<app_id>"]`.
  - Unrecognized browser names default to resolving `"brave"`.
- **Error Handling**:
  - Raises `BraveBrowserError` when no valid executable or package is found on
    the host system.

### FR-BROWSER-002: Dynamic Remote Debugging Port Allocation

- **Description**: Scans localhost TCP ports to identify an unbound, available
  port starting from a designated base port for CDP debugging.
- **Input**:
  - `base_port`: Initial port number to probe (`PortNumber` or `None`,
    default: `None` → falls back to the capability default of `9222`).
- **Output**:
  - Allocated `PortNumber` (e.g. `9222`, `9223`) that is free for binding on
    `127.0.0.1`.
- **Business Rules**:
  - Probes ports sequentially from the starting port upward using non-blocking
    socket bind checks.
  - Avoids collisions between concurrent automation runs and existing browser
    sessions.
  - Returns the first port that binds successfully.
- **Edge Cases**:
  - `base_port=None` falls back to the capability default start port of `9222`.
  - Ports already bound by another automation run or an existing browser
    session are skipped without error.
- **Error Handling**:
  - Raises `BraveBrowserError` when the candidate port range is exhausted with
    no free port.

### FR-BROWSER-003: Subprocess Process Lifecycle Execution

- **Description**: Spawns, monitors, and terminates isolated browser
  subprocesses with remote debugging enabled on the allocated port.
- **Input**:
  - `binary`: Resolved executable path (`str`).
  - `args`: Prefix arguments (`list[str]`) from the binary resolver capability.
  - `port`: Allocated debugging port (`PortNumber`).
  - `profile`: Profile directory name (`ProfileName`, `str`, or `None`;
    `None` maps to `"Default"`).
  - `headless`: Whether to run without a window (`bool`, default: `False`).
- **Output**:
  - A running process handle (POSIX process object) once the CDP debugging
    endpoint responds, or nothing on teardown.
- **Business Rules**:
  - Composes the launch command from the resolved binary, the remote debugging
    port, the profile directory, standard automation flags
    (`--no-first-run`, `--no-default-browser-check`,
    `--disable-blink-features=AutomationControlled`, `--lang=en-US`), and
    password-store flags.
  - Appends `--headless=new` when `headless` is true.
  - Polls the debugging endpoint until the process is ready or the readiness
    timeout (default: `60` seconds, poll interval `0.2` seconds) elapses.
  - `terminate_process` terminates gracefully and force-kills on timeout.
  - `is_process_running` reports whether the process is still active.
- **Edge Cases**:
  - `profile=None` is rendered as `--profile-directory=Default`.
  - `headless=True` replaces the windowed mode; it does not change the port or
    profile wiring.
  - A subprocess that ignores graceful termination is force-killed so no
    orphan browser survives the capability call.
- **Error Handling**:
  - Raises `BraveBrowserError` when the executable cannot be found, the process
    fails to spawn, or the readiness timeout elapses with no debugging
    endpoint.

### FR-BROWSER-004: Playwright CDP Connection Management

- **Description**: Establishes and tears down Playwright sessions over CDP
  against a browser subprocess listening on the allocated debugging port.
- **Input**:
  - `port`: Allocated debugging port (`PortNumber`) of the running browser.
- **Output**:
  - Asynchronous context manager yielding the active Page object for automation.
- **Business Rules**:
  - Resolves the debugging endpoint from the port, connects Playwright to the
    live browser target, and yields the active page.
  - Releases the connection and browser resources on context exit.
- **Edge Cases**:
  - A port with no listener is treated as an unreachable endpoint and fails
    fast rather than hanging on connect.
  - Tearing down the context after a mid-session failure still releases the
    connection to the browser it owns.
- **Error Handling**:
  - Raises `BraveBrowserError` when the endpoint is unreachable or the
    connection or page setup fails.

### FR-BROWSER-005: Composite Browser Driver Facade

- **Description**: Exposes a combined start/stop/connect driver interface
  that composes the process lifecycle and CDP connection capabilities into a
  single callable surface for higher-level consumers.
- **Input**:
  - `profile`: Target profile name (`ProfileName` or `str`, optional).
  - `headless`: Whether to launch in headless mode (`bool`, default: `False`).
- **Output**:
  - `start`: opaque process handle for the running browser.
  - `stop`: `None` (side-effect terminates the process).
  - `connect`: asynchronous context manager yielding the active `Page`.
- **Business Rules**:
  - `start` delegates to the process executor; `stop` terminates it.
  - `connect` delegates to the CDP connector against the allocated port.
- **Edge Cases**:
  - Calling `stop` when no process is running is a no-op.
  - Calling `connect` before `start` raises the same unreachable-endpoint
    error as FR-BROWSER-004.
- **Error Handling**:
  - Propagates `BraveBrowserError` from the underlying process and CDP
    capabilities.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `resolve_binary` | `browser_type: BrowserKind \| str = "brave"` | `tuple[str, list[str]]` (command, prefix args) | `BraveBrowserError` when no executable or package is found | `Resolved browser executable` | Detects and resolves the browser executable binary and prefix arguments across native, Snap, and Flatpak packaging. |
| `select_free_port` | `base_port: PortNumber \| None = None` | `PortNumber` | `BraveBrowserError` when the port range is exhausted | `Allocated remote debugging port` | Scans and allocates an available TCP port for remote debugging. |
| `execute_process` | `binary: str, args: list[str], port: PortNumber, profile: ProfileName \| str \| None = None, headless: bool = False` | Process handle of the running browser | `BraveBrowserError` on spawn failure or readiness timeout | `Browser process launched`, `Browser process terminated gracefully` | Spawns and monitors the browser subprocess until the debugging endpoint responds. |
| `terminate_process` | `proc: <process handle>` | `None` | `BraveBrowserError` when termination fails | `Browser process terminated gracefully`, `Browser process force-killed` | Gracefully terminates or force-kills the browser subprocess. |
| `is_process_running` | `proc: <process handle>` | `bool` | None | None | Reports whether the browser process is currently active. |
| `connect_cdp` | `port: PortNumber` | Async context manager yielding the active `Page` | `BraveBrowserError` when the endpoint is unreachable | None | Establishes the CDP connection context yielding the active page. |
| `start` | `profile: ProfileName \| str \| None = None`, `headless: bool = False` | Opaque process handle | `BraveBrowserError` when the browser fails to launch | `Browser process launched` | Composite driver entry: start the process and keep it running for CDP. |
| `stop` | None | `None` | None | `Browser process terminated` | Composite driver entry: terminate the managed browser process. |
| `connect` | None | Async context manager yielding the active `Page` | `BraveBrowserError` when the endpoint is unreachable | None | Composite driver entry: connect CDP against the allocated port. |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `execute` | `profile: ProfileName \| str \| None = None, headless: bool = False, browser_type: BrowserKind \| str = "brave"` | Async context manager yielding the active `Page` of the launched browser | `BraveBrowserError` when binary resolution, port allocation, process launch, or CDP connection fails | `Resolved browser executable`, `Allocated remote debugging port`, `Browser process launched` | Single composite entry point: resolves the binary, allocates a port, launches the browser, connects CDP, yields the page, and ensures teardown. |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| Brave / Chromium / Google Chrome / Microsoft Edge | out | Launch the chosen browser variant as an isolated subprocess with remote debugging enabled. | Binary absent → `BraveBrowserError` from the binary resolver capability, surfaced to the caller. |
| Playwright CDP endpoint | out | Drive automation against the live browser over the Chrome DevTools Protocol. | Endpoint unreachable or connection refused → `BraveBrowserError` from the CDP connector capability. |
| Host TCP port range (`127.0.0.1`) | out | Allocate a free debugging port per automation run. | Range exhausted → `BraveBrowserError` from the port selector capability. |
| Google login & logout feature | in | Consume CDP sessions for profile sign-in and sign-out automation. | Session teardown handled inside `execute` guarantees the browser is released even when sign-in automation fails. |
| CLI surface | in | Expose browser lifecycle operations to the `baa google` commands. | Capability error propagates as a non-zero CLI exit. |
| Shared contract & taxonomy layer | in | Provide the browser protocol, aggregate, error, and value-object definitions the capabilities implement. | Contract mismatch fails at import time, before any browser is launched. |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| Browser process readiness wait | ≤ 60 s from spawn to debugging endpoint response | Capability readiness timeout, measured from process spawn to first successful endpoint poll. |
| Port allocation scan | Return the first free port on the initial probe pass | Socket bind probe run against `127.0.0.1` from the base port upward. |
| Resource release on failure | Browser subprocess terminated on every exit path of `execute` | Async context manager teardown assertions in the contract test suite. |
| Linux desktop packaging coverage | Brave, Chrome, Chromium, and Edge resolved across native, Snap, and Flatpak | Binary resolver capability probe matrix per browser variant. |
| Deterministic port allocation | No two concurrent runs bind the same debugging port | Concurrent `select_free_port` invocation check in the contract test suite. |

## Test Scenarios

- `resolve_binary("brave")` returns the `brave-browser` executable on a host
  where it is on `$PATH`, and the expected result is a `(command, args)` tuple
  with an empty prefix.
- `select_free_port()` returns a `PortNumber` greater than zero that can be
  bound immediately afterwards, and the expected result is a successful second
  bind of the same port by the caller.
- `select_free_port()` raises `BraveBrowserError` when the port range is fully
  occupied, and the expected result is an error instead of a duplicate
  allocation.
- `execute_process` spawns a browser subprocess with
  `--remote-debugging-port` set to the allocated port, and the expected result
  is a process handle whose debugging endpoint answers before the readiness
  timeout.
- `execute_process` converts `profile=None` to `--profile-directory=Default`,
  and the expected result is a launch command that names the Default profile.
- `terminate_process` stops a running handle and `is_process_running` then
  returns `False`, and the expected result is no lingering browser process.
- `terminate_process` force-kills a handle that ignores graceful termination,
  and the expected result is a reaped process within a bounded wait.
- `connect_cdp(port)` against a running browser yields a page object bound to
  that browser, and the expected result is a page that can be driven before
  context exit.
- `connect_cdp` against a port with no listener raises `BraveBrowserError`, and
  the expected result is an error rather than a hung connection.
- `execute(profile="p1", browser_type="brave")` yields an active page from a
  browser running with the `p1` profile directory, and the expected result is
  automatic subprocess teardown after the context exits.
- `execute` propagates `BraveBrowserError` when no browser binary exists on
  the host, and the expected result is an error with no spawned subprocess
  left behind.
- `execute` tears the browser down when the CDP connection fails mid-session,
  and the expected result is no orphan process after the error surfaces.

## Assumptions & Constraints

- Assumes a Linux desktop host: browser detection covers native packaging,
  Snap (`/snap/bin/<browser>`), and Flatpak app IDs only.
- Assumes the Chrome DevTools Protocol is available on the allocated port
  after spawn, as exposed by Chromium-based browsers only.
- Constrained to TCP ports on `127.0.0.1`; remote debugging endpoints on other
  interfaces are out of scope.
- Playwright provides the CDP transport; the module does not implement a raw
  CDP client.
- The `IBrowserDriverProtocol` adapter exists for backward compatibility with
  pre-capability callers and is not part of the capability contract above.

## Glossary

- **CDP**: Chrome DevTools Protocol — the debugging protocol Chromium-based
  browsers expose on a local TCP port for automation.
- **Capability**: A single-responsibility class implementing one protocol of
  the browser contract; one FR per capability.
- **BrowserKind**: The value-object type naming a supported browser variant:
  `"brave"`, `"chrome"`, `"chromium"`, or `"edge"`.
- **PortNumber**: The value-object type for a TCP port in `0..65535` used for
  remote debugging allocation.
- **ProfileName**: The value-object type naming a browser profile directory.
- **Readiness**: The state where the browser subprocess answers on its
  debugging endpoint, which is when `execute_process` returns.
- **Prefix arguments**: Leading command words injected before the browser
  executable path, e.g. Flatpak's `["run", "<app_id>"]`.
- **Agent Orchestrator**: The composition root that wires the four browser
  capabilities behind the single `execute` entry point.
