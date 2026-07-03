#!/usr/bin/env bash
set -euo pipefail

if [ -z "${HADOOP_HOME:-}" ]; then
  echo "HADOOP_HOME is not set. Run source ~/.bashrc first."
  exit 1
fi

cp hadoop/core-site.xml "$HADOOP_HOME/etc/hadoop/core-site.xml"
cp hadoop/hdfs-site.xml "$HADOOP_HOME/etc/hadoop/hdfs-site.xml"
cp hadoop/mapred-site.xml "$HADOOP_HOME/etc/hadoop/mapred-site.xml"
cp hadoop/yarn-site.xml "$HADOOP_HOME/etc/hadoop/yarn-site.xml"

mkdir -p "$HOME/hadoopdata/hdfs/namenode" "$HOME/hadoopdata/hdfs/datanode"

grep -q "JAVA_HOME" "$HADOOP_HOME/etc/hadoop/hadoop-env.sh" || {
  echo "export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}" >> "$HADOOP_HOME/etc/hadoop/hadoop-env.sh"
}

ssh-keygen -t rsa -P "" -f "$HOME/.ssh/id_rsa" || true
cat "$HOME/.ssh/id_rsa.pub" >> "$HOME/.ssh/authorized_keys"
chmod 0600 "$HOME/.ssh/authorized_keys"
sudo service ssh start

hdfs namenode -format -force
start-dfs.sh
jps
