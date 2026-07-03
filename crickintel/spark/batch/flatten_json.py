from __future__ import annotations

import argparse

from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    array,
    array_except,
    array_sort,
    coalesce,
    col,
    element_at,
    explode,
    input_file_name,
    lit,
    regexp_extract,
    size,
    transform,
)

from spark.common.logging_utils import get_logger
from spark.common.schemas import delivery_output_columns
from spark.common.spark_session import build_spark

logger = get_logger(__name__)


def flatten_matches(raw_df: DataFrame) -> DataFrame:
    matches = (
        raw_df.withColumn("source_file", input_file_name())
        .withColumn("match_id", regexp_extract(col("source_file"), r"([^/\\]+)\.json$", 1))
        .withColumn("team_names", array_sort(col("info.teams")))
        .withColumn("innings_pos", explode(transform(col("innings"), lambda x, i: i + 1)))
    )

    # Re-read innings object by array index because posexplode is awkward with deep nested columns.
    matches = matches.withColumn("inning", element_at(col("innings"), col("innings_pos")))

    overs = (
        matches.withColumn("over_obj", explode(col("inning.overs")))
        .withColumn("delivery_pos", explode(transform(col("over_obj.deliveries"), lambda x, i: i + 1)))
        .withColumn("delivery", element_at(col("over_obj.deliveries"), col("delivery_pos")))
    )

    flattened = (
        overs.withColumn("batting_team", col("inning.team"))
        .withColumn("bowling_team", element_at(array_except(col("team_names"), array(col("inning.team"))), 1))
        .withColumn("wicket_obj", element_at(col("delivery.wickets"), 1))
        .select(
            col("match_id"),
            element_at(col("info.dates"), 1).cast("string").alias("match_date"),
            col("info.venue").alias("venue"),
            col("info.city").alias("city"),
            col("info.match_type").alias("match_type"),
            col("info.gender").alias("gender"),
            col("info.season").cast("string").alias("season"),
            col("info.outcome.winner").alias("winner"),
            col("innings_pos").cast("int").alias("innings"),
            col("batting_team"),
            col("bowling_team"),
            col("over_obj.over").cast("int").alias("over"),
            col("delivery_pos").cast("int").alias("ball"),
            col("delivery.batter").alias("batter"),
            col("delivery.bowler").alias("bowler"),
            col("delivery.non_striker").alias("non_striker"),
            coalesce(col("delivery.runs.batter"), lit(0)).cast("int").alias("batter_runs"),
            coalesce(col("delivery.runs.extras"), lit(0)).cast("int").alias("extras"),
            coalesce(col("delivery.runs.total"), lit(0)).cast("int").alias("runs"),
            (size(col("delivery.wickets")) > 0).cast("int").alias("wicket"),
            col("wicket_obj.player_out").alias("player_out"),
            col("wicket_obj.kind").alias("wicket_kind"),
        )
    )
    return flattened.select(*delivery_output_columns)


def main() -> None:
    parser = argparse.ArgumentParser(description="Flatten nested cricket JSON into ball-by-ball Parquet.")
    parser.add_argument("--input", required=True, help="Local path, glob, or HDFS path to JSON files.")
    parser.add_argument("--output", required=True, help="Output Parquet path.")
    parser.add_argument("--limit-files", type=int, default=0, help="Development helper; use 0 for all files.")
    args = parser.parse_args()

    spark = build_spark("CrickIntelFlattenJSON")
    input_path = args.input
    logger.info("Reading raw JSON from %s", input_path)
    raw_df = spark.read.option("multiLine", "true").json(input_path)
    if args.limit_files:
        raw_df = raw_df.limit(args.limit_files)

    deliveries = flatten_matches(raw_df)
    logger.info("Writing flattened deliveries to %s", args.output)
    deliveries.write.mode("overwrite").partitionBy("match_type").parquet(args.output)
    logger.info("Flattened row count: %s", deliveries.count())
    spark.stop()


if __name__ == "__main__":
    main()
