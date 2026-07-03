# Setup Guide

## Windows Recommendation

Use WSL2 Ubuntu for Hadoop, Spark, and Kafka.

```powershell
wsl --install -d Ubuntu
wsl --set-default-version 2
wsl -l -v
```

## One-Shot WSL Install

From Ubuntu, inside the `crickintel` directory:

```bash
bash scripts/install_bigdata_stack_wsl.sh
source ~/.bashrc
```

## Configure Hadoop

```bash
bash scripts/configure_hadoop_wsl.sh
```

Expected `jps` output includes:

```text
NameNode
DataNode
SecondaryNameNode
```

## Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Verify

```bash
java -version
hadoop version
spark-submit --version
kafka-topics.sh --version
python -c "import pyspark, pandas, streamlit; print('ok')"
```

## Local UI Demo Without Spark/Kafka

```bash
bash scripts/run_local_dashboard_demo.sh
```

This seeds `data/processed/live_state` from one real JSON match and starts the dashboard.
