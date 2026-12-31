from pathlib import Path
import sys

import pytest

APP_DIR = Path(__file__).resolve().parents[2]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ml.industry_intelligence import analyze_dataset, handle_intelligence, predict_dataset, profile_dataset


@pytest.mark.parametrize(("industry", "task", "filename", "target", "kind"), [
    ("telecommunications", "iranian_telecom_churn", "telecom.csv", "churn", "probability"),
    ("banking", "term_deposit_adoption", "banking.csv", "y", "probability"),
    ("retail", "repeat_purchase_90d", "retail.csv", "repeat_purchase_next_90d", "probability"),
    ("retail", "revenue_forecast_90d", "retail.csv", "revenue_next_90d_gbp", "regression"),
])
def test_documented_samples_map_and_score(industry, task, filename, target, kind):
    csv = (APP_DIR / "public" / "samples" / filename).read_text(encoding="utf-8")
    profile = profile_dataset(industry, csv, task)
    mapping = {"target": target, "attributes": profile["suggested_mapping"]}
    scored = predict_dataset(industry, csv, mapping, task)
    assert len(scored["rows"]) == 100
    assert scored["skipped"] == 0
    first = scored["rows"][0]
    individual = handle_intelligence({"action": "predict", "industry": industry, "task_id": task, "profile": first["profile"]})
    assert individual["status"] == "scored"
    assert individual["result_kind"] == kind
    value = individual["prediction_value"] if kind == "regression" else individual["probability"]
    assert first["value"] == pytest.approx(value)
    local = individual["local_explanation"]
    assert local["base_value"] + sum(a["value"] for a in local["attributions"]) == pytest.approx(local["output_value"])


def test_prediction_requires_a_compatible_task_and_distinct_mapping():
    with pytest.raises(ValueError, match="historical task"):
        predict_dataset("banking", "a,b,c\n1,2,3\n", {}, "credit_card_attrition")
    with pytest.raises(ValueError, match="distinct"):
        predict_dataset("retail", "a,b,c\n1,2,3\n",
                        {"target": "a", "attributes": {"recency_days": "a", "orders_180d": "b", "spend_180d": "c"}},
                        "repeat_purchase_90d")


def test_revenue_queries_use_numeric_units():
    csv = "segment,revenue,orders\nA,10,1\nA,30,3\nB,50,5\n"
    mapping = {"target": "revenue", "group": "segment"}
    result = analyze_dataset("retail", csv, mapping, "Compare mean revenue across segments", "revenue_forecast_90d")
    assert result["facts"]["observed_revenue"]["mean"] == pytest.approx(30)
    assert result["chart"]["type"] == "group_mean_bar"
    correlated = analyze_dataset("retail", csv, mapping, "Show correlation with revenue", "revenue_forecast_90d")
    assert correlated["facts"]["numeric_correlations"][0]["value"] == pytest.approx(1)
