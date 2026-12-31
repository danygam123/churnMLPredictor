from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "vercel-app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ml.monitoring import build_monitoring_report
from ml.preprocessing import INPUT_FEATURES


def _reference() -> pd.DataFrame:
    path = APP_DIR / "public" / "sample_customers.csv"
    if not path.is_file():
        pytest.skip("Historical V2 sample is withdrawn from V4 pending provenance verification.")
    return pd.read_csv(path)


def _scored_rows(frame: pd.DataFrame) -> list[dict]:
    rows = frame[INPUT_FEATURES].copy()
    rows["Churn_Probability"] = [0.1] * len(rows)
    rows["Risk_Category"] = ["Low Risk"] * len(rows)
    return rows.to_dict(orient="records")


def test_monitoring_report_compares_inputs_and_reports_available_labels():
    reference = _reference()
    rows = _scored_rows(reference)
    for row, label in zip(rows, reference["Churn"].tolist()):
        row["Observed_Churn"] = bool(label)
    report = build_monitoring_report(rows, reference, {})
    assert report["portfolio_rows"] == len(reference)
    assert len(report["feature_drift"]) == len(INPUT_FEATURES)
    assert report["labeled_performance"]["available"] is True
    assert report["labeled_performance"]["metrics"]["accuracy"] == pytest.approx(0.7)


def test_monitoring_report_marks_invalid_values_without_mutating_input():
    reference = _reference()
    rows = _scored_rows(reference.iloc[:5])
    rows[0]["Total day minutes"] = "bad"
    rows[1]["Customer service calls"] = 999
    report = build_monitoring_report(rows, reference, {})
    assert report["data_quality"]["invalid_cells"] == 2
    assert report["data_quality"]["invalid_by_feature"]["Total day minutes"] == 1
    assert rows[0]["Total day minutes"] == "bad"


def test_duplicate_count_uses_only_model_inputs_not_row_metadata():
    reference = _reference()
    rows = _scored_rows(reference.iloc[:2])
    rows[1] = dict(rows[0])
    rows[1]["Customer ID"] = "different-id"
    rows[1]["Churn_Probability"] = 0.9
    rows[1]["Risk_Category"] = "High Risk"
    report = build_monitoring_report(rows, reference, {})
    assert report["data_quality"]["duplicate_feature_rows"] == 1


@pytest.mark.parametrize("probability", [float("nan"), float("inf"), -0.01, 1.01])
def test_monitoring_rejects_non_probability_scores(probability):
    reference = _reference()
    rows = _scored_rows(reference.iloc[:2])
    rows[0]["Churn_Probability"] = probability
    with pytest.raises(ValueError, match="probability"):
        build_monitoring_report(rows, reference, {})


def test_monitoring_rejects_non_binary_observed_labels():
    reference = _reference()
    rows = _scored_rows(reference.iloc[:2])
    rows[0]["Observed_Churn"] = "maybe"
    with pytest.raises(ValueError, match="binary"):
        build_monitoring_report(rows, reference, {})


def test_monitoring_report_does_not_claim_performance_without_both_classes():
    reference = _reference()
    rows = _scored_rows(reference.iloc[:4])
    for row in rows:
        row["Observed_Churn"] = False
    report = build_monitoring_report(rows, reference, {})
    assert report["labeled_performance"]["available"] is False
    assert report["labeled_performance"]["labeled_rows"] == 4


def test_monitoring_rejects_incomplete_rows_and_large_portfolios():
    reference = _reference()
    with pytest.raises(ValueError, match="missing model inputs"):
        build_monitoring_report([{"Churn_Probability": 0.1}], reference, {})
    with pytest.raises(ValueError, match="10,000"):
        build_monitoring_report(_scored_rows(reference) * 126, reference, {})


def test_model_registry_alias_rejects_missing_or_unready_versions():
    from ml.model_registry import set_model_alias

    class Client:
        status = "READY"
        alias_set = None
        tags = {"candidate_only": "true"}

        def get_model_version(self, _name, _version):
            if _version == "missing":
                raise LookupError("not found")
            return type("Version", (), {"status": self.status, "tags": self.tags})()

        def set_registered_model_alias(self, name, alias, version):
            self.alias_set = (name, alias, version)

        def set_model_version_tag(self, _name, _version, key, value):
            self.tags[key] = value

    client = Client()
    set_model_alias(2, alias="candidate", client=client)
    assert client.alias_set == ("CRAMChurnModel", "candidate", "2")
    with pytest.raises(ValueError, match="release_approved"):
        set_model_alias(2, client=client)
    from ml.model_registry import approve_model_version
    approve_model_version(2, client=client)
    set_model_alias(2, client=client)
    assert client.alias_set == ("CRAMChurnModel", "champion", "2")
    with pytest.raises(ValueError, match="not registered"):
        set_model_alias("missing", client=client)
    client.status = "PENDING_REGISTRATION"
    with pytest.raises(ValueError, match="not ready"):
        set_model_alias(3, client=client)


def test_mlflow_opt_in_fails_with_actionable_message_when_optional_package_is_missing(monkeypatch):
    import builtins

    from ml.experiment_tracking import log_training_run

    real_import = builtins.__import__

    def import_without_mlflow(name, *args, **kwargs):
        if name == "mlflow" or name.startswith("mlflow."):
            raise ImportError("simulated optional MLflow dependency missing")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_mlflow)

    with pytest.raises(RuntimeError, match="requirements-mlops.txt"):
        log_training_run(
            model=object(),
            metadata={},
            benchmark_results={},
            repository_root=APP_DIR.parent,
        )
