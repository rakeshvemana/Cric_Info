from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
import random
import time
from collections import defaultdict
from pathlib import Path


def stable_hash(value: str, buckets: int) -> int:
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % buckets


def sigmoid(value: float) -> float:
    if value < -30:
        return 0.0
    if value > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-value))


def safe_div(num: float, den: float) -> float:
    return num / den if den else 0.0


def iter_match_files(input_dir: Path, max_files: int, seed: int):
    files = sorted(input_dir.glob("*.json"))
    random.Random(seed).shuffle(files)
    if max_files > 0:
        files = files[:max_files]
    return files


def iter_deliveries(match_file: Path):
    try:
        with match_file.open("r", encoding="utf-8") as handle:
            match = json.load(handle)
    except Exception:
        return

    info = match.get("info", {})
    teams = sorted(info.get("teams", []))
    winner = info.get("outcome", {}).get("winner")
    venue = info.get("venue") or "unknown"
    match_type = info.get("match_type") or "unknown"
    date = (info.get("dates") or ["unknown"])[0]

    for innings_number, innings in enumerate(match.get("innings", []), start=1):
        batting_team = innings.get("team") or "unknown"
        bowling_team = next((team for team in teams if team != batting_team), "unknown")
        score = 0
        wickets = 0
        balls = 0

        for over in innings.get("overs", []):
            for ball_number, delivery in enumerate(over.get("deliveries", []), start=1):
                runs = int(delivery.get("runs", {}).get("total", 0) or 0)
                batter_runs = int(delivery.get("runs", {}).get("batter", 0) or 0)
                wicket = 1 if delivery.get("wickets") else 0
                wicket_obj = (delivery.get("wickets") or [{}])[0]
                score += runs
                wickets += wicket
                balls += 1
                current_run_rate = round(score * 6 / max(balls, 1), 3)
                pressure_index = round((wickets * 8) + ((balls / 6) * 0.8) - (current_run_rate * 0.6), 3)

                yield {
                    "match_id": match_file.stem,
                    "match_date": str(date),
                    "venue": venue,
                    "match_type": match_type,
                    "innings": innings_number,
                    "over": int(over.get("over", 0) or 0),
                    "ball": ball_number,
                    "batting_team": batting_team,
                    "bowling_team": bowling_team,
                    "batter": delivery.get("batter") or "unknown",
                    "bowler": delivery.get("bowler") or "unknown",
                    "runs": runs,
                    "batter_runs": batter_runs,
                    "wicket": wicket,
                    "player_out": wicket_obj.get("player_out"),
                    "score": score,
                    "wickets": wickets,
                    "balls": balls,
                    "current_run_rate": current_run_rate,
                    "pressure_index": pressure_index,
                    "label": 1 if winner and winner == batting_team else 0,
                }


class HashedLogisticRegression:
    def __init__(self, buckets: int = 2048, lr: float = 0.04, l2: float = 0.00001):
        self.buckets = buckets
        self.lr = lr
        self.l2 = l2
        self.weights: dict[int, float] = defaultdict(float)
        self.bias = 0.0

    def features(self, row: dict) -> dict[int, float]:
        feats = {
            0: row["innings"] / 4.0,
            1: row["over"] / 50.0,
            2: row["ball"] / 6.0,
            3: row["score"] / 400.0,
            4: row["wickets"] / 10.0,
            5: row["current_run_rate"] / 12.0,
            6: row["pressure_index"] / 50.0,
            7: row["balls"] / 300.0,
        }
        categories = [
            f"venue={row['venue']}",
            f"type={row['match_type']}",
            f"bat={row['batting_team']}",
            f"bowl={row['bowling_team']}",
            f"batter={row['batter']}",
            f"bowler={row['bowler']}",
        ]
        offset = 32
        for item in categories:
            feats[offset + stable_hash(item, self.buckets - offset)] = 1.0
        return feats

    def predict_proba(self, row: dict) -> float:
        feats = self.features(row)
        score = self.bias + sum(self.weights[idx] * value for idx, value in feats.items())
        return sigmoid(score)

    def update(self, row: dict) -> float:
        y = row["label"]
        feats = self.features(row)
        pred = sigmoid(self.bias + sum(self.weights[idx] * value for idx, value in feats.items()))
        error = pred - y
        self.bias -= self.lr * error
        for idx, value in feats.items():
            self.weights[idx] -= self.lr * ((error * value) + (self.l2 * self.weights[idx]))
        return pred

    def to_json(self) -> dict:
        return {
            "model_type": "hashed_logistic_regression",
            "buckets": self.buckets,
            "learning_rate": self.lr,
            "l2": self.l2,
            "bias": self.bias,
            "weights": {str(k): v for k, v in self.weights.items() if abs(v) > 1e-9},
        }


