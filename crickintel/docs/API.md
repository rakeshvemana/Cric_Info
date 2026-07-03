# CrickIntel Data Contracts

## Kafka Topic: live-match-events

Value format: JSON.

```json
{
  "match_id": "1000851",
  "match_date": "2016-11-03",
  "venue": "Western Australia Cricket Association Ground",
  "city": "Perth",
  "match_type": "Test",
  "innings": 1,
  "over": 0,
  "ball": 1,
  "batting_team": "South Africa",
  "bowling_team": "Australia",
  "batter": "SC Cook",
  "bowler": "MA Starc",
  "non_striker": "D Elgar",
  "batter_runs": 0,
  "extras": 0,
  "runs": 0,
  "wicket": 0,
  "player_out": null,
  "wicket_kind": null
}
```

## Dashboard State: latest.json

```json
{
  "match_id": "1000851",
  "over": 10,
  "ball": 2,
  "current_batter": "HM Amla",
  "current_bowler": "JR Hazlewood",
  "score": 42,
  "wickets": 2,
  "current_run_rate": 4.2,
  "pressure_index": 10.88,
  "best_bowler": "MA Starc",
  "bowler_confidence": 22.4,
  "best_batter": "AB de Villiers",
  "batter_confidence": 136.5,
  "win_probability": 0.57
}
```
