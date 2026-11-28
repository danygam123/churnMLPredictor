"""Dataset-level quality, drift, and labeled-outcome monitoring.

Monitoring is computed for the portfolio supplied with each request. Uploaded
rows and identifiers are not retained. The bundled 80-row research sample is
the comparison reference; it is not a production population baseline.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ml.evaluate import compute_metrics
from ml.preprocessing import CATEGORICAL_INPUTS, INPUT_FEATURES, CustomerDataValidator
from ml.risk_intelligence import RISK_LABELS, RiskThresholds, classify_risk

PSI_WATCH = 0.10
PSI_ALERT = 0.25
_EPSILON = 1e-6


def _psi(reference: np.ndarray, current: np.ndarray, categorical: bool) -> float:
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    ref = ref[np.isfinite(ref)]
    cur = cur[np.isfinite(cur)]
    if not len(ref) or not len(cur):
        return 0.0
    if categorical:
        edges = np.array([-np.inf, -0.5, 0.5, np.inf])
    else:
        edges = np.unique(np.quantile(ref, np.linspace(0.0, 1.0, 11)))
        if len(edges) < 2:
            center = float(edges[0])
            edges = np.array([-np.inf, center, np.inf])
        else:
            edges[0], edges[-1] = -np.inf, np.inf
    ref_counts = np.histogram(ref, bins=edges)[0].astype(float)
    cur_counts = np.histogram(cur, bins=edges)[0].astype(float)
    ref_share = (ref_counts + _EPSILON) / (ref_counts.sum() + _EPSILON * len(ref_counts))
    cur_share = (cur_counts + _EPSILON) / (cur_counts.sum() + _EPSILON * len(cur_counts))
    return float(np.sum((cur_share - ref_share) * np.log(cur_share / ref_share)))


def _quality_counts(frame: pd.DataFrame) -> Dict[str, Any]:
    # Duplicate quality is defined on model inputs, independent of IDs, labels,
    # scores, or browser-side display fields.
    raw = frame.reindex(columns=INPUT_FEATURES)
    validated = CustomerDataValidator().validate(raw, remove_duplicates=False)
    cleaned = validated.cleaned_df[INPUT_FEATURES]
    missing_cells = int(raw.isna().sum().sum())
    invalid_cells = int((raw.notna() & cleaned.isna()).sum().sum())
    duplicate_rows = int(raw.duplicated().sum())
    return {
        "missing_cells": missing_cells,
        "invalid_cells": invalid_cells,
        "duplicate_feature_rows": duplicate_rows,
        "missing_by_feature": {
            str(name): int(count) for name, count in raw.isna().sum().items() if count
        },
        "invalid_by_feature": {
            str(name): int(count)
            for name, count in (raw.notna() & cleaned.isna()).sum().items()
            if count
        },
    }


def build_monitoring_report(
    rows: List[Dict[str, Any]], reference: pd.DataFrame, thresholds: Dict[str, float]
) -> Dict[str, Any]:
    """Compare one scored portfolio to the built-in benchmark sample."""
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise ValueError("A non-empty scored portfolio is required for monitoring.")
    if len(rows) > 10_000:
        raise ValueError("Monitoring accepts at most 10,000 customer rows.")
    current = pd.DataFrame(rows)
    missing = [name for name in INPUT_FEATURES if name not in current.columns]
    if missing:
        raise ValueError("The portfolio is missing model inputs: " + ", ".join(missing))
    if reference.empty or any(name not in reference.columns for name in INPUT_FEATURES):
        raise ValueError("The monitoring reference sample is unavailable or incomplete.")

    current_validated = CustomerDataValidator().validate(
        current[INPUT_FEATURES], remove_duplicates=False
    ).cleaned_df
    reference_validated = CustomerDataValidator().validate(
        reference[INPUT_FEATURES], remove_duplicates=False
    ).cleaned_df
    feature_drift = []
    for feature in INPUT_FEATURES:
        value = _psi(
            reference_validated[feature].to_numpy(),
            current_validated[feature].to_numpy(),
            categorical=feature in CATEGORICAL_INPUTS,
        )
        feature_drift.append({
            "feature": feature,
            "psi": round(value, 6),
            "status": "alert" if value >= PSI_ALERT else "watch" if value >= PSI_WATCH else "stable",
        })
    feature_drift.sort(key=lambda item: item["psi"], reverse=True)

    if "Churn_Probability" not in current:
        raise ValueError("Every scored row must include a valid churn probability.")
    probabilities = pd.to_numeric(current["Churn_Probability"], errors="coerce")
    if len(probabilities) != len(current) or not np.isfinite(probabilities.to_numpy()).all():
        raise ValueError("Every scored row must include a valid churn probability.")
    if ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError("Churn probability values must be between 0 and 1.")
    current_binary = (probabilities >= 0.5).astype(int)
    if "Risk_Category" not in current.columns and not {"medium_threshold", "high_threshold"}.issubset(thresholds):
        raise ValueError("Risk bands were not included for this portfolio.")
    if {"medium_threshold", "high_threshold"}.issubset(thresholds):
        bands = classify_risk(
            probabilities.to_list(),
            RiskThresholds(float(thresholds["medium_threshold"]), float(thresholds["high_threshold"])),
        )
    else:
        bands = current["Risk_Category"].astype(str).tolist()
    band_counts = {label: int(sum(value == label for value in bands)) for label in RISK_LABELS}
    prediction_drift = None
    reference_probs = (
        pd.to_numeric(reference["Churn_Probability"], errors="coerce")
        if "Churn_Probability" in reference.columns
        else None
    )
    if reference_probs is not None and reference_probs.notna().all():
        prediction_drift = round(
            _psi(reference_probs.to_numpy(), probabilities.to_numpy(), categorical=False), 6
        )

    observed = current.get("Observed_Churn")
    labeled_metrics = None
    labeled_rows = 0
    if observed is not None:
        numeric_labels = pd.to_numeric(observed, errors="coerce")
        invalid_labels = observed.notna() & ~numeric_labels.isin([0, 1])
        if invalid_labels.any():
            raise ValueError("Observed churn labels must be binary values (0 or 1).")
        label_mask = numeric_labels.notna()
        labeled_rows = int(label_mask.sum())
        labels = numeric_labels[label_mask].astype(int).to_numpy()
        if labeled_rows and len(np.unique(labels)) == 2:
            labeled_metrics = compute_metrics(labels, probabilities[label_mask].to_numpy(), threshold=0.5)

    quality = _quality_counts(current)
    return {
        "portfolio_rows": int(len(current)),
        "reference_rows": int(len(reference)),
        "reference_note": "The reference is the bundled 80-customer benchmark sample, not a production or full-training baseline.",
        "data_quality": quality,
        "feature_drift": feature_drift,
        "drift_thresholds": {"watch_psi": PSI_WATCH, "alert_psi": PSI_ALERT},
        "prediction_distribution": {
            "mean_probability": round(float(probabilities.mean()), 6),
            "median_probability": round(float(probabilities.median()), 6),
            "predicted_churners_at_50_percent": int(current_binary.sum()),
            "risk_bands": band_counts,
            "psi_vs_reference_sample": prediction_drift,
        },
        "labeled_performance": {
            "available": labeled_metrics is not None,
            "labeled_rows": labeled_rows,
            "metrics": labeled_metrics,
            "note": "Performance metrics are calculated only when labels include both classes; distribution drift alone is not evidence of lower model accuracy.",
        },
    }
