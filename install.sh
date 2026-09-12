#!/usr/bin/env bash
# Installation script for baa (Brave Automation)
# Standalone XDG Installation Mode:
# Completely separate Source Code (Development) from the Installed Application (XDG Runtime).
# The package is installed with pip into a private venv at $XDG_DATA_HOME/venv; runtime files
# (logs/state/config/cache) follow the XDG Base Directory Specification.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCAL_BIN="$HOME/.local/bin"

# 1. Define Standard XDG Directories
#    Spec: values must be absolute; if relative/invalid, ignore them and use the default.
_xdg_base() {
    local var="$1" default="$2"
    local value="${!var:-}"
    case "$value" in
        /*) printf '%s' "$value" ;;
        "") printf '%s' "$default" ;;
        *)  echo "⚠️  [install] $var='$value' is not an absolute path — ignoring it and using '$default'." >&2
            printf '%s' "$default" ;;
    esac
}
APP_DATA_DIR="$(_xdg_base XDG_DATA_HOME "$HOME/.local/share")/baa"
APP_STATE_DIR="$(_xdg_base XDG_STATE_HOME "$HOME/.local/state")/baa"
APP_CONFIG_DIR="$(_xdg_base XDG_CONFIG_HOME "$HOME/.config")/baa"
APP_CACHE_DIR="$(_xdg_base XDG_CACHE_HOME "$HOME/.cache")/baa"

STANDALONE_VENV="$APP_DATA_DIR/venv"

echo "🚀 [install] Starting standalone XDG installation for baa..."
echo "📂 Source Code  : $PROJECT_ROOT"
echo "⚙️  Target Venv  : $STANDALONE_VENV"
echo "📁 Target Bin   : $LOCAL_BIN/baa"

# 2. Create the XDG directory structure (spec: provisioned directories are created with mode 0700)
mkdir -p "$APP_DATA_DIR/output"
mkdir -p "$APP_DATA_DIR/session"
mkdir -p "$APP_STATE_DIR/log"
mkdir -p "$APP_CONFIG_DIR"
mkdir -p "$APP_CACHE_DIR"
mkdir -p "$LOCAL_BIN"
chmod 700 "$APP_DATA_DIR" "$APP_DATA_DIR/output" "$APP_DATA_DIR/session" \
          "$APP_STATE_DIR" "$APP_STATE_DIR/log" "$APP_CONFIG_DIR" "$APP_CACHE_DIR" 2>/dev/null || true

# 3. Setup Standalone Python Virtual Environment di XDG
STANDALONE_PYTHON="$STANDALONE_VENV/bin/python"
if [ ! -d "$STANDALONE_VENV" ] || [ ! -f "$STANDALONE_PYTHON" ]; then
    echo "🐍 [install] Creating standalone virtual environment at $STANDALONE_VENV..."
    python3 -m venv --system-site-packages "$STANDALONE_VENV"
    chmod 700 "$STANDALONE_VENV" 2>/dev/null || true
fi

# 4. Install the package from the source tree into the standalone venv (Immutable Copy Mode).
#    The package is physically copied into the standalone venv's site-packages.
#    Code changes in $PROJECT_ROOT will not affect the installed application
#    until './install.sh' is run again.
echo "📦 [install] Building and installing the package into the standalone venv (immutable copy)..."
rm -rf "$PROJECT_ROOT/build" "$PROJECT_ROOT"/*.egg-info 2>/dev/null || true
find "$STANDALONE_VENV" -name "__editable__*.pth" -delete 2>/dev/null || true
find "$STANDALONE_VENV" -name "*.egg-link" -delete 2>/dev/null || true

# Ensure setuptools is available for building without network isolation
if ! "$STANDALONE_PYTHON" -c "import setuptools" 2>/dev/null; then
    if [ -d /usr/share/python-wheels ]; then
        "$STANDALONE_PYTHON" -m pip install --quiet --no-index --find-links=/usr/share/python-wheels setuptools 2>/dev/null || true
    fi
    if ! "$STANDALONE_PYTHON" -c "import setuptools" 2>/dev/null; then
        "$STANDALONE_PYTHON" -m pip install --quiet setuptools 2>/dev/null || true
    fi
fi

# Check if runtime dependencies are already installed. If not, install them.
if ! "$STANDALONE_PYTHON" -c "import structlog, pydantic, playwright, cryptography" 2>/dev/null; then
    echo "📦 [install] Installing required dependencies..."
    "$STANDALONE_PYTHON" -m pip install --quiet "$PROJECT_ROOT" 2>/dev/null || true
    if ! "$STANDALONE_PYTHON" -c "import cryptography" 2>/dev/null && [ -d /usr/lib/python3/dist-packages/cryptography ]; then
        cp -r /usr/lib/python3/dist-packages/cryptography* "$STANDALONE_VENV/lib"/python*/site-packages/ 2>/dev/null || true
        cp -r /usr/lib/python3/dist-packages/_cffi_backend* "$STANDALONE_VENV/lib"/python*/site-packages/ 2>/dev/null || true
    fi
fi

# Install the package into the standalone venv (immutable physical copy)
"$STANDALONE_PYTHON" -m pip install --quiet --no-build-isolation --no-deps --force-reinstall "$PROJECT_ROOT"
echo "✅ [install] Package installed in $STANDALONE_VENV (immutable physical copy)"

# 5. Connect to ~/.local/bin via symlinks
for CMD in baa brave-automation-arwaky; do
    SRC="$STANDALONE_VENV/bin/$CMD"
    DST="$LOCAL_BIN/$CMD"
    rm -f "$DST"
    ln -sf "$SRC" "$DST"
    echo "🔗 [install] Symlinked: $DST -> $SRC"
done

# 6. Initialize workspace symlinks (.baa/ and .venv) in the source repository
"$STANDALONE_PYTHON" -c "from modules.workspace import WorkspaceProvisioner; WorkspaceProvisioner().init_workspace('$PROJECT_ROOT')"
echo "🔗 [install] Symlinked workspace venv: $PROJECT_ROOT/.venv -> $STANDALONE_VENV"

# 9. Ensure ~/.local/bin is listed in PATH
BASHRC="$HOME/.bashrc"
PATH_LINE='export PATH="${HOME}/.local/bin:${PATH}"'
if [ -f "$BASHRC" ]; then
    if ! grep -q '\.local/bin' "$BASHRC"; then
        echo "📝 [install] Adding ~/.local/bin to PATH in ~/.bashrc..."
        echo -e "\n# baa (Brave Automation) CLI PATH\n$PATH_LINE" >> "$BASHRC"
    fi
fi


echo ""
echo "✅ [install] Standalone XDG installation complete!"
echo "✨ Status: The installed binary at ~/.local/bin/baa is fully isolated from the Projects folder."
echo "👉 Changes to source code in $PROJECT_ROOT will not affect the 'baa' command until './install.sh' is run again."
echo "👉 Check profile information: baa --list"
echo "👉 Re-initialize the workspace: baa init"