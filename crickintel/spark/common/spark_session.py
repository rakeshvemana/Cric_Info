from __future__ import annotations

from pyspark.sql import SparkSession

from spark.common.config import load_yaml


def build_spark(app_name: str | None = None) -> SparkSession:
    config = load_yaml("configs/spark_config.yaml")["spark"]
    builder = (
        SparkSession.builder.appName(app_name or config["app_name"])
        .master(config.get("master", "local[*]"))
        .config("spark.sql.shuffle.partitions", str(config.get("shuffle_partitions", 8)))
        .config("spark.sql.streaming.forceDeleteTempCheckpointLocation", "true")
        .config("spark.jars.packages", "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6")
    )
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel(config.get("log_level", "WARN"))
    return spark
