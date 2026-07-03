$ErrorActionPreference = "Stop"

$env:PYTHONPATH = "$PWD;$env:PYTHONPATH"
$rawInput = if ($args.Count -ge 1) { $args[0] } else { "..\all_json\*.json" }
$processedDir = if ($args.Count -ge 2) { $args[1] } else { "data\processed" }

spark-submit spark\batch\flatten_json.py --input $rawInput --output "$processedDir\deliveries"
spark-submit spark\batch\batch_analytics.py --input "$processedDir\deliveries" --output "$processedDir\analytics"
spark-submit spark\batch\feature_engineering.py --input "$processedDir\deliveries" --output "$processedDir\features"
spark-submit spark\ml\train_recommender.py --features "$processedDir\features" --output "$processedDir\recommenders"
spark-submit spark\ml\train_win_model.py --features "$processedDir\features" --model-output models\win_probability_rf
