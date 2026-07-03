# CrickIntel: Architecture & Command Cheat Sheet

This document outlines the complete technology stack used in the CrickIntel platform, the underlying Master/Slave architecture of the Big Data tools, and the essential commands used to operate them.

---

## 1. Complete Technology Stack Overview

1. **Hadoop Distributed File System (HDFS)**
   * **Role:** The foundational storage layer. It is used to store the massive historical JSON datasets of cricket matches across multiple nodes, ensuring fault tolerance and high availability.
2. **Apache Spark (PySpark & Structured Streaming)**
   * **Role:** The processing and AI engine. PySpark was used to read data from HDFS, train the machine learning models (Gradient-Boosted Trees), and act as a streaming consumer to process live Kafka events with extremely low latency.
3. **Apache Kafka**
   * **Role:** The real-time message broker. Kafka acts as the pipeline that absorbs massive amounts of live ball-by-ball data and holds it in a queue (`live-match-events`) until Spark is ready to process it.
4. **Python (Streamlit)**
   * **Role:** The presentation layer. Streamlit is used to build the responsive, enterprise-grade dashboard, rendering dynamic Plotly charts and live metrics.
5. **CricAPI (Real-World Integration)**
   * **Role:** The external data source. Used to prove the platform's production readiness by pulling live, real-world stadium data from the internet directly into the Kafka pipeline.

---

## 2. Big Data Node Architecture (Pseudo-Distributed Cluster)

Because this platform was built and executed on a single laptop (using Windows/WSL), it operates as a **"Pseudo-Distributed Cluster."** This means the single physical machine is pretending to be an entire room full of servers by running both the Master software and the Slave software simultaneously in the background.

If asked by a professor how the master/slave architecture works on a local machine, here is the exact breakdown:

### A. Hadoop/HDFS Storage Architecture
* **The Master Node (`NameNode`):** A background Java process that acts as the "librarian." When the massive JSON dataset is uploaded, the NameNode doesn't store the data itself; it remembers exactly where the data blocks are kept.
* **The Slave Node (`DataNode`):** Another background process running on the hard drive. It does the heavy lifting of physically storing the blocks of JSON text.

### B. Apache Spark Architecture (The AI Brain)
* **The Master Node (`Driver`):** Whenever a Python ML script (like `train_local_baseline.py`) is run, that terminal window becomes the Master. It creates the ML model and orchestrates the mathematical tasks.
* **The Slave Nodes (`Executors`):** The Master looks at the laptop's CPU and spawns multiple "Slave" worker threads across the available CPU cores. These slaves grab the JSON data from the Hadoop DataNode, process the Gradient-Boosted Trees math simultaneously in the laptop's RAM, and hand the final Win Probability back to the Master.

### C. Apache Kafka Architecture (The Pipeline)
* **The Master Node (`Zookeeper`):** The supreme master that manages the cluster state and ensures the pipelines don't crash.
* **The Slave Node (`Kafka Broker`):** The service running on port `9092`. It acts as the slave that blindly accepts the live ball-by-ball JSON payloads from the API Tracker and holds them in memory until Spark asks for them.

**Presentation Summary Statement:** 
*"To build this locally, I utilized a pseudo-distributed architecture. My local machine orchestrates the Master nodes (Zookeeper, NameNode, and Spark Driver) while simultaneously running the Slave worker processes (Kafka Brokers, DataNodes, and Spark CPU Executors) to process the streaming data."*

---

## 3. The Essential Commands List

### Hadoop Commands
*These commands are used to manage the HDFS storage and the YARN resource manager.*

```bash
# 1. Start the entire Hadoop Cluster (Master and all Slaves)
start-all.sh

# 2. Check running Java processes (Verify NameNode and DataNodes are up)
jps

# 3. Create a directory in HDFS for the cricket data
hdfs dfs -mkdir -p /crickintel/raw_data

# 4. Upload local JSON files into the HDFS Slave nodes
hdfs dfs -put ./all_json/* /crickintel/raw_data/

# 5. Check the size of the uploaded data on the cluster
hdfs dfs -du -h /crickintel/raw_data

# 6. Stop the Hadoop Cluster
stop-all.sh
```

### Apache Kafka Commands
*These commands are used to start the message broker and manage the data streams.*

```bash
# 1. Start the Zookeeper Master Node (Required for Kafka)
bin/zookeeper-server-start.sh config/zookeeper.properties

# 2. Start the Kafka Broker (The message server)
bin/kafka-server-start.sh config/server.properties

# 3. Create a new Topic for live match streaming
bin/kafka-topics.sh --create --topic live-match-events --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1

# 4. List all active Kafka topics
bin/kafka-topics.sh --list --bootstrap-server localhost:9092

# 5. Open a console consumer to manually read the live stream (Debugging)
bin/kafka-console-consumer.sh --topic live-match-events --from-beginning --bootstrap-server localhost:9092
```

### Apache Spark Commands
*These commands are used to execute the distributed processing tasks.*

```bash
# 1. Start a PySpark interactive shell (with Kafka packages loaded)
pyspark --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0

# 2. Submit the Machine Learning Training Job to the Cluster
spark-submit \
  --master yarn \
  --deploy-mode cluster \
  scripts/train_local_baseline.py

# 3. Submit the Live Streaming Consumer Job
spark-submit \
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0 \
  scripts/realtime_recommendations.py
```
