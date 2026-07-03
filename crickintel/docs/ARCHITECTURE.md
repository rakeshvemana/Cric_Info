# CrickIntel Architecture

```mermaid
flowchart LR
    A[Cricket JSON Dataset] --> B[HDFS Raw Zone]
    B --> C[Spark Batch JSON Flattening]
    C --> D[Parquet Deliveries Table]
    D --> E[Batch Analytics]
    D --> F[Feature Engineering]
    F --> G[Spark MLlib Win Model]
    F --> H[Recommendation Tables]
    D --> I[Kafka Producer Simulator]
    I --> J[Kafka live-match-events]
    J --> K[Spark Structured Streaming]
    G --> K
    H --> K
    K --> L[Live State JSON]
    L --> M[Streamlit Dashboard]
```

## Storage Zones

- Raw: original JSON files in HDFS.
- Processed: flattened Parquet delivery table.
- Features: model-ready match state features.
- Models: Spark MLlib pipeline models and recommendation lookup tables.

## Streaming Contract

Each Kafka event represents one delivery and includes match context, batter, bowler, runs, wicket, venue, and team fields.
