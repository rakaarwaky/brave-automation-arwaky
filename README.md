# Brave Profile & Native Password Manager Automation (`bwc`)

> Linux CLI to provision local Brave browser profiles and generate native Chromium Password Manager CSVs for zero-master-password autofill.

## Prerequisites

- **Python**: `>= 3.10`
- **Brave Browser**: Native, Flatpak, or Snap installation
- **Operating System**: Linux

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/rakaarwaky/brave-automation.git
cd brave-automation

# 2. Install editable package
pip install -e .
# or using uv:
uv pip install -e .

# 3. Initialize workspace (creates .bwc/ symlinks, template profile.csv, and .gitignore)
bwc init

# 4. Configure credentials in profile.csv
# Example format:
# no,profile,username,password
# 1,profile1,user1@gmail.com,securepassword

# 5. Discover existing profiles and check missing ones
bwc profile list

# 6. Ensure/create profiles in Brave's Local State
bwc profile ensure

# 7. Generate Chromium password manager import CSVs
bwc password generate
```

## Architecture

`bwc` operates directly on Chromium's native state files and implements strict separation of concerns across dedicated modules:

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

## Project Structure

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
├── workspace/        # Workspace initialization & XDG symlink setup (`bwc init`)
│   └── FRD.md
├── google/           # Google authentication workflows & session persistence
│   └── FRD.md
└── cli/              # Main CLI router and subcommands
    └── FRD.md
```

## Available Scripts

| Command | Description |
| ------- | ----------- |
| `bwc --list` | Quick list of detected Brave profiles |
| `bwc init [--dir PATH]` | Initialize workspace with XDG symlinks, `profile.csv`, and `.gitignore` |
| `bwc profile list [--csv FILE]` | Show user-data directory, mapped profiles, and compare with `profile.csv` |
| `bwc profile ensure [NAMES] [--csv FILE]` | Register profiles from `profile.csv` into Chromium/Brave `Local State` |
| `bwc password list [--csv FILE]` | List configured credentials from `profile.csv` or `passwords.csv` |
| `bwc password generate [--csv FILE]` | Generate consolidated and per-profile password CSVs |
| `bwc password import [--csv FILE]` | Validate and inspect Chromium native password CSV |
| `bwc google login [--csv FILE]` | Automated Google login with 2FA/TOTP and session cookie caching |
| `bwc google logout --profile NAME` | Automated Google logout & session cookie purge |
| `bwc google session list` | List profiles with persisted Google session cookies |
| `bwc google session clear [--profile NAME]` | Clear saved Google session cookies |
| `pytest` | Run automated test suite |
| `mypy modules tests` | Perform strict static type checking |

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

- `BWC_BRAVE_USER_DATA_DIR`: Override automatic discovery of Brave's user-data directory.
- `BWC_NO_FILE_LOG`: Set to `1` to suppress file logging to `$XDG_STATE_HOME/bwc/log/app.log`.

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
