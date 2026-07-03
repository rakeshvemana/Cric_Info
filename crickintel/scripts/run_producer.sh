#!/usr/bin/env bash
set -euo pipefail

MATCH_FILE="${1:-../all_json/1000851.json}"
DELAY="${2:-0.5}"

python kafka/producer_live_match.py \
  --match-file "$MATCH_FILE" \
  --topic live-match-events \
  --bootstrap-servers "${BOOTSTRAP_SERVERS:-localhost:9092}" \
  --delay "$DELAY"
