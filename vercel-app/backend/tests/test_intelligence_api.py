from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

APP_DIR = Path(__file__).resolve().parents[2]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.main import app
from ml.industry_intelligence import (
    analyze_customer,
    analyze_dataset,
    parse_customer_description,
    profile_dataset,
)

client = TestClient(app)

BANK_PROFILE = {
    "contact": "cellular",
    "month": "may",
    "day": 15,
    "campaign": 2,
    "pdays": -1,
    "previous": 0,
    "poutcome": "unknown",
}
RETAIL_PROFILE = {
    "recency_days": 30,
    "orders_180d": 4,
    "spend_180d": 190.50,
    "units_180d": 12,
    "avg_order_value_180d": 47.63,
    "distinct_products_180d": 8,
    "returns_180d": 0,
    "tenure_days": 230,
}
TELECOM_PROFILE = {
    "Account length": 180,
    "International plan": False,
    "Voice mail plan": True,
    "Number vmail messages": 10,
    "Total day minutes": 120,
    "Total day calls": 90,
    "Total eve minutes": 100,
    "Total eve calls": 75,
    "Total night minutes": 140,
    "Total night calls": 80,
    "Total intl minutes": 4,
    "Total intl calls": 2,
    "Customer service calls": 1,
}


def test_registry_lists_all_four_industries_with_truthful_model_status():
    response = client.get("/api/intelligence")
    assert response.status_code == 200
    industries = {item["id"]: item for item in response.json()["industries"]}
    assert set(industries) == {"telecommunications", "banking", "retail", "saas"}
    assert industries["banking"]["model_status"] == "validated_research_model"
    assert industries["saas"]["model_id"] is None
    assert "rights remain unresolved" in industries["telecommunications"]["warnings"][0]


def test_bank_model_returns_probability_and_actual_evaluation_metadata():
    result = analyze_customer("banking", BANK_PROFILE)
    assert result["status"] == "scored"
    assert 0 <= result["probability"] <= 1
    assert result["task"] == "term_deposit_adoption"
    assert result["risk_category"] is None
    assert result["evaluation_metadata"]["pr_auc"] > result["evaluation_metadata"]["positive_rate"]
    assert result["model_version"] == "1.0.0"
    assert result["feature_contributions"]
    assert "not a credit" in result["warnings"][0]


def test_retail_model_has_repeat_purchase_target_and_no_clv_claim():
    result = analyze_customer("retail", RETAIL_PROFILE)
    assert result["status"] == "scored"
    assert result["task"] == "repeat_purchase_90d"
    assert result["probability_semantics"].startswith("Model probability")
    assert "not lifetime value" in result["warnings"][0]
    assert result["recommendations"][0]["basis"]


def test_telecom_uses_preserved_champion_without_retraining():
    result = analyze_customer("telecommunications", TELECOM_PROFILE)
    assert result["status"] == "scored"
    assert result["task"] == "customer_churn"
    assert 0 <= result["probability"] <= 1
    assert any("rights remain unresolved" in warning for warning in result["warnings"])


def test_saas_profile_is_supported_but_scoring_is_explicitly_unavailable():
    result = analyze_customer("saas", {
        "subscription_tenure_months": 12,
        "plan": "growth",
        "monthly_recurring_revenue": 199,
    })
    assert result["status"] == "unavailable"
    assert result["probability"] is None
    assert result["model_version"] is None
    assert "real-world, rights-cleared dataset" in result["explanation"]


def test_insufficient_information_and_invalid_values_do_not_get_scored():
    insufficient = analyze_customer("banking", {"campaign": 2})
    assert insufficient["status"] == "insufficient_information"
    assert insufficient["probability"] is None
    invalid = analyze_customer("banking", {"campaign": 200})
    assert invalid["status"] == "needs_correction"
    assert invalid["probability"] is None


def test_natural_language_extracts_approximate_values_and_flags_range_issue():
    parsed = parse_customer_description(
        "telecommunications",
        "Jacob has been with us for about two years and contacts customer support approximately 15 times a month.",
    )
    values = parsed["profile"]
    assert values["Account length"]["value"] is None
    assert values["Account length"]["status"] == "invalid"
    assert values["Customer service calls"]["value"] == 15
    assert values["Customer service calls"]["status"] == "approximate"
    assert parsed["clarifying_questions"]


def test_natural_language_flags_contradictory_binary_attributes():
    parsed = parse_customer_description(
        "telecommunications",
        "The customer has an international plan but no international plan.",
    )
    assert parsed["profile"]["International plan"]["status"] == "contradictory"
    result = analyze_customer("telecommunications", parsed["profile"])
    assert result["status"] == "needs_correction"


def test_unknown_fields_are_rejected_without_echoing_sensitive_values():
    response = client.post("/api/intelligence", json={
        "action": "predict",
        "industry": "banking",
        "profile": {**BANK_PROFILE, "private_customer_number": "sensitive-123"},
    })
    assert response.status_code == 400
    assert "sensitive-123" not in response.text


