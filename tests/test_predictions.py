"""Unit tests for C.R.A.M. V2 prediction and inference engine."""

import pandas as pd
import pytest
from ml.predict import ChurnPredictor
from legacy_v2 import CHAMPION_AVAILABLE, REASON

pytestmark = pytest.mark.skipif(not CHAMPION_AVAILABLE, reason=REASON)


def test_single_customer_prediction():
    predictor = ChurnPredictor()
    sample_customer = {
        "Account length": 128,
        "International plan": "no",
        "Voice mail plan": "yes",
        "Number vmail messages": 25,
        "Total day minutes": 265.1,
        "Total day calls": 110,
        "Total eve minutes": 197.4,
        "Total eve calls": 99,
        "Total night minutes": 244.7,
        "Total night calls": 91,
        "Total intl minutes": 10.0,
        "Total intl calls": 3,
        "Customer service calls": 1,
    }
    result = predictor.predict_single(sample_customer)
    assert "churn_probability" in result
    assert 0.0 <= result["churn_probability"] <= 1.0
    assert result["risk_category"] in ["High Risk", "Medium Risk", "Low Risk"]
    assert result["prediction"] in ["Likely to churn", "Less likely to churn"]
    assert result["estimated_fields_count"] == 0


def test_sensitivity_counterfactuals_are_vectorized_without_changing_values(monkeypatch):
    from ml.preprocessing import INPUT_FEATURES

    predictor = ChurnPredictor()
    profile = {
        "Account length": 128,
        "International plan": "no",
        "Voice mail plan": "yes",
        "Number vmail messages": 25,
        "Total day minutes": 265.1,
        "Total day calls": 110,
        "Total eve minutes": 197.4,
        "Total eve calls": 99,
        "Total night minutes": 244.7,
        "Total night calls": 91,
        "Total intl minutes": 10.0,
        "Total intl calls": 3,
        "Customer service calls": 1,
    }
    model_predict = predictor.model.predict_proba
    batch_sizes = []

    def counted_predict(values):
        batch_sizes.append(len(values))
        return model_predict(values)

    monkeypatch.setattr(predictor.model, "predict_proba", counted_predict)
    result = predictor.predict_single(profile, threshold=0.5, explain_sensitivities=True)
    assert batch_sizes == [1, len(INPUT_FEATURES)]

    base_probability = model_predict(
        predictor.validator.validate(pd.DataFrame([profile]), remove_duplicates=False).cleaned_df
    )[0, 1]
    expected = []
    for feature in INPUT_FEATURES:
        perturbed = dict(profile)
        perturbed[feature] = predictor.medians[feature]
        cleaned = predictor.validator.validate(
            pd.DataFrame([perturbed]), remove_duplicates=False
        ).cleaned_df
        delta = float(base_probability - model_predict(cleaned)[0, 1])
        expected.append({"name": feature, "delta": delta})
    expected.sort(key=lambda item: abs(item["delta"]), reverse=True)

    actual = result["top_sensitivity_signals"]
    assert [item["feature"] for item in actual] == [item["name"] for item in expected[:5]]
    assert [item["score_delta_vs_typical"] for item in actual] == pytest.approx(
        [item["delta"] for item in expected[:5]]
    )


def test_batch_customer_prediction():
    predictor = ChurnPredictor()
    df = pd.DataFrame([
        {
            "Account length": 50,
            "International plan": "yes",
            "Voice mail plan": "no",
            "Number vmail messages": 0,
            "Total day minutes": 320.0,
            "Total day calls": 100,
            "Total eve minutes": 210.0,
            "Total eve calls": 100,
            "Total night minutes": 180.0,
            "Total night calls": 100,
            "Total intl minutes": 15.0,
            "Total intl calls": 5,
            "Customer service calls": 5,
        },
        {
            "Account length": 150,
            "International plan": "no",
            "Voice mail plan": "yes",
            "Number vmail messages": 30,
            "Total day minutes": 120.0,
            "Total day calls": 80,
            "Total eve minutes": 140.0,
            "Total eve calls": 80,
            "Total night minutes": 150.0,
            "Total night calls": 80,
            "Total intl minutes": 8.0,
            "Total intl calls": 2,
            "Customer service calls": 0,
        },
    ])
    results, warnings = predictor.predict_batch(df)
    assert len(results) == 2
    assert "Churn_Probability" in results.columns
    assert "Risk_Category" in results.columns
    assert "Prediction" in results.columns
    # Row 0 has high usage + 5 customer service calls + international plan, probability should be higher than row 1
    assert results["Churn_Probability"].iloc[0] > results["Churn_Probability"].iloc[1]
