$ErrorActionPreference = "Stop"

$bootstrap = if ($env:BOOTSTRAP_SERVERS) { $env:BOOTSTRAP_SERVERS } else { "localhost:9092" }

kafka-topics.sh --create --if-not-exists --topic live-match-events --bootstrap-server $bootstrap --partitions 3 --replication-factor 1
kafka-topics.sh --create --if-not-exists --topic player-recommendations --bootstrap-server $bootstrap --partitions 3 --replication-factor 1
kafka-topics.sh --create --if-not-exists --topic win-predictions --bootstrap-server $bootstrap --partitions 3 --replication-factor 1
kafka-topics.sh --list --bootstrap-server $bootstrap
