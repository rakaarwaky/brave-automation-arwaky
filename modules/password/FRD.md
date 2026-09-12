# FRD — Native Password Manager Module (`modules/password`)

## System Overview

The Password module handles the listing, importing, exporting, and resetting of credentials adhering strictly to the native Chromium Password Manager CSV format (`username,password,sites,note`) and direct synchronization with Chromium `Login Data` SQLite databases.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                    modules/password                    │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_password_orchestrator.py    │
│  DI Container:       root_password_container.py        │
├────────────────────────────────────────────────────────┤
│  FR-001: Password Lister Capability                    │
│          (capabilities_password_lister.py)             │
├────────────────────────────────────────────────────────┤
│  FR-002: Chromium Password CSV Import Capability       │
│          (capabilities_password_importer.py)           │
├────────────────────────────────────────────────────────┤
│  FR-003: Chromium Password CSV Export Capability       │
│          (capabilities_password_exporter.py)           │
├────────────────────────────────────────────────────────┤
│  FR-004: Browser Password Reset Capability             │
│          (capabilities_password_reset.py)              │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Password Credential Listing

- **Description**: Loads configured credentials from `passwords.csv` (or fallback `profile.csv` / environment) and presents them as structured domain models.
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

### FR-002: Chromium Password CSV Import & Profile Synchronization

- **Description**: Parses and validates an existing Chromium-compatible password CSV file (`passwords.csv`), extracts structured credentials into domain models, and automatically synchronizes them into the native `Login Data` SQLite databases across all discovered Brave profiles.
- **Input**:
  - `csv_path`: File system path to the password CSV file (`Path | str`, default: `"passwords.csv"`).
  - `sync_profiles`: Boolean indicating whether to synchronize credentials into browser profile SQLite databases (default: `True`).
- **Output**:
  - Structured mapping of profile names to credentials (`dict[str, ProfileCreds]`).
- **Business Rules**:
  - Validates CSV header contains required columns: `username`, `password`, `sites` (column `note` is optional).
  - All browser profiles share credentials; importing a `passwords.csv` updates all profiles (`Default`, `arwaky001`, `arwaky002`, etc.) automatically.
  - Plaintext passwords are encrypted into Chromium `v11` OSCrypt format using the system's Brave Safe Storage key retrieved from Secret Service (D-Bus).
  - Enforces a maximum file size limit of 50 MB (`MAX_CSV_SIZE_BYTES`) to protect against memory exhaustion.
  - Skips empty rows or rows missing username/password with structured warnings.
  - Validates entry uniqueness; duplicate usernames within the same CSV trigger a `ConfigurationError` to prevent silent overwrites.
- **Edge Cases**:
  - Handles UTF-8 BOM encoding (`utf-8-sig`) transparently.
  - Trailing commas or empty lines at the end of the file are safely ignored.
- **Error Handling**:
  - Raises `ConfigurationError` with clear diagnostics if the file is missing, exceeds size limits, has empty contents, or lacks required column headers (`username,password,sites`).

### FR-003: Chromium Password CSV Export

- **Description**: Exports all passwords stored across Brave browser profile databases and/or `passwords.csv` into a single consolidated `passwords.csv` file formatted for native Chromium Password Manager import, created with strict `0600` file permissions.
- **Input**:
  - `csv_path`: Input path to credentials CSV (`Path | str | None`, default: `"passwords.csv"`).
  - `creds`: Optional pre-parsed credentials mapping (`Mapping[str, ProfileCreds] | None`).
  - `output_dir`: Target directory for exported passwords.csv (`Path | str`, default: `"."`).
  - `user_data_dir`: Optional Brave user-data directory to extract existing browser logins from.
- **Output**:
  - Structured summary dictionary:
    - `total_accounts`: Integer count of exported profiles.
    - `passwords_csv`: Absolute `Path` to the generated CSV file.
