#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"
python scripts/seed_dashboard_state.py --match-file ../all_json/1000851.json --balls 48 --output data/processed/live_state
streamlit run dashboard/app.py --server.port 8501
