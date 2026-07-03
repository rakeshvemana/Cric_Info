#!/usr/bin/env bash
set -euo pipefail

BOOTSTRAP_SERVERS="${BOOTSTRAP_SERVERS:-localhost:9092}"

kafka-topics.sh --create --if-not-exists --topic live-match-events --bootstrap-server "$BOOTSTRAP_SERVERS" --partitions 3 --replication-factor 1
kafka-topics.sh --create --if-not-exists --topic player-recommendations --bootstrap-server "$BOOTSTRAP_SERVERS" --partitions 3 --replication-factor 1
kafka-topics.sh --create --if-not-exists --topic win-predictions --bootstrap-server "$BOOTSTRAP_SERVERS" --partitions 3 --replication-factor 1
kafka-topics.sh --list --bootstrap-server "$BOOTSTRAP_SERVERS"
