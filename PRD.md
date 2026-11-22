# PRD — Brave Automation Arwaky (`baa`)

## Project Overview

`baa` is a deterministic, zero-master-password local provisioning CLI that configures native Brave profiles directly into Chromium's registry and generates native Chromium password manager CSV files for instantaneous, 1-click autofill. It manages dozens of browser profiles for automated tasks, multi-account operations, and isolated workflows without third-party password manager extensions or manual editing of browser profile configuration files.

## Goals

- **Goal 1 (Instant Profile Provisioning from CSV)**: Provision and register multiple local Brave profiles into Chromium's `Local State` in under 1 second from `profile.csv` without GUI interaction.
- **Goal 2 (Direct SQLite Password Synchronization)**: Import, export, and wipe credentials directly to/from Chromium's native `Login Data` databases across all profiles using the system Brave Safe Storage AES key—completely eliminating the need for web UI clicks or third-party extensions.

## Non-Goals

- Environment variable based profile credential configuration (`BAA_PROFILE_*`).
- Third-party cloud password manager extensions (Bitwarden, 1Password).
- Modifying Chromium binary source code.
- Non-Chromium browsers (Firefox, Safari).

## Target Users

| Persona | Need | Current Pain | Desired Outcome |
|---------|------|--------------|-----------------|
| Automation Engineer / DevOps | Provision 10+ isolated browser profiles with pre-configured credentials from `profile.csv` | Manual profile setup is tedious, error-prone, and insecure | One-command profile provisioning from CSV |
| Power User / Multi-Account Operator | Distinct, pre-registered Brave profiles with zero password re-entry friction | Multiple Google/web accounts require repeated sign-in | Persistent sessions with pre-imported credentials |
| Security-Conscious Developer | Local state and credential files follow OS privacy standards (XDG compliance, strict permissions) without cloud vendor lock-in | Cloud password managers lock data behind vendor vaults | Local, XDG-compliant, `0700`/`0600`-protected state |

## Scope

### In Scope

- CSV as the sole input format (`profile.csv`) for profiles and accounts.
- CSV as the sole export/import format (`passwords.csv`) for password management.
- Symmetrical 4-verb lifecycle (`List`, `Import`, `Export`, `Reset`) across Profile and Password domains.
- Automated detection of Brave user-data directories across Linux (Native, Flatpak, Snap).
- Safe discovery and provisioning of Brave profiles in `Local State` and `Preferences`.
- Process running and lock file (`SingletonLock`, `SingletonSocket`) detection.
- XDG-compliant workspace initialization (`baa init`).
- Headless/CDP browser subprocess management with Playwright.
- Google account login automation, dynamic RFC 6238 TOTP 2FA handling, and session cookie persistence driven by `profile.csv`.

### Out of Scope

- Environment variable based profile credential configuration (`BAA_PROFILE_*`).
- Third-party cloud password manager extensions (Bitwarden, 1Password).
- Modifying Chromium binary source code.
- Non-Chromium browsers (Firefox, Safari).

---

## Project Requirements

### PR-BAA-001: Browser Infrastructure
<!-- Tier P0: entry -001 is always P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Automation Engineer | Provision multiple local Brave profiles into Chromium's `Local State` in under 1 second from `profile.csv` | I can run scraping, automated testing, or autonomous agents without GUI interaction | `baa profile import` completes in < 1s |

#### Proposed Solution

Parse `profile.csv` (`no,profile,username,password`) as the Single Source of Truth, detect Brave user-data directories across Linux (Native, Flatpak, Snap), enforce process running and lock file guards (`SingletonLock`, `SingletonSocket`), and atomically register profiles in `Local State` with timestamped backups.

#### Main User Flow

1. User writes `profile.csv`.
2. `baa init` creates `.baa/` symlinks to XDG paths, template `profile.csv`, and `.gitignore`.
3. `baa profile list` shows registered and candidate profiles.
4. `baa profile ensure [NAMES] [--csv FILE]` registers profiles into Chromium/Brave `Local State`.

### PR-BAA-002: CLI Command Surface
<!-- Tier P1: the first P1 entry. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Power User | Import, export, and wipe credentials directly to/from Chromium's native `Login Data` databases across all profiles | No web UI clicks or third-party extensions needed for autofill | `baa password generate` / `baa password import` in one command |

#### Proposed Solution

Use `passwords.csv` (Native Chromium Password Manager format) as the import/export format, convert plaintext passwords to Chromium v11 encrypted blobs via AES-128-CBC using the PBKDF2-derived key from the system Secret Service (`Brave Safe Storage`), and sync directly into SQLite `Login Data` databases across all profiles.

#### Main User Flow

1. User writes `passwords.csv` (`name,url,username,password,note`).
2. `baa password generate [--csv FILE]` generates consolidated and per-profile password CSVs (`0600`).
3. `baa password import [--csv FILE]` validates and inspects Chromium native password CSV.
4. `baa password reset` wipes all saved credentials across all Brave profiles' SQLite `Login Data` databases.

### PR-BAA-003: Google Session Automation
<!-- Tier P2: the first P2 entry. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Automation Engineer | Coordinate profile provisioning, password sync, and Google login sessions in one orchestrated run | Isolated profiles stay authenticated for automated tasks without manual intervention | P2 |

#### Proposed Solution

