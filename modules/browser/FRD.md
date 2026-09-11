# FRD — Browser Automation & CDP Module (`modules/browser`)

## System Overview

The Browser module controls the lifecycle of Chromium-based browser binaries (Brave, Chrome, Chromium, Edge), allocates dynamic Chrome DevTools Protocol (CDP) debugging ports, spawns isolated browser subprocesses, and manages Playwright CDP connections for automated profile operations.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────────────────────┐
│                          modules/browser                               │
├────────────────────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_browser_orchestrator.py                     │
│  DI Container:       root_browser_container.py                         │
├────────────────────────────────────────────────────────────────────────┤
│  FR-001: Browser Executable Resolution Capability                      │
│          (capabilities_browser_resolver.py)                            │
├────────────────────────────────────────────────────────────────────────┤
│  FR-002: Dynamic Port Allocation Capability                            │
│          (capabilities_browser_selector.py)                            │
├────────────────────────────────────────────────────────────────────────┤
│  FR-003: Subprocess Process Lifecycle Execution Capability             │
│          (capabilities_browser_executor.py)                            │
├────────────────────────────────────────────────────────────────────────┤
│  FR-004: Playwright CDP Connection Management Capability               │
│          (capabilities_browser_connector.py)                           │
└────────────────────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Browser Executable Resolution

- **Description**: Probes and resolves the browser binary executable path and prefix arguments across native system packaging formats (APT, DNF, Pacman), Snap, and Flatpak.
- **Input**:
  - `browser_type`: Browser variant identifier (`BrowserKind` or `str`, default: `"brave"`, supports `"brave"`, `"chrome"`, `"chromium"`, `"edge"`).
- **Output**:
  - Tuple of `(command, prefix_args)`: e.g. `("brave-browser", [])` or `("flatpak", ["run", "com.brave.Browser"])`.
- **Business Rules**:
  - Checks for native binaries in `$PATH` in prioritized order (`brave-browser`, `brave`, `google-chrome`, `chromium`, `microsoft-edge`).
  - Probes Snap package locations (`/snap/bin/<browser>`).
  - Probes Flatpak app IDs via `flatpak info <app_id>`.
  - Supports custom path overrides through environment variables.
- **Edge Cases**:
  - When Flatpak is detected, arguments must be prefixed with `["run", "<app_id>"]`.
  - Unrecognized browser names default to resolving `"brave"`.
- **Error Handling**:
  - Raises `ConfigurationError` when no valid executable or package is found on the host system.

### FR-002: Dynamic Remote Debugging Port Allocation

- **Description**: Scans localhost TCP ports to identify an unbound, available port starting from a designated base port, and constructs the corresponding CDP debugging endpoint URL.
- **Input**:
  - `start_port`: Initial port number to probe (`PortNumber` or `int`, default: `9222`).
  - `host`: Target interface address (`str`, default: `"127.0.0.1"`).
- **Output**:
  - `select_free_port`: Allocated `PortNumber` (e.g. `9222`, `9223`).
  - `build_debugging_url`: Debugging URL string (e.g. `"http://127.0.0.1:9222"`).
- **Business Rules**:
  - Probes ports sequentially from `start_port` up to `start_port + 100` using non-blocking socket bind checks (`SO_REUSEADDR`).
  - Avoids collisions between concurrent automation runs and existing browser sessions.
  - Returns the first verified open port.
- **Edge Cases**:
  - Passing port 0 triggers operating system ephemeral port assignment.
- **Error Handling**:
  - Raises `ConfigurationError` if no available port is found within the scan range (`start` to `start + 100`).

### FR-003: Subprocess Process Lifecycle Execution

- **Description**: Spawns browser subprocesses with isolated Chromium flags, monitors PID liveness, polls HTTP readiness endpoint (`/json/version`), and ensures clean process termination.
- **Input**:
  - `bin_path`: Executable command string (`str`).
  - `prefix_args`: Command prefix arguments (`list[str]`).
  - `profile`: Profile directory name (`ProfileName | str | None`).
  - `port`: Allocated CDP port (`PortNumber | int`).
  - `headless`: Flag to run without GUI window (`bool`).
- **Output**:
  - `spawn_browser_process`: Active `subprocess.Popen[bytes]` handle.
  - `is_process_running`: `bool` indicating whether the process is currently alive.
- **Business Rules**:
  - Spawns browser with isolation flags: `--remote-debugging-port=<port>`, `--profile-directory=<profile>`, `--no-first-run`, `--no-default-browser-check`, `--disable-blink-features=AutomationControlled`.
  - Polls `http://127.0.0.1:<port>/json/version` every 200ms up to 60s for HTTP readiness.
  - Terminates gracefully via `SIGTERM` (5s timeout) before falling back to `SIGKILL` to prevent lingering zombie processes.
