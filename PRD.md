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
- 9router gateway provider-connection automation (Antigravity, Kilo Code, Cline) via `baa nr`.
- Browser automation primitives (tab, navigation, screenshot) over per-profile CDP sessions.

### Out of Scope

- Environment variable based profile credential configuration (`BAA_PROFILE_*`).
- Third-party cloud password manager extensions (Bitwarden, 1Password).
- Modifying Chromium binary source code.
- Non-Chromium browsers (Firefox, Safari).

---

## Project Requirements

### PR-BAA-001: Browser Module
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

### PR-BAA-008: 9router Provider Automation

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Automation Engineer | Connect Brave profiles to 9router providers via `baa nr` | The 9router gateway authenticates across isolated profiles just like OmniRoute | P2 |

#### Proposed Solution

A 9router provider-connection feature targeted at `http://localhost:20128` (dashboard `/dashboard/`, login `/login`, local DB `~/.9router/db/data.sqlite`, `providerConnections` table). Same three provider workflows — Antigravity (agy) Google OAuth, Kilo Code device-auth, Cline OAuth redirect.

#### Main User Flow

1. User invokes `baa nr agy` / `baa nr kilocode` / `baa nr cline`.
2. Orchestrator connects to the 9router dashboard and retrieves auth/device URLs.
3. Brave performs OAuth/device approval; the 9router `providerConnections` table records the connection.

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

### PR-BAA-007: Shared Foundation and Workspace Module

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | Consistent taxonomy value objects, domain contracts, shared utilities, and a reproducible XDG workspace | Features interoperate cleanly across strict architecture layers and every `baa` run starts from the same local layout | P2 |

#### Proposed Solution

Maintain shared value objects, error hierarchies, contract ABCs, and cross-cutting filesystem and logging utilities in a common shared layer. Provision XDG directories, configure local `.baa/` symlinks, produce a template `profile.csv`, and set up gitignore rules via `baa init`.

#### Main User Flow

1. Feature modules import value objects and protocol contracts from the shared layer.
2. Boundary crossings enforce taxonomy types instead of raw primitives.
3. `baa init` creates XDG directories, `.baa/` symlinks, and the template `profile.csv`.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All eight PR-BAA entries are implemented in `modules/` (browser, profile, password, google, 9router, workspace, shared, cli); the CLI exposes `init`, `profile`, `password`, `google`, `nr`, `browser`, and `interactive` subcommands (`baa --help`).
- Evidence: `pytest tests/ -q` → 262 passed, 1 skipped (2026-12-04); `ruff check modules` → clean; `lint-arwaky-cli scan modules` → 0 violations.
- PR-BAA-008 (9router) remains In Progress pending live-dashboard integration validation — see [ROADMAP.md](ROADMAP.md).
