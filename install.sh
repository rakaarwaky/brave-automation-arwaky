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
XDG_DATA_HOME="$(_xdg_base XDG_DATA_HOME "$HOME/.local/share")/baa"
XDG_STATE_HOME="$(_xdg_base XDG_STATE_HOME "$HOME/.local/state")/baa"
XDG_CONFIG_HOME="$(_xdg_base XDG_CONFIG_HOME "$HOME/.config")/baa"
XDG_CACHE_HOME="$(_xdg_base XDG_CACHE_HOME "$HOME/.cache")/baa"

STANDALONE_VENV="$XDG_DATA_HOME/venv"

echo "🚀 [install] Starting standalone XDG installation for baa..."
echo "📂 Source Code  : $PROJECT_ROOT"
echo "⚙️  Target Venv  : $STANDALONE_VENV"
echo "📁 Target Bin   : $LOCAL_BIN/baa"

# 2. Create the XDG directory structure (spec: provisioned directories are created with mode 0700)
mkdir -p "$XDG_DATA_HOME/output"
mkdir -p "$XDG_DATA_HOME/session"
mkdir -p "$XDG_STATE_HOME/log"
mkdir -p "$XDG_CONFIG_HOME"
mkdir -p "$XDG_CACHE_HOME"
mkdir -p "$LOCAL_BIN"
chmod 700 "$XDG_DATA_HOME" "$XDG_DATA_HOME/output" "$XDG_DATA_HOME/session" \
          "$XDG_STATE_HOME" "$XDG_STATE_HOME/log" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" 2>/dev/null || true

# 3. Setup Standalone Python Virtual Environment di XDG
STANDALONE_PYTHON="$STANDALONE_VENV/bin/python"
if [ ! -d "$STANDALONE_VENV" ] || [ ! -f "$STANDALONE_PYTHON" ]; then
    echo "🐍 [install] Creating standalone virtual environment at $STANDALONE_VENV..."
    python3 -m venv "$STANDALONE_VENV"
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

"$STANDALONE_PYTHON" -m pip install --quiet --upgrade pip
"$STANDALONE_PYTHON" -m pip install --quiet --upgrade --force-reinstall --no-deps "$PROJECT_ROOT"
"$STANDALONE_PYTHON" -m pip install --quiet "$PROJECT_ROOT"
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