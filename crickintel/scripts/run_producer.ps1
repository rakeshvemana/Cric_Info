$ErrorActionPreference = "Stop"

$matchFile = if ($args.Count -ge 1) { $args[0] } else { "..\all_json\1000851.json" }
$delay = if ($args.Count -ge 2) { $args[1] } else { "0.5" }
$bootstrap = if ($env:BOOTSTRAP_SERVERS) { $env:BOOTSTRAP_SERVERS } else { "localhost:9092" }

python kafka\producer_live_match.py --match-file $matchFile --topic live-match-events --bootstrap-servers $bootstrap --delay $delay
