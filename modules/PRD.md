# PRD — Brave Automation Arwaky (`baa`)

## Problem Statement

Managing dozens of browser profiles manually for automated tasks, multi-account operations, or isolated workflows is tedious, error-prone, and insecure. Traditional approaches rely on third-party password manager extensions (e.g., Bitwarden) that suffer from frequent device-verification OTPs, master password locks upon browser restart, and cumbersome UI popups. Furthermore, manual editing of browser profile configuration files risks state corruption if performed while the browser is running. `baa` provides a deterministic, zero-master-password local provisioning CLI that configures native Brave profiles directly into Chromium's registry and generates native Chromium password manager CSV files for instantaneous, 1-click autofill.

### Strict CSV Input / Output Data Standard

The entire application standardizes **exclusively on CSV** for all operational input and output datasets:

1. **Master Identity Input (`profile.csv`)**: A single flat CSV file (`no,profile,username,password` + optional `totp`/`2fa` column) acts as the Single Source of Truth for profile provisioning, Google login automation, and password generation.
2. **Password Manager I/O (`passwords.csv`)**: Native Chromium Password Manager format (`username,password,sites,note`) used for exporting and directly synchronizing credentials into Brave's SQLite `Login Data` databases across all profiles without Web UI interaction.

---

## Architecture Principles: Capability-Based Specification

This project strictly adheres to a **Capability-Based Specification** hierarchy:

- **PRD (Product Requirements Document)**: Outlines **WHAT** and **WHY** at the product level for stakeholders and engineers.
- **FRD (Functional Requirements Document)**: Outlines **WHAT** each feature can do functionally, enforcing **1 Functional Requirement (FR) = 1 Capability**.
- **Capabilities (Code Layer)**: Implement **HOW** each FR executes under the hood (classes, protocols, CDP drivers, atomic file operations).

```text
┌───────────────────────────────────────────────────────────────┐
│                 PRD (Root / modules/PRD.md)                   │
│          Product Requirements: WHAT & WHY (Product Level)     │
└──────────────────────────────┬────────────────────────────────┘
                               │ maps to
┌──────────────────────────────▼────────────────────────────────┐
│             Feature Module FRDs (modules/*/FRD.md)             │
│   Capability-Based: 1 Functional Requirement (FR) = 1 Capability│
│           Declares WHAT the feature module can do             │
└──────────────────────────────┬────────────────────────────────┘
                               │ realized by
┌──────────────────────────────▼────────────────────────────────┐
│           Capabilities Implementation (modules/*/src/)         │
│          Implements HOW each capability executes in code       │
└───────────────────────────────────────────────────────────────┘
```

---

## Goals & Success Metrics

- **Goal 1 (Instant Profile Provisioning from CSV)**: Provision and register multiple local Brave profiles into Chromium's `Local State` in under 1 second from `profile.csv` without GUI interaction.
- **Goal 2 (Direct SQLite Password Synchronization)**: Import, export, and wipe credentials directly to/from Chromium's native `Login Data` databases across all profiles using the system Brave Safe Storage AES key—completely eliminating the need for web UI clicks or third-party extensions.
- **Goal 3 (Strict Data Security & Privacy)**: Adhere 100% to XDG Base Directory Specification (v0.8) with `0700` directories and `0600` secret CSV files.
- **Goal 4 (State Integrity & Crash Protection)**: Prevent browser state corruption by enforcing strict running-state guards and automated atomic backup of `Local State`.
- **Goal 5 (Automated Google Operations from CSV)**: Automate Google account sign-in with 2FA/TOTP handling and persistent session cookie storage across isolated profiles using `profile.csv` as input.

---

## User Personas

- **Automation Engineer / DevOps**: Needs to provision 10+ isolated browser profiles with pre-configured credentials from a simple spreadsheet (`profile.csv`) for scraping, automated testing, or autonomous agents.
- **Power User / Multi-Account Operator**: Operates multiple Google/web accounts simultaneously and requires distinct, pre-registered Brave profiles with zero password re-entry friction.
- **Security-Conscious Developer**: Demands that local application state and credential files follow OS privacy standards (XDG compliance, strict permissions) without cloud vendor lock-in.

---

## Scope

- **In scope**:
  - CSV as the sole input format (`profile.csv`) for profiles and accounts.
  - CSV as the sole export/import format (`passwords.csv`) for password management.
  - Symmetrical 4-verb lifecycle (`List`, `Import`, `Export`, `Reset`) across Profile and Password domains.
  - Automated detection of Brave user-data directories across Linux (Native, Flatpak, Snap).
  - Safe discovery and provisioning of Brave profiles in `Local State` and `Preferences`.
  - Process running and lock file (`SingletonLock`, `SingletonSocket`) detection.
  - XDG-compliant workspace initialization (`baa init`).
  - Headless/CDP browser subprocess management with Playwright.
  - Google account login automation, dynamic RFC 6238 TOTP 2FA handling, and session cookie persistence driven by `profile.csv`.