Orchestrate the profile, password, and google features so a single command provisions isolated profiles, syncs credentials into Chromium native storage, and persists Google session cookies for headless automation.

#### Main User Flow

1. Orchestration provisions the isolated profiles and syncs their credentials.
2. It then drives Google login and persists the session cookies.
3. It finally tears down the isolated profiles cleanly.

### PR-BAA-004: OmniRoute Provider Automation

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Automation Engineer | Connect Brave profiles to OmniRoute providers | Third-party AI providers can authenticate across isolated profiles | P2 |

#### Proposed Solution

Automate dashboard login and OAuth/device-auth provider workflows for agy and kilocode providers using Playwright and CDP.

#### Main User Flow

1. User invokes `baa omni agy` or `baa omni kilocode`.
2. Orchestrator connects to OmniRoute dashboard and retrieves auth URLs.
3. Brave performs OAuth/device approval and updates connection status.

### PR-BAA-005: Password Storage Management

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Power User | Import and export credentials using native Chromium format | Passwords are automatically available in profile login stores | P1 |

#### Proposed Solution

Provide native password manager CSV generation, inspection, and direct SQLite encryption/decryption against Chromium Login Data databases.

#### Main User Flow

1. User generates or supplies a password CSV file.
2. `baa password import` inspects and validates the credential store.
3. `baa password export` retrieves stored credentials safely.

### PR-BAA-006: Profile Lifecycle Management

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| DevOps Engineer | Manage full profile lifecycle from creation to synchronization | Multi-profile automation environments remain reproducible | P0 |

#### Proposed Solution

Discover, register, backup, reconcile, and sync Brave profiles in Chromium Local State and sync chains across user data paths.

#### Main User Flow

1. User runs `baa profile list` to discover local profiles.
2. `baa profile ensure` registers missing profiles into Local State.
3. `baa profile sync` connects profiles into sync chains.

### PR-BAA-007: Shared Foundation and Taxonomy

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | Consistent taxonomy Value Objects, contracts, and utilities | Features interoperate cleanly across strict architecture layers | P2 |

#### Proposed Solution

Maintain shared value objects, error hierarchies, contract ABCs, and cross-cutting filesystem and logging utilities in a common shared layer.

#### Main User Flow

1. Feature modules import value objects and protocol contracts from shared.
2. Boundary crossings enforce taxonomy types instead of raw primitives.
3. Shared utilities provide consistent path, logging, and cryptographic primitives.

### PR-BAA-008: Workspace Provisioning and Setup

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| New User | Initialize workspace with standard XDG layout and templates | The project is ready for profile configuration and automation | P2 |

#### Proposed Solution

Provision XDG directories, configure local symlinks, produce template `profile.csv`, and set up gitignore rules via `baa init`.

#### Main User Flow

1. User runs `baa init`.
2. Workspace provisioner creates XDG directories and `.baa/` symlinks.
3. Template `profile.csv` and default configs are established.

### PR-BAA-009: Multi-Profile Browser Execution (browser_exec + browser_screenshot)
<!-- Tier P2: multi-profile browser execution primitives. -->

> **Not yet implemented — proposed.** The commands below (`baa browser exec`, `baa browser screenshot`) do not exist in the current CLI; they are planned work for this feature. State is `proposed` (ROADMAP.md). This entry describes the intended design and behavior; none of it is available in a released build today.

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Automation Engineer | Run a checkout flow, scrape a page, or fill a form against a named Brave profile from a single command | A multi-profile workflow completes in one command instead of manual per-profile clicks (e.g. run `goto_url` + `type_text` across 3 profiles in seconds, rather than minutes of GUI work) | P2 |

#### Proposed Solution

Add `browser_exec` (primitives: `new_tab`, `goto_url`, `page_info`, `click_at_xy`, `type_text`, `js`, `cdp`, `wait_for_load`, `list_tabs`) and `browser_screenshot`, each taking an explicit `profile` argument. Reuse the existing launch+CDP machinery (`BrowserOrchestrator`, `BrowserCdpConnector`, `BrowserProcessExecutor`, `BrowserPortSelector`, `BrowserBinaryResolver`) via Playwright `connect_over_cdp`, and implement under AES layering with `IBrowserExecProtocol` + `IBrowserExecAggregate` contracts and a `BrowserExecOrchestrator` agent wired into `ApplicationContainer`.

#### Main User Flow

1. User invokes `baa browser exec --profile <NAME> <op> [...]` or `baa browser screenshot --profile <NAME>`.
2. The executor validates the named profile, attaches to a Brave instance for it via CDP, and yields the target page.
3. The requested primitive runs against that profile's page; on teardown cookies are flushed and the browser process for the profile terminates.

**Example — run and capture:**

```text
$ baa browser exec --profile work-gmail goto_url https://example.com
page: https://example.com (Example Domain)

$ baa browser exec --profile work-gmail list_tabs
- [0] https://example.com

$ baa browser screenshot --profile work-gmail
wrote screenshot: $XDG_STATE_HOME/baa/screenshots/work-gmail-<timestamp>.png
```

**Common failures and recovery:**

- Profile does not exist: run `baa profile list` to confirm the name and `baa profile ensure <NAME>` to register it.
- Brave already running with that profile: close the Brave window for the profile first (a running instance owns the CDP port).
- CDP attach or primitive timeout: re-run with `BAA_LOG_LEVEL=DEBUG` for details.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
