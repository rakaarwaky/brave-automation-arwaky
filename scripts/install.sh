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
VENV_DIR=".venv"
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

    # The system interpreter is PEP 668 externally managed and has no pip, so a
    # bare `uv pip install -e .` fails. Install into a project-local venv instead
    # and drive every later step through its interpreter.
    if [ ! -x "$VENV_DIR/bin/python" ]; then
        echo "Creating virtual environment at $VENV_DIR..."
        uv venv --python "python3$REQUIRED_PYTHON" "$VENV_DIR" >/dev/null 2>&1 \
            || uv venv --python python3 "$VENV_DIR"
    fi
    venv_python="$repo_dir/$VENV_DIR/bin/python"

    echo "Installing brave-automation-arwaky (editable) with uv..."
    uv pip install --python "$venv_python" -e ".[dev]"

    echo
    echo "Verifying installation..."
    "$venv_python" --version
    "$venv_python" -c "import playwright; print('playwright ok')"

    echo
    echo "baa installed in $VENV_DIR. Run:"
    echo "  source $VENV_DIR/bin/activate && baa init"
    echo "State dir: $XDG_STATE_HOME/baa"
}

main "$@"
