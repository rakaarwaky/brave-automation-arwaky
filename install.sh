#!/usr/bin/env bash
# Installation script for bwc (Brave Automation)
# Standalone XDG Installation Mode:
# Memisahkan total antara Source Code (Development) dan Installed Application (XDG Runtime).
# Package di-install (pip) ke venv privat di $XDG_DATA_HOME/venv, runtime files
# (log/state/config/cache) mengikuti XDG Base Directory Specification.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCAL_BIN="$HOME/.local/bin"

# 1. Definisi Direktori Standar XDG
#    Spec: nilai harus absolut; jika relatif/invalid, abaikan dan pakai default.
_xdg_base() {
    local var="$1" default="$2" value="${!1}"
    case "$value" in
        /*) printf '%s' "$value" ;;
        "") printf '%s' "$default" ;;
        *)  echo "⚠️  [install] $var='$value' bukan path absolut — diabaikan, pakai '$default'." >&2
            printf '%s' "$default" ;;
    esac
}
XDG_DATA_HOME="$(_xdg_base XDG_DATA_HOME "$HOME/.local/share")/bwc"
XDG_STATE_HOME="$(_xdg_base XDG_STATE_HOME "$HOME/.local/state")/bwc"
XDG_CONFIG_HOME="$(_xdg_base XDG_CONFIG_HOME "$HOME/.config")/bwc"
XDG_CACHE_HOME="$(_xdg_base XDG_CACHE_HOME "$HOME/.cache")/bwc"

STANDALONE_VENV="$XDG_DATA_HOME/venv"

echo "🚀 [install] Memulai Standalone XDG Installation untuk bwc..."
echo "📂 Source Code  : $PROJECT_ROOT"
echo "⚙️  Target Venv  : $STANDALONE_VENV"
echo "📁 Target Bin   : $LOCAL_BIN/bwc"

# 2. Buat struktur folder XDG (spec: direktori hasil-provisi dibuat 0700)
mkdir -p "$XDG_DATA_HOME/output"
mkdir -p "$XDG_DATA_HOME/session"
mkdir -p "$XDG_STATE_HOME/log"
mkdir -p "$XDG_CONFIG_HOME"
mkdir -p "$XDG_CACHE_HOME"
mkdir -p "$LOCAL_BIN"
chmod 700 "$XDG_DATA_HOME" "$XDG_DATA_HOME/output" "$XDG_DATA_HOME/session" \
          "$XDG_STATE_HOME" "$XDG_STATE_HOME/log" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" 2>/dev/null || true

# 3. Setup Standalone Python Virtual Environment di XDG
if [ ! -d "$STANDALONE_VENV" ]; then
    echo "🐍 [install] Membuat standalone virtual environment di $STANDALONE_VENV..."
    python3 -m venv "$STANDALONE_VENV"
fi
STANDALONE_PYTHON="$STANDALONE_VENV/bin/python"

# 4. Install package dari source tree ke venv standalone.
#    Console scripts 'bwc' dan 'brave-automation' ikut dibuat dari
#    [project.scripts] di pyproject.toml.
#    (Cara lama menyalin site-packages dev venv secara diam-diam dan
#    MeLEWATKAN dependency yang tidak terdeclare di pyproject.toml.)
echo "📦 [install] pip install package dari source tree..."
"$STANDALONE_PYTHON" -m pip install --quiet --upgrade pip
"$STANDALONE_PYTHON" -m pip install --quiet "$PROJECT_ROOT"
echo "✅ [install] Package ter-install ke $STANDALONE_VENV (deps per pyproject.toml)"

# 5. Hubungkan ke ~/.local/bin via symlink
for CMD in bwc brave-automation; do
    SRC="$STANDALONE_VENV/bin/$CMD"
    DST="$LOCAL_BIN/$CMD"
    rm -f "$DST"
    ln -sf "$SRC" "$DST"
    echo "🔗 [install] Symlinked: $DST -> $SRC"
done

# 6. Sinkronisasi konfigurasi default ke XDG Config (~/.config/bwc/.env)
#    File .env memuat kredensial → wajib 0600, bukan default umask.
if [ ! -f "$XDG_CONFIG_HOME/.env" ] && [ -f "$PROJECT_ROOT/.env" ]; then
    install -m 600 "$PROJECT_ROOT/.env" "$XDG_CONFIG_HOME/.env"
    echo "📄 [install] Konfigurasi disinkronkan (mode 600) ke $XDG_CONFIG_HOME/.env"
fi

# 7. Inisialisasi workspace symlink (.bwc/) di source repo
"$STANDALONE_PYTHON" -c "from modules.workspace import WorkspaceProvisioner; WorkspaceProvisioner().init_workspace('$PROJECT_ROOT')"

# 9. Pastikan ~/.local/bin terdaftar di PATH
BASHRC="$HOME/.bashrc"
PATH_LINE='export PATH="${HOME}/.local/bin:${PATH}"'
if [ -f "$BASHRC" ]; then
    if ! grep -q '\.local/bin' "$BASHRC"; then
        echo "📝 [install] Menambahkan ~/.local/bin ke PATH di ~/.bashrc..."
        echo -e "\n# bwc (Brave Automation) CLI PATH\n$PATH_LINE" >> "$BASHRC"
    fi
fi


echo ""
echo "✅ [install] Standalone XDG Installation Selesai!"
echo "✨ Status: Installed binary di ~/.local/bin/bwc terisolasi 100% dari folder Projects."
echo "👉 Perubahan pada source code di $PROJECT_ROOT tidak akan mempengaruhi perintah 'bwc' sampai './install.sh' dijalankan lagi."
echo "👉 Cek info profil: bwc --list"
echo "👉 Re-init workspace: bwc init"
