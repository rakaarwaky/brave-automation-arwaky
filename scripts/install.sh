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
LAUNCHER_BIN="$HOME/.local/bin"
LAUNCHER="$LAUNCHER_BIN/baa"
XDG_STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"

require_command() {
    command -v "$1" >/dev/null 2>&1 || {
        echo "Missing required command: $1" >&2
        return 1
    }
}

# A venv is valid only if its own interpreter is executable AND the console
# script's shebang points at that interpreter. When the folder moves, the
# shebangs still reference the old absolute path, so the venv is stale even
# though the file exists — rebuild it.
venv_is_valid() {
    local repo_dir="$1"
    local python="$repo_dir/$VENV_DIR/bin/python"
    local baa="$repo_dir/$VENV_DIR/bin/baa"
    [ -x "$python" ] || return 1
    [ -x "$baa" ] || return 1
    local shebang
    shebang="$(head -n1 "$baa" || true)"
    [ "$shebang" = "#!$python" ]
}

main() {
    # Linux only — the shared taxonomy raises on other platforms.
    if [ "$(uname -s)" != "Linux" ]; then
        echo "baa supports Linux only; detected $(uname -s)" >&2
        exit 1
    fi

    require_command python3
    require_command uv

    repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    cd "$repo_dir"

    # Python 3.10+ required (enforced by the project).
    if [ "$(uname -s)" = "Linux" ] && ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' >/dev/null 2>&1; then
        echo "Python $REQUIRED_PYTHON+ required; found $(python3 --version 2>&1)" >&2
        exit 1
    fi

    # The system interpreter is PEP 668 externally managed and has no pip, so a
    # bare `uv pip install -e .` fails. Install into a project-local venv instead
    # and drive every later step through its interpreter. Rebuild the venv when
    # it is missing or stale (e.g. the repo was moved/renamed).
    if venv_is_valid "$repo_dir"; then
        echo "Reusing existing virtual environment at $VENV_DIR..."
    else
        [ -e "$VENV_DIR" ] && echo "Rebuilding $VENV_DIR (missing or stale from a moved path)..."
        echo "Creating virtual environment at $VENV_DIR..."
        uv venv --python "python3$REQUIRED_PYTHON" "$VENV_DIR" >/dev/null 2>&1 \
            || uv venv --python python3 "$VENV_DIR"
    fi
    venv_python="$repo_dir/$VENV_DIR/bin/python"

    echo "Installing brave-automation-arwaky (editable) with uv..."
    uv pip install --python "$venv_python" -e ".[dev]"

    install_global_launcher "$repo_dir"

    echo
    echo "Verifying installation..."
    "$venv_python" --version
    "$venv_python" -c "import playwright; print('playwright ok')"

    verify_global_baa "$repo_dir"

    echo
    echo "baa installed in $VENV_DIR. Run anywhere: baa init"
    echo "State dir: $XDG_STATE_HOME/baa"
}

# Install a global launcher in ~/.local/bin (on PATH) so `baa` resolves from any
# CWD without activating the venv. The shim delegates to the project venv, keeping
# the editable source tree the single source of truth and self-healing on move.
install_global_launcher() {
    local repo_dir="$1"
    mkdir -p "$LAUNCHER_BIN"
    cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
# Global launcher for the brave-automation-arwaky (baa) CLI.
# Delegates to the project venv so \`baa\` resolves from any CWD and still
# tracks the editable source tree. Rebuilt at install time by scripts/install.sh.
set -euo pipefail
REPO_DIR="$repo_dir"
VENV_BIN="\$REPO_DIR/$VENV_DIR/bin"
if [ ! -x "\$VENV_BIN/python" ]; then
  echo "baa: venv missing at \$VENV_BIN. Reinstall with: cd \$REPO_DIR && bash scripts/install.sh" >&2
  exit 1
fi
exec "\$VENV_BIN/python" "\$REPO_DIR/$VENV_DIR/bin/baa" "\$@"
EOF
    chmod +x "$LAUNCHER"
}

# Confirm the global entry point actually works after install; if ~/.local/bin is
# not on PATH, surface it so the user knows where to look.
verify_global_baa() {
    local repo_dir="$1"
    case ":$PATH:" in
        *":$LAUNCHER_BIN:"*)
            "$LAUNCHER" --version >/dev/null 2>&1 || {
                echo "baa global launcher installed but failed: $LAUNCHER" >&2
                return 1
            }
            ;;
        *)
            echo "Note: $LAUNCHER_BIN is not on PATH in this shell."
            echo "The launcher was installed at $LAUNCHER; run it by full path or add $LAUNCHER_BIN to PATH."
            "$LAUNCHER" --version >/dev/null 2>&1 || {
                echo "baa global launcher installed but failed: $LAUNCHER" >&2
                return 1
            }
            ;;
    esac
    echo "Global baa launcher verified at $LAUNCHER"
}

main "$@"
