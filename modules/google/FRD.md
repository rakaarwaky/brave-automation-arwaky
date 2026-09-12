# FRD — Google Automation Module (`modules/google`)

## System Overview

The Google module provides automated authentication, session management, and signout workflows for Google accounts in Brave browser profiles using Chrome DevTools Protocol (CDP) and native session cookie persistence.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                     modules/google                     │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_google_orchestrator.py      │
│  DI Container:       root_google_container.py          │
├────────────────────────────────────────────────────────┤
│  FR-001: Google Login Automation Capability            │
│          (capabilities_google_login.py)                │
├────────────────────────────────────────────────────────┤
│  FR-002: Google Logout Automation Capability           │
│          (capabilities_google_logout.py)               │
├────────────────────────────────────────────────────────┤
│  FR-003: Google Session Storage Capability             │
│          (capabilities_google_session.py)              │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Google Login Automation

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
  - When Google returns a verification challenge (`Verify it's you`, `Couldn't sign you in`, `This browser or app may not be secure`), browser stays open up to 60 seconds for manual CAPTCHA resolution; script polls error element and continues to password field once challenge is cleared.
  - Confirms authentication by checking redirection to `myaccount.google.com` or avatar presence.
  - Persists session cookies via FR-003 upon `success` or `already_logged_in`.
- **Edge Cases**:
  - Missing or blank rows in `profile.csv` are skipped with structured warnings without failing the entire batch.
  - Google presenting an unassisted verification challenge (CAPTCHA, phone prompt) keeps browser open up to 60s; script polls for error clearance and continues to password field automatically once resolved.
  - Profile directory not matching display name is resolved case-insensitively using `Local State` cache.
- **Error Handling**:
  - Catches navigation and selector timeouts, returning `{ "status": "failed", "message": ... }`.
  - Plaintext passwords and TOTP codes are strictly redacted and never leaked into logs or error messages.
  - Browser process is guaranteed to terminate in a `finally` block even if unexpected exceptions occur.

### FR-002: Google Logout Automation

- **Description**: Terminates active Google account sessions for a specified profile by navigating to Google's sign-out endpoint and clearing persisted local session cookies.
- **Input**:
  - `profile_name`: Profile display name or directory name (`str`).
  - Options: `headless` (`bool`), `timeout_ms` (`int`), `user_data_dir` (`Path | None`), `session_dir` (`Path | None`).
- **Output**:
  - Structured dictionary containing:
    - `profile`: Profile display name.
    - `dir_name`: Resolved Chromium directory name.
    - `status`: Outcome code (`success`, `failed`).
    - `message`: Descriptive status message.
- **Business Rules**:
  - Resolves profile directory name via `resolve_profile_dir`.
  - Launches isolated Brave instance and navigates to `https://accounts.google.com/Logout`.
  - Awaits DOM stabilization to ensure server-side session termination requests complete.
  - Automatically purges local stored cookies for the profile via FR-003 upon sign-out completion.
  - Idempotent: succeeds cleanly even if the profile was not currently logged in.
- **Edge Cases**:
  - Invoking logout when no session cookies exist still performs the browser sign-out URL visit and succeeds.
- **Error Handling**:
  - Browser launch failures or navigation timeouts return structured `{ "status": "failed" }` without crashing the application.
  - Process lifecycle is managed via `finally: bpm.stop()` to prevent orphan browser instances.

### FR-003: Google Session Storage & Persistence

- **Description**: Securely exports, restores, inspects, and purges Google browser context cookies across automation runs, enabling instantaneous authenticated access without repeated credential entry.
- **Input**:
  - `page`: Playwright `Page` instance (for cookie export and context injection).
  - `profile_name`: Profile identifier (`str` or `ProfileName`).
  - `session_dir`: Optional directory path (`Path | None`, defaults to `$XDG_DATA_HOME/baa/session`).
- **Output**:
  - `save_session_cookies`: Absolute `Path` of the persisted cookie JSON file.
  - `load_session_cookies`: `bool` indicating whether valid cookies were injected.
  - `clear_session_cookies`: `bool` indicating whether the cookie file was deleted.
  - `list_saved_sessions`: `list[dict]` containing session inventory metadata (`profile`, `path`, `cookie_count`, `size_bytes`, `modified`).
- **Business Rules**:
  - Session files are stored at `$XDG_DATA_HOME/baa/session/{safe_profile_name}_cookies.json`.
  - Session directory is verified with mode `0700` (`ensure_private_dir`); cookie files are written atomically with mode `0600` (`write_private_text`).
  - Loading validates that the file exists, contains non-empty JSON list data, and catches malformed JSON without raising uncaught exceptions.
  - Purging unlinks the file and returns `True` if removed, `False` if not present.
