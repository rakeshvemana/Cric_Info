from __future__ import annotations

import argparse
import json
from pathlib import Path

from pyspark.ml.functions import vector_to_array
from pyspark.ml.pipeline import PipelineModel
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, desc, from_json

from spark.common.schemas import live_event_schema
from spark.common.spark_session import build_spark


def _read_json(path: Path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    tmp_path.replace(path)


def _update_match_state(output_dir: Path, events: list[dict]) -> dict:
    state_path = output_dir / "match_state.json"
    state = _read_json(state_path, {})

    latest = None
    for event in sorted(events, key=lambda row: (row["match_id"], row["innings"], row["over"], row["ball"])):
        key = f"{event['match_id']}::{event['innings']}"
        innings_state = state.setdefault(
            key,
            {
                "match_id": event["match_id"],
                "innings": event["innings"],
                "batting_team": event["batting_team"],
                "bowling_team": event["bowling_team"],
                "venue": event["venue"],
                "match_type": event["match_type"],
                "score": 0,
                "wickets": 0,
                "balls": 0,
            },
        )
        innings_state["score"] += int(event.get("runs") or 0)
        innings_state["wickets"] += int(event.get("wicket") or 0)
        innings_state["balls"] += 1
        innings_state["over"] = event["over"]
        innings_state["ball"] = event["ball"]
        innings_state["current_batter"] = event["batter"]
        innings_state["current_bowler"] = event["bowler"]
        latest = event

    _write_json(state_path, state)
    if latest is None:
        return {}

    latest_key = f"{latest['match_id']}::{latest['innings']}"
    latest_state = state[latest_key]
    balls = max(int(latest_state["balls"]), 1)
    score = int(latest_state["score"])
    wickets = int(latest_state["wickets"])
    current_run_rate = round(score * 6 / balls, 2)
    pressure_index = round((wickets * 8) + ((balls / 6) * 0.8) - (current_run_rate * 0.6), 2)

    return {
        **latest,
        "score": score,
        "wickets": wickets,
        "balls": balls,
        "current_run_rate": current_run_rate,
        "pressure_index": pressure_index,
        "innings_runs": score,
        "innings_wickets": wickets,
    }


def recommend_from_batch(batch_df: DataFrame, batch_id: int, args) -> None:
    if batch_df.rdd.isEmpty():
        return

    spark = batch_df.sparkSession
    output_dir = Path(args.output)
    events = [row.asDict(recursive=True) for row in batch_df.orderBy("match_id", "innings", "over", "ball").collect()]
    current_row = _update_match_state(output_dir, events)
    if not current_row:
        return

    bowler_tables = spark.read.parquet(f"{args.recommender_tables}/bowler_matchups")
    batter_tables = spark.read.parquet(f"{args.recommender_tables}/batter_situations")

    batter = current_row["batter"]
    venue = current_row["venue"]
    match_type = current_row["match_type"]
    batting_team = current_row["batting_team"]
    over = current_row["over"]
    phase = 1 if over < 6 else 2 if over < 16 else 3

    best_bowler = (
        bowler_tables.where(
            (col("venue") == venue)
            & (col("match_type") == match_type)
            & (col("batter") == batter)
        )
        .orderBy(desc("bowler_score"))
        .limit(1)
        .collect()
    )
    best_batter = (
        batter_tables.where(
            (col("venue") == venue)
            & (col("match_type") == match_type)
            & (col("batting_team") == batting_team)
            & (col("phase") == phase)
        )
        .orderBy(desc("batter_score"))
        .limit(1)
        .collect()
    )

    payload = {
        "match_id": current_row.get("match_id"),
        "over": current_row.get("over"),
        "ball": current_row.get("ball"),
        "current_batter": current_row.get("batter"),
        "current_bowler": current_row.get("bowler"),
        "score": current_row.get("score"),
        "wickets": current_row.get("wickets"),
        "current_run_rate": current_row.get("current_run_rate"),
        "pressure_index": current_row.get("pressure_index"),
    }

    payload["best_bowler"] = best_bowler[0]["bowler"] if best_bowler else "Use highest-form available bowler"
    payload["bowler_confidence"] = float(best_bowler[0]["bowler_score"]) if best_bowler else 0.0
    payload["bowler_reason"] = "Historical matchup score combines wickets and economy at this venue."
    payload["best_batter"] = best_batter[0]["batter"] if best_batter else "Use next specialist batter"
    payload["batter_confidence"] = float(best_batter[0]["batter_score"]) if best_batter else 0.0
    payload["batter_reason"] = "Situation score combines strike rate, dismissal risk, venue, and innings phase."

    if args.win_model:
        try:
            model = PipelineModel.load(args.win_model)
            current = spark.createDataFrame([current_row])
            prediction = model.transform(current.withColumn("innings_runs", col("score")).withColumn("innings_wickets", col("wickets")))
            probability = prediction.select(vector_to_array("win_probability_vector")[1].alias("p")).first()["p"]
            payload["win_probability"] = round(float(probability), 4)
        except Exception as exc:
            payload["win_probability"] = None
            payload["model_warning"] = str(exc)
    else:
        payload["win_probability"] = None

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "latest.json").open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    with (output_dir / "events.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Spark Structured Streaming recommendation engine.")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--topic", default="live-match-events")
    parser.add_argument("--checkpoint", default="data/processed/checkpoints/realtime")
    parser.add_argument("--output", default="data/processed/live_state")
    parser.add_argument("--recommender-tables", required=True)
    parser.add_argument("--win-model", default="")
    args = parser.parse_args()

    spark = build_spark("CrickIntelRealtimeRecommendations")
    kafka_df = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", args.bootstrap_servers)
        .option("subscribe", args.topic)
        .option("startingOffsets", "latest")
        .load()
    )
    events = (
        kafka_df.select(from_json(col("value").cast("string"), live_event_schema).alias("event"))
        .select("event.*")
        .dropna(subset=["match_id", "batter", "bowler"])
    )
    query = (
        events.writeStream.foreachBatch(lambda df, batch_id: recommend_from_batch(df, batch_id, args))
        .option("checkpointLocation", args.checkpoint)
        .outputMode("append")
        .start()
    )
    query.awaitTermination()


if __name__ == "__main__":
    main()
