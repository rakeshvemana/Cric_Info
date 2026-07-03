from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path


BOWLER_WICKET_TYPES = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
    "hit the ball twice",
}


def safe_div(num: float, den: float) -> float:
    return num / den if den else 0.0


def safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def iter_match_files(input_dir: Path, max_files: int):
    files = sorted(input_dir.glob("*.json"))
    return files[:max_files] if max_files > 0 else files


def parse_match(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        match = json.load(handle)
    info = match.get("info", {})
    return match, info


def delivery_extra_type(delivery: dict) -> str | None:
    extras = delivery.get("extras") or {}
    return next(iter(extras.keys()), None) if extras else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Build complete all-player and batter-vs-bowler analytics from every JSON match.")
    parser.add_argument("--input-dir", default="../all_json")
    parser.add_argument("--output-dir", default="data/processed/complete_analytics")
    parser.add_argument("--max-files", type=int, default=0)
    args = parser.parse_args()

    start = time.time()
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    files = iter_match_files(input_dir, args.max_files)

    batting = defaultdict(lambda: defaultdict(float))
    bowling = defaultdict(lambda: defaultdict(float))
    fielding = defaultdict(lambda: defaultdict(float))
    matchups = defaultdict(lambda: defaultdict(float))
    venues = defaultdict(lambda: defaultdict(float))
    player_matches = defaultdict(set)
    pair_matches = defaultdict(set)
    team_matches = defaultdict(set)
    match_type_counts = defaultdict(int)

    deliveries = 0
    legal_deliveries = 0
    skipped = 0

    for file_index, match_file in enumerate(files, start=1):
        try:
            match, info = parse_match(match_file)
        except Exception:
            skipped += 1
            continue

        match_id = match_file.stem
        match_type = info.get("match_type") or "unknown"
        venue = info.get("venue") or "unknown"
        winner = info.get("outcome", {}).get("winner")
        match_type_counts[match_type] += 1

        for team in info.get("teams", []):
            team_matches[team].add(match_id)

        for innings in match.get("innings", []):
            batting_team = innings.get("team") or "unknown"
            for over in innings.get("overs", []):
                phase = "powerplay" if int(over.get("over", 0)) < 6 else "middle" if int(over.get("over", 0)) < 16 else "death"
                for delivery in over.get("deliveries", []):
                    deliveries += 1
                    batter = delivery.get("batter") or "unknown"
                    bowler = delivery.get("bowler") or "unknown"
                    non_striker = delivery.get("non_striker") or "unknown"
                    runs = int(delivery.get("runs", {}).get("total", 0) or 0)
                    bat_runs = int(delivery.get("runs", {}).get("batter", 0) or 0)
                    extra_type = delivery_extra_type(delivery)
                    legal_ball = extra_type not in {"wides", "noballs", "no_ball", "wide"}
                    boundary = 1 if bat_runs in {4, 6} else 0
                    six = 1 if bat_runs == 6 else 0
                    dot = 1 if runs == 0 else 0

                    if legal_ball:
                        legal_deliveries += 1

                    player_matches[batter].add(match_id)
                    player_matches[bowler].add(match_id)
                    player_matches[non_striker].add(match_id)
                    pair_key = (batter, bowler)
                    pair_matches[pair_key].add(match_id)

                    bat = batting[batter]
                    bat["runs"] += bat_runs
                    bat["balls"] += 1 if legal_ball else 0
                    bat["dots"] += dot if legal_ball else 0
                    bat["boundaries"] += boundary
                    bat["sixes"] += six
                    bat[f"{phase}_runs"] += bat_runs
                    bat[f"{phase}_balls"] += 1 if legal_ball else 0

                    bowl = bowling[bowler]
                    bowl["balls"] += 1 if legal_ball else 0
                    bowl["runs_conceded"] += runs
                    bowl["dots"] += dot if legal_ball else 0
                    bowl["boundaries_conceded"] += boundary
                    bowl["sixes_conceded"] += six
                    bowl[f"{phase}_balls"] += 1 if legal_ball else 0
                    bowl[f"{phase}_runs"] += runs

                    pair = matchups[pair_key]
                    pair["balls"] += 1 if legal_ball else 0
                    pair["runs"] += bat_runs
                    pair["total_runs"] += runs
                    pair["dots"] += dot if legal_ball else 0
                    pair["boundaries"] += boundary
                    pair["sixes"] += six
                    pair[f"{phase}_balls"] += 1 if legal_ball else 0
                    pair[f"{phase}_runs"] += bat_runs

                    venue_key = (venue, match_type)
                    ven = venues[venue_key]
                    ven["deliveries"] += 1
                    ven["legal_deliveries"] += 1 if legal_ball else 0
                    ven["runs"] += runs
                    ven["dots"] += dot if legal_ball else 0
                    ven["boundaries"] += boundary

                    for wicket in delivery.get("wickets") or []:
                        kind = wicket.get("kind") or "unknown"
                        player_out = wicket.get("player_out") or "unknown"
                        batting[player_out]["outs"] += 1
                        pair["dismissals"] += 1 if player_out == batter else 0
                        pair[f"wicket_{kind}"] += 1
                        ven["wickets"] += 1
                        if kind in BOWLER_WICKET_TYPES:
                            bowl["wickets"] += 1
                        for fielder in wicket.get("fielders") or []:
                            name = fielder.get("name")
                            if name:
                                fielding[name]["fielding_dismissals"] += 1

        if file_index % 1000 == 0:
            print(f"processed {file_index}/{len(files)} files")

    batting_rows = []
    for player, stats in batting.items():
        balls = int(stats["balls"])
        runs = int(stats["runs"])
        outs = int(stats["outs"])
        batting_rows.append(
            {
                "player": player,
                "matches": len(player_matches[player]),
                "runs": runs,
                "balls": balls,
                "outs": outs,
                "average": round(safe_div(runs, outs), 2) if outs else runs,
                "strike_rate": round(safe_div(runs * 100, balls), 2),
                "dot_pct": round(safe_div(stats["dots"] * 100, balls), 2),
                "boundary_pct": round(safe_div(stats["boundaries"] * 100, balls), 2),
                "sixes": int(stats["sixes"]),
                "powerplay_sr": round(safe_div(stats["powerplay_runs"] * 100, stats["powerplay_balls"]), 2),
                "middle_sr": round(safe_div(stats["middle_runs"] * 100, stats["middle_balls"]), 2),
                "death_sr": round(safe_div(stats["death_runs"] * 100, stats["death_balls"]), 2),
            }
        )

    bowling_rows = []
    for player, stats in bowling.items():
        balls = int(stats["balls"])
        overs = balls / 6
        bowling_rows.append(
            {
                "player": player,
                "matches": len(player_matches[player]),
                "balls": balls,
                "runs_conceded": int(stats["runs_conceded"]),
                "wickets": int(stats["wickets"]),
                "economy": round(safe_div(stats["runs_conceded"], overs), 2),
                "strike_rate": round(safe_div(balls, stats["wickets"]), 2) if stats["wickets"] else 0,
                "dot_pct": round(safe_div(stats["dots"] * 100, balls), 2),
                "boundary_conceded_pct": round(safe_div(stats["boundaries_conceded"] * 100, balls), 2),
                "sixes_conceded": int(stats["sixes_conceded"]),
                "powerplay_economy": round(safe_div(stats["powerplay_runs"] * 6, stats["powerplay_balls"]), 2),
                "middle_economy": round(safe_div(stats["middle_runs"] * 6, stats["middle_balls"]), 2),
                "death_economy": round(safe_div(stats["death_runs"] * 6, stats["death_balls"]), 2),
            }
        )

    matchup_rows = []
    for (batter, bowler), stats in matchups.items():
        balls = int(stats["balls"])
        if balls == 0:
            continue
        matchup_rows.append(
            {
                "batter": batter,
                "bowler": bowler,
                "matches": len(pair_matches[(batter, bowler)]),
                "balls": balls,
                "runs": int(stats["runs"]),
                "total_runs": int(stats["total_runs"]),
                "dismissals": int(stats["dismissals"]),
                "runs_per_ball": round(safe_div(stats["runs"], balls), 3),
                "dismissal_probability": round(safe_div(stats["dismissals"], balls), 4),
                "dot_pct": round(safe_div(stats["dots"] * 100, balls), 2),
                "boundary_pct": round(safe_div(stats["boundaries"] * 100, balls), 2),
                "six_pct": round(safe_div(stats["sixes"] * 100, balls), 2),
                "powerplay_rpb": round(safe_div(stats["powerplay_runs"], stats["powerplay_balls"]), 3),
                "middle_rpb": round(safe_div(stats["middle_runs"], stats["middle_balls"]), 3),
                "death_rpb": round(safe_div(stats["death_runs"], stats["death_balls"]), 3),
            }
        )

    profile_rows = []
    all_players = set(batting) | set(bowling) | set(fielding)
    batting_by_player = {row["player"]: row for row in batting_rows}
    bowling_by_player = {row["player"]: row for row in bowling_rows}
    for player in all_players:
        bat = batting_by_player.get(player, {})
        bowl = bowling_by_player.get(player, {})
        impact = (
            safe_float(bat.get("strike_rate")) * 0.45
            + safe_float(bat.get("average")) * 0.25
            + safe_float(bowl.get("wickets")) * 0.35
            + safe_float(bowl.get("dot_pct")) * 0.2
            - safe_float(bowl.get("economy")) * 0.8
        )
        profile_rows.append(
            {
                "player": player,
                "matches": len(player_matches[player]),
                "batting_runs": bat.get("runs", 0),
                "batting_sr": bat.get("strike_rate", 0),
                "batting_average": bat.get("average", 0),
                "bowling_wickets": bowl.get("wickets", 0),
                "bowling_economy": bowl.get("economy", 0),
                "fielding_dismissals": int(fielding[player]["fielding_dismissals"]),
                "complete_impact_score": round(impact, 2),
            }
        )

    venue_rows = []
    for (venue, match_type), stats in venues.items():
        balls = int(stats["legal_deliveries"])
        venue_rows.append(
            {
                "venue": venue,
                "match_type": match_type,
                "deliveries": int(stats["deliveries"]),
                "legal_deliveries": balls,
                "runs": int(stats["runs"]),
                "wickets": int(stats["wickets"]),
                "runs_per_ball": round(safe_div(stats["runs"], balls), 3),
                "wicket_rate": round(safe_div(stats["wickets"], balls), 4),
                "dot_pct": round(safe_div(stats["dots"] * 100, balls), 2),
                "boundary_pct": round(safe_div(stats["boundaries"] * 100, balls), 2),
            }
        )

    batting_rows.sort(key=lambda row: row["runs"], reverse=True)
    bowling_rows.sort(key=lambda row: row["wickets"], reverse=True)
    matchup_rows.sort(key=lambda row: (row["balls"], row["dismissals"]), reverse=True)
    profile_rows.sort(key=lambda row: row["complete_impact_score"], reverse=True)
    venue_rows.sort(key=lambda row: row["legal_deliveries"], reverse=True)

    write_csv(output_dir / "complete_player_batting.csv", batting_rows, list(batting_rows[0].keys()))
    write_csv(output_dir / "complete_player_bowling.csv", bowling_rows, list(bowling_rows[0].keys()))
    write_csv(output_dir / "complete_matchups.csv", matchup_rows, list(matchup_rows[0].keys()))
    write_csv(output_dir / "complete_player_profiles.csv", profile_rows, list(profile_rows[0].keys()))
    write_csv(output_dir / "complete_venue_profiles.csv", venue_rows, list(venue_rows[0].keys()))

    metadata = {
        "files_processed": len(files),
        "files_skipped": skipped,
        "deliveries_processed": deliveries,
        "legal_deliveries": legal_deliveries,
        "unique_players": len(all_players),
        "unique_matchups": len(matchup_rows),
        "unique_venues": len(venue_rows),
        "match_type_counts": dict(match_type_counts),
        "runtime_seconds": round(time.time() - start, 2),
        "source": "all_json",
        "coverage": "all available match files" if args.max_files == 0 else f"first {args.max_files} files",
    }
    (output_dir / "complete_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