- **Business Rules**:
  - Reads stored credentials from browser profile `Login Data` SQLite databases across all profiles, decrypting via Safe Storage key.
  - Merges with configured credentials from `passwords.csv` (deduplicating by username).
  - CSV header must strictly match Chromium's native schema: `username,password,sites,note`.
  - Empty or missing sites values default to `https://accounts.google.com`.
  - Output file is created with mode `0600` directly at file-creation time via private file descriptor to eliminate TOCTOU race conditions.
- **Edge Cases**:
  - In automated test environments (`PYTEST_CURRENT_TEST`), browser database extraction is skipped unless an explicit `user_data_dir` is provided, preventing host credential leakage into test assertions.
- **Error Handling**:
  - Raises `ConfigurationError` if password CSV is missing or contains no valid credentials.
  - Secret passwords are never included in error messages or logs.

### FR-004: Browser Password Reset

- **Description**: Wipes all saved credentials from the `Login Data` SQLite databases across all discovered Brave profiles.
- **Input**:
  - `user_data_dir`: Path to Brave user-data directory (`Path | str | None`).
- **Output**:
  - Structured summary dictionary:
    - `profiles_reset`: Count of profiles where passwords were deleted.
    - `total_deleted`: Total number of credential rows removed.
    - `details`: Per-profile breakdown of deleted credential counts.
- **Business Rules**:
  - Discovers all profile directories containing a `Login Data` SQLite database.
  - Clears `logins` table records via atomic SQLite transactions (`DELETE FROM logins`).
  - Does not corrupt or delete the SQLite database file itself, ensuring browser stability.
- **Error Handling**:
  - Gracefully logs warnings if browser profile directories are locked or inaccessible without crashing the CLI.

## API Contract

| Operation                   | Input                                                                                | Output                    | Description                                                        |
| --------------------------- | ------------------------------------------------------------------------------------ | ------------------------- | ------------------------------------------------------------------ |
| `list_credentials(...)`     | `Path | str | None`, `Mapping[str, str] | None`                                    | `dict[str, ProfileCreds]` | List credentials from passwords.csv or profile.csv                 |
| `import_password_csv(...)`  | `Path | str`, `bool`                                                                         | `dict[str, ProfileCreds]` | Parse, validate, and synchronize credentials across all profiles   |
| `export_password_csvs(...)` | `Path | str | None`, `Mapping[str, ProfileCreds] | None`, `Path | str`, `Path | str | None` | `dict[str, Any]`          | Export consolidated passwords.csv (0600 mode)                      |
| `reset_all_passwords(...)`  | `Path | str | None`                                                                         | `dict[str, Any]`          | Wipe all saved logins across all profile Login Data SQLite DBs     |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_profile_credential` for credential validation and parsing, `utility_password_crypto` for AES OSCrypt encryption, decryption, and SQLite operations, and `taxonomy_common_vo` for `ProfileCreds`.
  - `modules/cli`: Exposes `baa password list`, `baa password import`, `baa password export`, and `baa password reset` commands.
- **External**:
  - Linux Secret Service API (via D-Bus / `secretstorage`) for the Chrome Safe Storage master key.
  - Chromium Password Manager (`brave://password-manager/settings`) for native browser import.

## Non-functional Requirements (Detailed)

- **Security**:
  - All password CSV files are created with private permissions (`0600`) at inception using `os.open` flags.
  - Plaintext passwords are never output to console or logs during processing.
- **Performance**:
  - CSV generation, SQLite direct injection, and reset operations complete in `< 50ms`.
- **Compliance**:
  - Strictly adheres to Chromium's native password export/import comma-separated specification (`username,password,sites,note`).

## Test Scenarios / QA Checklist

- [X] Generates valid 4-column header (`username,password,sites,note`).
- [X] Applies `0600` mode at creation time on all generated CSV files.
- [X] Successfully parses Chromium native CSV files (`username,password,sites,note`).
- [X] Rejects files exceeding 50 MB size limit.
- [X] Rejects CSVs with missing required headers or duplicate entries.
- [X] Skips empty username or password entries gracefully.
- [X] Resets passwords across multiple profile SQLite databases cleanly.

## Reference

- PRD: [PRD.md](../PRD.md)
