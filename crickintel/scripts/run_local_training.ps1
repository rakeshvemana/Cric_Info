$ErrorActionPreference = "Stop"

$maxFiles = if ($args.Count -ge 1) { $args[0] } else { "0" }
$epochs = if ($args.Count -ge 2) { $args[1] } else { "1" }

$env:PYTHONDONTWRITEBYTECODE = "1"
py -3.11 scripts\train_local_baseline.py --input-dir ..\all_json --output-dir data\processed\local_training --max-files $maxFiles --epochs $epochs
