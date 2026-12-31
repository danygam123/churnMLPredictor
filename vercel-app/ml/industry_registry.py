"""Shared customer schema and model registry for the C.R.A.M. V4 engines."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

FieldType = Literal["number", "boolean", "category"]


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    kind: FieldType
    aliases: tuple[str, ...] = ()
    unit: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    options: tuple[str, ...] = ()
    required_for_task: bool = False


@dataclass(frozen=True)
class IndustrySpec:
    id: str
    name: str
    description: str
    supported_tasks: tuple[str, ...]
    fields: tuple[FieldSpec, ...]
    model_status: str
    model_id: str | None
    model_version: str | None
    dataset_name: str | None
    target_definition: str | None
    min_observed_fields: int
    warnings: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class AnalysisTaskSpec:
    id: str
    label: str
    fields: tuple[FieldSpec, ...]
    model_status: str
    model_id: str | None
    model_version: str | None
    dataset_name: str | None
    target_definition: str | None
    min_observed_fields: int
    warnings: tuple[str, ...] = field(default_factory=tuple)
    output_kind: Literal["probability", "regression", "unavailable"] = "probability"
    engine: Literal["registered_model", "legacy_telecom", "unavailable"] = "registered_model"


TELECOM_FIELDS = (
    FieldSpec("Account length", "Account tenure", "number", ("tenure", "time with provider", "account age", "been with us", "been a customer", "with the provider"), "days", 0, 500),
    FieldSpec("International plan", "International calling plan", "boolean", ("international plan", "international calling")),
    FieldSpec("Voice mail plan", "Voicemail plan", "boolean", ("voicemail plan", "voice mail")),
    FieldSpec("Number vmail messages", "Voicemail messages", "number", ("voicemail messages", "voice mail messages"), "per month", 0, 150),
    FieldSpec("Total day minutes", "Daytime minutes", "number", ("day minutes", "daytime minutes"), "minutes per month", 0, 600),
    FieldSpec("Total day calls", "Daytime calls", "number", ("day calls", "daytime calls"), "calls per month", 0, 300),
    FieldSpec("Total eve minutes", "Evening minutes", "number", ("evening minutes", "eve minutes"), "minutes per month", 0, 600),
    FieldSpec("Total eve calls", "Evening calls", "number", ("evening calls", "eve calls"), "calls per month", 0, 300),
    FieldSpec("Total night minutes", "Nighttime minutes", "number", ("night minutes", "nighttime minutes"), "minutes per month", 0, 600),
    FieldSpec("Total night calls", "Nighttime calls", "number", ("night calls", "nighttime calls"), "calls per month", 0, 300),
    FieldSpec("Total intl minutes", "International minutes", "number", ("international minutes", "intl minutes"), "minutes per month", 0, 100),
    FieldSpec("Total intl calls", "International calls", "number", ("international calls", "intl calls"), "calls per month", 0, 100),
    FieldSpec("Customer service calls", "Customer support contacts", "number", ("customer service calls", "contacts customer support", "contact customer support", "customer support", "support calls", "support contacts", "times called support", "called support"), "contacts in dataset period", 0, 50),
)

BANK_FIELDS = (
    FieldSpec("contact", "Campaign contact channel", "category", ("contact channel", "contact method"), options=("cellular", "telephone", "unknown")),
    FieldSpec("month", "Campaign contact month", "category", ("contact month",), options=("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "unknown")),
    FieldSpec("day", "Campaign contact day of month", "number", ("day of month", "contact day"), "day", 1, 31),
    FieldSpec("campaign", "Contacts in current campaign", "number", ("campaign contacts", "current campaign contacts", "contacts this campaign"), "contacts", 1, 63),
    FieldSpec("pdays", "Days since previous campaign contact", "number", ("days since previous contact", "days since prior campaign", "p days"), "days; -1 means no previous campaign contact", -1, 999),
    FieldSpec("previous", "Prior campaign contacts", "number", ("previous contacts", "prior campaign contacts"), "contacts", 0, 275),
    FieldSpec("poutcome", "Previous campaign outcome", "category", ("previous outcome", "prior campaign outcome"), options=("success", "failure", "other", "unknown")),
)

RETAIL_FIELDS = (
    FieldSpec("recency_days", "Days since last purchase", "number", ("days since last purchase", "recency", "last purchase"), "days", 0, 180),
    FieldSpec("orders_180d", "Orders in prior 180 days", "number", ("orders in 180 days", "orders in six months", "orders last six months", "orders"), "orders", 1, 10000),
    FieldSpec("spend_180d", "Spend in prior 180 days", "number", ("spend in 180 days", "spend last six months", "spend", "monetary value"), "GBP per 180 days", 0, 100000000),
    FieldSpec("units_180d", "Units in prior 180 days", "number", ("units in 180 days", "units purchased", "units"), "units", 1, 10000000),
    FieldSpec("avg_order_value_180d", "Average order value", "number", ("average order value", "avg order value", "order value"), "GBP", 0, 10000000),
    FieldSpec("distinct_products_180d", "Distinct products in prior 180 days", "number", ("distinct products", "different products", "product count"), "products", 1, 100000),
    FieldSpec("returns_180d", "Cancellation lines in prior 180 days", "number", ("returns", "cancellations", "cancelled lines"), "lines", 0, 100000),
    FieldSpec("tenure_days", "Observed customer tenure", "number", ("customer tenure", "tenure", "days as customer"), "days", 0, 10000),
)

SAAS_FIELDS = (
    FieldSpec("subscription_tenure_months", "Subscription tenure", "number", ("subscription tenure", "time subscribed", "customer tenure"), "months", 0, 600),
    FieldSpec("plan", "Current subscription plan", "category", ("plan type", "subscription plan", "tier")),
    FieldSpec("monthly_recurring_revenue", "Monthly recurring revenue", "number", ("mrr", "monthly recurring revenue", "monthly subscription revenue"), "currency per month", 0, 100000000),
    FieldSpec("active_users", "Active users", "number", ("monthly active users", "active users", "seats active"), "users", 0, 10000000),
    FieldSpec("seats_purchased", "Purchased seats", "number", ("seats purchased", "licensed seats", "seats"), "seats", 0, 10000000),
    FieldSpec("login_days_30d", "Login days in prior 30 days", "number", ("login days", "days logged in", "active days"), "days", 0, 30),
    FieldSpec("feature_adoption_count", "Features adopted", "number", ("features used", "feature adoption", "features adopted"), "features", 0, 100000),
    FieldSpec("support_tickets_30d", "Support tickets in prior 30 days", "number", ("support tickets", "tickets last month", "support requests"), "tickets", 0, 100000),
    FieldSpec("renewal_history", "Renewal history", "category", ("renewals", "renewal history", "renewal status")),
    FieldSpec("subscription_status", "Subscription status", "category", ("subscription status", "account status"), options=("active", "cancelled", "non-renewed", "downgraded", "expanded", "unknown")),
)

TELECOM_IRANIAN_FIELDS = (
    FieldSpec("call_failures", "Call failures", "number", ("failed calls", "call failures"), "calls in the first nine months", 0, 36),
    FieldSpec("complains", "Complaint recorded", "boolean", ("complaint", "complained", "made a complaint")),
    FieldSpec("subscription_length_months", "Subscription tenure", "number", ("subscription length", "tenure", "months subscribed"), "months", 0, 47),
    FieldSpec("charge_amount_band", "Charge amount band", "number", ("charge amount", "charge band"), "ordinal band from 0 to 10", 0, 10),
    FieldSpec("seconds_of_use", "Phone use", "number", ("seconds of use", "call seconds", "seconds used"), "seconds in the first nine months", 0, 17090),
    FieldSpec("call_frequency", "Call frequency", "number", ("frequency of use", "calls in period", "call frequency"), "calls in the first nine months", 0, 255),
    FieldSpec("sms_frequency", "Text message frequency", "number", ("frequency of sms", "sms frequency", "text messages"), "messages in the first nine months", 0, 522),
    FieldSpec("distinct_called_numbers", "Distinct numbers called", "number", ("distinct called numbers", "different numbers called"), "numbers in the first nine months", 0, 97),
    FieldSpec("tariff_plan", "Tariff plan", "category", ("tariff", "service plan"), options=("pay_as_you_go", "contract")),
)

BANK_ATTRITION_FIELDS = (
    FieldSpec("card_category", "Card category", "category", ("card type", "card tier"), options=("Blue", "Silver", "Gold", "Platinum")),
    FieldSpec("months_on_book", "Months on book", "number", ("account tenure", "months as a customer"), "months", 0, 60),
    FieldSpec("relationship_count", "Products held with the institution", "number", ("products held", "product count", "relationship count"), "products", 1, 6),
    FieldSpec("inactive_months_12m", "Inactive months in prior 12 months", "number", ("inactive months", "months inactive"), "months", 0, 12),
    FieldSpec("contacts_count_12m", "Service contacts in prior 12 months", "number", ("service contacts", "contacts last year", "customer service contacts"), "contacts", 0, 12),
    FieldSpec("transaction_amount_12m", "Transaction amount in prior 12 months", "number", ("transaction amount", "amount spent", "annual transaction amount"), "source currency units", 0, 100000),
    FieldSpec("transaction_count_12m", "Transactions in prior 12 months", "number", ("transaction count", "transactions", "transactions last year"), "transactions", 0, 200),
    FieldSpec("amount_change_q4_q1", "Transaction amount change", "number", ("amount change", "transaction amount change"), "Q4-to-Q1 ratio", 0, 10),
    FieldSpec("count_change_q4_q1", "Transaction count change", "number", ("count change", "transaction count change"), "Q4-to-Q1 ratio", 0, 10),
    FieldSpec("utilization_ratio", "Average utilization ratio", "number", ("utilization", "average utilization"), "ratio from 0 to 1", 0, 1),
)

INDUSTRIES: dict[str, IndustrySpec] = {
    "telecommunications": IndustrySpec(
        id="telecommunications",
        name="Telecommunications",
        description="Customer churn and service-use research with the preserved C.R.A.M. telecom champion.",
        supported_tasks=("customer_churn", "iranian_telecom_churn"),
        fields=TELECOM_FIELDS,
        model_status="preserved_existing_champion_rights_unresolved",
        model_id="telecom_v2_champion",
        model_version="see served model metadata",
        dataset_name="existing telecom champion; historical source lineage unresolved",
        target_definition="Existing champion predicts the public telecom dataset's churn label; the current champion's exact training-file lineage and rights remain unresolved.",
        min_observed_fields=4,
        warnings=("Preserved champion only. No V4 retraining was performed because the current champion dataset lineage and rights remain unresolved.",),
    ),
    "banking": IndustrySpec(
        id="banking",
        name="Banking and financial services",
        description="Campaign-based term-deposit adoption research. No credit or lending decisions are supported.",
        supported_tasks=("term_deposit_adoption", "credit_card_attrition"),
        fields=BANK_FIELDS,
        model_status="validated_research_model",
        model_id="banking_term_deposit_adoption",
        model_version="1.0.0",
        dataset_name="UCI Bank Marketing",
        target_definition="Probability of term-deposit subscription in the source campaign dataset; not account attrition.",
        min_observed_fields=3,
        warnings=("The model estimates product uptake in the historical UCI campaign population. It is not a credit, lending, eligibility, or customer-attrition model.",),
    ),
    "retail": IndustrySpec(
        id="retail",
        name="E-commerce and retail",
        description="Purchase-frequency and repeat-purchase research using a time-bounded repeat-purchase target.",
        supported_tasks=("repeat_purchase_90d", "revenue_forecast_90d"),
        fields=RETAIL_FIELDS,
        model_status="validated_research_model",
        model_id="retail_repeat_purchase_90d",
        model_version="1.0.0",
        dataset_name="UCI Online Retail",
        target_definition="Probability of at least one completed purchase in the next 90 days for customers active in the prior 180 days; not churn or lifetime value.",
        min_observed_fields=3,
        warnings=("The training population is one UK retailer's historical customer cohort and is not a general retail benchmark. This score is not lifetime value or a causal estimate.",),
    ),
    "saas": IndustrySpec(
        id="saas",
        name="Software as a Service",
        description="Subscription, product-engagement, renewal, and expansion analysis.",
        supported_tasks=("subscription_churn", "renewal_review", "product_engagement", "expansion_and_downgrade_review"),
        fields=SAAS_FIELDS,
        model_status="prediction_unavailable_dataset_validation_outstanding",
        model_id=None,
        model_version=None,
        dataset_name=None,
        target_definition=None,
        min_observed_fields=3,
        warnings=("No suitable real-world, rights-cleared SaaS customer-level outcome dataset was verified. SaaS predictions are unavailable until an independently evaluated dataset and model are approved.",),
    ),
}


def _base_task(spec: IndustrySpec) -> AnalysisTaskSpec:
    if spec.id == "telecommunications":
        return AnalysisTaskSpec(
            id=spec.supported_tasks[0], label="Existing telecom champion (lineage unresolved)", fields=spec.fields,
            model_status=spec.model_status, model_id=None, model_version=spec.model_version,
            dataset_name=spec.dataset_name, target_definition=spec.target_definition,
            min_observed_fields=spec.min_observed_fields, warnings=spec.warnings, engine="legacy_telecom",
        )
    return AnalysisTaskSpec(
        id=spec.supported_tasks[0], label={
            "banking": "Term-deposit campaign adoption",
            "retail": "Repeat purchase within 90 days",
            "saas": "Subscription churn",
        }.get(spec.id, spec.supported_tasks[0].replace("_", " ").title()),
        fields=spec.fields, model_status=spec.model_status, model_id=spec.model_id,
        model_version=spec.model_version, dataset_name=spec.dataset_name,
        target_definition=spec.target_definition, min_observed_fields=spec.min_observed_fields,
        warnings=spec.warnings, engine="unavailable" if spec.model_id is None else "registered_model",
        output_kind="unavailable" if spec.model_id is None else "probability",
    )


def analysis_task_options(industry_id: str) -> tuple[AnalysisTaskSpec, ...]:
    spec = get_industry(industry_id)
    primary = _base_task(spec)
    if industry_id == "telecommunications":
        research = AnalysisTaskSpec(
            id="iranian_telecom_churn", label="Telecom churn research · UCI Iranian Churn",
            fields=TELECOM_IRANIAN_FIELDS, model_status="validated_research_model",
            model_id="telecommunications_iranian_churn", model_version="1.0.0",
            dataset_name="UCI Iranian Churn", target_definition="Historical churn status at the end of month 12 using activity aggregated over months 1–9; not the preserved champion's task or cohort.",
            min_observed_fields=3,
            warnings=("Research benchmark from one Iranian telecom dataset. It does not replace the existing champion and is not directly comparable to its unresolved historical holdout.",),
        )
        return research, primary
    if industry_id == "banking":
        attrition = AnalysisTaskSpec(
            id="credit_card_attrition", label="Credit-card account attrition research",
            fields=BANK_ATTRITION_FIELDS, model_status="validated_research_model",
            model_id="banking_credit_card_attrition", model_version="1.0.0",
            dataset_name="Kaggle Credit Card customers (BankChurners)",
            target_definition="Historical Attrited Customer versus Existing Customer label in a public credit-card account snapshot; the source provides no dated prospective prediction point.",
            min_observed_fields=3,
            warnings=("This is retrospective historical attrition classification, not a verified prospective warning system, creditworthiness, eligibility, or lending model. Kaggle marks the file CC0; the uploader attributes the file to Analyttica LEAPS, while the original bank and collection details are not disclosed.",),
        )
        return attrition, primary
    if industry_id == "retail":
        revenue = AnalysisTaskSpec(
            id="revenue_forecast_90d", label="Gross completed-purchase revenue forecast · next 90 days",
            fields=spec.fields, model_status="validated_research_model",
            model_id="retail_revenue_forecast_90d", model_version="1.0.0",
            dataset_name="UCI Online Retail", target_definition="Predicted gross completed-purchase revenue in GBP over the next 90 days from a fixed historical snapshot; not profit, discounted value, or customer lifetime value.",
            min_observed_fields=3,
            warnings=("One historical UK retailer and one 90-day outcome window. This is short-horizon revenue prediction, not customer lifetime value or a general retail benchmark.",),
            output_kind="regression",
        )
        return primary, revenue
    return (primary,)


def get_analysis_task(industry_id: str, task_id: str | None = None) -> AnalysisTaskSpec:
    options = analysis_task_options(industry_id)
    if task_id is None:
        spec = get_industry(industry_id)
        return _base_task(spec)
    for option in options:
        if option.id == task_id:
            return option
    raise ValueError("Choose a supported analysis task for this industry.")


def get_industry(industry_id: str) -> IndustrySpec:
    try:
        return INDUSTRIES[industry_id]
    except KeyError as error:
        raise ValueError("Choose one of the supported industries.") from error


def registry_payload() -> dict[str, Any]:
    model_dir = Path(__file__).resolve().parent.parent / "models" / "industry"

    def model_card(model_id: str | None) -> dict[str, Any] | None:
        if not model_id:
            return None
        metadata_path = model_dir / f"{model_id}.json"
        if not metadata_path.is_file():
            return None
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        return {
            "model_id": metadata.get("model_id"),
            "version": metadata.get("version"),
            "training_date_utc": metadata.get("training_date_utc"),
            "training_rows": metadata.get("training_rows"),
            "validation_rows": metadata.get("validation_rows"),
            "test_rows": metadata.get("test_rows"),
            "random_seed": metadata.get("random_seed"),
            "selected_candidate": metadata.get("selected_candidate"),
            "candidate_validation_pr_auc": metadata.get("candidate_validation_pr_auc"),
            "candidate_validation_mae": metadata.get("candidate_validation_mae"),
            "test_metrics": metadata.get("test_metrics"),
            "majority_prior_baseline_test_metrics": metadata.get("majority_prior_baseline_test_metrics"),
            "permutation_importance_on_test": metadata.get("permutation_importance_on_test"),
            "artifact_sha256": metadata.get("artifact_sha256"),
            "dataset": metadata.get("dataset"),
            "output_kind": metadata.get("output_kind", "probability"),
            "explainability_method": metadata.get("explainability_method"),
        }

    return {
        "industries": [
            {
                "id": spec.id,
                "name": spec.name,
                "description": spec.description,
                "supported_tasks": list(spec.supported_tasks),
                "model_status": spec.model_status,
                "model_id": spec.model_id,
                "model_version": spec.model_version,
                "dataset_name": spec.dataset_name,
                "target_definition": spec.target_definition,
                "min_observed_fields": spec.min_observed_fields,
                "warnings": list(spec.warnings),
                "fields": [asdict(field_spec) for field_spec in spec.fields],
                "model_card": model_card(spec.model_id),
                "analysis_tasks": [
                    {
                        "id": task.id,
                        "label": task.label,
                        "model_status": task.model_status,
                        "model_id": task.model_id,
                        "model_version": task.model_version,
                        "dataset_name": task.dataset_name,
                        "target_definition": task.target_definition,
                        "min_observed_fields": task.min_observed_fields,
                        "warnings": list(task.warnings),
                        "output_kind": task.output_kind,
                        "fields": [asdict(field_spec) for field_spec in task.fields],
                        "model_card": model_card(task.model_id),
                    }
                    for task in analysis_task_options(spec.id)
                ],
            }
            for spec in INDUSTRIES.values()
        ]
    }
