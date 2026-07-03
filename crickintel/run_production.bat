@echo off
set PYTHONPATH=.

echo ===================================================
echo   Starting CrickIntel Live Production Environment
echo ===================================================

echo [1/2] Starting the Real-World API Tracker (in a new window)...
start cmd /k "py -3.11 scripts\real_api_tracker.py"

echo [2/2] Launching the Streamlit Dashboard...
py -3.11 -m streamlit run dashboard\app.py
