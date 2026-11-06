# DATA — baa

## Data Overview

The shared layer manages XDG base directory paths, profile metadata (Local State JSON entries), Chromium password CSV files, native Login Data SQLite databases, and Google session cookie files. Feature modules read and write these data shapes through the shared contracts; the shared layer enforces atomic I/O with 0700/0600 permissions on all private artifacts.

## Data Requirements

### DT-SHARED-001: Profile Credential CSV

| Type | Description |
|------|-------------|
| Type | `profile.csv` / `passwords.csv` rows: `username,password,sites,note` |
| Description | Human-readable credential records consumed by the profile and password features. |

### DT-SHARED-002: Local State JSON Metadata

| Type | Description |
|------|-------------|
| Type | Chromium `Local State` JSON: profile directory names, display names |
| Description | Read/written by the profile feature to register and reconcile profiles. |

### DT-SHARED-003: Login Data SQLite Database

| Type | Description |
|------|-------------|
| Type | Per-profile `Login Data` SQLite DB (Chromium schema) |
| Description | Native password storage; injected/wiped by the password feature via OSCrypt v11. |

### DT-SHARED-004: Session Cookie Files

| Type | Description |
|------|-------------|
| Type | JSON session cookie files under `$XDG_DATA_HOME/baa/session/<profile>/` |
| Description | Persisted Google session cookies; saved/loaded/cleared by the Google feature. |

### DT-SHARED-005: XDG Directory Layout

| Type | Description |
|------|-------------|
| Type | Directories under `$XDG_STATE_HOME/baa` and `$XDG_DATA_HOME/baa` |
| Description | State and data directories; created with 0700, secret files with 0600. |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
