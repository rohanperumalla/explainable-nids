#!/usr/bin/env bash
# One-command setup for the Explainable NIDS baseline.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null; then
  echo "python3 is required" >&2; exit 1
fi

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip >/dev/null
pip install -r requirements.txt

# XGBoost needs OpenMP on macOS
if [[ "$(uname -s)" == "Darwin" ]] && ! brew list libomp >/dev/null 2>&1; then
  echo "Installing libomp (required by XGBoost on macOS)..."
  brew install libomp
fi
if [[ "$(uname -s)" == "Darwin" ]]; then
  LIBOMP="$(brew --prefix)/opt/libomp/lib/libomp.dylib"
  if [[ -f "$LIBOMP" ]]; then
    mkdir -p "$(brew --prefix)/lib"
    ln -sf "$LIBOMP" "$(brew --prefix)/lib/libomp.dylib"
  fi
fi

echo
echo "Setup complete. Next:"
echo "  source .venv/bin/activate"
echo "  python scripts/verify_split.py    # rebuilds data/processed from data/raw"
echo "  python scripts/train_baseline.py  # baseline model comparison"
echo "  python scripts/final_eval.py      # full-split models + robustness"
echo "  streamlit run app.py              # dashboard"
