#!/bin/sh
# Use `python -m` so the space in "Default Project" and macOS provenance
# attributes on pip-generated console scripts cannot block execution.
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python -m streamlit run app.py "$@"
