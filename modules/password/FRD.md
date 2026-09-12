# FRD — Native Password Manager Module (`modules/password`)

## System Overview

The Password module handles the generation, export, import, and validation of credentials adhering strictly to the native Chromium Password Manager CSV format (`username,password,sites,note`) with strict permissions and atomic writes.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                    modules/password                    │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_password_orchestrator.py    │
│  DI Container:       root_password_container.py        │
├────────────────────────────────────────────────────────┤
│  FR-001: Chromium Password CSV Export Capability       │
│          (capabilities_password_exporter.py)           │
├────────────────────────────────────────────────────────┤
│  FR-002: Chromium Password CSV Import Capability       │
│          (capabilities_password_importer.py)           │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Chromium Password CSV Export

- **Description**: Generates a single `passwords.csv` file formatted for native import into Chromium Password Manager (`brave://password-manager/settings`), created with strict `0600` file permissions.
- **Input**:
  - `csv_path`: Input path to credentials CSV (`Path | str | None`, default: `"passwords.csv"`).
  - `creds`: Optional pre-parsed credentials mapping (`Mapping[str, ProfileCreds] | None`, defaults to loading from `csv_path`).
  - `output_all_dir`: Target directory for passwords.csv (`Path | str`, default: `"password_manager"`).
- **Output**:
  - Structured summary dictionary:
    - `total_accounts`: Integer count of exported profiles.
    - `passwords_csv`: Absolute `Path` to the generated CSV file.
- **Business Rules**:
  - Reads credential entries from `passwords.csv` (`username,password,sites,note`) or takes pre-parsed credentials.
  - Profile lifecycle and profile registration is strictly the responsibility of `modules/profile`. The password module is exclusively responsible for credential management and generating native `passwords.csv`.
  - CSV header must strictly match Chromium's native schema: `username,password,sites,note`.
  - Empty or missing sites values default to `https://accounts.google.com`.
  - Note column defaults to empty string.
  - Output file is created with mode `0600` directly at file-creation time via private file descriptor to eliminate race conditions (TOCTOU).
  - Parent output directory is ensured with mode `0700`.
  - Entries lacking `username` or `password` are safely skipped with warning logs without failing remaining entries.
- **Edge Cases**:
  - Profile names containing path traversal characters (`..`, `/`, `\`) or reserved names are caught and rejected via `validate_profile_name`.
  - If output directory does not exist, it is created automatically with mode `0700`.
- **Error Handling**:
  - Raises `ConfigurationError` if password CSV is missing or contains no valid credentials.
  - Secret passwords are never included in error messages or logs.

### FR-002: Chromium Password CSV Import & Profile Synchronization

- **Description**: Parses and validates an existing Chromium-compatible password CSV file (`passwords.csv`), extracts structured credentials into domain models, and automatically synchronizes them into the native `Login Data` SQLite databases across all discovered Brave profiles.
- **Input**:
  - `csv_path`: File system path to the password CSV file (`Path | str`, default: `"passwords.csv"`).
  - `sync_profiles`: Boolean indicating whether to synchronize credentials into browser profile SQLite databases (default: `True`).
- **Output**:
  - Structured mapping of profile names to credentials (`dict[str, ProfileCreds]`).
- **Business Rules**:
  - Validates CSV header contains required columns: `username`, `password`, `sites` (column `note` is optional).
  - All browser profiles share the exact same credentials; importing a `passwords.csv` updates all profiles (`Default`, `arwaky001`, `arwaky002`, etc.) automatically.
  - Plaintext passwords are encrypted into Chromium `v11` OSCrypt format using the system's Brave Safe Storage key.
  - Enforces a maximum file size limit of 50 MB (`MAX_CSV_SIZE_BYTES`) to protect against memory exhaustion.
  - Skips empty rows or rows missing username/password with structured warnings.
  - Validates entry uniqueness; duplicate usernames within the same CSV trigger a `ConfigurationError` to prevent silent overwrites.
- **Edge Cases**:
  - Handles UTF-8 BOM encoding (`utf-8-sig`) transparently.
  - Trailing commas or empty lines at the end of the file are safely ignored.
- **Error Handling**:
  - Raises `ConfigurationError` with clear diagnostics if the file is missing, exceeds size limits, has empty contents, or lacks required column headers (`username,password,sites`).

## API Contract

| Operation                       | Input                                                                                | Output                    | Description                                                                       |
| --------------------------------- | -------------------------------------------------------------------------------------- | --------------------------- | ----------------------------------------------------------------------------------- |
| `export_password_csvs(...)`     | `Path | str | None`, `Mapping[str, ProfileCreds] | None`, `Path | str`                  | `dict[str, Any]`          | Generate single passwords.csv (0600 mode)                                          |
| `import_password_csv(csv_path)` | `Path | str`, `bool`                                                                         | `dict[str, ProfileCreds]` | Parse, validate, and synchronize credentials across all profiles (`passwords.csv`) |
| `export_passwords(...)`         | `Path | str | None`, `Mapping[str, ProfileCreds] | None`, `Path | str`                  | `dict[str, Any]`          | High-level orchestrator export workflow driven by `passwords.csv` or `creds`      |
| `list_credentials(csv_path)`    | `Path | str | None`                                                                  | `dict[str, ProfileCreds]` | Parse and list credentials loaded from `passwords.csv`                            |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_profile_credential` for `validate_profile_name` and CSV parsing, `utility_password_crypto` for AES encryption and SQLite sync, and `taxonomy_common_vo` for `ProfileCreds`.
  - `modules/cli`: Exposes `baa password list`, `baa password export`, `baa password generate`, and `baa password import` commands.
- **External**:
  - Chromium Password Manager (`brave://password-manager/settings` or `chrome://password-manager/settings`) for native browser import.

## Non-functional Requirements (Detailed)

- **Security**:
  - All password CSV files are created with private permissions (`0600`) at inception using `os.open` flags to eliminate time-of-check to time-of-use (TOCTOU) file exposure.
  - Plaintext passwords are never output to console or logs during export/import processing.
- **Performance**:
  - CSV generation and parsing of 100+ accounts completes in `< 50ms`.
- **Compliance**:
  - Strictly adheres to Chromium's native password export/import comma-separated specification (`username,password,sites,note`).

## Test Scenarios / QA Checklist

- [X]  Generates valid 4-column header (`username,password,sites,note`).
- [X]  Applies `0600` mode at creation time on all generated CSV files.
- [X]  Validates profile names against directory traversal attempts.
- [X]  Successfully parses Chromium native CSV files (`username,password,sites,note`).
- [X]  Rejects files exceeding 50 MB size limit.
- [X]  Rejects CSVs with missing required headers or duplicate entries.
- [X]  Skips empty username or password entries gracefully.

## Assumptions & Constraints

- Target browser must support Chromium standard password CSV imports.
- Filesystem must support POSIX permission bits for `0600`/`0700` enforcement (Linux-only).

## Glossary

- **Chromium Password CSV**: The standard comma-separated format recognized by Chromium-based browsers (`username,password,sites,note`) for credential backup and migration.
- **TOCTOU**: Time-of-check to time-of-use race condition, prevented by setting file mode `0600` at creation time.

## Reference

- PRD: [PRD.md](../PRD.md)
