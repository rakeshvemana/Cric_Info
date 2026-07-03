from __future__ import annotations

from pyspark.sql.types import (
    ArrayType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)


live_event_schema = StructType(
    [
        StructField("match_id", StringType()),
        StructField("match_date", StringType()),
        StructField("venue", StringType()),
        StructField("city", StringType()),
        StructField("match_type", StringType()),
        StructField("innings", IntegerType()),
        StructField("over", IntegerType()),
        StructField("ball", IntegerType()),
        StructField("batting_team", StringType()),
        StructField("bowling_team", StringType()),
        StructField("batter", StringType()),
        StructField("bowler", StringType()),
        StructField("non_striker", StringType()),
        StructField("batter_runs", IntegerType()),
        StructField("extras", IntegerType()),
        StructField("runs", IntegerType()),
        StructField("wicket", IntegerType()),
        StructField("player_out", StringType()),
        StructField("wicket_kind", StringType()),
    ]
)


delivery_output_columns = [
    "match_id",
    "match_date",
    "venue",
    "city",
    "match_type",
    "gender",
    "season",
    "winner",
    "innings",
    "batting_team",
    "bowling_team",
    "over",
    "ball",
    "batter",
    "bowler",
    "non_striker",
    "batter_runs",
    "extras",
    "runs",
    "wicket",
    "player_out",
    "wicket_kind",
]