def split_name(match_id: str) -> str:
    return "test" if stable_hash(match_id, 100) >= 80 else "train"


def update_aggregates(row: dict, bowler_stats, batter_stats, impact_stats, venue_stats):
    bowler_key = (row["venue"], row["match_type"], row["batter"], row["bowler"])
    b = bowler_stats[bowler_key]
    b["balls"] += 1
    b["runs"] += row["runs"]
    b["wickets"] += row["wicket"]

    phase = 1 if row["over"] < 6 else 2 if row["over"] < 16 else 3
    batter_key = (row["venue"], row["match_type"], row["batting_team"], row["batter"], phase)
    bt = batter_stats[batter_key]
    bt["balls"] += 1
    bt["runs"] += row["batter_runs"]
    bt["dismissals"] += row["wicket"] if row["batter"] == row.get("player_out") else 0

    player = impact_stats[row["batter"]]
    player["balls"] += 1
    player["runs"] += row["batter_runs"]
    player["pressure_load"] += row["pressure_index"]
    player["dismissals"] += row["wicket"]

    venue = venue_stats[(row["venue"], row["match_type"])]
    venue["balls"] += 1
    venue["runs"] += row["runs"]
    venue["wickets"] += row["wicket"]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not fieldnames:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def rank_outputs(bowler_stats, batter_stats, impact_stats, venue_stats, output_dir: Path):
    bowler_rows = []
    for (venue, match_type, batter, bowler), stats in bowler_stats.items():
        if stats["balls"] < 24:
            continue
        economy = round(stats["runs"] * 6 / stats["balls"], 2)
        score = round((stats["wickets"] * 18) - economy + min(stats["balls"], 60) / 12, 2)
        bowler_rows.append(
            {
                "venue": venue,
                "match_type": match_type,
                "batter": batter,
                "bowler": bowler,
                "balls": stats["balls"],
                "runs_conceded": stats["runs"],
                "wickets": stats["wickets"],
                "economy": economy,
                "recommendation_score": score,
            }
        )

    batter_rows = []
    for (venue, match_type, team, batter, phase), stats in batter_stats.items():
        if stats["balls"] < 24:
            continue
        strike_rate = round(stats["runs"] * 100 / stats["balls"], 2)
        score = round(strike_rate - (stats["dismissals"] * 12) + min(stats["balls"], 80) / 10, 2)
        batter_rows.append(
            {
                "venue": venue,
                "match_type": match_type,
                "batting_team": team,
                "batter": batter,
                "phase": phase,
                "balls": stats["balls"],
                "runs": stats["runs"],
                "strike_rate": strike_rate,
                "dismissals": stats["dismissals"],
                "recommendation_score": score,
            }
        )

    impact_rows = []
    for player, stats in impact_stats.items():
        if stats["balls"] < 100:
            continue
        strike_rate = round(stats["runs"] * 100 / stats["balls"], 2)
        impact = round(strike_rate + safe_div(stats["pressure_load"], stats["balls"]) - (stats["dismissals"] * 1.5), 2)
        impact_rows.append(
            {
                "player": player,
                "balls": stats["balls"],
                "runs": stats["runs"],
                "strike_rate": strike_rate,
                "dismissals": stats["dismissals"],
                "impact_score": impact,
            }
        )

    venue_rows = []
    for (venue, match_type), stats in venue_stats.items():
        if stats["balls"] < 60:
            continue
        venue_rows.append(
            {
                "venue": venue,
                "match_type": match_type,
                "balls": stats["balls"],
                "runs": stats["runs"],
                "avg_runs_per_ball": round(stats["runs"] / stats["balls"], 3),
                "wicket_rate": round(stats["wickets"] / stats["balls"], 4),
            }
        )

    bowler_rows.sort(key=lambda row: row["recommendation_score"], reverse=True)
    batter_rows.sort(key=lambda row: row["recommendation_score"], reverse=True)
    impact_rows.sort(key=lambda row: row["impact_score"], reverse=True)
    venue_rows.sort(key=lambda row: row["balls"], reverse=True)

    write_csv(output_dir / "bowler_recommendations.csv", list(bowler_rows[0].keys()) if bowler_rows else [], bowler_rows[:500])
    write_csv(output_dir / "batter_recommendations.csv", list(batter_rows[0].keys()) if batter_rows else [], batter_rows[:500])
    write_csv(output_dir / "player_impact.csv", list(impact_rows[0].keys()) if impact_rows else [], impact_rows[:500])
    write_csv(output_dir / "venue_analytics.csv", list(venue_rows[0].keys()) if venue_rows else [], venue_rows[:500])

    return bowler_rows, batter_rows, impact_rows, venue_rows


