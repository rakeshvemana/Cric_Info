#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

java -version
python --version
spark-submit --version || true
kafka-topics.sh --version || true
