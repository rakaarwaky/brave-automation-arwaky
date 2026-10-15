# FRD — Google Automation Module (`modules/google`)

## Reference

- PRD: [`PRD.md`](../../PRD.md)
- Backlog: [`BACKLOG.md`](BACKLOG.md)

## System Overview

The Google module provides automated authentication, session management, and
signout workflows for Google accounts in Brave browser profiles using Chrome
DevTools Protocol (CDP) and native session cookie persistence.

The module follows the **1 FR = 1 Capability** design, where each Functional
Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                     modules/google                     │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: the Google orchestrator agent     │
│  DI Container:       the Google feature container      │
├────────────────────────────────────────────────────────┤
│  FR-GOOGLE-001: Google Login Automation Capability     │
│          (the login automation capability)             │
├────────────────────────────────────────────────────────┤
│  FR-GOOGLE-002: Google Logout Automation Capability    │
│          (the logout automation capability)            │
├────────────────────────────────────────────────────────┤
│  FR-GOOGLE-003: Google Session Storage Capability      │
│          (the session storage capability)              │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-GOOGLE-001: Google Login Automation

- **Description**: Automates Google Account sign-in for individual profiles or batch runs from `profile.csv`, resolves RFC 6238 TOTP 2FA challenges dynamically, re-uses existing valid sessions, and verifies authentication success.
- **Input**:
  - `profile_name`: Logical profile name (`str` or `ProfileName`).
  - `username`: Google email / username (`str`).
  - `password`: Google account password (`str`).
  - `totp_secret`: Optional base32 TOTP secret (`str | None`).
  - `csv_path`: Optional path to `profile.csv` (`Path | str`) for batch runs.
  - Options: `headless` (`bool`), `timeout_ms` (`int`), `persist_session` (`bool`), `delay_between` (`float`).
- **Output**:
  - Structured dictionary containing:
    - `profile`: Profile display name.
    - `dir_name`: Resolved Chromium directory name (e.g. `Default`, `Profile 1`).
    - `username`: Account username.
    - `status`: Outcome taxonomy (`success`, `already_logged_in`, `challenge_required`, `failed`).
    - `message`: Descriptive status summary.
- **Business Rules**:
  - Validates required columns (`profile`, `username`, `password`) and optional 2FA columns (`totp`, `2fa`, `totp_secret`, `otp`) in `profile.csv`.
  - Maps logical profile names to real Chromium profile directories via `resolve_profile_dir`.
  - Restores existing session cookies prior to navigation; if already authenticated (`myaccount.google.com` or active avatar), skips credential entry and returns `already_logged_in`.
  - Handles Google Account Chooser tiles or navigates email input (`#identifierId`) followed by password field.
  - When a 2-Step Verification prompt appears (`input[type="tel"]` or `input[name="totpPin"]`), automatically generates and submits a 6-digit TOTP code if `totp_secret` is configured.
  - When Google returns a verification challenge (`Verify it's you`, `Couldn't sign you in`, `This browser or app may not be secure`), browser stays open up to 60 s to allow manual resolution, then returns `challenge_required`.
  - Persists session cookies after successful login when `persist_session` is enabled.
- **Edge Cases**:
  - Missing `profile.csv` → `ConfigurationError` with clear message.
  - Malformed CSV rows (missing username/password) are skipped with a warning log.
  - Profile name with special characters is sanitized via `validate_profile_name`.
  - TOTP generation failure (invalid base32 secret) falls back to manual 2FA entry window.
- **Error Handling**:
  - `BraveAutomationError` → `failed` status with summary message.
  - Playwright timeout → `failed` status with timeout message.
  - Browser launch failure → `ConfigurationError` surfaces to caller.

### FR-GOOGLE-002: Google Logout Automation

- **Description**: Automates Google Account sign-out for a specific Brave profile, then purges its persisted session cookies to force fresh authentication on next login.
- **Input**:
  - `profile_name`: Logical profile name (`str` or `ProfileName`).
  - Options: `headless` (`bool`), `timeout_ms` (`int`, default `20000`).
- **Output**:
  - Structured dictionary containing:
    - `profile`: Profile display name.
    - `dir_name`: Resolved Chromium directory name.
    - `status`: Outcome taxonomy (`success`, `already_logged_out`, `failed`).
    - `message`: Descriptive status summary.
- **Business Rules**:
  - Maps logical profile name to Chromium directory via `resolve_profile_dir`.
  - Navigates to the Google logout endpoint and confirms sign-out.
  - Detects already-signed-out state (no account avatar / login page present) and returns `already_logged_out`.
  - Purges the persisted session cookie file after successful sign-out.
- **Edge Cases**:
  - Unknown profile name → `ConfigurationError`.
  - Logout navigation timeout → `failed` status with timeout message.
  - Missing session file during purge is treated as success (already clean).
- **Error Handling**:
  - Browser launch failure → `ConfigurationError` surfaces to caller.
  - `BraveAutomationError` → `failed` status with summary message.

### FR-GOOGLE-003: Google Session Storage

