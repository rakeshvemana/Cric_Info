$ErrorActionPreference = "Stop"

$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD;$env:PYTHONPATH"
py -3.11 scripts\seed_dashboard_state.py --match-file ..\all_json\1000851.json --balls 300 --output data\processed\live_state --results-dir data\processed\local_training
py -3.11 -m streamlit run dashboard\app.py --server.port 8501
