$ErrorActionPreference = "Stop"

$env:PYTHONPATH = "$PWD;$env:PYTHONPATH"
$bootstrap = if ($env:BOOTSTRAP_SERVERS) { $env:BOOTSTRAP_SERVERS } else { "localhost:9092" }

spark-submit `
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6 `
  spark\streaming\realtime_recommendations.py `
  --bootstrap-servers $bootstrap `
  --topic live-match-events `
  --recommender-tables data\processed\recommenders `
  --win-model models\win_probability_rf `
  --output data\processed\live_state `
  --checkpoint data\processed\checkpoints\realtime
