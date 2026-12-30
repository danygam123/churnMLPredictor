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

INDUSTRIES: dict[str, IndustrySpec] = {
    "telecommunications": IndustrySpec(
        id="telecommunications",
        name="Telecommunications",
        description="Customer churn and service-use research with the preserved C.R.A.M. telecom champion.",
        supported_tasks=("customer_churn", "service_usage", "support_activity", "contract_and_subscription_review"),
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
        supported_tasks=("term_deposit_adoption", "campaign_engagement", "product_adoption"),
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
        supported_tasks=("repeat_purchase_90d", "purchase_frequency", "purchase_behavior", "customer_retention_review"),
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


def get_industry(industry_id: str) -> IndustrySpec:
    try:
        return INDUSTRIES[industry_id]
    except KeyError as error:
        raise ValueError("Choose one of the supported industries.") from error


def registry_payload() -> dict[str, Any]:
    model_cards: dict[str, dict[str, Any]] = {}
    model_dir = Path(__file__).resolve().parent.parent / "models" / "industry"
    for spec in INDUSTRIES.values():
        if not spec.model_id:
            continue
        metadata_path = model_dir / f"{spec.model_id}.json"
        if not metadata_path.is_file():
            continue
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        model_cards[spec.id] = {
            "model_id": metadata.get("model_id"),
            "version": metadata.get("version"),
            "training_date_utc": metadata.get("training_date_utc"),
            "training_rows": metadata.get("training_rows"),
            "validation_rows": metadata.get("validation_rows"),
            "test_rows": metadata.get("test_rows"),
            "random_seed": metadata.get("random_seed"),
            "selected_candidate": metadata.get("selected_candidate"),
            "candidate_validation_pr_auc": metadata.get("candidate_validation_pr_auc"),
            "test_metrics": metadata.get("test_metrics"),
            "majority_prior_baseline_test_metrics": metadata.get("majority_prior_baseline_test_metrics"),
            "permutation_importance_on_test": metadata.get("permutation_importance_on_test"),
            "artifact_sha256": metadata.get("artifact_sha256"),
            "dataset": metadata.get("dataset"),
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
                "model_card": model_cards.get(spec.id),
            }
            for spec in INDUSTRIES.values()
        ]
    }