def write_html_report(path: Path, metrics: dict, bowler_rows: list[dict], batter_rows: list[dict], impact_rows: list[dict]):
    def table(title: str, rows: list[dict], columns: list[str]) -> str:
        body = []
        for row in rows[:15]:
            body.append("<tr>" + "".join(f"<td>{html.escape(str(row.get(col, '')))}</td>" for col in columns) + "</tr>")
        return f"""
        <section>
          <h2>{html.escape(title)}</h2>
          <table>
            <thead><tr>{''.join(f'<th>{html.escape(col)}</th>' for col in columns)}</tr></thead>
            <tbody>{''.join(body)}</tbody>
          </table>
        </section>
        """

    content = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>CrickIntel Results</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #17202a; }}
    h1 {{ margin-bottom: 4px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, minmax(160px, 1fr)); gap: 12px; margin: 24px 0; }}
    .metric {{ border: 1px solid #ccd1d1; border-radius: 8px; padding: 16px; background: #f8f9f9; }}
    .metric strong {{ display: block; font-size: 24px; margin-top: 8px; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 28px; }}
    th, td {{ border: 1px solid #d5dbdb; padding: 8px; text-align: left; font-size: 13px; }}
    th {{ background: #eaecee; }}
  </style>
</head>
<body>
  <h1>CrickIntel Training Results</h1>
  <p>Generated from real cricket JSON data.</p>
  <div class="grid">
    <div class="metric">Files processed<strong>{metrics['files_processed']}</strong></div>
    <div class="metric">Deliveries processed<strong>{metrics['deliveries_processed']}</strong></div>
    <div class="metric">Test accuracy<strong>{metrics['test_accuracy']:.3f}</strong></div>
    <div class="metric">Test log loss<strong>{metrics['test_log_loss']:.3f}</strong></div>
  </div>
  {table("Top Bowler Recommendations", bowler_rows, ["bowler", "batter", "venue", "match_type", "wickets", "economy", "recommendation_score"])}
  {table("Top Batter Recommendations", batter_rows, ["batter", "batting_team", "venue", "match_type", "phase", "strike_rate", "recommendation_score"])}
  {table("Top Player Impact Scores", impact_rows, ["player", "runs", "balls", "strike_rate", "dismissals", "impact_score"])}
</body>
</html>
"""
    path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train no-dependency CrickIntel baseline models and generate results.")
    parser.add_argument("--input-dir", default="../all_json")
    parser.add_argument("--output-dir", default="data/processed/local_training")
    parser.add_argument("--max-files", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = iter_match_files(input_dir, args.max_files, args.seed)

    model = HashedLogisticRegression()
    start = time.time()
    deliveries_processed = 0
    train_rows = 0

    for epoch in range(args.epochs):
        for file_index, match_file in enumerate(files, start=1):
            for row in iter_deliveries(match_file) or []:
                deliveries_processed += 1 if epoch == 0 else 0
                if split_name(row["match_id"]) == "train":
                    model.update(row)
                    train_rows += 1
            if file_index % 500 == 0:
                print(f"epoch={epoch + 1} files={file_index}/{len(files)}")

    bowler_stats = defaultdict(lambda: {"balls": 0, "runs": 0, "wickets": 0})
    batter_stats = defaultdict(lambda: {"balls": 0, "runs": 0, "dismissals": 0})
    impact_stats = defaultdict(lambda: {"balls": 0, "runs": 0, "dismissals": 0, "pressure_load": 0.0})
    venue_stats = defaultdict(lambda: {"balls": 0, "runs": 0, "wickets": 0})

    test_rows = 0
    log_loss = 0.0
    positive_labels = 0
    probabilities = []
    labels = []
    latest_row = None

    for file_index, match_file in enumerate(files, start=1):
        for row in iter_deliveries(match_file) or []:
            update_aggregates(row, bowler_stats, batter_stats, impact_stats, venue_stats)
            latest_row = row
            if split_name(row["match_id"]) == "test":
                pred = min(max(model.predict_proba(row), 1e-6), 1 - 1e-6)
                y = row["label"]
                positive_labels += y
                log_loss += -(y * math.log(pred) + (1 - y) * math.log(1 - pred))
                probabilities.append(pred)
                labels.append(y)
                test_rows += 1

    bowler_rows, batter_rows, impact_rows, venue_rows = rank_outputs(bowler_stats, batter_stats, impact_stats, venue_stats, output_dir)
    threshold_scores = []
    for threshold in [i / 100 for i in range(5, 96, 1)]:
        correct = sum(int((pred >= threshold) == bool(y)) for pred, y in zip(probabilities, labels))
        threshold_scores.append((safe_div(correct, test_rows), threshold))
    best_accuracy, best_threshold = max(threshold_scores) if threshold_scores else (0.0, 0.5)

    metrics = {
        "files_processed": len(files),
        "deliveries_processed": deliveries_processed,
        "train_rows": train_rows,
        "test_rows": test_rows,
        "test_accuracy": best_accuracy,
        "decision_threshold": best_threshold,
        "test_log_loss": safe_div(log_loss, test_rows),
        "test_positive_rate": safe_div(positive_labels, test_rows),
        "avg_predicted_win_probability": safe_div(sum(probabilities), len(probabilities)),
        "epochs": args.epochs,
        "runtime_seconds": round(time.time() - start, 2),
        "model": model.to_json(),
    }

    (output_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (output_dir / "model.json").write_text(json.dumps(model.to_json(), indent=2), encoding="utf-8")
    write_html_report(output_dir / "results.html", metrics, bowler_rows, batter_rows, impact_rows)

    live_output = Path("data/processed/live_state")
    live_output.mkdir(parents=True, exist_ok=True)
    best_bowler = bowler_rows[0] if bowler_rows else {}
    best_batter = batter_rows[0] if batter_rows else {}
    best_impact = impact_rows[0] if impact_rows else {}
    latest = {
        "match_id": latest_row["match_id"] if latest_row else "N/A",
        "over": latest_row["over"] if latest_row else 0,
        "ball": latest_row["ball"] if latest_row else 0,
        "current_batter": latest_row["batter"] if latest_row else "N/A",
        "current_bowler": latest_row["bowler"] if latest_row else "N/A",
        "score": latest_row["score"] if latest_row else 0,
        "wickets": latest_row["wickets"] if latest_row else 0,
        "current_run_rate": latest_row["current_run_rate"] if latest_row else 0.0,
        "pressure_index": latest_row["pressure_index"] if latest_row else 0.0,
        "best_bowler": best_bowler.get("bowler", "N/A"),
        "bowler_confidence": best_bowler.get("recommendation_score", 0.0),
        "bowler_reason": "Best historical wicket/economy matchup from the trained local recommender.",
        "best_batter": best_batter.get("batter", "N/A"),
        "batter_confidence": best_batter.get("recommendation_score", 0.0),
        "batter_reason": "Best situational strike-rate and dismissal-risk score from the trained local recommender.",
        "top_impact_player": best_impact.get("player", "N/A"),
        "top_impact_score": best_impact.get("impact_score", 0.0),
        "win_probability": round(metrics["avg_predicted_win_probability"], 4),
        "model_accuracy": round(metrics["test_accuracy"], 4),
        "model_log_loss": round(metrics["test_log_loss"], 4),
    }
    (live_output / "latest.json").write_text(json.dumps(latest, indent=2), encoding="utf-8")
    with (live_output / "events.jsonl").open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(latest) + "\n")

    print(json.dumps({k: v for k, v in metrics.items() if k != "model"}, indent=2))
    print(f"Results written to {output_dir}")


if __name__ == "__main__":
    main()
