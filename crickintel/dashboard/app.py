from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.xai_engine import explain_prediction


STATE_DIR = Path("data/processed/live_state")
RESULTS_DIR = Path("data/processed/local_training")
COMPLETE_DIR = Path("data/processed/complete_analytics")


def safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def split_candidates(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def read_json(path: Path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_history() -> pd.DataFrame:
    path = STATE_DIR / "events.jsonl"
    if not path.exists():
        return pd.DataFrame()
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    return pd.DataFrame(rows)


@st.cache_data
def load_tables(results_dir: str, complete_dir: str):
    base = Path(results_dir)
    complete = Path(complete_dir)
    tables = {}
    for name in ["bowler_recommendations", "batter_recommendations", "player_impact", "venue_analytics"]:
        path = base / f"{name}.csv"
        tables[name] = pd.read_csv(path) if path.exists() and path.stat().st_size else pd.DataFrame()
    for name in ["complete_player_profiles", "complete_player_batting", "complete_player_bowling", "complete_matchups", "complete_venue_profiles"]:
        path = complete / f"{name}.csv"
        tables[name] = pd.read_csv(path) if path.exists() and path.stat().st_size else pd.DataFrame()
    metrics = read_json(base / "metrics.json", {})
    model = read_json(base / "model.json", {})
    complete_metadata = read_json(complete / "complete_metadata.json", {})
    return tables, metrics, model, complete_metadata


def phase_for_over(over: int) -> int:
    return 1 if over < 6 else 2 if over < 16 else 3


def recommend_bowler(bowler_df, venue_df, batter, venue, match_type, over, wickets, recent_sr, candidates):
    if bowler_df.empty:
        return pd.DataFrame(), {}
    df = bowler_df.copy()
    if candidates:
        df = df[df["bowler"].isin(candidates)]
    for column, value in [("batter", batter), ("venue", venue), ("match_type", match_type)]:
        if value and column in df:
            exact = df[df[column].astype(str).str.lower() == str(value).lower()]
            if not exact.empty:
                df = exact
    if df.empty:
        df = bowler_df[bowler_df["bowler"].isin(candidates)] if candidates else bowler_df.copy()
    if df.empty:
        return pd.DataFrame(), {}
    venue_rate = 0.0
    if not venue_df.empty and venue:
        venue_rows = venue_df[venue_df["venue"].astype(str).str.lower() == str(venue).lower()]
        if not venue_rows.empty:
            venue_rate = safe_float(venue_rows.iloc[0].get("wicket_rate"))
    pressure = 1.25 if over >= 16 or wickets >= 6 or recent_sr >= 140 else 1.0
    scored = df.copy()
    scored["economy_component"] = (10 - scored["economy"].astype(float)).clip(lower=0) * 6
    scored["wicket_component"] = scored["wickets"].astype(float) * 18
    scored["sample_component"] = scored["balls"].astype(float).clip(upper=120) / 6
    scored["venue_component"] = venue_rate * 250
    scored["pressure_component"] = pressure * 8
    scored["final_score"] = scored[["economy_component", "wicket_component", "sample_component", "venue_component", "pressure_component"]].sum(axis=1).round(2)
    scored = scored.sort_values("final_score", ascending=False)
    return scored.head(12), scored.iloc[0].to_dict()


def recommend_batter(batter_df, impact_df, venue, match_type, team, over, wickets, required_rr, candidates):
    if batter_df.empty:
        return pd.DataFrame(), {}
    phase = phase_for_over(over)
    df = batter_df.copy()
    if candidates:
        df = df[df["batter"].isin(candidates)]
    for column, value in [("batting_team", team), ("venue", venue), ("match_type", match_type)]:
        if value and column in df:
            exact = df[df[column].astype(str).str.lower() == str(value).lower()]
            if not exact.empty:
                df = exact
    phase_rows = df[df["phase"].astype(int) == phase] if "phase" in df else pd.DataFrame()
    if not phase_rows.empty:
        df = phase_rows
    if df.empty:
        df = batter_df[batter_df["batter"].isin(candidates)] if candidates else batter_df.copy()
    if df.empty:
        return pd.DataFrame(), {}
    impact_lookup = impact_df.set_index("player")["impact_score"].to_dict() if not impact_df.empty else {}
    scored = df.copy()
    scored["strike_component"] = scored["strike_rate"].astype(float) * 0.65
    scored["survival_component"] = (20 - scored["dismissals"].astype(float)).clip(lower=0) * 3
    scored["sample_component"] = scored["balls"].astype(float).clip(upper=100) / 5
    scored["phase_component"] = 18 if required_rr >= 9 or wickets >= 5 else 8
    scored["impact_component"] = scored["batter"].map(lambda player: safe_float(impact_lookup.get(player)) * 0.12)
    scored["final_score"] = scored[["strike_component", "survival_component", "sample_component", "phase_component", "impact_component"]].sum(axis=1).round(2)
    scored = scored.sort_values("final_score", ascending=False)
    return scored.head(12), scored.iloc[0].to_dict()


def metric_strip(latest, metrics):
    cols = st.columns(5)
    cols[0].metric("Live Score", f"{latest.get('score', 0)}/{latest.get('wickets', 0)}")
    cols[1].metric("Current RR", latest.get("current_run_rate", 0))
    wp = latest.get("win_probability")
    cols[2].metric("Win Probability", "N/A" if wp is None else f"{wp * 100:.1f}%")
    cols[3].metric("Pressure Index", latest.get("pressure_index", 0))
    cols[4].metric("Projected Score", latest.get("projected_score", "N/A"))
    if metrics:
        cols = st.columns(4)
        cols[0].metric("Files Trained", metrics.get("files_processed", 0))
        cols[1].metric("Deliveries", metrics.get("deliveries_processed", 0))
        cols[2].metric("Model Accuracy", f"{metrics.get('test_accuracy', 0) * 100:.1f}%")
        cols[3].metric("XAI Target", "5 ms")


def force_plot(explanation):
    values = explanation["force_plot"]["features"]
    fig = go.Figure()
    running = explanation["base_value"]
    for item in values:
        fig.add_trace(go.Bar(x=[item["effect"]], y=[item["display_name"]], orientation="h", name=item["display_name"]))
        running += item["effect"]
    fig.update_layout(height=320, barmode="relative", title=f"Force Plot Data: base {explanation['base_value']} -> prediction {explanation['prediction']}")
    return fig


def interactive_recommender(tables, latest):
    st.subheader("Interactive SHAP Recommendation Engine")
    with st.form("strategy_inputs"):
        c = st.columns(4)
        venues = sorted(tables["venue_analytics"]["venue"].dropna().unique().tolist()) if not tables["venue_analytics"].empty else ["Unknown"]
        match_types = sorted(tables["venue_analytics"]["match_type"].dropna().unique().tolist()) if not tables["venue_analytics"].empty else ["T20", "ODI", "Test"]
        venue = c[0].selectbox("Venue", venues)
        match_type = c[1].selectbox("Match Type", match_types)
        over = c[2].number_input("Current Over", 0, 50, int(latest.get("over", 15)))
        wickets = c[3].number_input("Wickets Down", 0, 10, int(latest.get("wickets", 3)))
        c = st.columns(4)
        batter = c[0].text_input("Current Batter", str(latest.get("current_batter", "")))
        team = c[1].text_input("Batting Team")
        recent_sr = c[2].number_input("Recent Strike Rate", 0.0, 300.0, 120.0)
        required_rr = c[3].number_input("Required Run Rate", 0.0, 30.0, 8.0)
        c = st.columns(2)
        bowler_candidates = c[0].text_area("Candidate Bowlers", "SM Boland,NM Lyon,MA Starc,TA Boult")
        batter_candidates = c[1].text_area("Candidate Batters", "Manan Bashir,Taranjit Singh,DMW Rawlins,Hamza Dar")
        submitted = st.form_submit_button("Run Recommendation + SHAP")
    if not submitted:
        return

    bowler_scores, best_bowler = recommend_bowler(tables["bowler_recommendations"], tables["venue_analytics"], batter, venue, match_type, int(over), int(wickets), float(recent_sr), split_candidates(bowler_candidates))
    batter_scores, best_batter = recommend_batter(tables["batter_recommendations"], tables["player_impact"], venue, match_type, team, int(over), int(wickets), float(required_rr), split_candidates(batter_candidates))
    left, right = st.columns(2)
    with left:
        st.markdown("#### Bowler Decision")
        if best_bowler:
            exp = explain_prediction(best_bowler["bowler"], best_bowler, ["wicket_component", "economy_component", "sample_component", "venue_component", "pressure_component"])
            st.metric("Recommended Bowler", best_bowler["bowler"], f"score {best_bowler['final_score']}")
            st.success(exp["human_reason"])
            st.caption(f"Explanation latency: {exp['latency_ms']} ms | target: {exp['latency_target_ms']} ms | {exp['latency_status']}")
            st.dataframe(pd.DataFrame(exp["shap_values"]), width="stretch")
            st.plotly_chart(force_plot(exp), width="stretch")
            st.json(exp["force_plot"], expanded=False)
            st.dataframe(pd.DataFrame(exp["interaction_values"]), width="stretch")
            st.dataframe(bowler_scores[["bowler", "batter", "venue", "wickets", "economy", "balls", "final_score"]], width="stretch")
    with right:
        st.markdown("#### Batter Decision")
        if best_batter:
            exp = explain_prediction(best_batter["batter"], best_batter, ["strike_component", "survival_component", "sample_component", "phase_component", "impact_component"])
            st.metric("Recommended Batter", best_batter["batter"], f"score {best_batter['final_score']}")
            st.success(exp["human_reason"])
            st.caption(f"Explanation latency: {exp['latency_ms']} ms | target: {exp['latency_target_ms']} ms | {exp['latency_status']}")
            st.dataframe(pd.DataFrame(exp["shap_values"]), width="stretch")
            st.plotly_chart(force_plot(exp), width="stretch")
            st.json(exp["force_plot"], expanded=False)
            st.dataframe(pd.DataFrame(exp["interaction_values"]), width="stretch")
            st.dataframe(batter_scores[["batter", "batting_team", "venue", "phase", "strike_rate", "dismissals", "balls", "final_score"]], width="stretch")


def page_live(latest, history, tables, metrics):
    metric_strip(latest, metrics)
    c = st.columns(3)
    c[0].metric("Best Bowler", latest.get("best_bowler", "N/A"), latest.get("bowler_confidence", 0))
    c[1].metric("Best Batter", latest.get("best_batter", "N/A"), latest.get("batter_confidence", 0))
    c[2].metric("Impact Player", latest.get("top_impact_player", "N/A"), latest.get("top_impact_score", 0))
    if not history.empty:
        history = history.copy()
        history["ball_label"] = history["over"].astype(str) + "." + history["ball"].astype(str)
        st.plotly_chart(px.line(history, x="ball_label", y=["score", "pressure_index", "current_run_rate"], title="Momentum"), width="stretch")
        st.plotly_chart(px.area(history, x="ball_label", y="win_probability", title="Win Probability Trend"), width="stretch")
        st.dataframe(history.tail(25), width="stretch")
        
    import time
    time.sleep(1)
    st.rerun()


def page_player(tables):
    st.subheader("Deep Player Analytics")
    profiles = tables.get("complete_player_profiles", pd.DataFrame())
    batting = tables.get("complete_player_batting", pd.DataFrame())
    bowling = tables.get("complete_player_bowling", pd.DataFrame())
    if profiles.empty:
        st.warning("No complete player profile table available.")
        return
    player = st.selectbox("Player", sorted(profiles["player"].dropna().unique().tolist()))
    row = profiles[profiles["player"] == player].iloc[0]
    c = st.columns(5)
    for idx, name in enumerate(["matches", "batting_runs", "batting_sr", "bowling_wickets", "complete_impact_score"]):
        c[idx].metric(name.replace("_", " ").title(), row[name])
    left, right = st.columns(2)
    with left:
        player_bat = batting[batting["player"] == player]
        st.markdown("#### Batting Profile")
        st.dataframe(player_bat, width="stretch")
    with right:
        player_bowl = bowling[bowling["player"] == player]
        st.markdown("#### Bowling Profile")
        st.dataframe(player_bowl, width="stretch")
    st.plotly_chart(px.scatter(profiles.head(500), x="batting_sr", y="complete_impact_score", size="matches", hover_name="player", title="All-Player Impact Map"), width="stretch")
    st.dataframe(profiles.head(150), width="stretch")


def page_simulator(latest):
    st.subheader("Match Simulator")
    c = st.columns(4)
    score = c[0].number_input("Score", 0, 500, int(latest.get("score", 120)))
    wickets = c[1].number_input("Wickets", 0, 10, int(latest.get("wickets", 4)))
    overs = c[2].number_input("Overs", 0.0, 50.0, float(latest.get("over", 20)))
    target = c[3].number_input("Target", 0, 500, 180)
    balls = max(overs * 6, 1)
    rr = score * 6 / balls
    required = max(target - score, 0)
    balls_left = max(300 - balls, 1)
    rrr = required * 6 / balls_left
    pressure = wickets * 8 + overs * 0.8 + rrr * 1.2 - rr * 0.6
    win = max(min(0.5 + (rr - rrr) / 12 - wickets * 0.035, 0.97), 0.03)
    c = st.columns(4)
    c[0].metric("Run Rate", f"{rr:.2f}")
    c[1].metric("Required RR", f"{rrr:.2f}")
    c[2].metric("Pressure", f"{pressure:.2f}")
    c[3].metric("Win Probability", f"{win * 100:.1f}%")


def page_strategy(tables, latest):
    interactive_recommender(tables, latest)


def page_global(tables):
    st.subheader("Global Analytics")
    venues = tables["venue_analytics"]
    if not venues.empty:
        st.plotly_chart(px.scatter(venues.head(500), x="avg_runs_per_ball", y="wicket_rate", size="balls", color="match_type", hover_name="venue", title="Venue Scoring vs Wicket Profile"), width="stretch")
        st.dataframe(venues.head(100), width="stretch")


def page_matchup(tables, latest):
    st.subheader("Matchup Explorer")
    matchups = tables.get("complete_matchups", pd.DataFrame())
    if matchups.empty:
        st.warning("Complete matchup matrix not found. Run `py -3.11 scripts\\build_complete_player_matchups.py`.")
        return
    c = st.columns(2)
    batter = c[0].selectbox("Batter", sorted(matchups["batter"].dropna().unique().tolist()), index=0)
    bowler_options = sorted(matchups[matchups["batter"] == batter]["bowler"].dropna().unique().tolist())
    bowler = c[1].selectbox("Bowler", bowler_options if bowler_options else sorted(matchups["bowler"].dropna().unique().tolist()), index=0)
    row_df = matchups[(matchups["batter"] == batter) & (matchups["bowler"] == bowler)]
    if row_df.empty:
        st.warning("No direct head-to-head balls found for this pair.")
    else:
        row = row_df.iloc[0].to_dict()
        c = st.columns(6)
        c[0].metric("Balls", int(row["balls"]))
        c[1].metric("Runs", int(row["runs"]))
        c[2].metric("Dismissals", int(row["dismissals"]))
        c[3].metric("Runs / Ball", row["runs_per_ball"])
        c[4].metric("Dismissal Prob", f"{safe_float(row['dismissal_probability']) * 100:.2f}%")
        c[5].metric("Dot %", f"{row['dot_pct']}%")
        explain_row = {
            "wicket_component": safe_float(row["dismissals"]) * 18,
            "economy_component": max(0, 1.2 - safe_float(row["runs_per_ball"])) * 40,
            "sample_component": min(safe_float(row["balls"]), 120) / 6,
            "venue_component": 0,
            "pressure_component": safe_float(row["dot_pct"]) / 5,
        }
        exp = explain_prediction(f"{bowler} vs {batter}", explain_row, ["wicket_component", "economy_component", "sample_component", "venue_component", "pressure_component"])
        st.success(exp["human_reason"])
        st.caption(f"SHAP latency: {exp['latency_ms']} ms | 5ms target: {exp['latency_status']}")
        st.plotly_chart(force_plot(exp), width="stretch")
        st.dataframe(pd.DataFrame(exp["shap_values"]), width="stretch")
        st.dataframe(pd.DataFrame(exp["interaction_values"]), width="stretch")
        phase_df = pd.DataFrame(
            [
                {"phase": "Powerplay", "runs_per_ball": row["powerplay_rpb"]},
                {"phase": "Middle", "runs_per_ball": row["middle_rpb"]},
                {"phase": "Death", "runs_per_ball": row["death_rpb"]},
            ]
        )
        st.plotly_chart(px.bar(phase_df, x="phase", y="runs_per_ball", title="Phase-Specific Matchup Scoring"), width="stretch")
    st.markdown("#### Top Matchups By Historical Balls")
    st.dataframe(matchups.head(100), width="stretch")


def page_records(tables, history):
    st.subheader("Records & History")
    tabs = st.tabs(["Impact Records", "Bowler Records", "Batter Records", "Live History"])
    with tabs[0]:
        st.dataframe(tables.get("complete_player_profiles", tables["player_impact"]).head(100), width="stretch")
    with tabs[1]:
        st.dataframe(tables["bowler_recommendations"].head(100), width="stretch")
    with tabs[2]:
        st.dataframe(tables["batter_recommendations"].head(100), width="stretch")
    with tabs[3]:
        st.dataframe(history.tail(200), width="stretch")


def page_demo(latest, metrics):
    st.subheader("Kafka Stream Simulator Control")
    st.markdown("Use this to simulate a live Kafka stream without needing the full Linux infrastructure running.")
    
    match_files = list(Path("../all_json").glob("*.json"))
    options = [f.name for f in match_files] if match_files else ["1000851.json"]
    
    selected = st.selectbox("Select Match to Simulate", options)
    
    if st.button("▶️ Start Live Stream"):
        import subprocess
        import sys
        match_path = f"../all_json/{selected}"
        # Start the continuous stream in the background
        subprocess.Popen([sys.executable, "scripts/seed_dashboard_state.py", "--match-file", match_path, "--continuous", "--output", "data/processed/live_state", "--results-dir", "data/processed/local_training"])
        st.success(f"Successfully started live streaming for {selected}! Go to the Live Command Center to see it updating.")
        
    if st.button("⏹️ Stop All Streams"):
        import os
        import psutil
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['cmdline'] and 'seed_dashboard_state.py' in proc.info['cmdline']:
                    proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        st.info("Stopped all background streaming processes.")

    st.markdown("---")
    st.markdown("#### Latest Output Payload (Kafka Format)")
    st.json(latest, expanded=True)


st.set_page_config(
    page_title="CrickIntel - Cricket Intelligence Platform",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
/* Minimal, professional styling */
div[data-testid="stMetricValue"] {
    font-size: 1.8rem !important;
    font-weight: 700 !important;
    color: #00E5FF !important;
}
div[data-testid="stMetricLabel"] {
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-size: 0.8rem !important;
    color: #8B949E !important;
}
hr {
    margin-top: 1rem;
    margin-bottom: 1rem;
    border-color: #30363D;
}
.stDataFrame {
    border: 1px solid #30363D;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

latest = read_json(STATE_DIR / "latest.json", {})
history = read_history()
tables, metrics, model, complete_metadata = load_tables(str(RESULTS_DIR), str(COMPLETE_DIR))

if not latest:
    st.error("No live state found!")
    st.info("Run the demo seed script first: py -3.11 scripts\\seed_dashboard_state.py")
    st.stop()

# Professional sidebar
with st.sidebar:
    st.title("CrickIntel")

pages = {
    "Live Command Center": lambda: page_live(latest, history, tables, metrics),
    "Deep Player Analytics": lambda: page_player(tables),
    "Match Simulator": lambda: page_simulator(latest),
    "Strategy Workshop": lambda: page_strategy(tables, latest),
    "Global Analytics": lambda: page_global(tables),
    "Matchup Explorer": lambda: page_matchup(tables, latest),
    "Records & History": lambda: page_records(tables, history),
    "Demo Control": lambda: page_demo(latest, metrics),
}

choice = st.sidebar.radio("Select Page", list(pages.keys()))
pages[choice]()