- **Description**: Persists, restores, lists, and clears Google session cookies per profile so repeat runs skip interactive login.
- **Input**:
  - `profile_name`: Logical profile name (`str` or `ProfileName`).
  - `session_dir`: Optional override for the cookie store root (`Path | None`).
- **Output**:
  - `save_session_cookies` → `Path` to the written cookie file, or `None` on failure.
  - `load_session_cookies` → `bool` restore success.
  - `list_saved_sessions` → `list[dict[str, Any]]` of profile metadata.
  - `clear_session_cookies` → `bool` removal success.
- **Business Rules**:
  - Session files are stored at `$XDG_DATA_HOME/baa/session/{safe_profile_name}_cookies.json`.
  - Session directory is verified with mode `0700`; cookie files are written atomically with mode `0600`.
  - Loading validates that the file exists, contains non-empty JSON list data, and catches malformed JSON without raising uncaught exceptions.
  - Purging unlinks the file and returns `True` if removed, `False` if not present.
- **Edge Cases**:
  - Profile names containing special characters or path traversal are sanitized via `validate_profile_name`.
  - Empty or corrupt cookie files are safely ignored with a warning log, returning `False` without failing the calling workflow.
- **Error Handling**:
  - File system I/O errors (permission denied, OS errors) are logged as warnings and handled gracefully.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `login_google` | `page: Page`, `creds: Mapping[str, str]`, `timeout_ms: int = 30000` | `dict[str, Any]` with `profile`, `dir_name`, `username`, `status`, `message` | Raises `BraveAutomationError` on navigation failure; returns `status="failed"` on timeout or `status="challenge_required"` when manual resolution is needed | Emits structured log lines for each login phase (session restore, credential entry, 2FA, verification) | Execute the Google sign-in workflow on a Playwright page, handling TOTP 2FA and session re-use |
| `load_profiles_from_csv` | `csv_path: Path \| str` | `list[dict[str, str]]` of credential rows | Raises `ConfigurationError` when the file is missing or required columns are absent | Emits a warning log for each skipped malformed row | Load and validate profile login credentials from a CSV file |
| `logout_google` | `page: Page`, `timeout_ms: int = 20000` | `dict[str, Any]` with `profile`, `dir_name`, `status`, `message` | Raises `BraveAutomationError` on navigation failure; returns `status="failed"` on timeout | Emits structured log lines for sign-out navigation and cookie purge | Execute the Google sign-out workflow on a Playwright page |
| `save_session_cookies` | `page: Page`, `profile_name: str \| ProfileName`, `session_dir: Path \| None = None` | `Path \| None` — path of the written cookie file, or `None` on failure | Returns `None` and logs a warning on I/O or serialization error | Emits a log event with the destination path | Persist session cookies from the browser context |
| `load_session_cookies` | `page: Page`, `profile_name: str \| ProfileName`, `session_dir: Path \| None = None` | `bool` — `True` when cookies were restored | Returns `False` (no raise) when the file is missing, empty, or malformed | Emits a warning log when a cookie file is skipped | Restore persisted session cookies into the browser context |
| `list_saved_sessions` | `session_dir: Path \| None = None` | `list[dict[str, Any]]` of per-profile session metadata | Returns an empty list when the session directory is absent | Emits a debug log with the resolved session directory | List all profiles that currently have saved session cookies |
| `clear_session_cookies` | `profile_name: str \| ProfileName`, `session_dir: Path \| None = None` | `bool` — `True` when a file was removed | Returns `False` when no file exists to remove | Emits a log event naming the purged profile | Delete saved session cookies for a given profile |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `execute` | `request: GoogleRequest` with `op` in `{"login", "logout", "list_sessions", "clear_session"}`, plus `profile_name`, `csv_path`, `timeout_ms`, `headless`, `delay_between`, `persist_session` | `GoogleResponse` carrying `op`, `ok`, `payload` (login/logout result rows, session list, or clear flag) and `error` | Returns `GoogleResponse` with `ok=False` and an `error` message for `BraveAutomationError`, `ConfigurationError`, `OSError`, `TimeoutError`, `ValueError`, `RuntimeError`, `KeyError`, or an unsupported `op` | Emits a structured error log with the failing `op` | Single entry point: run the requested Google operation through the injected login, logout, and session capabilities |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| Browser feature | Outbound | Manages Brave browser subprocess lifecycle and CDP connectivity | Browser launch or CDP attach failure raises `ConfigurationError` |
| Profile feature | Outbound | Resolves the user-data directory and maps logical profile names to Chromium directories | Unknown profile name raises `ConfigurationError` |
| Shared kernel | Outbound | Provides atomic private file I/O, structured logging, TOTP computation, and credential validation | I/O or validation failure is logged and surfaced to the caller |
| CLI surface | Inbound | Exposes Google automation commands (`baa google login`, `baa google logout`) | Argument parsing or missing `profile.csv` surfaces a `ConfigurationError` to the operator |
| Google Accounts | Outbound | Serves the sign-in flow at `https://accounts.google.com` | Network error or bot-detection challenge yields `status="failed"` or `status="challenge_required"` |
| Google Logout endpoint | Outbound | Serves sign-out at `https://accounts.google.com/Logout` | Navigation timeout yields `status="failed"` |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| Credential confidentiality | Credentials and TOTP secrets never appear in plaintext logs or error traces | Audit log output during login runs; grep for secret material in captured logs |
| Cookie file privacy | Cookie persistence files written with mode `0600` inside a `0700` directory under `$XDG_DATA_HOME/baa/session/` | Inspect filesystem modes after `save_session_cookies` runs |
| Login timeout budget | Login workflow bounded by `timeout_ms` (default 30 s) | Measure wall-clock duration of `login_google` against the configured timeout |
| Logout timeout budget | Logout workflow bounded by `timeout_ms` (default 20 s) | Measure wall-clock duration of `logout_google` against the configured timeout |
| Session restore fast-path | Repeat runs with valid cookies skip interactive login | Observe `status="already_logged_in"` on second consecutive run |
| Subprocess cleanup | All browser subprocesses terminate after each run, including on failure | Verify no orphan Brave processes remain after an error case |
| Anti-detection posture | Browser launched with `--disable-blink-features=AutomationControlled` | Inspect the launch arguments used by the browser subprocess manager |

