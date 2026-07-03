#!/usr/bin/env bash
set -euo pipefail

RAW_JSON_SOURCE="${1:-../all_json}"

hdfs dfs -mkdir -p /crickintel/raw/json
hdfs dfs -mkdir -p /crickintel/processed
hdfs dfs -mkdir -p /crickintel/features
hdfs dfs -mkdir -p /crickintel/models
hdfs dfs -put -f "$RAW_JSON_SOURCE"/*.json /crickintel/raw/json/
hdfs dfs -ls /crickintel/raw/json | head
