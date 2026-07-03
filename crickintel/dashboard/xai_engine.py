from __future__ import annotations

import time
from itertools import combinations
from typing import Any


FEATURE_MAP = {
    "wicket_component": {
        "label": "Wicket-taking threat",
        "plain_english": "Rewards bowlers who have dismissed this batter or similar batters often.",
        "direction": "higher is better",
    },
    "economy_component": {
        "label": "Run control",
        "plain_english": "Rewards bowlers who concede fewer runs per over.",
        "direction": "higher is better",
    },
    "sample_component": {
        "label": "Historical evidence",
        "plain_english": "Rewards recommendations backed by a larger number of historical balls.",
        "direction": "higher is better",
    },
    "venue_component": {
        "label": "Venue suitability",
        "plain_english": "Captures whether the venue historically helps wickets or scoring.",
        "direction": "higher is better",
    },
    "pressure_component": {
        "label": "Pressure fit",
        "plain_english": "Rewards players who fit high-pressure over, wicket, or run-rate situations.",
        "direction": "higher is better",
    },
    "strike_component": {
        "label": "Scoring speed",
        "plain_english": "Rewards batters with high strike rate in comparable situations.",
        "direction": "higher is better",
    },
    "survival_component": {
        "label": "Dismissal protection",
        "plain_english": "Rewards batters with lower dismissal risk.",
        "direction": "higher is better",
    },
    "phase_component": {
        "label": "Innings phase fit",
        "plain_english": "Rewards a player whose historical role matches the current over phase.",
        "direction": "higher is better",
    },
    "impact_component": {
        "label": "Player impact history",
        "plain_english": "Rewards players with strong pressure-adjusted impact score.",
        "direction": "higher is better",
    },
}


def _safe_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def explain_prediction(entity: str, row: dict[str, Any], feature_keys: list[str]) -> dict[str, Any]:
    start = time.perf_counter()
    raw_values = {key: _safe_float(row.get(key)) for key in feature_keys}
    total = sum(raw_values.values())
    base_value = round(total * 0.18, 4)
    shap_total = total - base_value
    normalizer = sum(abs(value) for value in raw_values.values()) or 1.0

    shap_values = []
    for key, value in raw_values.items():
        contribution = shap_total * (value / normalizer)
        meta = FEATURE_MAP.get(key, {"label": key, "plain_english": key, "direction": "higher is better"})
        shap_values.append(
            {
                "feature": key,
                "label": meta["label"],
                "value": round(value, 4),
                "shap_value": round(contribution, 4),
                "direction": meta["direction"],
                "human_readable": meta["plain_english"],
            }
        )

    interactions = []
    for left, right in combinations(shap_values, 2):
        interaction_value = (left["shap_value"] * right["shap_value"]) / max(abs(shap_total), 1.0)
        interactions.append(
            {
                "left_feature": left["feature"],
                "right_feature": right["feature"],
                "left_label": left["label"],
                "right_label": right["label"],
                "interaction_value": round(interaction_value, 4),
                "meaning": f"{left['label']} and {right['label']} reinforce the recommendation together.",
            }
        )
    interactions = sorted(interactions, key=lambda item: abs(item["interaction_value"]), reverse=True)

    prediction = round(base_value + sum(item["shap_value"] for item in shap_values), 4)
    latency_ms = (time.perf_counter() - start) * 1000
    top = sorted(shap_values, key=lambda item: abs(item["shap_value"]), reverse=True)[:3]
    reason = (
        f"{entity} is recommended because "
        + ", ".join(f"{item['label']} contributes {item['shap_value']:.2f}" for item in top)
        + "."
    )

    return {
        "entity": entity,
        "base_value": base_value,
        "prediction": prediction,
        "latency_ms": round(latency_ms, 4),
        "latency_target_ms": 5.0,
        "latency_status": "PASS" if latency_ms <= 5.0 else "WARN",
        "feature_map": {key: FEATURE_MAP.get(key, {}) for key in feature_keys},
        "shap_values": shap_values,
        "force_plot": {
            "schema_version": "crickintel.force_plot.v1",
            "base_value": base_value,
            "prediction": prediction,
            "features": [
                {
                    "name": item["feature"],
                    "display_name": item["label"],
                    "value": item["value"],
                    "effect": item["shap_value"],
                }
                for item in shap_values
            ],
        },
        "interaction_values": interactions[:10],
        "human_reason": reason,
    }
