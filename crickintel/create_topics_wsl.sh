#!/bin/bash
export KAFKA_HOME=~/kafka
export PATH=$PATH:$KAFKA_HOME/bin
bash kafka/create_topics.sh
