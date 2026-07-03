from __future__ import annotations

import argparse

from pyspark.sql.functions import avg, col, count, countDistinct, desc, round, sum as spark_sum

from spark.common.spark_session import build_spark


def main() -> None:
    parser = argparse.ArgumentParser(description="Create core CrickIntel batch analytics tables.")
    parser.add_argument("--input", required=True, help="Flattened deliveries Parquet path.")
    parser.add_argument("--output", required=True, help="Output directory for analytics tables.")
    args = parser.parse_args()

    spark = build_spark("CrickIntelBatchAnalytics")
    deliveries = spark.read.parquet(args.input).cache()

    batter_stats = (
        deliveries.groupBy("batter")
        .agg(
            spark_sum("batter_runs").alias("runs"),
            count("*").alias("balls"),
            spark_sum("wicket").alias("dismissals"),
            countDistinct("match_id").alias("matches"),
        )
        .withColumn("strike_rate", round(col("runs") * 100 / col("balls"), 2))
        .orderBy(desc("runs"))
    )

    bowler_stats = (
        deliveries.groupBy("bowler")
        .agg(
            spark_sum("runs").alias("runs_conceded"),
            count("*").alias("balls"),
            spark_sum("wicket").alias("wickets"),
            countDistinct("match_id").alias("matches"),
        )
        .withColumn("economy", round(col("runs_conceded") * 6 / col("balls"), 2))
        .orderBy(desc("wickets"))
    )

    venue_stats = (
        deliveries.groupBy("venue", "match_type")
        .agg(
            countDistinct("match_id").alias("matches"),
            round(avg("runs"), 3).alias("avg_runs_per_ball"),
            round(avg("wicket"), 3).alias("wicket_prob_per_ball"),
        )
        .orderBy(desc("matches"))
    )

    batter_stats.write.mode("overwrite").parquet(f"{args.output}/batter_stats")
    bowler_stats.write.mode("overwrite").parquet(f"{args.output}/bowler_stats")
    venue_stats.write.mode("overwrite").parquet(f"{args.output}/venue_stats")
    spark.stop()


if __name__ == "__main__":
    main()
