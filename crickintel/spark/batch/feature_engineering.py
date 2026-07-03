from __future__ import annotations

import argparse

from pyspark.sql import Window
from pyspark.sql.functions import col, max as spark_max, round, sum as spark_sum, when

from spark.common.spark_session import build_spark


def build_features(input_path: str):
    spark = build_spark("CrickIntelFeatureEngineering")
    df = spark.read.parquet(input_path)

    order_window = Window.partitionBy("match_id", "innings").orderBy("over", "ball")
    innings_window = order_window.rowsBetween(Window.unboundedPreceding, Window.currentRow)
    match_window = Window.partitionBy("match_id")

    first_innings_totals = (
        df.where(col("innings") == 1)
        .groupBy("match_id")
        .agg(spark_sum("runs").alias("first_innings_total"))
    )

    features = (
        df.join(first_innings_totals, on="match_id", how="left")
        .withColumn("legal_ball_number", col("over") * 6 + col("ball"))
        .withColumn("innings_runs", spark_sum("runs").over(innings_window))
        .withColumn("innings_wickets", spark_sum("wicket").over(innings_window))
        .withColumn("current_run_rate", round(col("innings_runs") * 6 / col("legal_ball_number"), 2))
        .withColumn("is_chase", (col("innings") > 1).cast("int"))
        .withColumn("target", when(col("innings") > 1, col("first_innings_total") + 1))
        .withColumn("runs_required", when(col("innings") > 1, col("target") - col("innings_runs")))
        .withColumn("balls_remaining_t20_proxy", when(col("match_type") == "T20", 120 - col("legal_ball_number")))
        .withColumn(
            "required_run_rate",
            when(
                (col("innings") > 1) & (col("balls_remaining_t20_proxy") > 0),
                round(col("runs_required") * 6 / col("balls_remaining_t20_proxy"), 2),
            ),
        )
        .withColumn(
            "pressure_index",
            round(
                (col("innings_wickets") * 8)
                + (col("over") * 0.8)
                + when(col("required_run_rate").isNotNull(), col("required_run_rate") * 1.2).otherwise(0)
                - (col("current_run_rate") * 0.6),
                2,
            ),
        )
        .withColumn("batting_team_won", (col("winner") == col("batting_team")).cast("int"))
        .withColumn("match_max_pressure", spark_max("pressure_index").over(match_window))
        .fillna({"current_run_rate": 0.0, "pressure_index": 0.0, "batting_team_won": 0, "required_run_rate": 0.0})
    )
    return spark, features


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Spark ML features from flattened deliveries.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    spark, features = build_features(args.input)
    features.write.mode("overwrite").partitionBy("match_type").parquet(args.output)
    spark.stop()


if __name__ == "__main__":
    main()
