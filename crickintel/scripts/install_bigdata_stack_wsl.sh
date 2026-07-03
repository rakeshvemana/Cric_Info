#!/usr/bin/env bash
set -euo pipefail

HADOOP_VERSION="${HADOOP_VERSION:-3.3.6}"
SPARK_VERSION="${SPARK_VERSION:-3.5.6}"
KAFKA_VERSION="${KAFKA_VERSION:-3.7.0}"
KAFKA_SCALA_VERSION="${KAFKA_SCALA_VERSION:-2.13}"

sudo apt update
sudo apt install -y wget curl tar unzip git python3 python3-pip python3-venv openssh-server openjdk-17-jdk

cd "$HOME"

if [ ! -d "$HOME/hadoop" ]; then
  wget "https://downloads.apache.org/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz"
  tar -xzf "hadoop-${HADOOP_VERSION}.tar.gz"
  mv "hadoop-${HADOOP_VERSION}" hadoop
fi

if [ ! -d "$HOME/spark" ]; then
  wget "https://downloads.apache.org/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop3.tgz"
  tar -xzf "spark-${SPARK_VERSION}-bin-hadoop3.tgz"
  mv "spark-${SPARK_VERSION}-bin-hadoop3" spark
fi

if [ ! -d "$HOME/kafka" ]; then
  wget "https://downloads.apache.org/kafka/${KAFKA_VERSION}/kafka_${KAFKA_SCALA_VERSION}-${KAFKA_VERSION}.tgz"
  tar -xzf "kafka_${KAFKA_SCALA_VERSION}-${KAFKA_VERSION}.tgz"
  mv "kafka_${KAFKA_SCALA_VERSION}-${KAFKA_VERSION}" kafka
fi

ENV_BLOCK='
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export HADOOP_HOME=$HOME/hadoop
export HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
export SPARK_HOME=$HOME/spark
export KAFKA_HOME=$HOME/kafka
export PYSPARK_PYTHON=python3
export PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$SPARK_HOME/bin:$SPARK_HOME/sbin:$KAFKA_HOME/bin
'

if ! grep -q "CRICKINTEL BIG DATA ENV" "$HOME/.bashrc"; then
  {
    echo "# CRICKINTEL BIG DATA ENV"
    echo "$ENV_BLOCK"
  } >> "$HOME/.bashrc"
fi

echo "Installed/verified Hadoop, Spark, Kafka, Java, and Python tooling."
echo "Run: source ~/.bashrc"
