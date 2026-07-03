from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def iter_deliveries(match_file: Path):
    with match_file.open("r", encoding="utf-8") as handle:
        match = json.load(handle)

    info = match["info"]
    teams = sorted(info.get("teams", []))
    for innings_number, innings in enumerate(match.get("innings", []), start=1):
        batting_team = innings["team"]
        bowling_team = next((team for team in teams if team != batting_team), None)
        for over in innings.get("overs", []):
            for ball_number, delivery in enumerate(over.get("deliveries", []), start=1):
                wicket = (delivery.get("wickets") or [{}])[0]
                yield {
                    "match_id": match_file.stem,
                    "match_date": (info.get("dates") or [None])[0],
                    "venue": info.get("venue"),
                    "city": info.get("city"),
                    "match_type": info.get("match_type"),
                    "innings": innings_number,
                    "over": over["over"],
                    "ball": ball_number,
                    "batting_team": batting_team,
                    "bowling_team": bowling_team,
                    "batter": delivery.get("batter"),
                    "bowler": delivery.get("bowler"),
                    "non_striker": delivery.get("non_striker"),
                    "batter_runs": delivery.get("runs", {}).get("batter", 0),
                    "extras": delivery.get("runs", {}).get("extras", 0),
                    "runs": delivery.get("runs", {}).get("total", 0),
                    "wicket": 1 if delivery.get("wickets") else 0,
                    "player_out": wicket.get("player_out"),
                    "wicket_kind": wicket.get("kind"),
                }


def main() -> None:
    from kafka import KafkaProducer

    parser = argparse.ArgumentParser(description="Replay a historical cricket JSON as Kafka live ball events.")
    parser.add_argument("--match-file", required=True)
    parser.add_argument("--topic", default="live-match-events")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()

    producer = KafkaProducer(
        bootstrap_servers=args.bootstrap_servers,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        key_serializer=lambda value: value.encode("utf-8"),
    )
    for event in iter_deliveries(Path(args.match_file)):
        producer.send(args.topic, key=event["match_id"], value=event)
        print(f"sent {event['match_id']} inn={event['innings']} over={event['over']}.{event['ball']} {event['batter']} vs {event['bowler']}")
        time.sleep(args.delay)
    producer.flush()
    producer.close()


if __name__ == "__main__":
    main()
