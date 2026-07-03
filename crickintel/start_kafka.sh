#!/bin/bash
export KAFKA_HOME=~/kafka
export PATH=$PATH:$KAFKA_HOME/bin
UUID=$(kafka-storage.sh random-uuid)
kafka-storage.sh format -t $UUID -c $KAFKA_HOME/config/kraft/server.properties
kafka-server-start.sh -daemon $KAFKA_HOME/config/kraft/server.properties
echo "Kafka started."
