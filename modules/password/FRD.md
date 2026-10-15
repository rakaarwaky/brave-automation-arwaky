# FRD — Native Password Manager Module (`modules/password`)

## Reference

- PRD: [PRD.md](../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The Password module handles the listing, importing, exporting, and resetting of
credentials adhering strictly to the native Chromium Password Manager CSV format
(`username,password,sites,note`) and direct synchronization with Chromium
`Login Data` SQLite databases.

The module follows the **1 FR = 1 Capability** design, where each Functional
Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                    modules/password                    │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: password orchestrator aggregate   │
│  DI Container:       password capability container     │
├────────────────────────────────────────────────────────┤
│  FR-PASSWORD-001: Password Credential Listing          │
│          (credential listing capability)               │
├────────────────────────────────────────────────────────┤
│  FR-PASSWORD-002: Chromium Password CSV Import         │
│          (password import capability)                  │
├────────────────────────────────────────────────────────┤
│  FR-PASSWORD-003: Chromium Password CSV Export         │
│          (password export capability)                  │
├────────────────────────────────────────────────────────┤
│  FR-PASSWORD-004: Browser Password Reset               │
│          (password reset capability)                   │
└────────────────────────────────────────────────────────┘
```

The orchestrator aggregates these four capabilities behind a single `execute`
entry point that dispatches a request to the matching capability, and the
container wires the capability implementations together for the surface layer.

## Functional Requirements

### FR-PASSWORD-001: Password Credential Listing

- **Description**: Loads configured credentials from `passwords.csv` (or fallback
  `profile.csv` / environment) and presents them as structured domain models.
- **Input**:
  - `csv_path`: Input path to credentials CSV (`Path | str | None`, default: `"passwords.csv"`).
  - `environ`: Optional environment mapping fallback (`Mapping[str, str] | None`).
- **Output**:
  - Structured mapping of profile names to credentials (`dict[str, ProfileCreds]`).
- **Business Rules**:
  - Attempts to load from `passwords.csv` first.
  - If `passwords.csv` is not specified or not found, checks for `profile.csv`.
  - Parses rows into `ProfileCreds` value objects.
  - Never logs or exposes plaintext passwords.
- **Edge Cases**:
  - `passwords.csv` absent but `profile.csv` present — the profile CSV is used.
  - Neither CSV present — the environment mapping supplies the credentials.
  - Empty CSV (header only) — an empty mapping is returned.
- **Error Handling**:
  - Malformed rows or an unsupported header produce a `ConfigurationError` describing the expectation.

### FR-PASSWORD-002: Chromium Password CSV Import & Profile Synchronization

- **Description**: Parses and validates an existing Chromium-compatible password
  CSV file (`passwords.csv`), extracts structured credentials into domain
  models, and automatically synchronizes them into the native `Login Data`
  SQLite databases across all discovered Brave profiles.
- **Input**:
  - `csv_path`: File system path to the password CSV file (`Path | str`, default: `"passwords.csv"`).
  - `sync_profiles`: Boolean indicating whether to synchronize credentials into browser profile SQLite databases (default: `True`).
- **Output**:
  - Structured mapping of profile names to credentials (`dict[str, ProfileCreds]`).
- **Business Rules**:
  - Validates CSV header contains required columns: `username`, `password`, `sites` (column `note` is optional).
  - All browser profiles share credentials; importing a `passwords.csv` updates all profiles (`Default`, `arwaky001`, `arwaky002`, etc.) automatically.
  - Plaintext passwords are encrypted into Chromium `v11` OSCrypt format using the system's Brave Safe Storage key retrieved from Secret Service (D-Bus).
  - Enforces a maximum file size limit of 50 MB to protect against oversized or malicious files.
  - Returns a `ConfigurationError` when the CSV path is missing, the file cannot be read, or required columns are absent.
- **Edge Cases**:
  - Oversized file (> 50 MB) — rejected before parsing.
  - Optional `note` column absent — import proceeds without notes.
  - `sync_profiles` false — credentials are parsed and returned without touching profile databases.
- **Error Handling**:
  - A missing `csv_path` raises `ConfigurationError` at the aggregate boundary.
  - A locked or missing `Login Data` database is reported per profile rather than aborting the whole import.

### FR-PASSWORD-003: Chromium Password CSV Export

- **Description**: Generates native Chromium Password Manager CSV files from
  configured credentials and writes a consolidated `all_passwords.csv` plus a
  per-profile CSV for each profile, so every profile can import them natively
  without extensions or master passwords.
- **Input**:
  - `creds`: Pre-loaded credentials mapping (`Mapping[str, ProfileCreds] | None`); when omitted, credentials are loaded the same way as listing.
  - `csv_path`: Input path to credentials CSV (`Path | str | None`).
  - `output_all_dir`: Directory for the consolidated `all_passwords.csv` output (`Path | str | None`).
  - `output_file`: Explicit output file path for a single-file export (`Path | str | None`).
- **Output**:
  - Summary report of written paths and row counts (`dict[str, Any]`).
- **Business Rules**:
  - Row order follows the site-sorted credential ordering shared with the profile feature.
  - Login URLs without an `http://`/`https://` scheme fall back to the default Google Accounts URL with a warning.
  - Files are written atomically so a partial CSV is never observable.
  - Never logs or exposes plaintext passwords.
- **Edge Cases**:
  - Credentials supplied directly via `creds` — no input CSV is read.
  - Login URL empty or scheme-less — the default Google Accounts URL is used with a warning.
  - Explicit `output_file` given — a single-file export replaces the directory pair.
- **Error Handling**:
  - An unreadable or missing credentials CSV returns a `ConfigurationError`.
  - A non-writable output location returns a `ConfigurationError`.

### FR-PASSWORD-004: Browser Password Reset

- **Description**: Wipes all saved passwords from the `Login Data` SQLite
  databases of every discovered Brave profile.
- **Input**:
  - `user_data_dir`: Override for the Brave user-data directory (`Path | str | None`); defaults to discovery.
- **Output**:
  - Per-profile wipe report (`dict[str, Any]`).
- **Business Rules**:
  - Operates across all existing browser profiles, not only a target profile.
  - A profile whose database is missing or unreadable is reported as failed rather than aborting the whole reset.
- **Edge Cases**:
  - No profiles discovered — an empty report is returned, not an error.
  - `user_data_dir` overridden — discovery is scoped to that directory.
- **Error Handling**:
  - An unresolved user-data directory returns a `ConfigurationError`.
  - Per-profile failures are collected into the report so a single failure does not stop the reset.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|---|---|---|---|---|---|
| `export_password_csvs` | `creds: Mapping[str, ProfileCreds] \| None`, `output_all_dir: Path \| str \| None`, `csv_path: Path \| str \| None`, `output_file: Path \| str \| None` | `dict[str, Any]` summary of written paths and row counts | `ConfigurationError` on unreadable input CSV or missing output location | `password_csvs_exported` | Generates the consolidated and per-profile native password CSVs. |
| `import_password_csv` | `csv_path: Path \| str`, `sync_profiles: bool = True`, `user_data_dir: Path \| str \| None` | `dict[str, ProfileCreds]` parsed credentials | `ConfigurationError` on missing path, missing required columns, or oversized file | `password_csv_imported` | Parses a Chromium password CSV and synchronizes it into profile `Login Data` databases. |
| `list_credentials` | `csv_path: Path \| str \| None`, `environ: Mapping[str, str] \| None` | `dict[str, ProfileCreds]` configured credentials | `ConfigurationError` on malformed CSV rows | `credentials_listed` | Loads configured credentials from `passwords.csv`, `profile.csv`, or the environment. |
| `reset_all_passwords` | `user_data_dir: Path \| str \| None` | `dict[str, Any]` per-profile wipe report | `ConfigurationError` when the user-data directory cannot be resolved | `passwords_reset` | Wipes saved passwords from every discovered browser profile database. |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|---|---|---|---|---|---|
| `execute` | `PasswordRequest` with `op` of `export_passwords`, `list_credentials`, `import_password_csv`, or `reset_passwords` (plus `csv_path`, `sync_profiles`, `user_data_dir`, `output_all_dir`, `output_file`, `environ`) | `PasswordResponse` carrying `op`, `ok`, `payload`, and `error` | `PasswordResponse` with `ok=false` and the failure message; `ConfigurationError` when `import_password_csv` is requested without a `csv_path` | `password_aggregate_executed` | Single entry point that dispatches the requested operation to its capability and wraps the outcome in a response envelope. |

## Integration Points

| System | Direction | Purpose | Failure mode |
|---|---|---|---|
| Brave `Local State` & profile discovery (shared) | Inbound | Resolves the user-data directory and the set of existing browser profiles. | Discovery returns no profiles; operations report an empty result instead of failing. |
| Chromium `Login Data` SQLite databases | Outbound | Writes imported credentials and wipes stored passwords per profile. | Database locked, missing, or unreadable; reported per profile without aborting the whole run. |
| Chromium `Login Data` SQLite databases (profile `Default`) | Inbound | On reset, identifies the target profile database to wipe. | Database locked, missing, or unreadable; wipe is reported as failed for that profile. |
| Secret Service (D-Bus) | Inbound | Retrieves the Brave Safe Storage key for `v11` OSCrypt encryption on import. | Key unavailable; import fails with a configuration error. |
| Credentials CSV files (`passwords.csv`, `profile.csv`) | Inbound | Loads profile credentials for listing, import, and export. | File missing or malformed; listing falls back to the environment, import returns a configuration error. |
| Output directories (`password_manager/`, `profile_passwords/`) | Outbound | Receives the consolidated and per-profile native password CSVs. | Directory not writable; export returns a configuration error. |
| CLI surface (`baa password …`) | Inbound | Drives listing, generation, import, and reset through the aggregate. | Aggregate returns `ok=false`; surface reports the error message. |

## Non-functional Requirements

| Metric | Target | Measurement method |
|---|---|---|
| CSV parse correctness | 100% of rows with the required `username`, `password`, `sites` columns parse into `ProfileCreds` | Unit tests over header variants, missing optional `note` column, and malformed rows |
| Import ceiling | Files above 50 MB are rejected before parsing | Unit test asserting a configuration error for an oversized file |
| Plaintext leakage | Zero plaintext passwords in logs or non-target output | Unit tests asserting log records and written CSVs contain only expected fields |
| Export atomicity | No partially written CSV is observable | Unit test reading output paths mid-write via a fault injection point |
| Cross-profile consistency | All discovered profiles receive the same credential set on import | Unit test over a fixture user-data directory with multiple profiles |
| Reset coverage | Every discovered profile is reported (wiped or failed) | Unit test asserting the report enumerates all existing profiles |

## Test Scenarios

- Loads credentials from `passwords.csv` when the file exists.
- Falls back to `profile.csv` when `passwords.csv` is absent.
- Falls back to the environment mapping when neither CSV is present.
- Lists credentials as `ProfileCreds` value objects keyed by profile name.
- Imports a valid Chromium password CSV and returns parsed credentials.
- Rejects a CSV whose header is missing a required column.
- Rejects an import whose file exceeds 50 MB.
- Rejects an import request without a `csv_path`.
- Synchronizes imported credentials into the `Login Data` database of every discovered profile.
- Skips profile synchronization when `sync_profiles` is false.
- Exports a consolidated `all_passwords.csv` covering all profiles.
- Exports one per-profile CSV per profile.
- Resolves a login URL without a scheme to the default Google Accounts URL.
- Writes CSV files atomically so no partial file is observable.
- Resets passwords across multiple profile SQLite databases cleanly.
- Reports a failed profile instead of aborting when one `Login Data` database is unreadable.
- Dispatches each aggregate operation to the matching capability and returns a response envelope.
- Returns `ok=false` with the failure message when a capability raises.

## Assumptions & Constraints

- Brave is not running while profile databases are read or written; locked databases are a failure mode, not a retry path.
- The Brave Safe Storage key is obtainable from Secret Service (D-Bus) on the host.
- Credential CSVs follow the Chromium native format with `username`, `password`, `sites`, and optional `note`.
- Output directories are writable by the current user.
- All file operations stay within the paths supplied by the caller or discovered from the Brave user-data directory.

## Glossary

- **Native Chromium Password Manager CSV**: the CSV dialect with the header `username,password,sites,note` that Chromium-based browsers import natively.
- **`Login Data`**: the SQLite database inside a browser profile that stores encrypted credentials.
- **`v11` OSCrypt**: the Chromium encrypted-value prefix produced with the Brave Safe Storage key.
- **`ProfileCreds`**: the shared value object describing one profile's credentials.
- **`PasswordRequest` / `PasswordResponse`**: the request and response envelopes crossing the aggregate boundary.
- **Capability**: a single FR-sized collaborator implementing one protocol method of the password feature.
- **Aggregate**: the orchestrator exposing one `execute` entry point over all password capabilities.