- **Out of scope**:
  - Environment variable based profile credential configuration (`BAA_PROFILE_*`).
  - Third-party cloud password manager extensions (Bitwarden, 1Password).
  - Modifying Chromium binary source code.
  - Non-Chromium browsers (Firefox, Safari).

---

## Product Capability Matrix (1 FR = 1 Capability)

Every product feature corresponds to a dedicated Feature Module, where each Functional Requirement (FR) represents one concrete architectural Capability:


| Feature Module | FR ID      | Capability Name        | Description / Scope                                                                      | Implementation File                                              |       Module Spec       |
| :--------------- | :----------- | :----------------------- | :----------------------------------------------------------------------------------------- | :----------------------------------------------------------------- | :-----------------------: |
| **Google**     | **FR-001** | Login Automation       | Automated Google authentication from `profile.csv` with 2FA/TOTP and session verification | `capabilities_google_login.py` (`GoogleLoginAutomation`)         |  [FRD](google/FRD.md)  |
| **Google**     | **FR-002** | Logout Automation      | Invalidate Google session and clear local session cookies                                | `capabilities_google_logout.py` (`GoogleLogoutAutomation`)       |  [FRD](google/FRD.md)  |
| **Google**     | **FR-003** | Session Storage        | Persist, restore, list, and purge Google session cookies (mode `0600`)                    | `capabilities_google_session.py` (`GoogleSessionStorage`)        |  [FRD](google/FRD.md)  |
| **Profile**    | **FR-001** | Profile Lister         | Lists registered and candidate browser profiles and user-data paths                      | `capabilities_profile_lister.py` (`ProfileLister`)                |  [FRD](profile/FRD.md)  |
| **Profile**    | **FR-002** | Profile Importer       | Provisions profiles from `profile.csv` and updates `Local State` atomically              | `capabilities_profile_importer.py` (`ProfileImporter`)            |  [FRD](profile/FRD.md)  |
| **Profile**    | **FR-003** | Profile Exporter       | Exports registered browser profiles into `profile.csv`                                  | `capabilities_profile_exporter.py` (`ProfileExporter`)           |  [FRD](profile/FRD.md)  |
| **Profile**    | **FR-004** | Profile Reset          | Resets and wipes non-Default profiles from `Local State` and filesystem                   | `capabilities_profile_reset.py` (`ProfileResetter`)               |  [FRD](profile/FRD.md)  |
| **Password**   | **FR-001** | Password Lister        | Lists configured credentials from `passwords.csv` or `profile.csv`                        | `capabilities_password_lister.py` (`PasswordLister`)             | [FRD](password/FRD.md) |
| **Password**   | **FR-002** | CSV Importer & Sync    | Parses `passwords.csv` and synchronizes directly into SQLite `Login Data` databases      | `capabilities_password_importer.py` (`PasswordImporter`)         | [FRD](password/FRD.md) |
| **Password**   | **FR-003** | CSV Exporter           | Extracts all Brave logins, merges with input, and writes `passwords.csv` (`0600`)         | `capabilities_password_exporter.py` (`PasswordExporter`)         | [FRD](password/FRD.md) |
| **Password**   | **FR-004** | Password Reset         | Wipes all saved credentials across all Brave profiles' SQLite `Login Data` databases    | `capabilities_password_reset.py` (`PasswordResetter`)             | [FRD](password/FRD.md) |
| **Browser**    | **FR-001** | Executable Resolver    | Detects browser binaries across native, Flatpak, and Snap formats                        | `capabilities_browser_resolver.py` (`BrowserBinaryResolver`)      |  [FRD](browser/FRD.md)  |
| **Browser**    | **FR-002** | Port Selector          | Dynamic TCP port scanning for CDP debugging                                              | `capabilities_browser_selector.py` (`BrowserPortSelector`)        |  [FRD](browser/FRD.md)  |
| **Browser**    | **FR-003** | Process Executor       | Spawns and manages browser subprocess lifecycle with isolation flags                     | `capabilities_browser_executor.py` (`BrowserProcessExecutor`)     |  [FRD](browser/FRD.md)  |
| **Browser**    | **FR-004** | CDP Connector          | Connects Playwright over CDP to active debugging sessions                                | `capabilities_browser_connector.py` (`BrowserCdpConnector`)       |  [FRD](browser/FRD.md)  |
| **Workspace**  | **FR-001** | Workspace Provisioner  | Inits `.baa/` symlinks, sets up `.env` (paths only), configures `.gitignore`              | `capabilities_workspace_provisioner.py` (`WorkspaceProvisioner`) | [FRD](workspace/FRD.md) |
| **Shared**     | **FR-001** | XDG Directory Resolver | Strict resolution of XDG v0.8 paths with canonicalization                                | `utility_common_fs.py` (`resolve_base_dir`)                      |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-002** | Permission Enforcement | Atomic file writing and umask-independent `0700`/`0600` enforcement                       | `utility_common_fs.py` (`write_private_text`)                    |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-003** | Structured Logging     | Structlog pipeline with sensitive data redaction & file rotation                         | `utility_common_logger.py` (`logger`)                            |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-004** | Process Safety Guard   | Stateless AF_UNIX socket and PID liveness probing for browser running state               | `utility_profile_guard.py` (`brave_is_running`)                  |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-005** | Password Crypto & Sync | Linux Secret Service master key extraction, AES OSCrypt v11, SQLite Login Data sync      | `utility_password_crypto.py` (`encrypt_password_v11`)            |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-006** | Credential Validation  | Profile name validation, CSV schema parsing (`profile.csv`, `passwords.csv`)             | `utility_profile_credential.py` (`validate_profile_name`)        |  [FRD](shared/FRD.md)  |
| **Shared**     | **FR-007** | TOTP 2FA Utility       | RFC 6238 Time-based One-Time Password generation from base32 secrets                     | `utility_common_totp.py` (`generate_totp_code`)                  |  [FRD](shared/FRD.md)  |

