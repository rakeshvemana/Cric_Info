# CrickIntel: Big Data Streaming & Analytics Platform
**Project Overview & Accomplishments**

## 1. The Core Objective
Successfully built an enterprise-grade Big Data analytics and streaming platform that processes live cricket data to provide real-time strategic insights, player match-ups, and live win probabilities. The project transitioned from a static historical dataset into a dynamic, real-time, internet-connected engine.

## 2. Machine Learning & Predictive Analytics
Upgraded from basic heuristic models to a robust machine learning pipeline using **PySpark MLlib**.
* **The Model:** Trained a **Gradient-Boosted Trees Classifier (GBTClassifier)**, an advanced ensemble learning technique highly respected in the industry for structured data.
* **The Function:** The AI dynamically recalculates the "Win Probability" after every single ball based on live metrics like wickets fallen, current run rate, and historical patterns, boasting a high degree of accuracy and low log-loss.

## 3. Big Data Engineering (The Pipeline)
Designed a production-ready streaming architecture capable of handling high-velocity data.
* **The Kafka Engine:** Configured an Apache Kafka pipeline with topics like `live-match-events` to handle incoming ball-by-ball payloads with zero data loss.
* **The Streaming Spark Consumer:** Utilized PySpark Structured Streaming to continuously ingest the Kafka stream, apply the GBT machine learning model in real-time, and calculate advanced situational metrics (e.g., the custom "Pressure Index").

## 4. Real-World API Integration
Proved the system's real-world viability by integrating a live internet data feed.
* **The Tracker:** Built a custom Python service (`real_api_tracker.py`) that securely polls the **CricAPI** servers to find active international matches while managing rate limits.
* **Live Injection:** Extracts real-world match data dynamically injecting it straight into the processing pipeline. This proves the architecture can plug seamlessly into commercial live-sports feeds.

## 5. Enterprise UI Dashboard (Streamlit)
Built a stunning, professional frontend to visualize the data stream.
* **Live Command Center:** A sleek, high-contrast dashboard featuring bouncing line charts and dynamic metrics that auto-refresh every second without requiring the user to reload the page.
* **Simulator Controls:** Built a dedicated "Demo Control" interface that safely simulates any historical match from local JSON files. This guarantees a flawless presentation environment even if the internet API goes down or no matches are playing.
* **One-Click Deployment:** Wrapped the entire complex ecosystem (API Tracker + UI) into a single master batch script (`run_production.bat`), allowing non-technical users to launch the entire platform with one click. 

---
**Summary for Defense:**
This project successfully demonstrates mastery over three major technical pillars: **Data Engineering** (Kafka/Spark pipelines), **Data Science** (GBT Machine Learning Models), and **Software Engineering** (Streamlit UI and external API integration).
