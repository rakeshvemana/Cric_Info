#!/usr/bin/env bash
set -euo pipefail

MAX_FILES="${1:-0}"
EPOCHS="${2:-1}"

export PYTHONDONTWRITEBYTECODE=1
python scripts/train_local_baseline.py --input-dir ../all_json --output-dir data/processed/local_training --max-files "$MAX_FILES" --epochs "$EPOCHS"
