#!/usr/bin/env bash
# ─────────────────────────────────────────────────────
# Wi-Fi Motion Detector — Hızlı Başlatıcı
# Linux / macOS
# ─────────────────────────────────────────────────────

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON="python3"

# ── Sanal ortam yoksa oluştur ──────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo "📦 Sanal ortam oluşturuluyor..."
    $PYTHON -m venv "$VENV_DIR"
fi

# ── Aktifleştir ────────────────────────────────────────
source "$VENV_DIR/bin/activate"

# ── Bağımlılıkları yükle (sadece eksikse) ─────────────
if ! python -c "import PyQt6" 2>/dev/null; then
    echo "📥 Bağımlılıklar yükleniyor..."
    pip install -q -r requirements.txt
fi

# ── Başlat ─────────────────────────────────────────────
echo "🚀 Wi-Fi Motion Detector başlatılıyor..."
python main.py "$@"
