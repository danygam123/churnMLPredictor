"""Build small attributed examples from the three UCI sources already on disk."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from train_v4_industry_models import build_retail_cohort

OUT = ROOT / "vercel-app" / "public" / "samples"
RAW = ROOT / "data" / "raw"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    telecom = pd.read_csv(RAW / "iranian-churn" / "unpacked" / "Customer Churn.csv")
    telecom.columns = telecom.columns.str.strip().str.replace(r"\s+", " ", regex=True).str.casefold()
    telecom = telecom.rename(columns={
        "call failure": "call_failures", "complains": "complains",
        "subscription length": "subscription_length_months", "charge amount": "charge_amount_band",
        "seconds of use": "seconds_of_use", "frequency of use": "call_frequency",
        "frequency of sms": "sms_frequency", "distinct called numbers": "distinct_called_numbers",
        "tariff plan": "tariff_plan",
    })
    telecom["tariff_plan"] = telecom["tariff_plan"].map({1: "pay_as_you_go", 2: "contract"})
    telecom["complains"] = telecom["complains"].map({0: "false", 1: "true"})
    fields = ["call_failures", "complains", "subscription_length_months", "charge_amount_band",
              "seconds_of_use", "call_frequency", "sms_frequency", "distinct_called_numbers", "tariff_plan", "churn"]
    telecom[fields].sample(n=100, random_state=42).to_csv(OUT / "telecom.csv", index=False)
    bank = pd.read_csv(RAW / "bank-marketing" / "bank-full.csv", sep=";")
    bank[["contact", "month", "day", "campaign", "pdays", "previous", "poutcome", "y"]].sample(
        n=100, random_state=42).to_csv(OUT / "banking.csv", index=False)
    _, retail = build_retail_cohort(RAW / "online-retail" / "Online Retail.xlsx")
    retail.sample(n=100, random_state=42).to_csv(OUT / "retail.csv", index=False)


if __name__ == "__main__":
    main()
