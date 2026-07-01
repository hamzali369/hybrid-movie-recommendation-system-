#!/usr/bin/env bash
# CineSoul — Start script (macOS / Linux)
# Just double-click this file or run: ./run.sh

set -euo pipefail

# cd into the folder where this script lives (so double-click works)
cd "$(dirname "$0")"

PORT=${1:-8501}
VENV_DIR=".venv"
ACTIVATE_PATH="$VENV_DIR/bin/activate"

echo "============================================"
echo "   🎬  CineSoul — Movie Recommender"
echo "============================================"
echo ""

# ── 1. Create virtual environment if it doesn't exist ──
if [ ! -d "$VENV_DIR" ]; then
  echo "📦 Creating virtual environment..."
  python3 -m venv "$VENV_DIR"
  echo "   ✅ Virtual environment created."
  echo ""
fi

# ── 2. Activate virtual environment ──
if [ -f "$ACTIVATE_PATH" ]; then
  # shellcheck disable=SC1091
  source "$ACTIVATE_PATH"
else
  echo "❌ Could not find $ACTIVATE_PATH"
  echo "   Try deleting .venv and running this script again."
  exit 1
fi

# ── 3. Install / update dependencies ──
echo "📥 Installing dependencies (if needed)..."
pip install -q -r requirements.txt
echo "   ✅ Dependencies ready."
echo ""

# ── 4. Open browser after a short delay ──
(
  sleep 3
  if command -v open &>/dev/null; then
    open "http://localhost:$PORT"       # macOS
  elif command -v xdg-open &>/dev/null; then
    xdg-open "http://localhost:$PORT"   # Linux
  fi
) &

# ── 5. Start Streamlit ──
echo "🚀 Starting Streamlit on http://localhost:$PORT"
echo "   Press Ctrl+C to stop."
echo ""
streamlit run app.py --server.port "$PORT" --server.headless true
