# FRD — Native Password Manager Module (`modules/password`)

## System Overview

The Password module handles the generation, export, import, and validation of credentials adhering strictly to the native Chromium Password Manager CSV format (`name,url,username,password,note`) with strict permissions and atomic writes.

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

- **Description**: Generates consolidated (`all_passwords.csv`) and per-profile (`<profile>.csv`) credential files from `profile.csv` formatted for native import into Chromium Password Manager (`brave://password-manager/settings`), created with strict `0600` file permissions.
- **Input**:
  - `csv_path`: Input path to master identity CSV (`Path | str | None`, default: `"profile.csv"`).
  - `creds`: Optional pre-parsed credentials mapping (`Mapping[str, ProfileCreds] | None`, defaults to loading from `csv_path`).
  - `output_all_dir`: Target directory for consolidated CSV (`Path | str`, default: `"password_manager"`).
  - `output_profile_dir`: Target directory for per-profile CSVs (`Path | str`, default: `"profile_passwords"`).
- **Output**:
  - Structured summary dictionary:
    - `total_profiles`: Integer count of exported profiles.
    - `all_passwords_csv`: Absolute `Path` to consolidated CSV file.
    - `profile_csvs`: List of absolute `Path` objects for per-profile CSV files.
- **Business Rules**:
  - Reads credential entries directly from `profile.csv` (`no,profile,username,password`).
  - Completely eliminates parsing from `.env` environment variables.
  - CSV header must strictly match Chromium's native schema: `name,url,username,password,note`.
  - Empty or missing URL values default to `https://accounts.google.com`.
  - Consolidated CSV entry names are labeled as `Google (<profile_name>)`.
  - Per-profile CSV entry names are labeled as `Google`.
  - Output files are created with mode `0600` directly at file-creation time via private file descriptor to eliminate race conditions (TOCTOU).
  - Parent output directories are ensured with mode `0700`.
  - Entries lacking `username` or `password` are safely skipped with warning logs without failing remaining entries.
- **Edge Cases**:
  - Profile names containing path traversal characters (`..`, `/`, `\`) or reserved names are caught and rejected via `validate_profile_name`.
  - If output directories do not exist, they are created automatically with mode `0700`.
- **Error Handling**:
  - Raises `ConfigurationError` if `profile.csv` is missing or contains no valid credentials.
  - Secret passwords are never included in error messages or logs.

### FR-002: Chromium Password CSV Import & Validation

- **Description**: Parses and validates an existing Chromium-compatible password CSV file (`passwords.csv`), extracts structured credentials into domain models, and guards against malformed input or resource exhaustion.
- **Input**:
  - `csv_path`: File system path to the password CSV file (`Path | str`, e.g. `"passwords.csv"`).
- **Output**:
  - Structured mapping of profile names to credentials (`dict[str, ProfileCreds]`).
- **Business Rules**:
  - Validates CSV header contains required columns: `name`, `url`, `username`, `password` (column `note` is optional).
  - Enforces a maximum file size limit of 50 MB (`MAX_CSV_SIZE_BYTES`) to protect against memory exhaustion.
  - Skips empty rows, rows with whitespace-only names, or rows missing username/password with structured warnings.
  - Validates entry name uniqueness; duplicate names within the same CSV trigger a `ConfigurationError` to prevent silent overwrites.
- **Edge Cases**:
  - Handles UTF-8 BOM encoding (`utf-8-sig`) transparently.
  - Trailing commas or empty lines at the end of the file are safely ignored.
- **Error Handling**:
  - Raises `ConfigurationError` with clear diagnostics if the file is missing, exceeds size limits, has empty contents, or lacks required column headers.

## API Contract


| Operation                       | Input                                                                                | Output                    | Description                                                                       |
| --------------------------------- | -------------------------------------------------------------------------------------- | --------------------------- | ----------------------------------------------------------------------------------- |
| `export_password_csvs(...)`     | `Path | str | None`, `Mapping[str, ProfileCreds] | None`, `Path | str`, `Path | str` | `dict[str, Any]`          | Generate consolidated and per-profile password CSVs from`profile.csv` (0600 mode) |
| `import_password_csv(csv_path)` | `Path | str`                                                                         | `dict[str, ProfileCreds]` | Parse, validate, and extract credentials from Chromium CSV (`passwords.csv`)      |
| `export_passwords(...)`         | `Path | str | None`, `Mapping[str, ProfileCreds] | None`, `Path | str`, `Path | str` | `dict[str, Any]`          | High-level orchestrator export workflow driven by`profile.csv`                    |
| `list_credentials(csv_path)`    | `Path | str | None`                                                                  | `dict[str, ProfileCreds]` | Parse and list credentials loaded from`profile.csv` or `passwords.csv`            |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_profile_credential` for `validate_profile_name` and CSV parsing, and `taxonomy_common_vo` for `ProfileCreds`.
  - `modules/cli`: Exposes `baa password list`, `baa password generate`, and `baa password import` commands.
- **External**:
  - Chromium Password Manager (`brave://password-manager/settings` or `chrome://password-manager/settings`) for native browser import.

## Non-functional Requirements (Detailed)

- **Security**:
  - All password CSV files are created with private permissions (`0600`) at inception using `os.open` flags to eliminate time-of-check to time-of-use (TOCTOU) file exposure.
  - Plaintext passwords are never output to console or logs during export/import processing.
- **Performance**:
  - CSV generation and parsing of 100+ accounts completes in `< 50ms`.
- **Compliance**:
  - Strictly adheres to Chromium's native password export/import comma-separated specification.

## Test Scenarios / QA Checklist

- [X]  Generates valid 5-column header (`name,url,username,password,note`).
- [X]  Applies `0600` mode at creation time on all generated CSV files.
- [X]  Validates profile names against directory traversal attempts.
- [X]  Successfully parses 4-column and 5-column Chromium CSV files.
- [X]  Rejects files exceeding 50 MB size limit.
- [X]  Rejects CSVs with missing required headers or duplicate names.
- [X]  Skips empty username or password entries gracefully.

## Assumptions & Constraints

- Target browser must support Chromium standard password CSV imports.
- Filesystem must support POSIX permission bits for `0600`/`0700` enforcement (Linux-only).

## Glossary

- **Chromium Password CSV**: The standard 5-column comma-separated format recognized by all Chromium-based browsers for credential backup and migration.
- **TOCTOU**: Time-of-check to time-of-use race condition, prevented by setting file mode `0600` at creation time.

## Reference

- PRD: [PRD.md](../PRD.md)
