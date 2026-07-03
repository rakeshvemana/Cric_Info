from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path


def load_iter_deliveries():
    producer_path = Path(__file__).resolve().parents[1] / "kafka" / "producer_live_match.py"
    spec = importlib.util.spec_from_file_location("crickintel_producer_live_match", producer_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load producer module from {producer_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.iter_deliveries


def read_top_csv(path: Path) -> dict:
    if not path.exists() or path.stat().st_size == 0:
        return {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return rows[0] if rows else {}


def read_metrics(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a local dashboard state without Kafka/Spark for UI demo.")
    parser.add_argument("--match-file", default="../all_json/1000851.json")
    parser.add_argument("--balls", type=int, default=36)
    parser.add_argument("--continuous", action="store_true", help="Stream balls continuously like a live match")
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()

    output = Path(args.output)
    results_dir = Path(args.results_dir)
    output.mkdir(parents=True, exist_ok=True)
    iter_deliveries = load_iter_deliveries()
    best_bowler = read_top_csv(results_dir / "bowler_recommendations.csv")
    best_batter = read_top_csv(results_dir / "batter_recommendations.csv")
    best_impact = read_top_csv(results_dir / "player_impact.csv")
    metrics = read_metrics(results_dir / "metrics.json")

    score = 0
    wickets = 0
    history = []
    latest_event = None
    
    # Clear history file if continuous
    if args.continuous:
        (output / "events.jsonl").write_text("", encoding="utf-8")

    import time
    for index, event in enumerate(iter_deliveries(Path(args.match_file)), start=1):
        if not args.continuous and index > args.balls:
            break
        score += event["runs"]
        wickets += event["wicket"]
        current_run_rate = round(score * 6 / index, 2)
        pressure_index = round((wickets * 8) + ((index / 6) * 0.8) - (current_run_rate * 0.6), 2)
        projected_score = round(current_run_rate * 50, 0)
        win_probability = min(max(0.5 + ((current_run_rate - 5.5) / 20) - (wickets * 0.035), 0.03), 0.97)
        latest_event = {
            "match_id": event["match_id"],
            "over": event["over"],
            "ball": event["ball"],
            "current_batter": event["batter"],
            "current_bowler": event["bowler"],
            "score": score,
            "wickets": wickets,
            "current_run_rate": current_run_rate,
            "pressure_index": pressure_index,
            "projected_score": projected_score,
            "best_bowler": best_bowler.get("bowler", "Historical model pending"),
            "bowler_confidence": float(best_bowler.get("recommendation_score", 0.0) or 0.0),
            "bowler_reason": "Historical wicket/economy matchup ranking from full-dataset training results.",
            "best_batter": best_batter.get("batter", "Historical model pending"),
            "batter_confidence": float(best_batter.get("recommendation_score", 0.0) or 0.0),
            "batter_reason": "Situational strike-rate and dismissal-risk ranking from full-dataset training results.",
            "top_impact_player": best_impact.get("player", "N/A"),
            "top_impact_score": float(best_impact.get("impact_score", 0.0) or 0.0),
            "win_probability": round(win_probability, 4),
            "model_accuracy": round(float(metrics.get("test_accuracy", 0.0) or 0.0), 4),
            "model_log_loss": round(float(metrics.get("test_log_loss", 0.0) or 0.0), 4),
        }
        history.append(latest_event)

        if args.continuous:
            (output / "latest.json").write_text(json.dumps(latest_event, indent=2), encoding="utf-8")
            with (output / "events.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(latest_event) + "\n")
            time.sleep(args.delay)

    if not args.continuous:
        if latest_event is None:
            raise RuntimeError("No deliveries found in match file.")
        (output / "latest.json").write_text(json.dumps(latest_event, indent=2), encoding="utf-8")
        with (output / "events.jsonl").open("w", encoding="utf-8") as handle:
            for row in history:
                handle.write(json.dumps(row) + "\n")
        print(f"Wrote dashboard demo state to {output}")


if __name__ == "__main__":
    main()
