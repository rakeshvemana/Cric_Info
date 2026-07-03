# Training Results

Generated from the full local dataset in `../all_json`.

## Dataset Scale

- Match JSON files processed: 21,676
- Ball-by-ball delivery rows processed: 11,113,956
- Training rows: 8,879,732
- Test rows: 2,234,224

## Win Prediction Model

- Model: no-dependency hashed logistic regression baseline
- Decision threshold: 0.81
- Test accuracy: 89.68%
- Test log loss: 1.1997
- Test positive label rate: 41.05%
- Average predicted win probability: 36.66%

This baseline is included so results can be produced on the current machine without Spark, pandas, or scikit-learn. The Spark MLlib Random Forest implementation remains available in `spark/ml/train_win_model.py` for the final distributed run.

## Top Bowler Recommendations

| Rank | Bowler | Batter | Venue | Match Type | Wickets | Economy | Score |
|---:|---|---|---|---|---:|---:|---:|
| 1 | SM Boland | CT Bancroft | Western Australia Cricket Association Ground, Perth | MDM | 8 | 2.34 | 146.66 |
| 2 | SM Boland | SM Whiteman | Western Australia Cricket Association Ground, Perth | MDM | 7 | 1.46 | 129.54 |
| 3 | DI Stevens | CDJ Dent | County Ground, Bristol | MDM | 7 | 1.73 | 129.27 |
| 4 | NM Lyon | AD Mathews | Galle International Stadium | Test | 7 | 3.16 | 127.84 |
| 5 | TS Roland-Jones | AZ Lees | Lord's, London | MDM | 6 | 2.48 | 110.52 |

## Top Batter Recommendations

| Rank | Batter | Team | Venue | Match Type | Phase | Strike Rate | Score |
|---:|---|---|---|---|---:|---:|---:|
| 1 | Manan Bashir | Bulgaria | Vassil Levski National Sports Academy, Sofia | T20 | 2 | 353.33 | 323.33 |
| 2 | Hamza Dar | Spain | Mladost Cricket Ground, Zagreb | T20 | 3 | 320.00 | 322.50 |
| 3 | DMW Rawlins | Bermuda | Belgrano Athletic Club Ground, Buenos Aires | T20 | 3 | 314.29 | 305.79 |
| 4 | LA Dunbar | Serbia | National Sports Academy, Sofia | T20 | 3 | 313.16 | 304.96 |
| 5 | Sahil Chauhan | Estonia | Happy Valley Ground | T20 | 1 | 300.00 | 302.50 |

## Top Player Impact Scores

| Rank | Player | Balls | Runs | Strike Rate | Dismissals | Impact Score |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Taranjit Singh | 123 | 247 | 200.81 | 11 | 238.47 |
| 2 | Manan Bashir | 152 | 352 | 231.58 | 10 | 237.42 |
| 3 | CA Barrett | 180 | 118 | 65.56 | 0 | 219.29 |
| 4 | Khalid Ahmadi | 129 | 217 | 168.22 | 11 | 218.72 |
| 5 | Kamran Ahmadzai | 119 | 203 | 170.59 | 7 | 209.71 |

## Generated Artifacts

```text
data/processed/local_training/model.json
data/processed/local_training/metrics.json
data/processed/local_training/results.html
data/processed/local_training/bowler_recommendations.csv
data/processed/local_training/batter_recommendations.csv
data/processed/local_training/player_impact.csv
data/processed/local_training/venue_analytics.csv
data/processed/live_state/latest.json
```

## Complete All-Player Analytics

The complete analytics builder was run across every available JSON match file.

```text
Files processed: 21,676
Files skipped: 0
Deliveries processed: 11,113,956
Legal deliveries: 10,870,267
Unique players: 12,867
Unique batter-vs-bowler matchups: 628,586
Unique venue-format profiles: 1,595
Runtime: 150.21 seconds
```

Generated files:

```text
data/processed/complete_analytics/complete_player_profiles.csv
data/processed/complete_analytics/complete_player_batting.csv
data/processed/complete_analytics/complete_player_bowling.csv
data/processed/complete_analytics/complete_matchups.csv
data/processed/complete_analytics/complete_venue_profiles.csv
data/processed/complete_analytics/complete_metadata.json
```

The dashboard Matchup Explorer now uses `complete_matchups.csv`, so selecting two players means exact historical head-to-head analysis between a batter and bowler, not a sampled recommendation table.
