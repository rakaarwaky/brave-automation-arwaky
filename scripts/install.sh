#!/usr/bin/env bash
# scripts/install.sh — Install brave-automation-arwaky (baa)
#
# Installs the baa CLI as editable packages on Linux so `baa` and
# `brave-automation-arwaky` resolve to modules.root_baa_entry:main.
#
# Usage:
#   ./scripts/install.sh

set -euo pipefail

REQUIRED_PYTHON="3.10"
XDG_STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"

require_command() {
    command -v "$1" >/dev/null 2>&1 || {
        echo "Missing required command: $1" >&2
        return 1
    }
}

main() {
    # Linux only — the shared taxonomy raises on other platforms.
    if [ "$(uname -s)" != "Linux" ]; then
        echo "baa supports Linux only; detected $(uname -s)" >&2
        exit 1
    fi

    python_version_full="$(python3 --version | sed 's/Python //')"
    python_version_major_minor="$(echo "$python_version_full" | cut -d. -f1-2)"
    if [ "$(printf '%s\n' "$REQUIRED_PYTHON" "$python_version_major_minor" | sort -V | head -n1)" != "$REQUIRED_PYTHON" ]; then
        echo "Python $REQUIRED_PYTHON+ required; found $python_version_full" >&2
        exit 1
    fi

    require_command uv

    repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    cd "$repo_dir"

    echo "Installing brave-automation-arwaky (editable) with uv..."
    uv pip install -e .

    echo
    echo "Verifying installation..."
    python --version
    python3 -c "import playwright; print('playwright ok')"

    echo
    echo "baa installed. Run: baa init"
    echo "State dir: $XDG_STATE_HOME/baa"
}

main "$@"