## Test Scenarios

**FR-GOOGLE-001 — Google login automation**

- Session re-use: with valid persisted cookies present, `login_google` returns `status="already_logged_in"` without entering credentials.
- Happy path with credentials: given `profile`, `username`, and `password`, the workflow returns `status="success"` and the resolved `dir_name`.
- TOTP 2FA: when Google presents the 2-Step Verification prompt and a `totp_secret` is configured, a generated 6-digit code is submitted and the outcome is `status="success"`.
- Verification challenge: when Google returns a `Verify it's you` style challenge, the browser stays open up to 60 s and the outcome is `status="challenge_required"`.
- Batch runs: `profile.csv` with multiple rows drives one login per row, honouring `delay_between`.
- Missing CSV: a missing `profile.csv` raises `ConfigurationError`.
- Malformed row: a row missing `username` or `password` is skipped with a warning and the batch continues.

**FR-GOOGLE-002 — Google logout automation**

- Happy path: `logout_google` returns `status="success"` and purges the persisted cookie file.
- Already signed out: when no account session exists, the outcome is `status="already_logged_out"`.
- Unknown profile: an unknown profile name raises `ConfigurationError`.
- Purge idempotency: purging when no session file exists still reports success.

**FR-GOOGLE-003 — Google session storage**

- Round trip: cookies saved then loaded restore an authenticated session without re-entry of credentials.
- Privacy modes: the session directory is `0700` and each cookie file is `0600`.
- Corrupt file: a malformed JSON cookie file is ignored with a warning and `load_session_cookies` returns `False`.
- Listing: `list_saved_sessions` returns one metadata entry per persisted profile and an empty list when the directory is absent.
- Clearing: `clear_session_cookies` returns `True` after removal and `False` when nothing was stored.
- Name sanitization: profile names with special characters or path traversal are sanitized before being used as a filename.

**Aggregate dispatch**

- `execute` with `op="login"` returns `GoogleResponse` with `ok=True` and the login result rows as payload.
- `execute` with `op="logout"` returns `GoogleResponse` with `ok=True` and the logout result as payload.
- `execute` with `op="list_sessions"` returns `GoogleResponse` with `ok=True` and the saved-session list as payload.
- `execute` with `op="clear_session"` returns `GoogleResponse` with `ok` reflecting whether a file was removed, and requires `profile_name`.
- `execute` with an unsupported `op` returns `GoogleResponse` with `ok=False` and an `Unsupported operation` error.
- `execute` converts capability exceptions into a `GoogleResponse` with `ok=False` and the error message, without raising.

## Assumptions & Constraints

- Brave browser is installed and reachable via the managed CDP port.
- Playwright with Chromium support is available at runtime.
- `profile.csv` follows the documented column contract (`profile`, `username`, `password`, optional `totp`/`2fa`/`totp_secret`/`otp`).
- Google sign-in and sign-out page structure matches the documented selectors; Google may change these without notice.
- Session cookie persistence is per-profile and per-machine; cookies are not shared across hosts.
- All state lives under `$XDG_DATA_HOME/baa/` per the XDG Base Directory v0.8 contract.

## Glossary

- **Aggregate**: The single `execute` entry point that dispatches Google operations to the injected capabilities.
- **CDP**: Chrome DevTools Protocol — the debugging protocol used to drive the Brave subprocess.
- **Capability**: A single-responsibility class implementing one protocol contract (login, logout, session storage).
- **DI Container**: The wiring layer that constructs capabilities and injects them into the orchestrator.
- **Logical profile name**: The human-facing profile identifier used in `profile.csv`, mapped to a Chromium directory.
- **Orchestrator agent**: The agent that routes a `GoogleRequest` to the matching capability without containing domain logic itself.
- **Session cookies**: Persisted authentication cookies written as JSON under the session directory.
- **TOTP**: Time-based One-Time Password (RFC 6238) generated from a base32 secret for 2-Step Verification.
