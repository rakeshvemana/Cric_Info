# CrickIntel

Real-Time AI-Based Cricket Player Recommendation and Match Analytics System using Hadoop HDFS, Spark, Kafka, Spark MLlib, Python, and Streamlit.

## What This Project Does

CrickIntel turns nested ball-by-ball cricket JSON into a production-style analytics pipeline:

1. Ingest historical JSON into HDFS or local storage.
2. Flatten innings, overs, and deliveries using Spark.
3. Build batch analytics and ML features.
4. Train Spark MLlib win prediction and recommendation tables.
5. Simulate live cricket events with Kafka.
6. Consume live events with Spark Structured Streaming.
7. Generate bowler recommendations, batter recommendations, win probability, pressure index, and live score.
8. Display live analytics in a Streamlit dashboard.

## Architecture

```text
all_json/*.json
  -> HDFS raw zone
  -> Spark JSON flattening
  -> Parquet delivery table
  -> Spark batch analytics
  -> Spark MLlib features/models
  -> Kafka live-match-events
  -> Spark Structured Streaming
  -> live recommendation state
  -> Streamlit dashboard
```

## Java Status

Java was checked on the host:

```text
openjdk version "25.0.1" 2025-10-21 LTS
```

Java is already installed. If Hadoop or Spark fails because of Java 25 compatibility, install Java 17 or Java 11 inside WSL and point `JAVA_HOME` to it.

## Recommended Environment

Use WSL2 Ubuntu for Hadoop, Spark, and Kafka.

```powershell
wsl --install -d Ubuntu
wsl --set-default-version 2
wsl -l -v
```

