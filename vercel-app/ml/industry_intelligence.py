"""Validated profile extraction, prediction, and CSV analysis for V4.

All natural-language extraction is deterministic. Predictions and statistics
are computed by the registered model or the bounded pandas operations below.
Uploaded records are held only for the duration of the request.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.industry_registry import AnalysisTaskSpec, FieldSpec, get_analysis_task, get_industry, registry_payload

ROOT = Path(__file__).resolve().parent.parent
INDUSTRY_MODEL_DIR = ROOT / "models" / "industry"
MAX_DESCRIPTION_CHARS = 3_000
MAX_CSV_BYTES = 3_800_000
MAX_DATASET_ROWS = 10_000
MAX_DATASET_COLUMNS = 100
ALLOWED_VALUE_STATUSES = {"explicit", "inferred", "approximate", "estimated", "unknown", "missing", "invalid", "contradictory"}
_NUMBER_WORDS = {
    "zero": 0.0, "one": 1.0, "two": 2.0,
    "three": 3.0, "four": 4.0, "five": 5.0, "six": 6.0,
    "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
    "fifteen": 15.0, "twenty": 20.0, "thirty": 30.0, "forty": 40.0,
    "fifty": 50.0, "sixty": 60.0, "ninety": 90.0, "one hundred": 100.0,
}
_APPROXIMATE = re.compile(r"\b(?:about|around|roughly|approximately|approx\.?|nearly|~)\b", re.I)
_NUMBER = r"(?P<number>\d{1,9}(?:\.\d{1,4})?|\b(?:" + "|".join(re.escape(word) for word in sorted(_NUMBER_WORDS, key=len, reverse=True)) + r")\b)"


def _value_entry(value: Any, status: str = "explicit", origin: str = "manual") -> dict[str, Any]:
    return {"value": value, "status": status if status in ALLOWED_VALUE_STATUSES else "explicit", "origin": origin}


def _number_value(text: str) -> float | None:
    cleaned = text.strip().casefold().replace(",", "")
    if cleaned in _NUMBER_WORDS:
        return _NUMBER_WORDS[cleaned]
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _field_match(text: str, field_spec: FieldSpec) -> tuple[Any, str] | None:
    aliases = (field_spec.key, field_spec.label, *field_spec.aliases)
    aliases = sorted({alias for alias in aliases if alias}, key=len, reverse=True)
    separators_after_alias = r"[^\n,;.!?]{0,28}?"
    separators_before_alias = r"[^\n,;.!?]{0,16}?"
    if field_spec.kind == "boolean":
        observations: set[bool] = set()
        for alias in aliases:
            escaped = re.escape(alias)
            for match in re.finditer(escaped, text, re.I):
                before = text[:match.start()]
                after = text[match.end():]
                before_boundary = max([before.rfind(mark) for mark in (".", ",", ";", "!", "?", " but ", " however ", " and ")])
                after_candidates = [index for index in (after.find(mark) for mark in (".", ",", ";", "!", "?", " but ", " however ", " and ")) if index >= 0]
                after_boundary = min(after_candidates) if after_candidates else len(after)
                context = (before[before_boundary + 1:] + text[match.start():match.end()] + after[:after_boundary]).casefold()
                negative = bool(re.search(r"\b(?:no|not|without|doesn't have|does not have|rarely|never)\b", context))
                positive = bool(re.search(r"\b(?:yes|has|have|with|included|uses|does)\b", context))
                if negative:
                    observations.add(False)
                elif positive:
                    observations.add(True)
        if len(observations) > 1:
            return None, "contradictory"
        if observations:
            return observations.pop(), "explicit"
        return None

    if field_spec.kind == "category":
        observations: list[str] = []
        for alias in aliases:
            escaped = re.escape(alias)
            for match in re.finditer(escaped, text, re.I):
                context = text[max(0, match.start() - 30): min(len(text), match.end() + 50)].casefold()
                found = next((option for option in field_spec.options if re.search(rf"\b{re.escape(option.casefold())}\b", context)), None)
                if found:
                    observations.append(found)
                elif not field_spec.options:
                    suffix = text[match.end(): match.end() + 50]
                    value_match = re.match(r"\s*(?:is|of|=|:|was|uses|has)?\s*([a-z][a-z0-9 _-]{0,24})", suffix, re.I)
                    if value_match:
                        value = value_match.group(1).strip().casefold()
                        if value not in {"unknown", "not sure", "unsure", "missing"}:
                            observations.append(value)
        distinct = list(dict.fromkeys(observations))
        if len(distinct) > 1:
            return None, "contradictory"
        if distinct:
            return distinct[0], "explicit"
        return None

    for alias in aliases:
        escaped = re.escape(alias)
        patterns = (
            re.compile(rf"{escaped}{separators_after_alias}{_NUMBER}", re.I),
            re.compile(rf"{_NUMBER}{separators_before_alias}{escaped}", re.I),
        )
        observations: list[tuple[float, str]] = []
        for pattern in patterns:
            for match in pattern.finditer(text):
                if (
                    field_spec.key == "Customer service calls"
                    and match.start("number") == match.start()
                    and re.search(r"\b(?:years?|months?|weeks?|days?)\b", text[match.end("number"):match.end()], re.I)
                ):
                    continue
                value = _number_value(match.group("number"))
                if value is None:
                    continue
                context = text[max(0, match.start() - 35): min(len(text), match.end() + 35)]
                unit_context = context.casefold()
                status = "approximate" if _APPROXIMATE.search(unit_context) else "explicit"
                key = field_spec.key
                if key == "Account length":
                    if re.search(r"\b(?:year|years|yr|yrs)\b", unit_context):
                        value *= 365
                    elif re.search(r"\b(?:month|months|mo)\b", unit_context):
                        value *= 30
                elif key == "subscription_tenure_months":
                    if re.search(r"\b(?:year|years|yr|yrs)\b", unit_context):
                        value *= 12
                    elif re.search(r"\b(?:day|days)\b", unit_context):
                        value /= 30
                elif key in {"orders_180d", "spend_180d", "units_180d"} and re.search(r"\b(?:per month|each month|monthly|a month)\b", unit_context):
                    value *= 6
                observations.append((value, status))
        distinct_values = list(dict.fromkeys(round(value, 4) for value, _ in observations))
        if len(distinct_values) > 1:
            return None, "contradictory"
        if observations:
            value, status = observations[0]
            return value, status
    return None


def parse_customer_description(industry_id: str, description: str, task_id: str | None = None) -> dict[str, Any]:
    task = get_analysis_task(industry_id, task_id)
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Describe at least one customer detail.")
    if len(description) > MAX_DESCRIPTION_CHARS:
        raise ValueError(f"Customer descriptions must be {MAX_DESCRIPTION_CHARS:,} characters or fewer.")
    profile: dict[str, dict[str, Any]] = {}
    for field_spec in task.fields:
        match = _field_match(description, field_spec)
        if match is None:
            profile[field_spec.key] = _value_entry(None, "unknown", "not_supplied")
        elif match[1] == "contradictory":
            profile[field_spec.key] = _value_entry(None, "contradictory", "conflicting_text")
        else:
            value, status = match
            profile[field_spec.key] = _value_entry(value, status, "customer_description")

    checked = validate_profile(industry_id, profile, task.id)
    questions = []
    for item in checked["fields"]:
        if item["status"] in {"missing", "unknown", "invalid", "contradictory"}:
            questions.append(item["question"])
        if len(questions) >= 3:
            break
    return {"industry": industry_id, "task": task.id, "profile": checked["profile"], "fields": checked["fields"], "warnings": checked["warnings"], "clarifying_questions": questions}


def _normalize_category(value: Any, field_spec: FieldSpec) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or isinstance(value, (dict, list)):
        return None
    text = str(value).strip().casefold()
    if not text or len(text) > 80:
        return None
    if field_spec.options:
        choices = {option.casefold(): option for option in field_spec.options}
        if text not in choices:
            return None
        return choices[text]
    return text


def validate_profile(industry_id: str, profile: dict[str, Any], task_id: str | None = None) -> dict[str, Any]:
    task = get_analysis_task(industry_id, task_id)
    if not isinstance(profile, dict):
        raise ValueError("Customer profile must be an object.")
    allowed = {item.key for item in task.fields}
    unknown = sorted(set(profile) - allowed)
    if unknown:
        raise ValueError("Unsupported fields for this industry: " + ", ".join(unknown[:8]))
    normalized: dict[str, dict[str, Any]] = {}
    fields: list[dict[str, Any]] = []
    warnings: list[str] = []
    for field_spec in task.fields:
        raw = profile.get(field_spec.key)
        if isinstance(raw, dict) and "value" in raw:
            value = raw.get("value")
            status = str(raw.get("status", "explicit"))
            origin = str(raw.get("origin", "manual"))[:40]
        else:
            value, status, origin = raw, "explicit", "manual"
        if status not in ALLOWED_VALUE_STATUSES:
            status = "invalid"
        question = f"What is the {field_spec.label.lower()}?"
        if value is None or status in {"unknown", "missing", "contradictory", "invalid"}:
            if status == "contradictory":
                warnings.append(f"{field_spec.label} has conflicting values. Correct it before analysis.")
            elif status == "invalid":
                warnings.append(f"{field_spec.label} is invalid. Correct it before analysis.")
            status = status if status in {"contradictory", "invalid"} else "unknown"
            normalized[field_spec.key] = _value_entry(None, status, origin)
            fields.append({"key": field_spec.key, "label": field_spec.label, "kind": field_spec.kind, "unit": field_spec.unit, "value": None, "status": status, "question": question})
            continue
        if field_spec.kind == "number":
            try:
                converted = float(value)
            except (TypeError, ValueError):
                converted = float("nan")
            valid = math.isfinite(converted)
            if valid and field_spec.minimum is not None:
                valid = converted >= field_spec.minimum
            if valid and field_spec.maximum is not None:
                valid = converted <= field_spec.maximum
            value = int(converted) if valid and converted.is_integer() else converted
        elif field_spec.kind == "boolean":
            if isinstance(value, bool):
                valid, value = True, value
            else:
                normalized_boolean = str(value).strip().casefold()
                if normalized_boolean in {"yes", "y", "true", "1", "1.0"}:
                    valid, value = True, True
                elif normalized_boolean in {"no", "n", "false", "0", "0.0"}:
                    valid, value = True, False
                else:
                    valid = False
        else:
            value = _normalize_category(value, field_spec)
            valid = value is not None
        if not valid:
            normalized[field_spec.key] = _value_entry(None, "invalid", origin)
            message = f"{field_spec.label} is outside its allowed format or range."
            warnings.append(message)
            fields.append({"key": field_spec.key, "label": field_spec.label, "kind": field_spec.kind, "unit": field_spec.unit, "value": None, "status": "invalid", "question": question, "minimum": field_spec.minimum, "maximum": field_spec.maximum, "options": list(field_spec.options)})
        else:
            normalized[field_spec.key] = _value_entry(value, status, origin)
            fields.append({"key": field_spec.key, "label": field_spec.label, "kind": field_spec.kind, "unit": field_spec.unit, "value": value, "status": status, "question": question, "minimum": field_spec.minimum, "maximum": field_spec.maximum, "options": list(field_spec.options)})
    observed = sum(item["value"] is not None for item in normalized.values())
    missing = [key for key, item in normalized.items() if item["value"] is None]
    return {
        "profile": normalized,
        "fields": fields,
        "warnings": warnings,
        "observed_fields": observed,
        "expected_fields": len(task.fields),
        "missing_fields": missing,
        "data_completeness": observed / max(1, len(task.fields)),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@lru_cache(maxsize=4)
def _load_model_bundle(model_id: str) -> tuple[Any, dict[str, Any]]:
    path = INDUSTRY_MODEL_DIR / f"{model_id}.joblib"
    metadata_path = INDUSTRY_MODEL_DIR / f"{model_id}.json"
    if not path.is_file() or not metadata_path.is_file():
        raise RuntimeError("The registered model files are unavailable.")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if _sha256(path) != metadata.get("artifact_sha256"):
        raise RuntimeError("The registered model artifact hash does not match its metadata.")
    return joblib.load(path), metadata


def _prediction(model: Any, feature_names: list[str], values: dict[str, Any]) -> float:
    row = pd.DataFrame([{key: values.get(key) for key in feature_names}], columns=feature_names)
    return float(model.predict_proba(row)[0, 1])


def _reference_attributions(
    model: Any, features: list[str], reference: dict[str, Any], values: dict[str, Any], regression: bool,
) -> dict[str, Any]:
    """Approximate interventional Shapley values against one fixed reference row.

    Each permutation telescopes from the reference to the actual model input.
    Pairing orders with their reversals reduces variation from the sampled orders.
    """
    rng = np.random.default_rng(20261230)
    orders = []
    for _ in range(8):
        order = list(rng.permutation(features))
        orders.extend([order, list(reversed(order))])
    rows = []
    for order in orders:
        current = {key: reference.get(key) for key in features}
        rows.append(dict(current))
        for key in order:
            current[key] = values.get(key) if values.get(key) is not None else np.nan
            rows.append(dict(current))
    frame = pd.DataFrame(rows, columns=features)
    if regression:
        outputs = np.maximum(0, np.asarray(model.predict(frame), dtype=float))
    else:
        outputs = np.asarray(model.predict_proba(frame)[:, 1], dtype=float)
    outputs = outputs.reshape(len(orders), len(features) + 1)
    changes = {key: [] for key in features}
    for index, order in enumerate(orders):
        for step, key in enumerate(order):
            changes[key].append(float(outputs[index, step + 1] - outputs[index, step]))
    attributions = sorted(
        [{"feature": key, "value": float(np.mean(changes[key]))} for key in features],
        key=lambda item: abs(item["value"]), reverse=True,
    )
    return {
        "method": "Approximate interventional Shapley values using 16 feature orders and one fixed reference profile",
        "base_value": float(outputs[0, 0]), "output_value": float(outputs[0, -1]),
        "unit": "GBP" if regression else "probability points", "attributions": attributions,
        "limitations": "Values depend on the chosen reference and feature order sampling. They explain model output and do not establish causes.",
    }


def _recommendations(industry_id: str, task_id: str, values: dict[str, Any], score: float) -> list[dict[str, str]]:
    if task_id == "credit_card_attrition":
        return [{
            "title": "Review account-engagement context",
            "basis": f"The retrospective benchmark model returned an attrition probability of {score:.1%}.",
            "action": "Review the source-window account activity with a person. The file has no dated prospective cutoff, and this score does not establish that an outreach action will prevent attrition.",
        }]
    if task_id == "iranian_telecom_churn":
        complaints = values.get("complains")
        return [{
            "title": "Review reported service experience",
            "basis": "The UCI research model scores historical churn from first-nine-month service and usage features.",
            "action": "Review complaints and usage context with a person. The result is a historical benchmark score, not evidence that a specific intervention changes churn.",
        }] if complaints else [{
            "title": "Review usage and plan context",
            "basis": "The UCI research model scores historical churn from first-nine-month service and usage features.",
            "action": "Use the score only for research triage and confirm the record’s context before considering outreach.",
        }]
    if task_id == "term_deposit_adoption":
        return [{
            "title": "Review the campaign context",
            "basis": f"The historical term-deposit adoption score is {score:.1%}.",
            "action": "Use this as a research signal for human review of the campaign record. It does not estimate creditworthiness or prove that a different contact strategy would change the outcome.",
        }]
    if task_id == "repeat_purchase_90d":
        recency = values.get("recency_days")
        frequency = values.get("orders_180d")
        basis = f"The profile has {int(frequency)} orders in the prior 180 days and {int(recency)} days since last purchase; estimated 90-day repeat-purchase probability is {score:.1%}." if recency is not None and frequency is not None else f"Estimated 90-day repeat-purchase probability is {score:.1%}."
        return [{"title": "Review purchase recency and history", "basis": basis, "action": "Review the underlying order history before considering outreach. The score is predictive and does not establish an intervention effect."}]
    if task_id == "revenue_forecast_90d":
        return [{
            "title": "Review the short-horizon revenue estimate",
            "basis": f"The model forecasts about £{score:,.2f} in gross completed-purchase revenue over the next 90 days for this research cohort.",
            "action": "Check recent order and cancellation records. This is revenue, not margin, profit, or lifetime value, and it does not estimate the effect of an intervention.",
        }]
    if task_id == "customer_churn":
        calls = values.get("Customer service calls")
        if calls is not None and calls >= 4:
            return [{"title": "Review repeated support contacts", "basis": f"The profile reports {int(calls)} support contacts and the preserved champion returned a {score:.1%} churn probability.", "action": "Review whether the recorded contacts point to unresolved service questions. This is a review prompt, not evidence that an intervention will prevent churn."}]
    return [{"title": "Check data and customer context", "basis": f"The registered model returned {score:.1%} for the explicitly named task.", "action": "Review the underlying records and any missing inputs before using the result in research or planning."}]


def analyze_customer(industry_id: str, profile: dict[str, Any], task_id: str | None = None) -> dict[str, Any]:
    get_industry(industry_id)
    task = get_analysis_task(industry_id, task_id)
    checked = validate_profile(industry_id, profile, task.id)
    invalid = [item["key"] for item in checked["fields"] if item["status"] in {"invalid", "contradictory"}]
    now = datetime.now(timezone.utc).isoformat()
    missing_data = {"fields": checked["missing_fields"], "observed": checked["observed_fields"], "expected": checked["expected_fields"], "completeness": checked["data_completeness"]}
    base = {
        "industry": industry_id, "task": task.id, "task_label": task.label,
        "result_kind": task.output_kind, "prediction": None, "prediction_value": None,
        "probability": None, "risk_category": None, "missing_data": missing_data,
        "model_version": task.model_version, "dataset_version": task.dataset_name,
        "execution_timestamp": now,
    }
    if invalid:
        return {**base, "status": "needs_correction", "explanation": "Correct or resolve the highlighted fields before analysis.", "warnings": checked["warnings"]}
    if task.engine == "unavailable" or (task.engine == "registered_model" and task.model_id is None):
        return {**base, "status": "unavailable", "explanation": "This historical task is unavailable for prediction because its source rights and lineage remain unverified.", "warnings": list(task.warnings)}

    if checked["observed_fields"] < task.min_observed_fields:
        return {**base, "status": "insufficient_information", "explanation": f"Only {checked['observed_fields']} usable fields were supplied; at least {task.min_observed_fields} are required for this research model.", "warnings": list(task.warnings)}

    values = {key: entry["value"] for key, entry in checked["profile"].items()}
    warnings = list(task.warnings) + checked["warnings"]
    if checked["missing_fields"]:
        warnings.append(f"{len(checked['missing_fields'])} of {checked['expected_fields']} registered attributes are missing. The model applies its documented preprocessing; missingness reduces how directly this profile matches the evaluation data.")
    if any(entry["status"] in {"approximate", "estimated"} for entry in checked["profile"].values()):
        warnings.append("At least one value is approximate or estimated. The model output does not measure that input uncertainty.")

    if task.engine == "legacy_telecom":
        from _engine import get_predictor

        predictor = get_predictor()
        source_values = {key: values.get(key) for key in (field.key for field in task.fields)}
        scored = predictor.predict_single(source_values, threshold=0.5, explain_sensitivities=True)
        score = float(scored["churn_probability"])
        metadata = predictor.metadata
        model_version = str(metadata.get("champion_model_name", "existing telecom champion"))
        evaluation = metadata.get("evaluation_model", {}).get("test_metrics", {})
        dataset_version = str(metadata.get("training_dataset", "lineage unresolved"))
        contributions = [{
            "feature": item["feature"], "delta_vs_reference": float(item["score_delta_vs_typical"]),
            "method": "one-feature-at-a-time reference sensitivity",
        } for item in scored.get("top_sensitivity_signals", [])]
        prediction = "Likely to churn" if score >= 0.5 else "Less likely to churn"
        result = {"prediction": prediction, "probability": score, "prediction_value": None, "result_kind": "probability"}
        local_explanation = None
    else:
        model, metadata = _load_model_bundle(task.model_id or "")
        feature_names = list(metadata["feature_definitions"])
        row = pd.DataFrame([{key: values.get(key) if values.get(key) is not None else np.nan for key in feature_names}], columns=feature_names)
        reference = metadata.get("reference_profile", {})
        local_explanation = _reference_attributions(model, feature_names, reference, values, task.output_kind == "regression")
        reference_row = pd.DataFrame([{key: reference.get(key) for key in feature_names}], columns=feature_names)
        contributions = []
        if task.output_kind == "regression":
            score = max(0.0, float(model.predict(row)[0]))
            base_score = max(0.0, float(model.predict(reference_row)[0]))
            for feature_name in feature_names:
                if values.get(feature_name) is None:
                    continue
                changed = dict(reference)
                changed[feature_name] = values[feature_name]
                changed_score = max(0.0, float(model.predict(pd.DataFrame([changed], columns=feature_names))[0]))
                contributions.append({"feature": feature_name, "delta_vs_reference": float(changed_score - base_score), "method": "one-feature-at-a-time reference sensitivity"})
            contributions.sort(key=lambda item: abs(item["delta_vs_reference"]), reverse=True)
            result = {"prediction": f"Estimated gross completed-purchase revenue over the next 90 days: £{score:,.2f}", "probability": None, "prediction_value": score, "result_kind": "regression", "prediction_semantics": "Revenue estimate for a defined 90-day window; not customer confidence, profit, or lifetime value."}
        else:
            score = float(model.predict_proba(row)[0, 1])
            base_score = float(model.predict_proba(reference_row)[0, 1])
            for feature_name in feature_names:
                if values.get(feature_name) is None:
                    continue
                changed = dict(reference)
                changed[feature_name] = values[feature_name]
                changed_score = float(model.predict_proba(pd.DataFrame([changed], columns=feature_names))[0, 1])
                contributions.append({"feature": feature_name, "delta_vs_reference": float(changed_score - base_score), "method": "one-feature-at-a-time reference sensitivity"})
            if task.id == "credit_card_attrition":
                prediction = "Historical attrition label more likely" if score >= 0.5 else "Historical existing-customer label more likely"
            elif task.id == "iranian_telecom_churn":
                prediction = "Historical churn label more likely" if score >= 0.5 else "Historical non-churn label more likely"
            elif task.id == "term_deposit_adoption":
                prediction = "Term-deposit subscription predicted" if score >= 0.5 else "Term-deposit subscription not predicted"
            else:
                prediction = "Repeat purchase predicted" if score >= 0.5 else "Repeat purchase not predicted"
            result = {"prediction": prediction, "probability": score, "prediction_value": None, "result_kind": "probability", "probability_semantics": f"Model probability for the documented outcome. {task.target_definition} This is separate from customer confidence and data completeness."}
        contributions.sort(key=lambda item: abs(item["delta_vs_reference"]), reverse=True)
        contributions = contributions[:8]
        model_version = str(metadata["version"])
        dataset_version = str(metadata["dataset"].get("version"))
        evaluation = metadata.get("test_metrics", {})

    score_for_recommendation = float(result["prediction_value"] if result["result_kind"] == "regression" else result["probability"])
    explanation = "The one-at-a-time values show model sensitivities against a reference profile. The separate approximate Shapley values sum to the difference from that reference. Both depend on the reference and do not establish causal effects."
    if task.engine == "legacy_telecom":
        explanation = "The listed values show one-at-a-time model sensitivities against a reference profile. They are not additive attributions or causal effects."
    if task.output_kind == "regression":
        explanation = "The forecast is a model estimate of gross completed-purchase revenue for one 90-day window. Individual feature values show one-at-a-time reference sensitivities, not profit, lifetime value, or causal effects."
    return {
        **base, **result, "status": "scored", "feature_contributions": contributions,
        "local_explanation": local_explanation,
        "explanation": explanation, "recommendations": _recommendations(industry_id, task.id, values, score_for_recommendation),
        "missing_data": missing_data, "warnings": warnings, "model_version": model_version,
        "dataset_version": dataset_version, "evaluation_metadata": evaluation,
    }


def _read_csv(csv_text: str) -> tuple[pd.DataFrame, str]:
    if not isinstance(csv_text, str) or not csv_text.strip():
        raise ValueError("Choose a non-empty CSV file.")
    try:
        encoded = csv_text.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("This file contains text that cannot be encoded as UTF-8.") from error
    if len(encoded) > MAX_CSV_BYTES:
        raise ValueError("CSV files must be 3.8 MB or smaller.")
    if "\x00" in csv_text:
        raise ValueError("This file is not valid UTF-8 CSV text.")
    try:
        header = next(csv.reader(io.StringIO(csv_text)))
    except (csv.Error, StopIteration) as error:
        raise ValueError("The CSV header could not be read.") from error
    if not 1 <= len(header) <= MAX_DATASET_COLUMNS:
        raise ValueError(f"CSV files must contain between 1 and {MAX_DATASET_COLUMNS} columns.")
    cleaned_header = [str(item).strip() for item in header]
    if any(not item or len(item) > 120 for item in cleaned_header):
        raise ValueError("Every CSV column needs a non-empty name of 120 characters or fewer.")
    if len({item.casefold() for item in cleaned_header}) != len(cleaned_header):
        raise ValueError("CSV column names must be unique after trimming spaces.")
    try:
        frame = pd.read_csv(io.StringIO(csv_text), dtype="string", keep_default_na=False, low_memory=False)
    except Exception as error:
        raise ValueError("The file could not be parsed as a rectangular CSV dataset.") from error
    frame.columns = cleaned_header
    if len(frame) < 1 or len(frame) > MAX_DATASET_ROWS:
        raise ValueError(f"CSV files must contain between 1 and {MAX_DATASET_ROWS:,} data rows.")
    frame = frame.apply(lambda column: column.map(lambda item: pd.NA if isinstance(item, str) and not item.strip() else item))
    fingerprint = hashlib.sha256(encoded).hexdigest()
    return frame, fingerprint


def _column_type(series: pd.Series) -> str:
    observed = series.dropna()
    if observed.empty:
        return "empty"
    numeric = pd.to_numeric(observed, errors="coerce")
    if float(numeric.notna().mean()) >= 0.95:
        return "numeric"
    date = pd.to_datetime(observed, errors="coerce", format="mixed")
    if float(date.notna().mean()) >= 0.95:
        return "date"
    return "categorical"


def _column_report(frame: pd.DataFrame) -> list[dict[str, Any]]:
    total = max(1, len(frame))
    reports = []
    for name in frame.columns:
        series = frame[name]
        nonmissing = series.dropna()
        unique = int(nonmissing.nunique(dropna=True))
        reports.append({
            "name": str(name),
            "type": _column_type(series),
            "missing": int(series.isna().sum()),
            "missing_rate": float(series.isna().mean()),
            "unique_values": unique,
            "possible_identifier": bool(len(frame) >= 20 and unique / total >= 0.9),
        })
    return reports


def profile_dataset(industry_id: str, csv_text: str, task_id: str | None = None) -> dict[str, Any]:
    task = get_analysis_task(industry_id, task_id)
    frame, fingerprint = _read_csv(csv_text)
    columns = _column_report(frame)
    names = [item["name"] for item in columns]
    target_aliases = ("churn", "attrition", "cancelled", "canceled", "renewal", "target", "label", "outcome")
    target_candidates = [name for name in names if any(alias in name.casefold() for alias in target_aliases)]
    suggestions: dict[str, str] = {}
    normalized_names = {re.sub(r"[^a-z0-9]+", "", name.casefold()): name for name in names}
    for field_spec in task.fields:
        candidates = (field_spec.key, field_spec.label, *field_spec.aliases)
        for candidate in candidates:
            normalized = re.sub(r"[^a-z0-9]+", "", candidate.casefold())
            if normalized in normalized_names:
                suggestions[field_spec.key] = normalized_names[normalized]
                break
    return {
        "industry": industry_id,
        "rows": int(len(frame)),
        "columns": columns,
        "duplicate_rows": int(frame.duplicated().sum()),
        "missing_cells": int(frame.isna().sum().sum()),
        "target_candidates": target_candidates,
        "suggested_mapping": suggestions,
        "industry_fields": [{"key": field.key, "label": field.label, "kind": field.kind, "unit": field.unit} for field in task.fields],
        "dataset_fingerprint": fingerprint,
        "data_retention": "Processed in request memory; not written to disk or logged.",
        "warnings": [
            f"{sum(item['possible_identifier'] for item in columns)} column(s) look identifier-like based on high uniqueness. Exclude identifiers from analytical features unless you have a documented reason.",
        ] if any(item["possible_identifier"] for item in columns) else [],
    }


def _truthy(value: Any, positive_value: str | None = None) -> bool | None:
    if pd.isna(value):
        return None
    text = str(value).strip().casefold()
    if positive_value is not None:
        return text == positive_value.strip().casefold()
    if text in {"yes", "y", "true", "1", "1.0", "churn", "churned", "attrited customer", "cancelled", "canceled", "non-renewed", "nonrenewed", "positive"}:
        return True
    if text in {"no", "n", "false", "0", "0.0", "active", "existing customer", "retained", "not churned", "negative"}:
        return False
    return None


def _target_summary(series: pd.Series, positive_value: str | None) -> dict[str, Any]:
    counts = series.astype("string").fillna("(missing)").value_counts(dropna=False).head(25)
    positives = series.map(lambda value: _truthy(value, positive_value))
    known = positives.dropna()
    return {
        "counts": [{"label": str(label), "count": int(count)} for label, count in counts.items()],
        "known_binary_rows": int(len(known)),
        "positive_rows": int(known.sum()) if len(known) else None,
        "positive_rate": float(known.mean()) if len(known) else None,
    }


def _distribution(series: pd.Series, label: str) -> dict[str, Any]:
    kind = _column_type(series)
    if kind == "numeric":
        values = pd.to_numeric(series, errors="coerce").dropna().to_numpy(dtype=float)
        bins, edges = np.histogram(values, bins=min(12, max(3, int(np.sqrt(max(1, len(values)))))))
        return {"type": "histogram", "label": label, "count": int(len(values)), "missing": int(series.isna().sum()), "mean": float(np.mean(values)), "median": float(np.median(values)), "bins": [{"from": float(edges[index]), "to": float(edges[index + 1]), "count": int(count)} for index, count in enumerate(bins)]}
    counts = series.astype("string").fillna("(missing)").value_counts(dropna=False).head(12)
    return {"type": "category_bar", "label": label, "count": int(series.notna().sum()), "missing": int(series.isna().sum()), "bars": [{"label": str(key)[:60], "count": int(value)} for key, value in counts.items()]}


def _group_positive_rates(frame: pd.DataFrame, group: str, target: str, positive_value: str | None, ascending: bool = False) -> dict[str, Any]:
    positive = frame[target].map(lambda value: _truthy(value, positive_value))
    work = pd.DataFrame({"group": frame[group].astype("string").fillna("(missing)"), "positive": positive})
    rows = []
    for name, subset in work.groupby("group", dropna=False, sort=False):
        valid = subset["positive"].dropna()
        rows.append({"group": str(name)[:60], "customers": int(len(valid)), "positive_rate": float(valid.mean()) if len(valid) else None})
    rows = [item for item in rows if item["positive_rate"] is not None and item["customers"] >= 3]
    rows.sort(key=lambda item: item["positive_rate"], reverse=not ascending)
    return {"group_column": group, "target_column": target, "groups": rows[:20]}


def _association_summary(frame: pd.DataFrame, target: str, positive_value: str | None) -> list[dict[str, Any]]:
    target_values = frame[target].map(lambda value: _truthy(value, positive_value))
    rows = []
    for column in frame.columns:
        if column == target or frame[column].nunique(dropna=True) < 2:
            continue
        if frame[column].nunique(dropna=True) > 30:
            continue
        if _column_type(frame[column]) == "numeric":
            values = pd.to_numeric(frame[column], errors="coerce")
            valid = values.notna() & target_values.notna()
            if int(valid.sum()) < 4:
                continue
            x = values[valid].to_numpy(dtype=float)
            y = target_values[valid].astype(int).to_numpy()
            if np.std(x) <= 0 or np.std(y) <= 0:
                continue
            magnitude = float(abs(np.corrcoef(x, y)[0, 1]))
            method = "absolute point-biserial correlation"
        else:
            work = pd.DataFrame({"category": frame[column].astype("string"), "positive": target_values})
            work = work.dropna()
            if work.empty:
                continue
            rates = work.groupby("category")["positive"].mean()
            magnitude = float(rates.max() - rates.min()) if len(rates) >= 2 else 0.0
            method = "range of group positive rates"
        rows.append({"feature": str(column), "association_strength": magnitude, "method": method})
    return sorted(rows, key=lambda item: item["association_strength"], reverse=True)[:10]


def analyze_dataset(industry_id: str, csv_text: str, mapping: dict[str, Any], question: str, task_id: str | None = None) -> dict[str, Any]:
    task = get_analysis_task(industry_id, task_id)
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Enter a question about the uploaded dataset.")
    if len(question) > 500:
        raise ValueError("Dataset questions must be 500 characters or fewer.")
    if not isinstance(mapping, dict):
        raise ValueError("Column mapping must be an object.")
    frame, fingerprint = _read_csv(csv_text)
    columns = set(frame.columns)
    target = mapping.get("target")
    group = mapping.get("group")
    positive_value = mapping.get("target_positive_value")
    if isinstance(positive_value, str) and not positive_value.strip():
        positive_value = None
    if target not in (None, "") and not isinstance(target, str):
        raise ValueError("Select a valid target column.")
    if group not in (None, "") and not isinstance(group, str):
        raise ValueError("Select a valid segment column.")
    attributes = mapping.get("attributes", {})
    if not isinstance(attributes, dict):
        raise ValueError("Industry attribute mapping must be an object.")
    known_fields = {item.key: item for item in task.fields}
    unknown_attributes = set(attributes) - set(known_fields)
    if unknown_attributes:
        raise ValueError("One or more mapped attributes are not part of this industry schema.")
    for field_key, column_name in attributes.items():
        if not isinstance(column_name, str) or column_name not in columns:
            raise ValueError("An industry attribute mapping refers to a column that is no longer present.")
    for name in (target, group):
        if name not in (None, "") and name not in columns:
            raise ValueError("A selected dataset mapping refers to a column that is no longer present.")
    if target and group and target == group:
        raise ValueError("The target and segment columns must be different.")
    if positive_value is not None and (not isinstance(positive_value, str) or len(positive_value) > 80):
        raise ValueError("The target positive value is invalid.")

    text = question.strip().casefold()
    facts: dict[str, Any] = {"rows": int(len(frame)), "columns": int(len(frame.columns)), "missing_cells": int(frame.isna().sum().sum()), "duplicate_rows": int(frame.duplicated().sum())}
    mapping_quality = []
    mapping_warnings = []
    for field_key, column_name in attributes.items():
        field_spec = known_fields[field_key]
        series = frame[column_name]
        observed = series.dropna()
        invalid = 0
        if field_spec.kind == "number":
            numeric = pd.to_numeric(series, errors="coerce")
            invalid_mask = series.notna() & numeric.isna()
            if field_spec.minimum is not None:
                invalid_mask |= numeric.notna() & (numeric < field_spec.minimum)
            if field_spec.maximum is not None:
                invalid_mask |= numeric.notna() & (numeric > field_spec.maximum)
            invalid = int(invalid_mask.sum())
        elif field_spec.kind == "boolean":
            valid_boolean = series.astype("string").str.strip().str.casefold().isin({"yes", "no", "y", "n", "true", "false", "1", "0", "1.0", "0.0"})
            invalid = int((series.notna() & ~valid_boolean).sum())
        elif field_spec.options:
            allowed_options = {option.casefold() for option in field_spec.options}
            invalid = int((series.notna() & ~series.astype("string").str.strip().str.casefold().isin(allowed_options)).sum())
        row = {"field": field_key, "label": field_spec.label, "column": column_name, "missing": int(series.isna().sum()), "invalid": invalid, "distinct_values": int(observed.nunique())}
        mapping_quality.append(row)
        if invalid:
            mapping_warnings.append(f"{field_spec.label}: {invalid} value(s) do not match the registered format or range.")
    mapped_feature_columns = set(attributes.values())
    if target in mapped_feature_columns:
        mapping_warnings.append("The mapped target column is also mapped as an industry feature; this is a potential target leakage issue.")
    if mapping_quality:
        facts["industry_mapping_quality"] = mapping_quality
    chart: dict[str, Any] | None = None
    caveats: list[str] = ["These are descriptive results from the uploaded file. Associations do not establish causes or intervention effects.", *mapping_warnings]
    intent: str

    distribution_match = re.search(r"\b(?:distribution|histogram|spread)\s+(?:of\s+)?(.+)$", text)
    column_match = next((name for name in frame.columns if name.casefold() in text), None)
    if distribution_match or re.search(r"\bdistribution\b", text):
        candidate = distribution_match.group(1).strip(" .?!\"'") if distribution_match else ""
        column = next((name for name in frame.columns if name.casefold() == candidate), None) or column_match
        if not column:
            return {"status": "cannot_answer", "question": question, "facts": facts, "chart": None, "caveats": caveats, "explanation": "Name one uploaded column to show its distribution.", "dataset_fingerprint": fingerprint}
        chart = _distribution(frame[column], column)
        facts["distribution"] = chart
        intent = "column_distribution"
        explanation = f"Computed the distribution of {column} from {facts['rows']:,} uploaded rows. Missing values are shown separately."
    elif task.output_kind == "regression" and re.search(r"\b(?:associations?|associated|correlations?|correlated|correlate|feature.*strong|strong.*feature)\b", text) and target in columns:
        numeric_target = pd.to_numeric(frame[target], errors="coerce")
        correlations = []
        for column in frame.columns:
            if column == target:
                continue
            values = pd.to_numeric(frame[column], errors="coerce")
            pair = pd.concat([values, numeric_target], axis=1).dropna()
            if len(pair) >= 3 and pair.iloc[:, 0].nunique() > 1 and pair.iloc[:, 1].nunique() > 1:
                value = float(pair.iloc[:, 0].corr(pair.iloc[:, 1]))
                if math.isfinite(value):
                    correlations.append({"label": str(column), "value": value})
        correlations.sort(key=lambda item: abs(item["value"]), reverse=True)
        facts["numeric_correlations"] = correlations[:20]
        chart = {"type": "correlation_bar", "label": f"Pearson correlation with {target}", "bars": correlations[:20]}
        intent = "numeric_correlation"
        explanation = "Computed pairwise Pearson correlations for numeric columns. Correlation does not establish causation."
    elif re.search(r"\b(?:associations?|associated|correlations?|correlated|correlate|feature.*strong|strong.*feature)\b", text) and target in columns:
        facts["target_column"] = target
        facts["target_summary"] = _target_summary(frame[target], positive_value)
        facts["associations"] = _association_summary(frame, target, positive_value)
        intent = "feature_association"
        chart = {"type": "association_bar", "label": "Descriptive feature associations", "bars": [{"label": item["feature"], "value": item["association_strength"]} for item in facts["associations"]]}
        explanation = "Computed descriptive associations against the selected target. The values show patterns in this file, not causes."
    elif task.output_kind == "regression" and re.search(r"\b(?:compare|segments?|groups?|average|mean|revenue|outcome rate|percentage|percent)\b", text):
        if target not in columns:
            return {"status": "cannot_answer", "facts": facts, "chart": None, "caveats": caveats,
                    "explanation": "Map the observed revenue column to summarize its values."}
        numeric = pd.to_numeric(frame[target], errors="coerce")
        if not numeric.notna().any():
            return {"status": "cannot_answer", "facts": facts, "chart": None, "caveats": caveats,
                    "explanation": "The mapped revenue column has no numeric values."}
        facts["observed_revenue"] = {"column": target, "count": int(numeric.count()), "mean": float(numeric.mean()), "unit": "GBP"}
        if group in columns:
            grouped = pd.DataFrame({"group": frame[group], "value": numeric}).dropna().groupby("group")["value"].agg(["mean", "count"]).sort_values("mean", ascending=False).head(20)
            bars = [{"label": str(index), "value": float(row["mean"]), "count": int(row["count"])} for index, row in grouped.iterrows()]
            facts["group_comparison"] = bars
            chart = {"type": "group_mean_bar", "label": f"Mean observed revenue by {group} (GBP)", "bars": bars}
        intent = "revenue_summary"
        explanation = f"The mean observed 90-day revenue in {target} is £{numeric.mean():,.2f} across {numeric.count():,} numeric rows. This is observed revenue, not lifetime value."
    elif re.search(r"\b(?:compare|segments?|groups?|highest|lowest|biggest retention|retention problem|churn|repeat purchase|renewal|cancellation|percentage|percent|outcome rate|target outcome)\b", text):
        if target not in columns:
            intent = "target_not_mapped"
            explanation = "Map the dataset's churn, adoption, renewal, or repeat-purchase target first. I cannot infer a model target from the question alone."
            return {"status": "cannot_answer", "question": question, "function": intent, "facts": facts, "chart": None, "caveats": caveats, "explanation": explanation, "dataset_fingerprint": fingerprint}
        facts["target_column"] = target
        facts["target_summary"] = _target_summary(frame[target], positive_value)
        if group in columns:
            lowest_first = bool(re.search(r"\b(?:lowest|least|smallest|fewest)\b", text))
            grouped = _group_positive_rates(frame, group, target, positive_value, ascending=lowest_first)
            facts["group_comparison"] = grouped
            chart = {"type": "group_rate_bar", "label": f"Positive rate by {group}", "bars": [{"label": item["group"], "value": item["positive_rate"], "count": item["customers"]} for item in grouped["groups"]]}
            intent = "compare_target_rate_by_group"
            ordering = "lowest" if lowest_first else "highest"
            explanation = f"Computed and sorted the {ordering} positive outcome rates for {len(grouped['groups'])} groups of {group}, using {target} as the mapped target."
        else:
            intent = "target_summary"
            explanation = f"Computed the selected target distribution for {target}. Map a segment column to compare groups."
        if facts["target_summary"]["positive_rate"] is None:
            caveats.append("The selected target values were not recognized as a binary outcome. Choose the exact positive target value in the mapping control.")
    elif re.search(r"\b(?:summary|summari[sz]e|summari[sz]ation|profile|overview|missing|quality|largest problem|retention problem)\b", text):
        facts["columns_profile"] = _column_report(frame)
        if target in columns:
            facts["target_summary"] = _target_summary(frame[target], positive_value)
        intent = "dataset_profile"
        chart = {"type": "missingness_bar", "label": "Missing values by column", "bars": [{"label": item["name"], "value": item["missing"]} for item in facts["columns_profile"] if item["missing"]]}
        explanation = f"Profiled {facts['rows']:,} rows and {facts['columns']:,} columns. The dataset contains {facts['missing_cells']:,} missing cells and {facts['duplicate_rows']:,} exact duplicate rows."
    elif column_match:
        chart = _distribution(frame[column_match], column_match)
        facts["distribution"] = chart
        intent = "column_distribution"
        explanation = f"Computed the distribution of {column_match} from the uploaded rows."
    else:
        return {"status": "cannot_answer", "question": question, "function": "unsupported_question", "facts": facts, "chart": None, "caveats": caveats, "explanation": "This question does not match a supported analysis. Ask for a dataset summary, a column distribution, a target comparison by group, or features associated with a mapped target.", "dataset_fingerprint": fingerprint}

    return {
        "status": "facts_only",
        "question": question,
        "function": intent,
        "facts": facts,
        "chart": chart,
        "caveats": caveats,
        "explanation": explanation,
        "dataset_fingerprint": fingerprint,
        "execution_timestamp": datetime.now(timezone.utc).isoformat(),
        "data_retention": "Processed in request memory; not written to disk or logged.",
    }


def _bounded_history(history: Any) -> list[dict[str, str]]:
    if not isinstance(history, list):
        return []
    bounded: list[dict[str, str]] = []
    for item in history[-8:]:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            bounded.append({"role": item["role"], "content": content[:500]})
    return bounded


def route_analysis_request(description: str) -> dict[str, Any]:
    if not isinstance(description, str) or not description.strip() or len(description) > MAX_DESCRIPTION_CHARS:
        raise ValueError("Describe the analysis in 3,000 characters or fewer.")
    text = description.casefold()
    industries = {
        "telecommunications": r"\b(?:telecom|telecommunications|carrier|mobile provider|phone plan|calls|sms)\b",
        "banking": r"\b(?:bank|banking|financial services|credit card|deposits?|cardholder)\b",
        "retail": r"\b(?:retail|e-commerce|ecommerce|shopping|purchase|orders?|store)\b",
    }
    matched = [key for key, pattern in industries.items() if re.search(pattern, text)]
    candidates: list[dict[str, str]] = []
    for industry in matched:
        if industry == "telecommunications":
            candidates.append({"industry": industry, "task_id": "iranian_telecom_churn"})
        elif industry == "banking":
            if re.search(r"\b(?:deposit|campaign|uptake|adoption)\b", text):
                candidates.append({"industry": industry, "task_id": "term_deposit_adoption"})
            if re.search(r"\b(?:attrition|attrited|churn|cancel|cancellation|leaving)\b", text) or (
                re.search(r"\b(?:credit card|cardholder)\b", text) and not candidates
            ):
                candidates.append({"industry": industry, "task_id": "credit_card_attrition"})
            if not any(item["industry"] == industry for item in candidates):
                candidates.extend([{"industry": industry, "task_id": task} for task in ("credit_card_attrition", "term_deposit_adoption")])
        elif industry == "retail":
            if re.search(r"\b(?:revenue|sales value|value|spend forecast|ltv|lifetime)\b", text):
                candidates.append({"industry": industry, "task_id": "revenue_forecast_90d"})
            if re.search(r"\b(?:repeat|purchase again|repurchase)\b", text):
                candidates.append({"industry": industry, "task_id": "repeat_purchase_90d"})
            if not any(item["industry"] == industry for item in candidates):
                candidates.extend([{"industry": industry, "task_id": task} for task in ("repeat_purchase_90d", "revenue_forecast_90d")])
    lifetime = bool(re.search(r"\b(?:ltv|lifetime value)\b", text))
    return {
        "status": "suggested" if len(candidates) == 1 else "clarify",
        "candidates": candidates,
        "message": ("The available retail value task forecasts gross revenue for 90 days. Lifetime value is unavailable." if lifetime else
                    "Review the suggested task before continuing." if len(candidates) == 1 else
                    "Choose the industry and outcome you want to analyze."),
    }


def customer_followup(
    industry_id: str, profile: dict[str, Any], question: str,
    task_id: str | None = None, history: Any = None,
) -> dict[str, Any]:
    task = get_analysis_task(industry_id, task_id)
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Ask a question about this customer analysis.")
    if len(question) > 500:
        raise ValueError("Follow-up questions must be 500 characters or fewer.")
    prior_turns = _bounded_history(history)
    parsed = parse_customer_description(industry_id, question, task.id)
    current = validate_profile(industry_id, profile, task.id)["profile"]
    changed: list[dict[str, Any]] = []
    merged = dict(current)
    for field in task.fields:
        proposed = parsed["profile"].get(field.key, {})
        old = current.get(field.key, _value_entry(None, "unknown", "not_supplied"))
        if proposed.get("value") is None or proposed.get("status") in {"invalid", "contradictory", "unknown"}:
            continue
        if proposed.get("value") != old.get("value"):
            merged[field.key] = {**proposed, "origin": "followup_correction"}
            changed.append({"key": field.key, "label": field.label, "previous": old.get("value"), "value": proposed["value"], "status": proposed.get("status", "explicit")})

    result = analyze_customer(industry_id, merged, task.id)
    corrections_needing_clarification = [
        {"key": field["key"], "label": field["label"], "status": field["status"]}
        for field in parsed["fields"] if field["status"] in {"invalid", "contradictory"}
    ]
    if corrections_needing_clarification and not changed:
        names = ", ".join(item["label"] for item in corrections_needing_clarification[:4])
        return {
            "status": "needs_clarification",
            "message": f"I could not apply that correction because {names} has an invalid or conflicting value. Give one value within the displayed range.",
            "correction_fields": corrections_needing_clarification,
            "result": result, "updated_profile": current,
            "history_turns_used": len(prior_turns),
        }
    if changed:
        prefix = "I updated the explicitly stated field values and recomputed the selected model. This is a model scenario, not a causal estimate."
        result["explanation"] = f"{prefix} {result.get('explanation', '')}".strip()
        return {
            "status": "scenario_updated", "message": prefix, "changes": changed,
            "updated_profile": result.get("missing_data") and validate_profile(industry_id, merged, task.id)["profile"],
            "result": result, "history_turns_used": len(prior_turns),
        }

    normalized = question.casefold()
    if re.search(r"\b(?:caus|cause|will (?:this|a)|would (?:this|a)|prevent|intervention|impact of outreach)\b", normalized):
        answer = "This analysis does not establish causes or intervention effects. Feature values are model sensitivities against a reference profile; a higher score cannot show that changing an input or contacting a customer would change the outcome."
    elif re.search(r"\b(?:missing|what (?:else )?(?:do you need|information)|what should i provide|complete(?:ness)?)\b", normalized):
        missing = result.get("missing_data", {}).get("fields", [])
        labels = {field.key: field.label for field in task.fields}
        answer = "No registered fields are missing." if not missing else "Still missing: " + ", ".join(labels.get(key, key) for key in missing[:8]) + ". You can edit those fields above or provide them here."
    elif re.search(r"\b(?:why|explain|factor|signal|what went into|how (?:was|did) (?:the )?(?:score|result|forecast))\b", normalized):
        if result.get("status") != "scored":
            answer = result.get("explanation", "The current profile does not have a score to explain.")
        else:
            local = result.get("local_explanation") or {}
            items = local.get("attributions", [])[:3]
            if items:
                unit = "GBP" if task.output_kind == "regression" else "probability points"
                scale = 1 if task.output_kind == "regression" else 100
                answer = "The largest approximate Shapley contributions relative to the fixed reference are " + "; ".join(
                    f"{item['feature']} ({item['value'] * scale:+,.2f} {unit})" for item in items
                ) + ". They explain this model output and do not establish causes."
                return {"status": "answered", "message": answer, "result": result, "updated_profile": merged, "history_turns_used": len(prior_turns)}
            items = result.get("feature_contributions", [])[:3]
            if not items:
                answer = "The current result has no individual model sensitivities available."
            elif task.output_kind == "regression":
                answer = "The largest one-at-a-time reference sensitivities are " + "; ".join(
                    f"{item['feature']} ({item['delta_vs_reference']:+,.2f} GBP)" for item in items
                ) + ". These are not additive feature attributions or causal effects."
            else:
                answer = "The largest one-at-a-time reference sensitivities are " + "; ".join(
                    f"{item['feature']} ({item['delta_vs_reference'] * 100:+.1f} percentage points)" for item in items
                ) + ". These are not additive feature attributions or causal effects."
    elif re.search(r"\b(?:risk|priority|prioritize|high|low|likely)\b", normalized):
        if result.get("status") != "scored":
            answer = result.get("explanation", "This task cannot currently produce a score.")
        elif result.get("probability") is not None:
            probability = float(result["probability"])
            direction = "at or above" if probability >= 0.5 else "below"
            answer = f"The model probability is {probability:.1%}, {direction} its documented 50% classification threshold. That threshold is not a business priority policy, and this single profile cannot be ranked against a customer portfolio."
        else:
            answer = f"The current 90-day gross revenue estimate is £{float(result['prediction_value']):,.2f}. It is not a lifetime value or a portfolio ranking."
    elif re.search(r"\b(?:compare|segment|portfolio|other customers|rank|highest group)\b", normalized):
        answer = "A single-customer profile cannot identify higher-risk segments or rank customers. Upload a dataset and map its target and segment column to compute those descriptive comparisons."
    elif prior_turns:
        answer = "I kept the current customer profile and selected task in context. Ask about its missing fields, model score, explanation sensitivities, or enter a corrected value such as ‘set subscription tenure to 12 months’."
    else:
        answer = "I can explain the computed score, list missing fields, discuss non-causal model sensitivities, or recompute after a clearly stated field correction."
    return {"status": "answered", "message": answer, "result": result, "updated_profile": merged, "history_turns_used": len(prior_turns)}


def dataset_followup(
    industry_id: str, csv_text: str, mapping: dict[str, Any], question: str,
    task_id: str | None = None, history: Any = None,
) -> dict[str, Any]:
    prior_turns = _bounded_history(history)
    effective_question = question
    normalized = question.casefold().strip()
    previous_user = next((item["content"] for item in reversed(prior_turns) if item["role"] == "user"), "")
    if re.search(r"\b(?:lowest|least|smallest|opposite group)\b", normalized) and re.search(r"\b(?:group|segment|highest|most)\b", previous_user.casefold()):
        effective_question = "Which groups have the lowest positive outcome rate?"
    elif re.fullmatch(r"\s*(?:why|explain that|tell me more|more details|what does that mean)\s*[?.!]*\s*", normalized) and previous_user:
        effective_question = previous_user
    answer = analyze_dataset(industry_id, csv_text, mapping, effective_question, task_id)
    answer["question"] = question
    answer["contextual_question"] = effective_question if effective_question != question else None
    answer["history_turns_used"] = len(prior_turns)
    if effective_question != question:
        answer["explanation"] = f"Using the same uploaded data and mapping, I treated this as a follow-up to the previous question. {answer['explanation']}"
    return answer


def predict_dataset(industry_id: str, csv_text: str, mapping: dict[str, Any], task_id: str | None) -> dict[str, Any]:
    """Score compatible rows in one model batch. Individual explanations are requested separately."""
    task = get_analysis_task(industry_id, task_id)
    if task.engine != "registered_model" or not task.model_id:
        raise ValueError("This historical task has no available prediction model.")
    frame, fingerprint = _read_csv(csv_text)
    if len(frame) > 1000:
        raise ValueError("Customer predictions support up to 1,000 rows at a time.")
    attributes = mapping.get("attributes", {}) if isinstance(mapping, dict) else {}
    fields = {field.key for field in task.fields}
    if not isinstance(attributes, dict) or not set(attributes).issubset(fields):
        raise ValueError("Map only fields belonging to the selected task.")
    if not all(isinstance(col, str) and col in frame.columns for col in attributes.values()):
        raise ValueError("Choose columns present in the dataset.")
    if len(set(attributes.values())) != len(attributes) or mapping.get("target") in attributes.values():
        raise ValueError("Each model field needs a distinct feature column separate from the outcome.")
    if len(attributes) < task.min_observed_fields:
        raise ValueError(f"Map at least {task.min_observed_fields} model fields before scoring.")
    profiles, row_numbers, skipped = [], [], 0
    for index, row in frame.iterrows():
        raw = {key: None if pd.isna(row[col]) else row[col] for key, col in attributes.items()}
        checked = validate_profile(industry_id, raw, task.id)
        if checked["observed_fields"] < task.min_observed_fields or any(
            field["status"] in {"invalid", "contradictory"} for field in checked["fields"]
        ):
            skipped += 1
            continue
        profiles.append(checked["profile"])
        row_numbers.append(int(index) + 1)
    if not profiles:
        raise ValueError("No rows have enough valid mapped model fields.")
    model, metadata = _load_model_bundle(task.model_id)
    feature_names = list(metadata["feature_definitions"])
    data = pd.DataFrame([{key: profile.get(key, {}).get("value") for key in feature_names} for profile in profiles],
                        columns=feature_names).replace({None: np.nan})
    if task.output_kind == "regression":
        scores = np.maximum(0, model.predict(data)).astype(float)
    else:
        scores = model.predict_proba(data)[:, 1].astype(float)
    rows = [{"row": number, "value": float(score), "profile": profile}
            for number, score, profile in zip(row_numbers, scores, profiles)]
    return {"rows": rows, "skipped": skipped, "unit": "GBP" if task.output_kind == "regression" else "probability",
            "dataset_fingerprint": fingerprint, "model_id": task.model_id,
            "note": "Rows with invalid or insufficient fields are skipped. Missing inputs use the model's fitted preprocessing."}


def handle_intelligence(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be an object.")
    action = payload.get("action")
    if action == "registry":
        return registry_payload()
    if action == "route":
        return route_analysis_request(payload.get("description", ""))
    industry_id = payload.get("industry")
    if not isinstance(industry_id, str):
        raise ValueError("Select a supported industry.")
    task_id = payload.get("task_id")
    if task_id is not None and not isinstance(task_id, str):
        raise ValueError("Choose a supported analysis task for this industry.")
    if action == "extract":
        return parse_customer_description(industry_id, payload.get("description", ""), task_id)
    if action == "validate":
        return validate_profile(industry_id, payload.get("profile", {}), task_id)
    if action == "predict":
        return analyze_customer(industry_id, payload.get("profile", {}), task_id)
    if action == "customer_followup":
        return customer_followup(industry_id, payload.get("profile", {}), payload.get("question", ""), task_id, payload.get("history"))
    if action == "dataset_profile":
        return profile_dataset(industry_id, payload.get("csv", ""), task_id)
    if action == "dataset_predict":
        return predict_dataset(industry_id, payload.get("csv", ""), payload.get("mapping", {}), task_id)
    if action == "dataset_query":
        return dataset_followup(industry_id, payload.get("csv", ""), payload.get("mapping", {}), payload.get("question", ""), task_id, payload.get("history"))
    raise ValueError("Choose a supported analysis operation.")
