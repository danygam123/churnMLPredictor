"""Optional MLflow tracking for reproducible offline training runs.

Uploaded customer datasets are never sent to MLflow. Training records use only
the research dataset fingerprint, configuration, metrics, model and metadata.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

EXPERIMENT_NAME = "cram-v3-churn"
REGISTERED_MODEL_NAME = "CRAMChurnModel"


def log_training_run(
    *,
    model: Any,
    metadata: Dict[str, Any],
    benchmark_results: Dict[str, Dict[str, Any]],
    repository_root: Path,
) -> Dict[str, str]:
    """Log and register one candidate model without promoting it to production."""
    try:
        import mlflow
        import mlflow.sklearn
    except ImportError as error:
        raise RuntimeError(
            "MLflow tracking was requested but is not installed. Install "
            "requirements-mlops.txt and retry."
        ) from error

    default_uri = f"sqlite:///{(repository_root / 'mlflow.db').resolve().as_posix()}"
    tracking_uri = os.environ.get("MLFLOW_TRACKING_URI", default_uri)
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT_NAME)

    champion = str(metadata.get("champion_model_name", "unknown"))
    dataset = metadata.get("dataset", {})
    held_out = metadata.get("held_out_test_metrics", {})
    default_metrics = held_out.get("at_default_0_50", {})
    optimal_metrics = held_out.get("at_optimal_threshold", {})
    params = {
        "model_type": champion,
        "random_state": 42,
        "cv_folds": 5,
        "dataset_rows": int(dataset.get("total_rows", 0)),
        "input_feature_count": int(dataset.get("input_feature_count", 0)),
        "dataset_fingerprint": _dataset_fingerprint(dataset.get("files", {})),
        "optimal_threshold": float(metadata.get("optimal_threshold", 0.5)),
        "decision_threshold": float(metadata.get("default_threshold", 0.5)),
    }
    metrics: Dict[str, float] = {}
    for prefix, values in (("test_050", default_metrics), ("test_optimal", optimal_metrics)):
        for key in ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "brier_score", "business_cost"):
            if values.get(key) is not None:
                metrics[f"{prefix}_{key}"] = float(values[key])
    for model_name, values in benchmark_results.items():
        safe_name = "".join(char.lower() if char.isalnum() else "_" for char in model_name).strip("_")
        for key in ("precision", "recall", "f1", "roc_auc", "pr_auc", "brier_score"):
            if values.get(key) is not None:
                metrics[f"cv_{safe_name}_{key}"] = float(values[key])

    with mlflow.start_run(run_name=champion) as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tags({
            "project": "C.R.A.M.",
            "candidate_only": "true",
            "production_promotion": "manual",
        })
        mlflow.log_dict(metadata, "model_metadata.json")
        model_info = mlflow.sklearn.log_model(
            sk_model=model,
            name="champion_candidate",
            registered_model_name=REGISTERED_MODEL_NAME,
        )
        version = str(getattr(model_info, "registered_model_version", ""))
        if not version:
            # MLflow can finish registration asynchronously; query by run lineage.
            from mlflow.tracking import MlflowClient

            client = MlflowClient()
            versions = client.search_model_versions(f"name='{REGISTERED_MODEL_NAME}'")
            match = next((item for item in versions if item.run_id == run.info.run_id), None)
            version = str(match.version) if match else ""
        if version:
            from mlflow.tracking import MlflowClient

            client = MlflowClient()
            client.set_model_version_tag(REGISTERED_MODEL_NAME, version, "candidate_only", "true")
            client.set_model_version_tag(REGISTERED_MODEL_NAME, version, "validation_status", "held_out_evaluated")
            client.set_registered_model_alias(REGISTERED_MODEL_NAME, "candidate", version)
        return {"run_id": str(run.info.run_id), "registered_version": version}


def _dataset_fingerprint(file_hashes: Dict[str, str]) -> str:
    import hashlib
    import json

    return hashlib.sha256(
        json.dumps(file_hashes, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
