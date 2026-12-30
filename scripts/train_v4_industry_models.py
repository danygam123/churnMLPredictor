"""Train the rights-reviewed V4 banking and retail research models.

Raw source files are read from data/raw and are never copied to the Vercel app.
The telecom champion is intentionally not retrained. SaaS has no suitable
real-world, rights-cleared dataset in this release and therefore gets no model.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "vercel-app" / "models" / "industry"
SEED = 20261230

BANK_FEATURES = [
    "contact", "month", "day", "campaign", "pdays", "previous",
    "poutcome",
]
BANK_CATEGORICAL = ["contact", "month", "poutcome"]
BANK_NUMERIC = [column for column in BANK_FEATURES if column not in BANK_CATEGORICAL]
RETAIL_FEATURES = [
    "recency_days", "orders_180d", "spend_180d", "units_180d",
    "avg_order_value_180d", "distinct_products_180d", "returns_180d",
    "tenure_days",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def metrics(y_true: pd.Series, probabilities: np.ndarray, threshold: float) -> dict[str, Any]:
    predictions = probabilities >= threshold
    tn, fp, fn, tp = confusion_matrix(y_true, predictions, labels=[0, 1]).ravel()
    order = np.argsort(probabilities)
    calibration_bins = []
    for indexes in np.array_split(order, min(10, len(order))):
        if not len(indexes):
            continue
        calibration_bins.append({
            "rows": int(len(indexes)),
            "mean_predicted_probability": float(np.mean(probabilities[indexes])),
            "observed_positive_rate": float(np.mean(np.asarray(y_true)[indexes])),
        })
    return {
        "rows": int(len(y_true)),
        "positive_rate": float(np.mean(y_true)),
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "brier_score": float(brier_score_loss(y_true, probabilities)),
        "calibration_deciles": calibration_bins,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def partitions(
    X: pd.DataFrame, y: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=SEED, stratify=y
    )
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train, y_train, test_size=0.25, random_state=SEED + 1, stratify=y_train
    )
    return X_train, X_validation, X_test, y_train, y_validation, y_test


def numeric_candidates() -> dict[str, Pipeline]:
    return {
        "logistic_regression_c_0.1": Pipeline([
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(C=0.1, max_iter=2000, random_state=SEED)),
        ]),
        "logistic_regression_c_1": Pipeline([
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(C=1, max_iter=2000, random_state=SEED)),
        ]),
        "hist_gradient_boosting": Pipeline([
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("model", HistGradientBoostingClassifier(
                max_iter=120, max_leaf_nodes=15, l2_regularization=2,
                random_state=SEED,
            )),
        ]),
    }


def mixed_candidates(categorical: list[str], numeric: list[str]) -> dict[str, Pipeline]:
    prep = ColumnTransformer([
        ("categorical", Pipeline([
            ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=2)),
        ]), categorical),
        ("numeric", Pipeline([
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
        ]), numeric),
    ], remainder="drop")
    return {
        "logistic_regression_c_0.25": Pipeline([
            ("prepare", prep),
            ("model", LogisticRegression(C=0.25, max_iter=2000, random_state=SEED)),
        ]),
        "logistic_regression_c_1": Pipeline([
            ("prepare", prep),
            ("model", LogisticRegression(C=1, max_iter=2000, random_state=SEED)),
        ]),
    }


def evaluate_and_save(
    *,
    industry: str,
    task: str,
    dataset: dict[str, Any],
    X: pd.DataFrame,
    y: pd.Series,
    feature_names: list[str],
    candidates: dict[str, Pipeline],
    numeric_fields: list[str] | None = None,
) -> dict[str, Any]:
    X_train, X_validation, X_test, y_train, y_validation, y_test = partitions(X, y)
    validation_scores: dict[str, float] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        probability = pipeline.predict_proba(X_validation)[:, 1]
        validation_scores[name] = float(average_precision_score(y_validation, probability))

    selected_name = max(validation_scores, key=validation_scores.get)
    selected = candidates[selected_name]
    X_fit = pd.concat([X_train, X_validation], axis=0)
    y_fit = pd.concat([y_train, y_validation], axis=0)
    selected.fit(X_fit, y_fit)
    test_probability = selected.predict_proba(X_test)[:, 1]
    final_metrics = metrics(y_test, test_probability, 0.5)
    reference_profile: dict[str, Any] = {}
    for feature in feature_names:
        values = X_fit[feature].dropna()
        if feature in (numeric_fields or feature_names):
            reference_profile[feature] = float(pd.to_numeric(values, errors="coerce").median()) if not values.empty else None
        else:
            modes = values.mode(dropna=True)
            reference_profile[feature] = str(modes.iloc[0]) if not modes.empty else "Unknown"
    permutation = permutation_importance(
        selected,
        X_test,
        y_test,
        scoring="average_precision",
        n_repeats=5,
        random_state=SEED,
        n_jobs=1,
    )
    importance = sorted(
        [
            {
                "feature": feature,
                "mean_pr_auc_drop": float(mean),
                "standard_deviation": float(std),
            }
            for feature, mean, std in zip(feature_names, permutation.importances_mean, permutation.importances_std)
        ],
        key=lambda item: item["mean_pr_auc_drop"],
        reverse=True,
    )
    dummy = DummyClassifier(strategy="prior", random_state=SEED).fit(X_fit, y_fit)
    baseline_probability = dummy.predict_proba(X_test)[:, 1]
    baseline_metrics = metrics(y_test, baseline_probability, 0.5)

    artifact_path = MODELS / f"{industry}_{task}.joblib"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(selected, artifact_path, compress=3)
    artifact_hash = sha256(artifact_path)
    metadata = {
        "model_id": f"{industry}_{task}",
        "industry": industry,
        "task": task,
        "version": "1.0.0",
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": SEED,
        "training_rows": int(len(X_fit)),
        "validation_rows": int(len(X_validation)),
        "test_rows": int(len(X_test)),
        "feature_definitions": feature_names,
        "reference_profile": reference_profile,
        "numeric_features": numeric_fields or feature_names,
        "preprocessing": "Train-only imputation and transformation fitted inside a scikit-learn Pipeline; final fit uses train plus validation after model selection.",
        "candidate_validation_pr_auc": validation_scores,
        "selected_candidate": selected_name,
        "test_metrics": final_metrics,
        "permutation_importance_on_test": importance,
        "majority_prior_baseline_test_metrics": baseline_metrics,
        "artifact_file": artifact_path.name,
        "artifact_sha256": artifact_hash,
        "dataset": dataset,
        "probability_semantics": "Probability of the explicitly defined positive outcome in this source dataset; it is not customer confidence and is not a causal estimate.",
    }
    metadata_path = artifact_path.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"industry": industry, "task": task, "model": selected_name, "metrics": final_metrics, "baseline": baseline_metrics, "artifact": str(artifact_path), "artifact_sha256": artifact_hash}, indent=2))
    return metadata


def bank_dataset_metadata(path: Path, frame: pd.DataFrame) -> dict[str, Any]:
    return {
        "name": "Bank Marketing",
        "original_publisher": "S. Moro, P. Rita, and P. Cortez; UCI Machine Learning Repository",
        "source_url": "https://archive.ics.uci.edu/dataset/222/bank+marketing",
        "doi": "10.24432/C5K306",
        "license": "CC BY 4.0",
        "access_date_utc": date.today().isoformat(),
        "version": "UCI dataset id 222; bank-full.csv; content hash pinned below",
        "file_sha256": sha256(path),
        "dimensions": {"rows": int(frame.shape[0]), "columns": int(frame.shape[1])},
        "target_definition": "y=yes means the client subscribed to a term deposit after a direct-marketing campaign. This is product adoption, not customer attrition.",
        "target_counts": {str(key): int(value) for key, value in frame["y"].value_counts().items()},
        "missingness": {str(key): int(value) for key, value in frame.isna().sum().items() if int(value)},
        "privacy_review": "Age, job, marital status, education, account balance, default, housing loan, and personal-loan fields are excluded. Customer names and identifiers are absent from the source schema. Campaign duration is excluded because it is only known after the campaign contact and can leak the outcome.",
        "preprocessing": "Semicolon-delimited source parsed as categorical and numeric fields. Only campaign, prior-contact, contact-channel, and calendar context features are used. No records are copied into the repository.",
        "split_method": "Stratified random 60/20/20 train/validation/test split; fixed seed; model chosen by validation PR-AUC; test set evaluated once.",
        "attribution": "Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.",
    }


def train_banking() -> dict[str, Any]:
    path = RAW / "bank-marketing" / "bank-full.csv"
    if not path.exists():
        raise FileNotFoundError(f"Expected UCI Bank Marketing source at {path}")
    frame = pd.read_csv(path, sep=";", low_memory=False)
    expected = set(BANK_FEATURES + ["y"])
    if not expected.issubset(frame.columns):
        raise ValueError("Bank Marketing source schema does not match the recorded UCI dataset.")
    X = frame[BANK_FEATURES].copy()
    y = frame["y"].astype(str).str.casefold().eq("yes").astype(int)
    return evaluate_and_save(
        industry="banking",
        task="term_deposit_adoption",
        dataset=bank_dataset_metadata(path, frame),
        X=X,
        y=y,
        feature_names=BANK_FEATURES,
        candidates=mixed_candidates(BANK_CATEGORICAL, BANK_NUMERIC),
        numeric_fields=BANK_NUMERIC,
    )


def retail_dataset_metadata(path: Path, raw: pd.DataFrame, cohort: pd.DataFrame) -> dict[str, Any]:
    source_dimensions = raw.attrs.get("source_dimensions", {"rows": int(raw.shape[0]), "columns": int(raw.shape[1])})
    source_missingness = raw.attrs.get("source_missingness", {})
    return {
        "name": "Online Retail",
        "original_publisher": "Daqing Chen; UCI Machine Learning Repository",
        "source_url": "https://archive.ics.uci.edu/dataset/352/online+retail",
        "doi": "10.24432/C5BW33",
        "license": "CC BY 4.0",
        "access_date_utc": date.today().isoformat(),
        "version": "UCI dataset id 352; Online Retail.xlsx; content hash pinned below",
        "file_sha256": sha256(path),
        "dimensions": source_dimensions,
        "usable_rows_after_required_field_filter": int(raw.shape[0]),
        "target_definition": "Among customers with at least one completed purchase in the prior 180 days, whether there is at least one completed purchase in the following 90 days after 2011-09-10. This is repeat-purchase behavior, not churn or lifetime value.",
        "target_counts": {str(key): int(value) for key, value in cohort["repeat_purchase_next_90d"].value_counts().items()},
        "missingness": source_missingness,
        "distinct_nonmissing_customer_ids": raw.attrs.get("source_distinct_customers"),
        "source_date_range": raw.attrs.get("source_date_range"),
        "privacy_review": "CustomerID is a pseudonymous key and 135,080 source rows have no CustomerID. IDs, invoice numbers, product codes, descriptions, and country are excluded from model inputs and are not retained in the model artifact. Raw source remains local and ignored by Git.",
        "preprocessing": "Excel dates normalized to timestamps. Cancelled invoices and nonpositive purchase lines excluded from completed purchases; cancellation lines counted as a behavioral feature. One aggregate row per eligible customer; identifiers discarded after cohort construction.",
        "split_method": "Stratified random customer-level 60/20/20 train/validation/test split; each customer appears in one split only; fixed seed; model chosen by validation PR-AUC; test set evaluated once.",
        "attribution": "Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33. CC BY 4.0.",
        "derived_cohort": {
            "snapshot_date": "2011-09-10",
            "lookback_days": 180,
            "outcome_days": 90,
            "eligible_customers": int(len(cohort)),
        },
    }


def build_retail_cohort(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_excel(path, engine="openpyxl")
    source_dimensions = {"rows": int(raw.shape[0]), "columns": int(raw.shape[1])}
    source_missingness = {str(key): int(value) for key, value in raw.isna().sum().items() if int(value)}
    source_distinct_customers = int(pd.to_numeric(raw["CustomerID"], errors="coerce").nunique(dropna=True)) if "CustomerID" in raw else None
    source_dates = pd.to_datetime(raw["InvoiceDate"], errors="coerce") if "InvoiceDate" in raw else pd.Series(dtype="datetime64[ns]")
    source_date_range = {
        "start": source_dates.min().isoformat() if not source_dates.empty and pd.notna(source_dates.min()) else None,
        "end": source_dates.max().isoformat() if not source_dates.empty and pd.notna(source_dates.max()) else None,
    }
    required = {"InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID"}
    if not required.issubset(raw.columns):
        raise ValueError("Online Retail source schema does not match the recorded UCI dataset.")
    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce")
    raw["CustomerID"] = pd.to_numeric(raw["CustomerID"], errors="coerce")
    raw["Quantity"] = pd.to_numeric(raw["Quantity"], errors="coerce")
    raw["UnitPrice"] = pd.to_numeric(raw["UnitPrice"], errors="coerce")
    raw = raw.dropna(subset=["InvoiceDate", "CustomerID", "Quantity", "UnitPrice"]).copy()
    raw.attrs["source_dimensions"] = source_dimensions
    raw.attrs["source_missingness"] = source_missingness
    raw.attrs["source_distinct_customers"] = source_distinct_customers
    raw.attrs["source_date_range"] = source_date_range
    raw["InvoiceNo"] = raw["InvoiceNo"].astype(str)
    raw["is_cancel"] = raw["InvoiceNo"].str.upper().str.startswith("C") | (raw["Quantity"] < 0)
    raw["line_value"] = raw["Quantity"] * raw["UnitPrice"]
    snapshot = pd.Timestamp("2011-09-10")
    start = snapshot - pd.Timedelta(days=180)
    end = snapshot + pd.Timedelta(days=90)

    purchases = raw.loc[
        (~raw["is_cancel"]) & (raw["Quantity"] > 0) & (raw["UnitPrice"] >= 0)
    ].copy()
    history = purchases.loc[purchases["InvoiceDate"] < snapshot]
    lookback = history.loc[history["InvoiceDate"] >= start].copy()
    followup = purchases.loc[
        (purchases["InvoiceDate"] >= snapshot) & (purchases["InvoiceDate"] <= end)
    ]
    if lookback.empty or followup.empty:
        raise ValueError("The source file does not cover the documented retail outcome window.")

    lookback["customer_order_value"] = lookback["line_value"]
    order_values = lookback.groupby(["CustomerID", "InvoiceNo"], sort=False)["line_value"].sum()
    base = lookback.groupby("CustomerID", sort=False).agg(
        last_purchase=("InvoiceDate", "max"),
        first_purchase=("InvoiceDate", "min"),
        orders_180d=("InvoiceNo", "nunique"),
        spend_180d=("line_value", "sum"),
        units_180d=("Quantity", "sum"),
        distinct_products_180d=("StockCode", "nunique"),
    )
    avg_order = order_values.groupby(level=0).mean().rename("avg_order_value_180d")
    base = base.join(avg_order)
    cancellation_window = raw.loc[
        raw["is_cancel"] & (raw["InvoiceDate"] >= start) & (raw["InvoiceDate"] < snapshot)
    ].groupby("CustomerID").size().rename("returns_180d")
    base = base.join(cancellation_window).fillna({"returns_180d": 0})
    base["recency_days"] = (snapshot - base["last_purchase"]).dt.days.clip(lower=0)
    base["tenure_days"] = (snapshot - base["first_purchase"]).dt.days.clip(lower=0)
    followup_counts = followup.groupby("CustomerID")["InvoiceNo"].nunique()
    base["repeat_purchase_next_90d"] = base.index.isin(followup_counts.index).astype(int)
    base = base[RETAIL_FEATURES + ["repeat_purchase_next_90d"]].replace([np.inf, -np.inf], np.nan)
    base = base.loc[base["orders_180d"] > 0].copy()
    return raw, base


def train_retail() -> dict[str, Any]:
    path = RAW / "online-retail" / "Online Retail.xlsx"
    if not path.exists():
        raise FileNotFoundError(f"Expected UCI Online Retail source at {path}")
    raw, cohort = build_retail_cohort(path)
    X = cohort[RETAIL_FEATURES].astype(float)
    y = cohort["repeat_purchase_next_90d"].astype(int)
    return evaluate_and_save(
        industry="retail",
        task="repeat_purchase_90d",
        dataset=retail_dataset_metadata(path, raw, cohort),
        X=X,
        y=y,
        feature_names=RETAIL_FEATURES,
        candidates={
            "logistic_regression_c_0.1": Pipeline([
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("scale", StandardScaler()),
                ("model", LogisticRegression(C=0.1, max_iter=2000, random_state=SEED)),
            ]),
            "random_forest_balanced": Pipeline([
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("model", RandomForestClassifier(
                    n_estimators=240, min_samples_leaf=5, max_features=0.8,
                    class_weight="balanced_subsample", n_jobs=1, random_state=SEED,
                )),
            ]),
        },
        numeric_fields=RETAIL_FEATURES,
    )


def main() -> int:
    MODELS.mkdir(parents=True, exist_ok=True)
    banking = train_banking()
    retail = train_retail()
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "trained_models": [banking["model_id"], retail["model_id"]],
        "not_trained": {
            "telecommunications": "The existing production champion is preserved; lineage rights for its historical training files remain unresolved.",
            "saas": "No suitable real-world, rights-cleared SaaS customer-level outcome dataset was verified. Synthetic practice data is not treated as real-world validation.",
        },
    }
    (MODELS / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
