# PPT Content

## Slide 1: Title

CrickIntel: Real-Time AI-Based Cricket Player Recommendation and Match Analytics System

## Slide 2: Problem Statement

Cricket teams need fast, data-backed decisions for bowler selection, batting order, pressure analysis, and win probability during live matches.

## Slide 3: Objectives

- Process historical nested cricket JSON at scale.
- Stream live ball-by-ball events.
- Train ML models for match prediction.
- Recommend bowlers and batters in real time.
- Visualize live match intelligence.

## Slide 4: Technology Stack

Hadoop HDFS, Apache Spark, Spark Structured Streaming, Kafka, Spark MLlib, Python, Pandas, Streamlit, Docker.

## Slide 5: Architecture

Show the Mermaid architecture from `docs/ARCHITECTURE.md`.

## Slide 6: Data Engineering

Nested JSON is flattened into delivery-level Parquet with match, innings, over, ball, batter, bowler, runs, wicket, venue, and team columns.

## Slide 7: Machine Learning

Spark MLlib Random Forest predicts batting team win probability. Recommendation tables rank players using strike rate, wickets, economy, pressure, venue, and phase.

## Slide 8: Streaming Pipeline

Kafka producer simulates live deliveries. Spark Structured Streaming consumes events and emits recommendations and dashboard state.

## Slide 9: Dashboard

Live score, run rate, win probability, best bowler, best batter, pressure index, impact metrics, and momentum graph.

## Slide 10: Results and Future Scope

Future extensions: player embeddings, deep learning sequence model, IPL-specific deployment, Cassandra serving layer, Airflow orchestration.
