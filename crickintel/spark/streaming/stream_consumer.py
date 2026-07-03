from __future__ import annotations

import argparse

from pyspark.sql.functions import col, from_json

from spark.common.schemas import live_event_schema
from spark.common.spark_session import build_spark


def main() -> None:
    parser = argparse.ArgumentParser(description="Debug consumer for live cricket Kafka events.")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--topic", default="live-match-events")
    args = parser.parse_args()

    spark = build_spark("CrickIntelKafkaDebugConsumer")
    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", args.bootstrap_servers)
        .option("subscribe", args.topic)
        .load()
    )
    parsed = raw.select(from_json(col("value").cast("string"), live_event_schema).alias("event")).select("event.*")
    query = parsed.writeStream.format("console").option("truncate", "false").start()
    query.awaitTermination()


if __name__ == "__main__":
    main()