Inside Ubuntu:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y wget curl tar unzip git python3 python3-pip python3-venv openssh-server
java -version
python3 --version
```

## Install Hadoop 3.3.6

```bash
cd ~
wget https://downloads.apache.org/hadoop/common/hadoop-3.3.6/hadoop-3.3.6.tar.gz
tar -xzf hadoop-3.3.6.tar.gz
mv hadoop-3.3.6 hadoop
```

Add to `~/.bashrc`:

```bash
export HADOOP_HOME=$HOME/hadoop
export HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
export PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin
```

Verify:

```bash
source ~/.bashrc
hadoop version
```

## Install Spark 3.5.6

```bash
cd ~
wget https://downloads.apache.org/spark/spark-3.5.6/spark-3.5.6-bin-hadoop3.tgz
tar -xzf spark-3.5.6-bin-hadoop3.tgz
mv spark-3.5.6-bin-hadoop3 spark
```

Add:

```bash
export SPARK_HOME=$HOME/spark
export PATH=$PATH:$SPARK_HOME/bin:$SPARK_HOME/sbin
export PYSPARK_PYTHON=python3
```

Verify:

```bash
source ~/.bashrc
spark-submit --version
```

## Install Kafka 3.7.0

```bash
cd ~
wget https://downloads.apache.org/kafka/3.7.0/kafka_2.13-3.7.0.tgz
tar -xzf kafka_2.13-3.7.0.tgz
mv kafka_2.13-3.7.0 kafka
```

Add:

```bash
export KAFKA_HOME=$HOME/kafka
export PATH=$PATH:$KAFKA_HOME/bin
```

Verify:

```bash
source ~/.bashrc
kafka-topics.sh --version
```

## Python Setup

From the `crickintel` directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## HDFS Ingestion

Start HDFS after configuring Hadoop XML files:

```bash
hdfs namenode -format
start-dfs.sh
jps
```

Ingest raw JSON:

```bash
cd crickintel
bash hadoop/hdfs_commands.sh ../all_json
```

Expected HDFS paths:

```text
/crickintel/raw/json
/crickintel/processed
/crickintel/features
/crickintel/models
```

## Run Batch Pipeline

Local mode:

```bash
cd crickintel
bash scripts/run_batch.sh "../all_json/*.json" data/processed
```

HDFS mode:

```bash
bash scripts/run_batch.sh "hdfs://localhost:9000/crickintel/raw/json/*.json" hdfs://localhost:9000/crickintel/processed
```

Outputs:

```text
data/processed/deliveries
data/processed/analytics/batter_stats
data/processed/analytics/bowler_stats
data/processed/analytics/venue_stats
data/processed/features
data/processed/recommenders
models/win_probability_rf
```

## Start Kafka

Kafka KRaft local server:

```bash
kafka-storage.sh random-uuid
kafka-storage.sh format -t <UUID> -c $KAFKA_HOME/config/kraft/server.properties
kafka-server-start.sh $KAFKA_HOME/config/kraft/server.properties
```

Create topics in another terminal:

```bash
bash kafka/create_topics.sh
```

## Run Streaming Pipeline

Terminal 1:

```bash
bash scripts/run_streaming.sh
```

Terminal 2:

```bash
bash scripts/run_producer.sh ../all_json/1000851.json 0.5
```

The streaming job writes:

```text
data/processed/live_state/latest.json
data/processed/live_state/events.jsonl
```

## Run Dashboard

```bash
bash scripts/run_dashboard.sh
```

Open:

```text
http://localhost:8501
```

## Quick Local Dashboard Demo

If Spark and Kafka are not installed yet, seed the dashboard from a real JSON match:

```bash
bash scripts/run_local_dashboard_demo.sh
```

Windows PowerShell:

```powershell
.\scripts\run_local_dashboard_demo.ps1
```

This is only a UI smoke test. The full project demo uses Spark, Kafka, and the ML/recommendation outputs.

## Core Files

```text
spark/batch/flatten_json.py          nested JSON -> flat deliveries
spark/batch/batch_analytics.py       batter/bowler/venue analytics
spark/batch/feature_engineering.py   ML features and pressure index
spark/ml/train_win_model.py          Spark MLlib Random Forest
spark/ml/train_recommender.py        bowler, batter, impact scoring tables
kafka/producer_live_match.py         live event simulator
spark/streaming/realtime_recommendations.py
dashboard/app.py
```

## Documentation

```text
docs/SETUP.md            environment setup
docs/ARCHITECTURE.md     architecture diagram
docs/API.md              Kafka and dashboard data contracts
docs/DEMO.md             demo runbook
docs/PPT_CONTENT.md      presentation content
docs/REPORT.md           academic report content
docs/GITHUB.md           GitHub portfolio guide
docs/INTERVIEW_NOTES.md  interview explanation notes
docs/RESULTS.md          full-corpus training results
```

## Latest Training Results

The local baseline model was trained on the full dataset:

```text
Files processed: 21,676
Deliveries processed: 11,113,956
Training rows: 8,879,732
Test rows: 2,234,224
Tuned test accuracy: 62.68%
```

Open `data/processed/local_training/results.html` for the generated result dashboard.

## Complete Player And Matchup Analytics

Run:

```powershell
py -3.11 scripts\build_complete_player_matchups.py --input-dir ..\all_json --output-dir data\processed\complete_analytics --max-files 0
```

Current generated coverage:

```text
Players: 12,867
Batter-vs-bowler matchups: 628,586
Deliveries processed: 11,113,956
```

The Streamlit **Matchup Explorer** page uses this complete matrix for exact player-vs-player analysis.

## Phase Roadmap

1. Environment setup: install Hadoop, Spark, Kafka, Python dependencies.
2. Dataset understanding: inspect real nested JSON match files.
3. JSON flattening: produce delivery-level Parquet.
4. HDFS integration: raw and processed zones.
5. Batch analytics: player, venue, team summaries.
6. Feature engineering: match state, pressure, run rate, win labels.
7. ML training: Random Forest win model and recommendation tables.
8. Kafka producer: replay ball-by-ball events.
9. Spark streaming: consume live event topic.
10. Recommendation engine: best bowler, best batter, pressure, win probability.
11. Dashboard: live score, RR, momentum, AI recommendations.
12. Dockerization: Kafka and dashboard support.
13. Testing and optimization: unit tests, Spark checks, partition tuning.

## Resume Bullets

- Built CrickIntel, a real-time cricket analytics platform using Hadoop HDFS, Apache Spark, Kafka, Spark Structured Streaming, MLlib, and Streamlit.
- Flattened 21K+ nested cricket JSON match files into optimized Parquet tables for large-scale batch and streaming analytics.
- Developed Spark MLlib win probability and player recommendation pipelines using match context, venue, pressure, and player performance features.
- Implemented Kafka-based live ball simulation and Spark Structured Streaming engine for real-time bowler and batter recommendations.