- **Edge Cases**:
  - Rapid process exit before readiness check completes detects early crash and captures stderr.
- **Error Handling**:
  - Raises `RuntimeError` or `TimeoutError` if the browser fails to expose its debugging endpoint within the timeout window.

### FR-004: Playwright CDP Connection Management

- **Description**: Establishes, maintains, and cleanly releases remote Playwright CDP connections to active browser debugging ports.
- **Input**:
  - `port`: Debugging port number (`PortNumber` or `int`).
  - `timeout_ms`: Connection timeout in milliseconds (`int`, default: `30000`).
- **Output**:
  - Async context manager yielding a connected Playwright `Page` instance.
- **Business Rules**:
  - Connects over CDP via `playwright.chromium.connect_over_cdp("http://127.0.0.1:<port>")`.
  - Configures standard automation viewport (1280x800).
  - Guarantees Playwright driver context and browser connection disconnect cleanly upon context manager exit or error.
- **Edge Cases**:
  - Re-uses default page if already opened by Chromium on startup, otherwise creates a new page.
- **Error Handling**:
  - Catches connection refused or timeout errors and re-raises structured browser connection exceptions.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `resolve_binary(browser_type)` | `BrowserKind \| str` | `tuple[str, list[str]]` | Detect browser executable command and prefix arguments |
| `select_free_port(start_port, host)` | `PortNumber \| int`, `str` | `PortNumber` | Scan and allocate an unbound TCP port for CDP |
| `build_debugging_url(port, host)` | `PortNumber \| int`, `str` | `str` | Format remote debugging endpoint URL string |
| `spawn_browser_process(...)` | `str`, `list[str]`, `str \| None`, `int`, `bool` | `subprocess.Popen` | Spawn isolated browser subprocess with automation flags |
| `wait_for_readiness(port, timeout_s)` | `PortNumber \| int`, `float` | `bool` | Poll `/json/version` until browser CDP endpoint is ready |
| `terminate_process(proc, timeout_s)` | `subprocess.Popen`, `float` | `None` | Terminate browser subprocess cleanly (SIGTERM -> SIGKILL) |
| `is_process_running(proc)` | `subprocess.Popen` | `bool` | Check if browser subprocess PID is actively running |
| `connect_cdp(port, timeout_ms)` | `PortNumber \| int`, `int` | `AsyncContextManager[Page]` | Establish Playwright CDP connection context |
| `open_session(profile, headless, ...)` | `str \| None`, `bool`, `str` | `AsyncContextManager[Page]` | High-level orchestrated browser lifecycle and CDP session |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `taxonomy_common_vo` for domain Value Objects (`BrowserKind`, `PortNumber`, `ProfileName`), and `taxonomy_common_error` for exceptions.
  - `modules/google`: Consumes `BrowserOrchestrator` / `BraveProcessManager` to execute authenticated page workflows.
- **3rd Party**:
  - Playwright (`playwright.async_api.chromium.connect_over_cdp`).
  - Operating System process manager (`subprocess.Popen`, `signal`).

## Non-functional Requirements (Detailed)

- **Performance**:
  - Binary resolution completes in `< 30ms`.
  - Port scanning completes in `< 50ms`.
  - Browser process reaches ready state in `< 3s` on warm cache.
- **Reliability & Cleanup**:
  - Guaranteed process and socket cleanup prevents leaked headless browser instances.
  - Double termination mechanism (SIGTERM with 5s timeout followed by SIGKILL).
- **Stealth**:
  - Uses `--disable-blink-features=AutomationControlled` to minimize anti-bot fingerprinting.

## Test Scenarios / QA Checklist

- [x] Resolves native, Snap, and Flatpak binaries correctly across Linux environments.
- [x] Finds an available port starting from 9222 and constructs valid URL.
- [x] Spawns browser subprocess with required flags and verifies PID liveness.
- [x] Waits for `/json/version` readiness before returning.
- [x] Connects Playwright over CDP and yields valid `Page` object.
- [x] Terminates browser cleanly without leaving orphaned subprocesses.

## Assumptions & Constraints

- Requires at least one Chromium-based browser installed (Brave, Chrome, Chromium, or Edge).
- Playwright Python package must be installed in the runtime environment.
- TCP loopback (`127.0.0.1`) must be available for socket binding.

## Glossary

- **CDP**: Chrome DevTools Protocol, the debugging interface used to inspect and automate Chromium browsers.
- **Flatpak App ID**: Reverse-DNS identifier (e.g. `com.brave.Browser`) used to invoke sandboxed Flatpak applications.
- **Readiness Polling**: Querying the `/json/version` HTTP endpoint to ensure the browser CDP service is operational.

## Reference

- PRD: [PRD.md](../PRD.md)
