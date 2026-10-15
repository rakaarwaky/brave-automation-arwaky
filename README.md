# Brave-Automation-Arwaky (baa)

> Linux CLI to provision local Brave browser profiles and generate native Chromium Password Manager CSVs for zero-master-password autofill.

## Prerequisites

- **Python**: `>= 3.10`
- **Brave Browser**: Native, Flatpak, or Snap installation
- **Operating System**: Linux

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/rakaarwaky/brave-automation-arwaky.git
cd brave-automation

# 2. Install editable package
pip install -e .
# or using uv:
uv pip install -e .

# 3. Initialize workspace (creates .baa/ symlinks, template profile.csv, and .gitignore)
baa init

# 4. Configure credentials in profile.csv
# Example format:
# no,profile,username,password
# 1,profile1,user1@gmail.com,securepassword

# 5. Discover existing profiles and check missing ones
baa profile list

# 6. Ensure/create profiles in Brave's Local State
baa profile ensure

# 7. Generate Chromium password manager import CSVs
baa password generate
```

## Architecture

`baa` operates directly on Chromium's native state files and implements strict separation of concerns across dedicated modules:

```text
[ profile.csv / passwords.csv ]
          │
          ▼
┌──────────────────┐       ┌────────────────────────┐
│  modules/profile │ ────> │ Brave Local State JSON │
└──────────────────┘       └────────────────────────┘
          │
          ▼
┌──────────────────┐       ┌────────────────────────┐
│ modules/password │ ────> │ Native Password CSV    │
└──────────────────┘       │ (all_passwords.csv)    │
                           └────────────────────────┘
```

### Project Structure

```text
modules/
├── shared/           # XDG resolution, permissions (0700/0600), logger, shared types
│   └── FRD.md
├── profile/          # Profile discovery, safety lock guards, & Local State provisioning
│   └── FRD.md
├── password/         # Native Chromium Password Manager CSV exporter & importer
│   └── FRD.md
├── browser/          # Brave binary detection, CDP port allocation, & Playwright connection
│   └── FRD.md
├── workspace/        # Workspace initialization & XDG symlink setup (`baa init`)
│   └── FRD.md
├── google/           # Google authentication workflows & session persistence
│   └── FRD.md
└── cli/              # Main CLI router and subcommands
    └── FRD.md
```

## Available Scripts / Commands


| Command                                     | Description                                                              |
| --------------------------------------------- | -------------------------------------------------------------------------- |
| `baa --list`                                | Quick list of detected Brave profiles                                    |
| `baa init [--dir PATH]`                     | Initialize workspace with XDG symlinks,`profile.csv`, and `.gitignore`   |
| `baa profile list [--csv FILE]`             | Show user-data directory, mapped profiles, and compare with`profile.csv` |
| `baa profile ensure [NAMES] [--csv FILE]`   | Register profiles from`profile.csv` into Chromium/Brave `Local State`    |
| `baa password list [--csv FILE]`            | List configured credentials from`profile.csv` or `passwords.csv`         |
| `baa password generate [--csv FILE]`        | Generate consolidated and per-profile password CSVs                      |
| `baa password import [--csv FILE]`          | Validate and inspect Chromium native password CSV                        |
| `baa google login [--csv FILE]`             | Automated Google login with 2FA/TOTP and session cookie caching          |
| `baa google logout --profile NAME`          | Automated Google logout & session cookie purge                           |
| `baa google session list`                   | List profiles with persisted Google session cookies                      |
| `baa google session clear [--profile NAME]` | Clear saved Google session cookies                                       |
| `pytest`                                    | Run automated test suite                                                 |
| `mypy modules tests`                        | Perform strict static type checking                                      |

## Configuration

Credentials and profile definitions are strictly managed via CSV files (`0600` permissions):

### 1. `profile.csv` (Profile Management & Google Login)

```csv
no,profile,username,password
1,arwaky001,arwaky001@gmail.com,secretpass1
2,arwaky002,arwaky002@gmail.com,secretpass2
```

### 2. `passwords.csv` (Native Chromium Password Manager Import/Export)

```csv
name,url,username,password,note
Google (arwaky001),https://accounts.google.com,arwaky001@gmail.com,secretpass1,
Google (arwaky002),https://accounts.google.com,arwaky002@gmail.com,secretpass2,
```

### Environment Overrides

- `BAA_BRAVE_USER_DATA_DIR`: Override automatic discovery of Brave's user-data directory.
- `BAA_NO_FILE_LOG`: Set to `1` to suppress file logging to `$XDG_STATE_HOME/baa/log/app.log`.

## Testing & Quality

```bash
# Run unit tests
pytest

# Type checking
mypy modules tests
```

## Contributing

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Ensure tests pass: `pytest && mypy modules tests`
3. Commit using conventional commits (`feat: ...`, `fix: ...`, `refactor: ...`)
4. Open a Pull Request.

## License

MIT
