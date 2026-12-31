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
    customer_followup,
    dataset_followup,
    parse_customer_description,
    profile_dataset,
    route_analysis_request,
    validate_profile,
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
IRANIAN_TELECOM_PROFILE = {
    "call_failures": 2, "complains": False, "subscription_length_months": 24,
    "charge_amount_band": 5, "seconds_of_use": 5500, "call_frequency": 70,
    "sms_frequency": 30, "distinct_called_numbers": 14, "tariff_plan": "contract",
}
BANK_ATTRITION_PROFILE = {
    "card_category": "Blue", "months_on_book": 24, "relationship_count": 4,
    "inactive_months_12m": 2, "contacts_count_12m": 3,
    "transaction_amount_12m": 2400, "transaction_count_12m": 58,
    "amount_change_q4_q1": 0.8, "count_change_q4_q1": 0.75,
    "utilization_ratio": 0.14,
}


def test_registry_lists_all_four_industries_with_truthful_model_status():
    response = client.get("/api/intelligence")
    assert response.status_code == 200
    industries = {item["id"]: item for item in response.json()["industries"]}
    assert set(industries) == {"telecommunications", "banking", "retail", "saas"}
    assert industries["banking"]["model_status"] == "validated_research_model"
    assert industries["saas"]["model_id"] is None
    assert "rights remain unresolved" in industries["telecommunications"]["warnings"][0]
    tasks = {item["id"] for item in industries["banking"]["analysis_tasks"]}
    assert {"term_deposit_adoption", "credit_card_attrition"} <= tasks
    assert {"repeat_purchase_90d", "revenue_forecast_90d"} <= {item["id"] for item in industries["retail"]["analysis_tasks"]}
    assert next(task for task in industries["telecommunications"]["analysis_tasks"] if task["id"] == "iranian_telecom_churn")["dataset_name"] == "UCI Iranian Churn"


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
    assert "real-world, rights-cleared customer-outcome dataset" in result["explanation"]


def test_task_specific_telecom_and_bank_attrition_models_are_real_and_evaluated():
    telecom = analyze_customer("telecommunications", IRANIAN_TELECOM_PROFILE, "iranian_telecom_churn")
    bank = analyze_customer("banking", BANK_ATTRITION_PROFILE, "credit_card_attrition")
    assert telecom["status"] == "scored"
    assert telecom["task"] == "iranian_telecom_churn"
    assert telecom["evaluation_metadata"]["pr_auc"] > telecom["evaluation_metadata"]["positive_rate"]
    assert "dataset id 563" in telecom["dataset_version"]
    assert bank["status"] == "scored"
    assert bank["task"] == "credit_card_attrition"
    assert bank["evaluation_metadata"]["pr_auc"] > bank["evaluation_metadata"]["positive_rate"]
    assert "historical" in bank["probability_semantics"].casefold()
    assert any("original bank" in warning.casefold() for warning in bank["warnings"])


def test_retail_revenue_is_regression_not_probability_or_lifetime_value():
    result = analyze_customer("retail", RETAIL_PROFILE, "revenue_forecast_90d")
    assert result["status"] == "scored"
    assert result["result_kind"] == "regression"
    assert result["probability"] is None
    assert result["prediction_value"] >= 0
    assert result["evaluation_metadata"]["mae"] < result["evaluation_metadata"]["median_baseline_mae"]
    assert "profit" in result["prediction_semantics"]


def test_task_specific_validation_extraction_and_invalid_values_are_scoped():
    parsed = parse_customer_description(
        "telecommunications", "The account had about 10 call failures and a contract tariff.", "iranian_telecom_churn"
    )
    assert parsed["profile"]["call_failures"]["value"] == 10
    assert parsed["profile"]["call_failures"]["status"] == "approximate"
    assert parsed["profile"]["tariff_plan"]["value"] == "contract"
    bank = parse_customer_description("banking", "Card category Blue. Months on book 24.", "credit_card_attrition")
    assert bank["profile"]["card_category"]["value"] == "Blue"
    invalid = validate_profile("banking", {"inactive_months_12m": 14}, "credit_card_attrition")
    assert invalid["fields"][3]["status"] == "invalid"
    assert invalid["data_completeness"] == 0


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


def test_dataset_followup_keeps_context_and_computes_the_lowest_group_from_same_data():
    text = "Plan,Churn,Spend\nA,Yes,10\nA,Yes,12\nA,Yes,13\nB,No,30\nB,No,40\nB,No,42\nC,Yes,50\nC,No,55\nC,No,60\n"
    mapping = {"target": "Churn", "group": "Plan", "target_positive_value": "Yes"}
    result = dataset_followup(
        "retail", text, mapping, "what about the lowest?", history=[
            {"role": "user", "content": "Which groups have the highest churn?"},
            {"role": "assistant", "content": "Computed group rates."},
        ],
    )
    assert result["status"] == "facts_only"
    assert result["contextual_question"] == "Which groups have the lowest positive outcome rate?"
    assert result["facts"]["group_comparison"]["groups"][0]["group"] == "B"
    assert result["history_turns_used"] == 2