def test_csv_profile_reports_types_missingness_and_identifier_warning_without_values():
    text = "CustomerID,Plan,Churn,Spend\nA-100,Monthly,Yes,10\nA-101,Annual,No,\nA-102,Monthly,Yes,20\n"
    result = profile_dataset("retail", text)
    assert result["rows"] == 3
    assert result["missing_cells"] == 1
    assert "Churn" in result["target_candidates"]
    assert result["dataset_fingerprint"] == hashlib.sha256(text.encode()).hexdigest()
    assert "A-100" not in json.dumps(result)


def test_dataset_tool_computes_group_rates_and_actual_chart_data():
    text = "CustomerID,Plan,Churn,Spend\nA-100,Monthly,Yes,10\nA-101,Annual,No,\nA-102,Monthly,Yes,20\nA-103,Annual,No,30\nA-104,Monthly,Yes,40\nA-105,Annual,No,50\n"
    result = analyze_dataset(
        "retail",
        text,
        {"target": "Churn", "group": "Plan", "target_positive_value": "Yes", "attributes": {"spend_180d": "Spend"}},
        "Which groups have the highest churn?",
    )
    assert result["status"] == "facts_only"
    assert result["function"] == "compare_target_rate_by_group"
    groups = result["facts"]["group_comparison"]["groups"]
    assert groups[0] == {"group": "Monthly", "customers": 3, "positive_rate": 1.0}
    assert result["chart"]["bars"][0]["value"] == 1.0
    assert result["facts"]["industry_mapping_quality"][0]["invalid"] == 0


def test_dataset_associations_and_distribution_are_computed():
    text = "Plan,Churn,Spend\nA,Yes,10\nA,Yes,12\nB,No,30\nB,No,40\n"
    associated = analyze_dataset("retail", text, {"target": "Churn", "target_positive_value": "Yes"}, "Which features are associated with churn?")
    assert associated["function"] == "feature_association"
    assert associated["facts"]["associations"]
    distribution = analyze_dataset("retail", text, {}, "Show the distribution of Spend")
    assert distribution["chart"]["type"] == "histogram"
    assert sum(item["count"] for item in distribution["chart"]["bins"]) == 4


def test_dataset_rejects_duplicate_columns_unmapped_targets_and_unsafe_sizes():
    response = client.post("/api/intelligence", json={"action": "dataset_profile", "industry": "retail", "csv": "A,A\n1,2\n"})
    assert response.status_code == 400
    unmapped = client.post("/api/intelligence", json={
        "action": "dataset_query", "industry": "retail", "csv": "Plan,Churn\nA,Yes\nB,No\n",
        "mapping": {}, "question": "Compare churn by plan",
    })
    assert unmapped.status_code == 200
    assert unmapped.json()["status"] == "cannot_answer"
    too_large = "A\n" + ("x" * 3_800_001)
    large = client.post("/api/intelligence", json={"action": "dataset_profile", "industry": "retail", "csv": too_large})
    assert large.status_code in {400, 413}


def test_dataset_target_leakage_is_reported():
    text = "Churn,Plan\nYes,A\nNo,B\nYes,A\nNo,B\n"
    result = analyze_dataset("retail", text, {"target": "Churn", "attributes": {"orders_180d": "Churn"}}, "Summarize the dataset")
    assert any("potential target leakage" in caveat for caveat in result["caveats"])


def test_model_artifact_hashes_and_evaluation_versions_are_recorded():
    model_dir = APP_DIR / "models" / "industry"
    for model_id in ("banking_term_deposit_adoption", "retail_repeat_purchase_90d"):
        metadata = json.loads((model_dir / f"{model_id}.json").read_text(encoding="utf-8"))
        artifact = model_dir / metadata["artifact_file"]
        assert metadata["artifact_sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
        assert metadata["dataset"]["license"] == "CC BY 4.0"
        assert metadata["test_metrics"]["pr_auc"] >= metadata["test_metrics"]["positive_rate"]
        assert metadata["test_metrics"]["calibration_deciles"]
        assert metadata["permutation_importance_on_test"]
    bank = json.loads((model_dir / "banking_term_deposit_adoption.json").read_text(encoding="utf-8"))
    retail = json.loads((model_dir / "retail_repeat_purchase_90d.json").read_text(encoding="utf-8"))
    assert "duration" not in bank["feature_definitions"]
    assert "product adoption, not customer attrition" in bank["dataset"]["target_definition"]
    assert retail["dataset"]["dimensions"] == {"rows": 541909, "columns": 8}
    assert retail["dataset"]["usable_rows_after_required_field_filter"] == 406829
    assert retail["dataset"]["missingness"]["CustomerID"] == 135080
    assert "not churn or lifetime value" in retail["dataset"]["target_definition"]
