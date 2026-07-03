#!/bin/bash
python3 -m venv .venv_wsl
source .venv_wsl/bin/activate
pip install pyspark kafka-python numpy pandas
export PYTHONPATH=$(pwd)
export SPARK_LOCAL_IP=127.0.0.1
python3 spark/streaming/realtime_recommendations.py --bootstrap-servers localhost:9092 --topic live-match-events --recommender-tables data/processed/recommenders --win-model models/win_probability_rf --output data/processed/live_state --checkpoint data/processed/checkpoints/realtime
