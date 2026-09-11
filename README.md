# Brave Profile & Native Password Manager Automation (`bwc`)

> Cross-platform CLI to provision local Brave browser profiles and generate native Chromium Password Manager CSVs for zero-master-password autofill.

## Prerequisites

- **Python**: `>= 3.10`
- **Brave Browser**: Native, Flatpak, or Snap installation
- **Operating System**: Linux (tested), macOS, or Windows

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/rakaarwaky/brave-automation.git
cd brave-automation

# 2. Install editable package
pip install -e .
# or using uv:
uv pip install -e .

# 3. Initialize workspace (creates .bwc/ symlinks and .env template)
bwc init

# 4. Configure credentials in .env
# Example format:
# BWC_PROFILE_1=work|user@example.com|securepassword|https://accounts.google.com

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
[ .env Configuration ]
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
| `bwc init [--dir PATH]` | Initialize workspace with XDG symlinks, `.env`, and `.gitignore` |
| `bwc profile list [--browser BROWSER]` | Show user-data directory, mapped profiles, and missing `.env` profiles |
| `bwc profile ensure [NAMES] [--browser BROWSER] [--dry-run] [--yes]` | Register profiles into Chromium/Brave `Local State` |
| `bwc password list` | List configured profile credentials from environment |
| `bwc password generate [--all-dir DIR] [--profile-dir DIR]` | Generate consolidated and per-profile password CSVs |
| `bwc google login [--csv FILE] [--profile NAME] [--headless]` | Automated Google login with 2FA/TOTP and session cookie caching |
| `bwc google logout --profile NAME [--headless]` | Automated Google logout & session cookie purge |
| `bwc google session list` | List profiles with persisted Google session cookies |
| `bwc google session clear [--profile NAME]` | Clear saved Google session cookies |
| `pytest` | Run automated test suite |
| `mypy modules tests` | Perform strict static type checking |

## Configuration

Credentials are read from `.env` in the current working directory or `$XDG_CONFIG_HOME/bwc/.env`:

```bash
# Syntax: BWC_PROFILE_<INDEX>=<NAME>|<USERNAME>|<PASSWORD>|<URL>[|<TOTP_SECRET>]
BWC_PROFILE_1=arwaky001|arwaky001@gmail.com|secretpass1|https://accounts.google.com|JBSWY3DPEHPK3PXP
BWC_PROFILE_2=arwaky002|arwaky002@gmail.com|secretpass2|https://accounts.google.com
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
