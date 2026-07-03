from __future__ import annotations

import argparse

from pyspark.sql.functions import col, count, desc, lit, round, sum as spark_sum

from spark.common.spark_session import build_spark


def main() -> None:
    parser = argparse.ArgumentParser(description="Build recommendation lookup tables from historical data.")
    parser.add_argument("--features", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    spark = build_spark("CrickIntelTrainRecommendationTables")
    df = spark.read.parquet(args.features).cache()

    bowler_matchups = (
        df.groupBy("venue", "match_type", "batter", "bowler")
        .agg(
            count("*").alias("balls"),
            spark_sum("runs").alias("runs_conceded"),
            spark_sum("wicket").alias("wickets"),
        )
        .where(col("balls") >= 6)
        .withColumn("economy", round(col("runs_conceded") * 6 / col("balls"), 2))
        .withColumn("bowler_score", round((col("wickets") * 18) - col("economy"), 2))
        .orderBy(desc("bowler_score"))
    )

    batter_situations = (
        df.withColumn("phase", 
            (col("over") < 6).cast("int") * lit(1) +
            ((col("over") >= 6) & (col("over") < 16)).cast("int") * lit(2) +
            (col("over") >= 16).cast("int") * lit(3)
        )
        .groupBy("venue", "match_type", "batting_team", "batter", "phase")
        .agg(
            count("*").alias("balls"),
            spark_sum("batter_runs").alias("runs"),
            spark_sum("wicket").alias("dismissals"),
        )
        .where(col("balls") >= 8)
        .withColumn("strike_rate", round(col("runs") * 100 / col("balls"), 2))
        .withColumn("batter_score", round(col("strike_rate") - (col("dismissals") * 12), 2))
        .orderBy(desc("batter_score"))
    )

    impact_scores = (
        df.groupBy("batter")
        .agg(
            spark_sum("batter_runs").alias("runs"),
            count("*").alias("balls"),
            spark_sum("wicket").alias("dismissals"),
            spark_sum("pressure_index").alias("pressure_load"),
        )
        .withColumn("strike_rate", round(col("runs") * 100 / col("balls"), 2))
        .withColumn("impact_score", round(col("strike_rate") + (col("pressure_load") / col("balls")) - (col("dismissals") * 2), 2))
        .orderBy(desc("impact_score"))
    )

    bowler_matchups.write.mode("overwrite").parquet(f"{args.output}/bowler_matchups")
    batter_situations.write.mode("overwrite").parquet(f"{args.output}/batter_situations")
    impact_scores.write.mode("overwrite").parquet(f"{args.output}/impact_scores")
    spark.stop()


if __name__ == "__main__":
    main()