- **Edge Cases**:
  - Profile names containing special characters or path traversal are sanitized via `validate_profile_name`.
  - Empty or corrupt cookie files are safely ignored with a warning log, returning `False` without failing the calling workflow.
- **Error Handling**:
  - File system I/O errors (permission denied, OS errors) are logged as warnings and handled gracefully.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `login_google(page, creds, timeout_ms)` | `Page`, `Mapping[str, str]`, `int` | `dict[str, Any]` | Execute Google login on a Playwright page with TOTP support |
| `load_profiles_from_csv(csv_path)` | `Path \| str` | `list[dict[str, str]]` | Parse and validate credentials from CSV file |
| `login_profile(profile_name, ...)` | `str`, `str`, `str`, `bool`, `int`, ... | `dict[str, Any]` | Automate browser launch, session re-use, and Google login for one profile |
| `login_all_profiles_from_csv(...)` | `Path`, `list[str] \| None`, `bool`, ... | `list[dict[str, Any]]` | Batch runner automating Google login across profiles in CSV |
| `logout_google(page, timeout_ms)` | `Page`, `int` | `dict[str, Any]` | Execute Google sign-out navigation on a Playwright page |
| `logout_profile(profile_name, ...)` | `str`, `bool`, `int`, ... | `dict[str, Any]` | Automate browser launch, Google sign-out, and cookie cache purge |
| `save_session_cookies(page, profile_name, ...)` | `Page`, `str`, `Path \| None` | `Path` | Export cookies from context and write to disk with mode 0600 |
| `load_session_cookies(page, profile_name, ...)` | `Page`, `str`, `Path \| None` | `bool` | Restore cookies from disk into browser context |
| `clear_session_cookies(profile_name, ...)` | `str \| ProfileName`, `Path \| None` | `bool` | Delete persisted cookie file for a profile |
| `list_saved_sessions(session_dir)` | `Path \| None` | `list[dict[str, Any]]` | List all profiles with persisted cookies and metadata |

## Integration Points

- **Internal**:
  - `modules/browser`: Manages Brave browser subprocess lifecycle and CDP connectivity (`BraveProcessManager`).
  - `modules/profile`: Provides user-data directory resolution and profile directory mapping (`resolve_profile_dir`).
  - `modules/shared`: Provides atomic file I/O (`utility_common_fs`), sensitive data logging (`utility_common_logger`), and TOTP computation (`utility_common_totp`).
  - `modules/cli`: Exposes Google automation commands (`baa google login/logout/session`).
- **3rd Party**:
  - Google Accounts (`https://accounts.google.com`).
  - Google Logout (`https://accounts.google.com/Logout`).

## Non-functional Requirements (Detailed)

- **Security**:
  - Credentials (passwords, TOTP secrets) are never emitted in plaintext logs or error traces.
  - Cookie persistence files are stored with mode `0600` inside a `0700` directory under `$XDG_DATA_HOME/baa/session/`.
- **Stealth & Anti-Detection**:
  - Browser is spawned with `--disable-blink-features=AutomationControlled` to minimize bot-detection during Google authentication.
- **Reliability & Performance**:
  - Fast-path session restoration eliminates redundant logins when existing cookies remain valid.
  - Configurable timeouts (default: 30s login, 20s logout) prevent indefinite hanging on slow connections.
  - All browser subprocesses are strictly cleaned up in `finally` blocks.

## Test Scenarios / QA Checklist

- [x] Parse `profile.csv` with mandatory and optional TOTP columns correctly.
- [x] Resolve logical profile display names to physical profile directories.
- [x] Detect pre-existing authenticated session and return `already_logged_in`.
- [x] Fill email, password, and resolve RFC 6238 TOTP prompts automatically.
- [x] Browser stays open on CAPTCHA/verification challenge for manual resolution (up to 60s).
- [x] After CAPTCHA cleared, script continues to password field automatically.
- [x] Navigate Google Logout endpoint and confirm clean sign-out.
- [x] Persist session cookies with mode `0600` upon successful authentication.
- [x] Inject stored cookies into browser context on subsequent runs.
- [x] Purge session cookies upon explicit logout or session clear command.
- [x] List saved sessions with accurate cookie count and file metadata.

## Assumptions & Constraints

- Requires Brave browser or Chromium binary installed on the host.
- Interactive CAPTCHA or Google Phone Prompts: browser stays open up to 60s for manual resolution; script continues automatically once challenge clears.
- Network access to `accounts.google.com` is required.

## Glossary

- **CDP**: Chrome DevTools Protocol, used by Playwright to control the browser instance via a remote debugging port.
- **TOTP**: Time-based One-Time Password (RFC 6238), used for two-factor authentication.
- **Session Cookies**: Browser cookies holding authentication tokens for Google services.

## Reference

- PRD: [PRD.md](../PRD.md)
