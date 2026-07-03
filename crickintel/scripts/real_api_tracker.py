import time
import requests
import json
from pathlib import Path

API_KEYS = [
    "b1d9c2f9-8e09-4987-92db-9b774d39f230",  # Primary Key
    "f2a28b9f-3c62-4f96-8b64-6954b8bf7e90"   # Backup Key
]

def get_live_match():
    for key in API_KEYS:
        url = f"https://api.cricapi.com/v1/currentMatches?apikey={key}&offset=0"
        try:
            r = requests.get(url).json()
            if r.get("status") != "success":
                continue # Try the next key if limit exceeded or failed
                
            for m in r.get("data", []):
                if m.get("matchStarted") and not m.get("matchEnded") and m.get("score"):
                    return m, key
            return None, key # Successfully fetched, but no active match
        except Exception:
            continue # Try next key on network error
            
    return None, None # All keys failed

def main():
    print("Starting REAL-WORLD API Tracker...")
    output_dir = Path("data/processed/live_state")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    hits = 0
    # Clear history to start fresh
    (output_dir / "events.jsonl").write_text("", encoding="utf-8")
    
    while True:
        match, used_key = get_live_match()
        hits += 1
        if not match:
            print(f"[{hits}] No active matches right now (or all API limits reached). Waiting 60s...")
            time.sleep(60)
            continue
            
        score_data = match["score"][-1]
        runs = score_data.get("r", 0)
        wickets = score_data.get("w", 0)
        overs = score_data.get("o", 0.0)
        
        balls = int(overs) * 6 + int(round((overs - int(overs)) * 10))
        balls = max(balls, 1)
        crr = round(runs * 6 / balls, 2)
        pressure = round((wickets * 8) + ((balls / 6) * 0.8) - (crr * 0.6), 2)
        proj = round(crr * 20, 0) if "t20" in match.get("matchType", "").lower() else round(crr * 50, 0)
        win = min(max(0.5 + ((crr - 5.5) / 20) - (wickets * 0.035), 0.03), 0.97)
        
        latest_event = {
            "match_id": match["id"],
            "match_name": match["name"],
            "over": int(overs),
            "ball": int(round((overs - int(overs)) * 10)),
            "score": runs,
            "wickets": wickets,
            "current_run_rate": crr,
            "pressure_index": pressure,
            "projected_score": proj,
            "win_probability": round(win, 4),
            "current_batter": "API Live Batter",
            "current_bowler": "API Live Bowler",
            "best_bowler": "Waiting for Model",
            "best_batter": "Waiting for Model",
            "top_impact_player": match["teams"][0] if match.get("teams") else "Unknown",
        }
        
        (output_dir / "latest.json").write_text(json.dumps(latest_event, indent=2), encoding="utf-8")
        with (output_dir / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(latest_event) + "\n")
            
        print(f"[{hits}] Updated UI with real API data for: {match['name']} ({runs}/{wickets} at {overs} overs)")
        
        # Stop if we hit the limit for both keys to save the free tier
        if hits >= 190:
            print("Approaching daily free tier limit for ALL keys. Stopping tracker.")
            break
            
        time.sleep(60) # Sleep 60 seconds so we don't exhaust the 100 hit limit

if __name__ == "__main__":
    main()
