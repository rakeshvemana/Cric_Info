# Interview Notes

## Why Hadoop?

HDFS demonstrates distributed storage for raw and processed cricket data. It separates durable raw ingestion from optimized Parquet analytics zones.

## Why Spark?

Spark handles nested JSON flattening, large-scale feature engineering, SQL analytics, and MLlib model training in one distributed compute engine.

## Why Kafka?

Kafka decouples live match event producers from streaming consumers. It makes the pipeline scalable and fault-tolerant for real-time ball-by-ball data.

## Why Structured Streaming?

Structured Streaming lets the project process Kafka events using the same DataFrame model as batch Spark, enabling batch-streaming code consistency.

## Why Streamlit?

Streamlit provides a fast, readable dashboard layer for project demonstration, live analytics, and recommendations.

## Important Design Decisions

- Store raw JSON separately from processed Parquet.
- Use Spark DataFrames instead of manual parsing for scalable transforms.
- Save ML models and recommendation tables separately.
- Maintain streaming match state for cumulative score and pressure.
- Keep config files separate from code.

## Common Questions

### How is pressure index calculated?

The pressure index combines wickets, innings phase, required run rate where available, and current run rate. Higher wickets and required rate increase pressure, while better scoring rate reduces it.

### How are bowlers recommended?

The bowler ranker uses historical batter-bowler-venue matchups. Wickets increase the score and poor economy reduces it.

### How are batters recommended?

The batter ranker uses venue, innings phase, batting team, strike rate, and dismissal risk.

### How is win probability predicted?

Spark MLlib Random Forest uses match context, teams, venue, innings, score, wickets, run rate, and pressure features.
