# CrickIntel Project Report

## Abstract

CrickIntel is a real-time cricket intelligence platform that combines big data engineering, stream processing, and machine learning. It processes nested ball-by-ball cricket JSON files, stores them in Hadoop HDFS, transforms them using Apache Spark, trains Spark MLlib models, streams live events through Kafka, and displays match recommendations on a Streamlit dashboard.

## Problem Statement

Cricket decision-making depends on live context: batter form, bowler matchups, venue behavior, wickets, run rate, and match pressure. Manual analysis is slow during live play. CrickIntel automates these decisions by recommending bowlers and batters while predicting match state in real time.

## Objectives

- Build a scalable batch pipeline for historical cricket JSON.
- Integrate Hadoop HDFS as distributed storage.
- Use Spark for flattening, analytics, and feature engineering.
- Train ML models using Spark MLlib.
- Simulate live ball-by-ball events with Kafka.
- Consume live streams with Spark Structured Streaming.
- Generate real-time recommendations and dashboard analytics.

## Methodology

The dataset is first stored in HDFS raw format. Spark reads multiline nested JSON and explodes innings, overs, and deliveries into a delivery-level table. Feature engineering creates cumulative score, wickets, run rate, target, required run rate, pressure index, and win labels. Spark MLlib trains a Random Forest classifier for win prediction. Separate recommendation tables rank bowlers and batters from historical matchup and situational performance.

## Algorithms

- Random Forest Classifier: win probability prediction.
- Rule-assisted ranking: bowler and batter recommendations.
- Impact scoring: strike rate, pressure load, dismissal risk, economy, and wickets.
- Streaming state accumulation: cumulative score, wickets, run rate, and pressure per innings.

## Expected Outputs

- Flattened delivery Parquet table.
- Batter, bowler, and venue analytics tables.
- ML-ready feature table.
- Saved Spark MLlib model.
- Kafka live event stream.
- Real-time `latest.json` dashboard state.
- Streamlit dashboard with live score, momentum, recommendations, and win probability.

## Future Scope

- Add Cassandra/MongoDB as a low-latency serving layer.
- Add Airflow DAGs for scheduled batch retraining.
- Add player embeddings and sequence models.
- Add IPL-specific squad and auction analytics.
- Deploy dashboard and stream jobs on Kubernetes.
