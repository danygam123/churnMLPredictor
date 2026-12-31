"""Train V4 research models from locally stored, documented public sources.

Raw data stays under ignored data/raw/. The historical telecom champion is
preserved and never overwritten. This script trains separate UCI telecom and
bank card-attrition tasks, retains the bank campaign and retail repeat tasks,
and adds a distinct 90-day retail revenue forecast. No SaaS model is trained.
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
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyRegressor
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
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
SOURCE_HASHES = {
    "iranian-churn/unpacked/Customer Churn.csv": "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1",
    "bank-churners/unpacked/BankChurners.csv": "c91b525a2a6755a1b0b80dad1d0d008ca97ec4df34552c8f47ffa12b6184b779",
    "bank-marketing/bank-full.csv": "d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d",
    "online-retail/Online Retail.xlsx": "43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d",
}

BANK_FEATURES = [
    "contact", "month", "day", "campaign", "pdays", "previous",
    "poutcome",
]
BANK_CATEGORICAL = ["contact", "month", "poutcome"]
BANK_NUMERIC = [column for column in BANK_FEATURES if column not in BANK_CATEGORICAL]
TELECOM_IRANIAN_FEATURES = [
    "call_failures", "complains", "subscription_length_months", "charge_amount_band",
    "seconds_of_use", "call_frequency", "sms_frequency", "distinct_called_numbers", "tariff_plan",
]
TELECOM_IRANIAN_CATEGORICAL = ["tariff_plan"]
TELECOM_IRANIAN_NUMERIC = [column for column in TELECOM_IRANIAN_FEATURES if column not in TELECOM_IRANIAN_CATEGORICAL]
BANK_ATTRITION_FEATURES = [
    "card_category", "months_on_book", "relationship_count", "inactive_months_12m",
    "contacts_count_12m", "transaction_amount_12m", "transaction_count_12m",
    "amount_change_q4_q1", "count_change_q4_q1", "utilization_ratio",
]
BANK_ATTRITION_CATEGORICAL = ["card_category"]
BANK_ATTRITION_NUMERIC = [column for column in BANK_ATTRITION_FEATURES if column not in BANK_ATTRITION_CATEGORICAL]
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
    X: pd.DataFrame, y: pd.Series, stratify: pd.Series | None = None
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    stratification = stratify if stratify is not None else y
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=SEED, stratify=stratification
    )
    train_stratification = stratification.loc[X_train.index] if isinstance(stratification, pd.Series) else None
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train, y_train, test_size=0.25, random_state=SEED + 1,
        stratify=train_stratification if train_stratification is not None else y_train,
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
        "random_forest_balanced": Pipeline([
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("model", RandomForestClassifier(
                n_estimators=240, min_samples_leaf=5, max_features=0.8,
                class_weight="balanced_subsample", n_jobs=1, random_state=SEED,
            )),
        ]),
    }


def mixed_candidates(categorical: list[str], numeric: list[str], *, include_forest: bool = False) -> dict[str, Pipeline]:
    def prepare() -> ColumnTransformer:
        return ColumnTransformer([
            ("categorical", Pipeline([
                ("impute", SimpleImputer(strategy="constant", fill_value="Unknown")),
                ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=2)),
            ]), categorical),
            ("numeric", Pipeline([
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("scale", StandardScaler()),
            ]), numeric),
        ], remainder="drop")

    candidates = {
        "logistic_regression_c_0.25": Pipeline([
            ("prepare", prepare()),
            ("model", LogisticRegression(C=0.25, max_iter=2000, random_state=SEED)),
        ]),
        "logistic_regression_c_1": Pipeline([
            ("prepare", prepare()),
            ("model", LogisticRegression(C=1, max_iter=2000, random_state=SEED)),
        ]),
    }
    if include_forest:
        candidates["random_forest_balanced"] = Pipeline([
            ("prepare", prepare()),
            ("model", RandomForestClassifier(
                n_estimators=240, min_samples_leaf=5, max_features=0.8,
                class_weight="balanced_subsample", n_jobs=1, random_state=SEED,
            )),
        ])
    return candidates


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
    X_train, X_validation, X_test, y_train, y_validation, y_test = partitions(
        X, y, stratify=(y > 0).astype(int)
    )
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
        "explainability_method": "Permutation importance on held-out test data for global importance; one-at-a-time reference sensitivity for individual profiles. Neither is a causal estimate.",
    }
    metadata_path = artifact_path.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"industry": industry, "task": task, "model": selected_name, "metrics": final_metrics, "baseline": baseline_metrics, "artifact": str(artifact_path), "artifact_sha256": artifact_hash}, indent=2))
    return metadata


def evaluate_regression_and_save(
    *, industry: str, task: str, dataset: dict[str, Any], X: pd.DataFrame,
    y: pd.Series, feature_names: list[str], candidates: dict[str, Pipeline],
) -> dict[str, Any]:
    X_train, X_validation, X_test, y_train, y_validation, y_test = partitions(
        X, y, stratify=(y > 0).astype(int)
    )
    validation_mae: dict[str, float] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        prediction = np.maximum(0, np.asarray(pipeline.predict(X_validation), dtype=float))
        validation_mae[name] = float(mean_absolute_error(y_validation, prediction))
    validation_baseline = DummyRegressor(strategy="median").fit(X_train, y_train)
    validation_baseline_mae = float(mean_absolute_error(y_validation, validation_baseline.predict(X_validation)))
    selected_name = min(validation_mae, key=validation_mae.get)
    if validation_mae[selected_name] >= validation_baseline_mae:
        raise RuntimeError("No 90-day revenue model beat the median baseline on validation; the forecast will not be registered.")
    selected = candidates[selected_name]
    X_fit = pd.concat([X_train, X_validation], axis=0)
    y_fit = pd.concat([y_train, y_validation], axis=0)
    selected.fit(X_fit, y_fit)
    test_prediction = np.maximum(0, np.asarray(selected.predict(X_test), dtype=float))
    baseline = DummyRegressor(strategy="median").fit(X_fit, y_fit)
    baseline_prediction = np.maximum(0, np.asarray(baseline.predict(X_test), dtype=float))
    final_metrics = {
        "rows": int(len(y_test)),
        "target_mean": float(y_test.mean()),
        "target_median": float(y_test.median()),
        "mae": float(mean_absolute_error(y_test, test_prediction)),
        "rmse": float(np.sqrt(mean_squared_error(y_test, test_prediction))),
        "r2": float(r2_score(y_test, test_prediction)),
        "median_baseline_mae": float(mean_absolute_error(y_test, baseline_prediction)),
        "median_baseline_rmse": float(np.sqrt(mean_squared_error(y_test, baseline_prediction))),
    }
    if final_metrics["mae"] >= final_metrics["median_baseline_mae"]:
        raise RuntimeError("The selected revenue model did not beat the median baseline on held-out test data; it will not be registered.")
    reference = {feature: float(pd.to_numeric(X_fit[feature], errors="coerce").median()) for feature in feature_names}
    permutation = permutation_importance(
        selected, X_test, y_test, scoring="neg_mean_absolute_error", n_repeats=5,
        random_state=SEED, n_jobs=1,
    )
    importance = sorted([
        {"feature": feature, "mean_mae_increase": float(mean), "standard_deviation": float(std)}
        for feature, mean, std in zip(feature_names, permutation.importances_mean, permutation.importances_std)
    ], key=lambda item: item["mean_mae_increase"], reverse=True)
    artifact_path = MODELS / f"{industry}_{task}.joblib"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(selected, artifact_path, compress=3)
    metadata = {
        "model_id": f"{industry}_{task}", "industry": industry, "task": task,
        "version": "1.0.0", "output_kind": "regression",
        "training_date_utc": datetime.now(timezone.utc).isoformat(), "random_seed": SEED,
        "training_rows": int(len(X_fit)), "validation_rows": int(len(X_validation)), "test_rows": int(len(X_test)),
        "feature_definitions": feature_names, "reference_profile": reference,
        "numeric_features": feature_names,
        "preprocessing": "Train-only median imputation inside the model pipeline; candidate selected on validation MAE; final fit uses train plus validation.",
        "candidate_validation_mae": validation_mae, "validation_median_baseline_mae": validation_baseline_mae,
        "selected_candidate": selected_name,
        "test_metrics": final_metrics, "permutation_importance_on_test": importance,
        "artifact_file": artifact_path.name, "artifact_sha256": sha256(artifact_path),
        "dataset": dataset,
        "prediction_semantics": "Gross completed-purchase revenue prediction over the next 90 days in GBP; not profit or lifetime value.",
        "explainability_method": "Held-out test permutation importance for global importance; one-at-a-time reference sensitivity for an individual profile. Neither is causal.",
    }
    artifact_path.with_suffix(".json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"industry": industry, "task": task, "model": selected_name, "metrics": final_metrics, "validation_mae": validation_mae, "artifact": str(artifact_path), "artifact_sha256": metadata["artifact_sha256"]}, indent=2))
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


def telecom_iranian_dataset_metadata(path: Path, frame: pd.DataFrame) -> dict[str, Any]:
    return {
        "name": "Iranian Churn", "original_publisher": "UCI Machine Learning Repository",
        "source_url": "https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset",
        "doi": "10.24432/C5JW3Z", "license": "CC BY 4.0",
        "access_date_utc": date.today().isoformat(),
        "version": "UCI dataset id 563; Customer Churn.csv; source file SHA-256 pinned below",
        "file_sha256": sha256(path), "dimensions": {"rows": int(frame.shape[0]), "columns": int(frame.shape[1])},
        "target_definition": "Churn status at the end of month 12. UCI says the other attributes are aggregated from months 1–9, leaving a three-month planning gap.",
        "target_counts": {str(key): int(value) for key, value in frame["churn"].value_counts().items()},
        "missingness": {str(key): int(value) for key, value in frame.isna().sum().items() if int(value)},
        "privacy_review": "Customer identifiers are excluded. Age, age group, post-period Status, and undocumented Customer Value are excluded from model features. The data is a historical single-provider benchmark; it is not representative evidence for every telecom customer population.",
        "preprocessing": "Column whitespace normalized; tariff codes mapped to pay_as_you_go or contract. Only first-nine-month usage, complaint, tenure, tariff, and charge-band features are used. No raw rows are committed.",
        "split_method": "Stratified random customer-level 60/20/20 train/validation/test split with fixed seed. Model is selected on validation PR-AUC; test set evaluated once.",
        "attribution": "Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository. https://doi.org/10.24432/C5JW3Z. CC BY 4.0.",
    }


def train_telecom_iranian() -> dict[str, Any]:
    path = RAW / "iranian-churn" / "unpacked" / "Customer Churn.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Expected UCI Iranian Churn source at {path}")
    raw = pd.read_csv(path, low_memory=False)
    raw.columns = raw.columns.str.strip().str.replace(r"\s+", " ", regex=True).str.casefold().str.replace(" ", "_", regex=False)
    if raw.shape != (3150, 14):
        raise ValueError("Iranian Churn source dimensions do not match UCI dataset id 563 (3,150 rows, 14 columns).")
    rename = {
        "call_failure": "call_failures", "complains": "complains", "subscription_length": "subscription_length_months",
        "charge_amount": "charge_amount_band", "seconds_of_use": "seconds_of_use", "frequency_of_use": "call_frequency",
        "frequency_of_sms": "sms_frequency", "distinct_called_numbers": "distinct_called_numbers", "tariff_plan": "tariff_plan",
        "churn": "churn",
    }
    frame = raw.rename(columns=rename)
    required = set(TELECOM_IRANIAN_FEATURES + ["churn"])
    if not required.issubset(frame.columns):
        raise ValueError("Iranian Churn source schema does not match UCI dataset id 563.")
    frame["tariff_plan"] = frame["tariff_plan"].map({1: "pay_as_you_go", 2: "contract"})
    y = pd.to_numeric(frame["churn"], errors="coerce")
    if y.isna().any() or set(y.unique()) - {0, 1}:
        raise ValueError("Iranian Churn target must contain only documented 0/1 labels.")
    X = frame[TELECOM_IRANIAN_FEATURES].copy()
    X["complains"] = pd.to_numeric(X["complains"], errors="coerce")
    return evaluate_and_save(
        industry="telecommunications", task="iranian_churn", dataset=telecom_iranian_dataset_metadata(path, raw),
        X=X, y=y.astype(int), feature_names=TELECOM_IRANIAN_FEATURES,
        candidates=mixed_candidates(TELECOM_IRANIAN_CATEGORICAL, TELECOM_IRANIAN_NUMERIC, include_forest=True),
        numeric_fields=TELECOM_IRANIAN_NUMERIC,
    )


def bank_attrition_dataset_metadata(path: Path, frame: pd.DataFrame) -> dict[str, Any]:
    return {
        "name": "Credit Card customers (BankChurners)",
        "original_publisher": "Sakshi Goyal; Kaggle dataset, with the uploader attributing the data to Analyttica LEAPS",
        "source_url": "https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers",
        "license": "CC0: Public Domain (Kaggle dataset metadata)",
        "access_date_utc": date.today().isoformat(),
        "version": "Kaggle dataset id 982921, version 1; BankChurners.csv; source file SHA-256 pinned below",
        "file_sha256": sha256(path), "dimensions": {"rows": int(frame.shape[0]), "columns": int(frame.shape[1])},
        "target_definition": "Attrition_Flag=Attrited Customer versus Existing Customer. The source does not provide an observation date or a prospective prediction cutoff, so this is retrospective historical classification, not a verified early-warning model.",
        "target_counts": {str(key): int(value) for key, value in frame["Attrition_Flag"].value_counts().items()},
        "missingness": {str(key): int(value) for key, value in frame.isna().sum().items() if int(value)},
        "privacy_review": "CLIENTNUM is excluded. Age, gender, dependents, education, marital status, income category, credit limit, and balance fields are excluded. Only product, inactivity, service-contact, and transaction-engagement signals are used. Raw data is local, ignored by Git, and never uploaded to the app.",
        "provenance_limitations": "The Kaggle uploader says the file came from Analyttica LEAPS and applies a CC0 license. The original institution, data-collection process, underlying source terms, and observation dates are not disclosed or independently verified; the file is treated as a bounded research benchmark and not representative banking evidence.",
        "preprocessing": "Target mapped to 1 for Attrited Customer. Client identifiers and two source Naive Bayes output columns are excluded. Demographic and direct credit-limit/balance fields are excluded from predictors.",
        "split_method": "Stratified random customer-level 60/20/20 train/validation/test split with fixed seed. Model is selected on validation PR-AUC; test set evaluated once. The source has no temporal split information.",
        "attribution": "Goyal, S. (2020). Credit Card customers [Dataset]. Kaggle, dataset id 982921, version 1. CC0: Public Domain per Kaggle metadata.",
    }


def train_bank_attrition() -> dict[str, Any]:
    path = RAW / "bank-churners" / "unpacked" / "BankChurners.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Expected Kaggle Credit Card customers source at {path}")
    raw = pd.read_csv(path, low_memory=False)
    required = {
        "Card_Category", "Months_on_book", "Total_Relationship_Count", "Months_Inactive_12_mon",
        "Contacts_Count_12_mon", "Total_Trans_Amt", "Total_Trans_Ct", "Total_Amt_Chng_Q4_Q1",
        "Total_Ct_Chng_Q4_Q1", "Avg_Utilization_Ratio", "Attrition_Flag",
    }
    if not required.issubset(raw.columns):
        raise ValueError("BankChurners source schema does not match the pinned Kaggle version.")
    frame = pd.DataFrame({
        "card_category": raw["Card_Category"].astype("string").str.strip().str.title(),
        "months_on_book": pd.to_numeric(raw["Months_on_book"], errors="coerce"),
        "relationship_count": pd.to_numeric(raw["Total_Relationship_Count"], errors="coerce"),
        "inactive_months_12m": pd.to_numeric(raw["Months_Inactive_12_mon"], errors="coerce"),
        "contacts_count_12m": pd.to_numeric(raw["Contacts_Count_12_mon"], errors="coerce"),
        "transaction_amount_12m": pd.to_numeric(raw["Total_Trans_Amt"], errors="coerce"),
        "transaction_count_12m": pd.to_numeric(raw["Total_Trans_Ct"], errors="coerce"),
        "amount_change_q4_q1": pd.to_numeric(raw["Total_Amt_Chng_Q4_Q1"], errors="coerce"),
        "count_change_q4_q1": pd.to_numeric(raw["Total_Ct_Chng_Q4_Q1"], errors="coerce"),
        "utilization_ratio": pd.to_numeric(raw["Avg_Utilization_Ratio"], errors="coerce"),
    })
    y = raw["Attrition_Flag"].astype("string").str.strip().str.casefold().eq("attrited customer").astype(int)
    if y.nunique() != 2 or frame.shape[0] != 10127:
        raise ValueError("BankChurners labels or expected source row count did not match the pinned dataset.")
    return evaluate_and_save(
        industry="banking", task="credit_card_attrition", dataset=bank_attrition_dataset_metadata(path, raw),
        X=frame, y=y, feature_names=BANK_ATTRITION_FEATURES,
        candidates=mixed_candidates(BANK_ATTRITION_CATEGORICAL, BANK_ATTRITION_NUMERIC, include_forest=True),
        numeric_fields=BANK_ATTRITION_NUMERIC,
    )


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
    base["revenue_next_90d_gbp"] = followup.groupby("CustomerID")["line_value"].sum().reindex(base.index).fillna(0.0)
    base = base[RETAIL_FEATURES + ["repeat_purchase_next_90d", "revenue_next_90d_gbp"]].replace([np.inf, -np.inf], np.nan)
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


def train_retail_revenue() -> dict[str, Any]:
    path = RAW / "online-retail" / "Online Retail.xlsx"
    if not path.exists():
        raise FileNotFoundError(f"Expected UCI Online Retail source at {path}")
    raw, cohort = build_retail_cohort(path)
    X = cohort[RETAIL_FEATURES].astype(float)
    y = cohort["revenue_next_90d_gbp"].astype(float)
    dataset = retail_dataset_metadata(path, raw, cohort)
    dataset["target_definition"] = "For each eligible customer, sum of gross completed purchase-line value in GBP from 2011-09-10 through 2011-12-09. This is a 90-day revenue outcome, not profit, discounted value, or lifetime value."
    dataset["target_counts"] = {"zero_revenue_customers": int((y == 0).sum()), "positive_revenue_customers": int((y > 0).sum())}
    dataset["revenue_target_summary_gbp"] = {"mean": float(y.mean()), "median": float(y.median()), "p90": float(y.quantile(0.9)), "max": float(y.max())}
    dataset["split_method"] = "Stratified by future zero-versus-positive revenue, then random customer-level 60/20/20 train/validation/test split with fixed seed. Customer IDs are excluded; each customer appears in one split only. Candidate selection is by validation MAE; test set evaluated once."
    return evaluate_regression_and_save(
        industry="retail", task="revenue_forecast_90d", dataset=dataset,
        X=X, y=y, feature_names=RETAIL_FEATURES,
        candidates={
            "hist_gradient_boosting_absolute_error": Pipeline([
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("model", HistGradientBoostingRegressor(
                    loss="absolute_error", max_iter=120, max_leaf_nodes=15,
                    l2_regularization=2, random_state=SEED,
                )),
            ]),
            "random_forest_absolute_error": Pipeline([
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("model", RandomForestRegressor(
                    n_estimators=240, min_samples_leaf=5, max_features=0.8,
                    criterion="absolute_error", n_jobs=1, random_state=SEED,
                )),
            ]),
        },
    )


def main() -> int:
    verify_sources()
    MODELS.mkdir(parents=True, exist_ok=True)
    telecom = train_telecom_iranian()
    campaign = train_banking()
    attrition = train_bank_attrition()
    retail = train_retail()
    revenue = train_retail_revenue()
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "trained_models": [telecom["model_id"], campaign["model_id"], attrition["model_id"], retail["model_id"], revenue["model_id"]],
        "not_trained": {
            "legacy_telecom_champion": "Preserved unchanged; exact historical source lineage and reuse rights remain unresolved. A separate UCI Iranian Churn research model is available in the V4 industry task selector.",
            "saas": "No suitable real-world, rights-cleared SaaS customer-level outcome dataset was verified. Synthetic practice data is not treated as real-world validation.",
        },
    }
    (MODELS / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0


def verify_sources() -> None:
    for relative, expected in SOURCE_HASHES.items():
        path = RAW / relative
        if not path.is_file() or sha256(path) != expected:
            raise ValueError(f"The source file {relative} is missing or differs from the documented version.")


if __name__ == "__main__":
    raise SystemExit(main())
