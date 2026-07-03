#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"

RAW_INPUT="${1:-../all_json/*.json}"
PROCESSED_DIR="${2:-data/processed}"

spark-submit spark/batch/flatten_json.py \
  --input "$RAW_INPUT" \
  --output "$PROCESSED_DIR/deliveries"

spark-submit spark/batch/batch_analytics.py \
  --input "$PROCESSED_DIR/deliveries" \
  --output "$PROCESSED_DIR/analytics"

spark-submit spark/batch/feature_engineering.py \
  --input "$PROCESSED_DIR/deliveries" \
  --output "$PROCESSED_DIR/features"

spark-submit spark/ml/train_recommender.py \
  --features "$PROCESSED_DIR/features" \
  --output "$PROCESSED_DIR/recommenders"

spark-submit spark/ml/train_win_model.py \
  --features "$PROCESSED_DIR/features" \
  --model-output models/win_probability_rf