def test_customer_followups_explain_noncausal_sensitivities_and_apply_corrections():
    explained = customer_followup("banking", BANK_ATTRITION_PROFILE, "Why is the score different?", "credit_card_attrition")
    assert explained["status"] == "answered"
    assert "approximate Shapley contributions" in explained["message"]
    local = explained["result"]["local_explanation"]
    assert abs(local["base_value"] + sum(item["value"] for item in local["attributions"]) - local["output_value"]) < 1e-9
    assert abs(local["output_value"] - explained["result"]["probability"]) < 1e-9
    noncausal = customer_followup("banking", BANK_ATTRITION_PROFILE, "Does inactivity cause attrition?", "credit_card_attrition")
    assert "does not establish causes" in noncausal["message"]
    correction = customer_followup("banking", BANK_ATTRITION_PROFILE, "Set inactive months to 4", "credit_card_attrition")
    assert correction["status"] == "scenario_updated"
    assert correction["changes"] == [{"key": "inactive_months_12m", "label": "Inactive months in prior 12 months", "previous": 2, "value": 4, "status": "explicit"}]
    assert correction["result"]["status"] == "scored"
    assert "not a causal estimate" in correction["result"]["explanation"]
    missing = customer_followup("banking", {"card_category": "Blue"}, "What information is missing?", "credit_card_attrition")
    assert "Still missing" in missing["message"]


def test_request_routing_preserves_distinct_outcomes_and_asks_when_ambiguous():
    assert route_analysis_request("Bank credit card customer attrition")["candidates"] == [
        {"industry": "banking", "task_id": "credit_card_attrition"}
    ]
    assert route_analysis_request("Retail lifetime value")["message"].endswith("Lifetime value is unavailable.")
    assert route_analysis_request("Bank analysis")["status"] == "clarify"
    assert route_analysis_request("SaaS subscription churn")["candidates"][0]["task_id"] == "subscription_churn"


def test_partial_registered_profile_uses_documented_imputation_for_explanations():
    result = analyze_customer("banking", {"months_on_book": 24, "inactive_months_12m": 2, "contacts_count_12m": 3}, "credit_card_attrition")
    assert result["status"] == "scored"
    assert result["missing_data"]["observed"] == 3
    assert result["local_explanation"]["attributions"]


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


def test_api_routes_selected_tasks_and_followups_without_echoing_customer_ids():
    response = client.post("/api/intelligence", json={
        "action": "predict", "industry": "banking", "task_id": "credit_card_attrition",
        "profile": BANK_ATTRITION_PROFILE,
    })
    assert response.status_code == 200
    assert response.json()["task"] == "credit_card_attrition"
    bad_task = client.post("/api/intelligence", json={
        "action": "predict", "industry": "banking", "task_id": "creditworthiness",
        "profile": {**BANK_ATTRITION_PROFILE, "client-number-secret": "DO_NOT_ECHO"},
    })
    assert bad_task.status_code == 400
    assert "DO_NOT_ECHO" not in bad_task.text


def test_dataset_target_leakage_is_reported():
    text = "Churn,Plan\nYes,A\nNo,B\nYes,A\nNo,B\n"
    result = analyze_dataset("retail", text, {"target": "Churn", "attributes": {"orders_180d": "Churn"}}, "Summarize the dataset")
    assert any("potential target leakage" in caveat for caveat in result["caveats"])


def test_model_artifact_hashes_and_evaluation_versions_are_recorded():
    model_dir = APP_DIR / "models" / "industry"
    for model_id in (
        "banking_term_deposit_adoption", "banking_credit_card_attrition",
        "retail_repeat_purchase_90d", "telecommunications_iranian_churn",
    ):
        metadata = json.loads((model_dir / f"{model_id}.json").read_text(encoding="utf-8"))
        artifact = model_dir / metadata["artifact_file"]
        assert metadata["artifact_sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
        expected_license = "CC0: Public Domain (Kaggle dataset metadata)" if model_id == "banking_credit_card_attrition" else "CC BY 4.0"
        assert metadata["dataset"]["license"] == expected_license
        assert metadata["test_metrics"]["pr_auc"] >= metadata["test_metrics"]["positive_rate"]
        assert metadata["test_metrics"]["calibration_deciles"]
        assert metadata["permutation_importance_on_test"]
    revenue = json.loads((model_dir / "retail_revenue_forecast_90d.json").read_text(encoding="utf-8"))
    artifact = model_dir / revenue["artifact_file"]
    assert revenue["artifact_sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert revenue["test_metrics"]["mae"] < revenue["test_metrics"]["median_baseline_mae"]
    assert revenue["output_kind"] == "regression"
    bank = json.loads((model_dir / "banking_term_deposit_adoption.json").read_text(encoding="utf-8"))
    retail = json.loads((model_dir / "retail_repeat_purchase_90d.json").read_text(encoding="utf-8"))
    assert "duration" not in bank["feature_definitions"]
    assert "product adoption, not customer attrition" in bank["dataset"]["target_definition"]
    assert retail["dataset"]["dimensions"] == {"rows": 541909, "columns": 8}
    assert retail["dataset"]["usable_rows_after_required_field_filter"] == 406829
    assert retail["dataset"]["missingness"]["CustomerID"] == 135080
    assert "not churn or lifetime value" in retail["dataset"]["target_definition"]
