# Demo Script

## 1. Prepare Python Environment

```bash
cd crickintel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Run Batch Pipeline

```bash
bash scripts/run_batch.sh "../all_json/*.json" data/processed
```

For a faster classroom demo, point Spark to a smaller folder containing 20-50 JSON files.

## 3. Start Kafka

```bash
kafka-storage.sh random-uuid
kafka-storage.sh format -t <UUID> -c $KAFKA_HOME/config/kraft/server.properties
kafka-server-start.sh $KAFKA_HOME/config/kraft/server.properties
```

```bash
bash kafka/create_topics.sh
```

## 4. Start Streaming

```bash
bash scripts/run_streaming.sh
```

## 5. Start Producer

```bash
bash scripts/run_producer.sh ../all_json/1000851.json 0.5
```

## 6. Start Dashboard

```bash
bash scripts/run_dashboard.sh
```

Open `http://localhost:8501`.