---

## Feature Requirements (Prioritized)

### P0 — Must Have

- [X]  **Profile Management (List, Import, Export, Reset)**: Full profile lifecycle operations via `baa profile [list|import|export|reset]` directly on Chromium's `Local State` with safety guards (`modules/profile`).
- [X]  **Password Management (List, Import, Export, Reset)**: Direct native SQLite `Login Data` synchronization with OSCrypt AES encryption and unified single-case export (`modules/password`).
- [X]  **Strict XDG Base Directory Compliance**: Enforce `$XDG_CONFIG_HOME`, `$XDG_DATA_HOME`, `$XDG_STATE_HOME`, `$XDG_CACHE_HOME` with strict permissions (`modules/shared`).
- [X]  **Process Safety Guard**: Block edits when Brave is running unless explicit `--yes` override is passed (`modules/profile`).

### P1 — Should Have

- [X]  **Interactive CLI Wizard (`baa -i` / `baa interactive`)**: 5-menu interactive CLI matching user workflows (`List`, `Import`, `Export`, `Reset`).
- [X]  **Workspace Provisioner (`baa init`)**: Setup `.baa/` symlinks to XDG paths, template path-only `.env`, and update `.gitignore` (`modules/workspace`).
- [X]  **Browser Subprocess & CDP Driver (`modules/browser`)**: Modular executable resolution, dynamic port scanning, headless process lifecycle, and Playwright CDP session connectivity.
- [X]  **Google Authentication Workflow (`modules/google`)**: Automated headless login and session cookie persistence using CDP and native autofill driven by `profile.csv`.

### P2 — Nice to Have

- [X]  **Multi-browser Profile Sync**: Support discovering and ensuring profiles for Edge, Chrome, or Chromium directly (`--browser`).
- [X]  **Dynamic OTP / 2FA Integration**: Integrate RFC 6238 TOTP generator for 2FA-enabled profile credentials without external dependencies.

---

## Non-functional Requirements (High-level)

- **Performance**: Profile discovery and CSV generation execute in `< 100ms`.
- **Security**: All state directories created with `0700` (POSIX); all credential files, cookie sessions, and `.env` created with `0600`. Secrets never logged in plaintext.
- **Reliability**: Atomic file writes for `Local State` and automated timestamped backups prevent corruption during sudden termination.
- **Compatibility**: Supports Python 3.10+ on Linux.

---

## Technical Notes

- **OSCrypt Password Encryption**: Plaintext passwords in `passwords.csv` are converted to Chromium v11 encrypted blobs via AES-128-CBC using the PBKDF2-derived key retrieved from the system Secret Service (`Brave Safe Storage`).
- **Flatpak Singleton Sockets**: On Linux Flatpak, socket connection probing (`SingletonSocket`) is utilized as the primary liveness signal across process boundaries.

