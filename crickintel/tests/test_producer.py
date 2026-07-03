from pathlib import Path

from kafka.producer_live_match import iter_deliveries


def test_iter_deliveries_reads_sample_match():
    match_file = Path(__file__).resolve().parents[2] / "all_json" / "1000851.json"
    first = next(iter_deliveries(match_file))

    assert first["match_id"] == "1000851"
    assert first["innings"] == 1
    assert first["over"] == 0
    assert first["ball"] == 1
    assert first["batter"]
    assert first["bowler"]
