# V4 dataset provenance and model cards

Access date for the UCI records and source files: 2026-12-30 UTC. The
serialized model hashes and complete metrics are also stored in
`vercel-app/models/industry/*.json`.

## Banking campaign adoption model

| Item | Record |
| --- | --- |
| Dataset | Bank Marketing, UCI dataset 222 |
| Original publisher | S. Moro, P. Rita, and P. Cortez; UCI Machine Learning Repository |
| Source | [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing) |
| DOI and license | `10.24432/C5K306`; CC BY 4.0 |
| Version and file | UCI `bank-full.csv`; source SHA-256 `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d` |
| Source size and missingness | 45,211 rows, 17 columns, no missing cells in the downloaded file; 5,289 positive rows (11.70%) |
| Target | `y=yes`: the client subscribed to a term deposit after a direct-marketing campaign. This is product adoption, not account attrition. |
| Features | `contact`, `month`, `day`, `campaign`, `pdays`, `previous`, `poutcome` |
| Exclusions | Demographic, account-balance, default, loan, and housing attributes were excluded. `duration` was excluded because it is only known after contact and can leak the campaign outcome. |
| Preprocessing and split | Categorical and numeric pipeline fitted on train only. Stratified, fixed-seed 60/20/20 train/validation/test split; select by validation PR-AUC; evaluate test once. Seed `20261230`. |
| Version | Model `1.0.0`; selected Logistic Regression `C=1`; artifact SHA-256 `8ce615e789a4dd959c4d81b1267376655b43084a21da3e2e3a6988744a685667` |

| Held-out test metric | Model | Majority prior baseline |
| --- | ---: | ---: |
| Rows / positive rate | 9,043 / 11.70% | 9,043 / 11.70% |
| Accuracy | 89.05% | 88.30% |
| Balanced accuracy | 58.30% | 50.00% |
| Precision at 0.5 | 60.76% | 0.00% |
| Recall at 0.5 | 18.15% | 0.00% |
| F1 at 0.5 | 27.95% | 0.00% |
| ROC-AUC | 0.7577 | 0.5000 |
| PR-AUC | 0.3799 | 0.1170 (positive prevalence) |
| Brier score | 0.0881 | 0.1033 |
| Confusion matrix `TN / FP / FN / TP` | `7861 / 124 / 866 / 192` | `7985 / 0 / 1058 / 0` |

The 0.5 cutoff misses most positive outcomes: recall is 18.15%. The score can
support a research exercise about historical campaign response. It should not
be used as a deployable campaign policy without a separate threshold study,
population review, and external validation. The result is not a credit,
lending, eligibility, attrition, or causal model.

## Retail repeat-purchase model

| Item | Record |
| --- | --- |
| Dataset | Online Retail, UCI dataset 352 |
| Original publisher | Daqing Chen; UCI Machine Learning Repository |
| Source | [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) |
| DOI and license | `10.24432/C5BW33`; CC BY 4.0 |
| Version and file | UCI `Online Retail.xlsx`; source SHA-256 `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d` |
| Original dimensions | 541,909 rows and 8 columns; 135,080 missing `CustomerID` values and 1,454 missing descriptions; 4,372 distinct non-missing customer IDs |
| Rows used for cohort construction | 406,829 rows after rows with missing date, customer ID, quantity, or unit price were excluded |
| Target population | Customers with at least one completed purchase in the 180 days before 2011-09-10 |
| Target | At least one completed purchase during the following 90 days (through 2011-12-09). This is repeat purchase, not churn or lifetime value. |
| Cohort | 2,787 customers; 1,721 positive outcomes (61.83%) |
| Features | Recency, orders, spend, units, average order value, distinct products, cancellation lines, and observed tenure; source currency is GBP |
| Preprocessing | Exclude cancelled and nonpositive purchase lines from completed orders; retain cancellation-line count as a lookback feature. Drop customer identifiers after cohort construction. One customer appears in only one split. |
| Split | Stratified customer-level fixed-seed 60/20/20 train/validation/test; select by validation PR-AUC; evaluate test once. Seed `20261230`. |
| Version | Model `1.0.0`; selected Logistic Regression `C=0.1`; artifact SHA-256 `e841a43a7169965be959c7b62f0516a83c10e4233d9f72ad6bab478b6525ac77` |

| Held-out test metric | Model | Majority prior baseline |
| --- | ---: | ---: |
| Rows / positive rate | 558 / 61.83% | 558 / 61.83% |
| Accuracy | 68.82% | 61.83% |
| Balanced accuracy | 66.88% | 50.00% |
| Precision at 0.5 | 74.64% | 61.83% |
| Recall at 0.5 | 75.07% | 100.00% |
| F1 at 0.5 | 74.86% | 76.41% |
| ROC-AUC | 0.7300 | 0.5000 |
| PR-AUC | 0.8295 | 0.6183 (positive prevalence) |
| Brier score | 0.1985 | 0.2360 |
| Confusion matrix `TN / FP / FN / TP` | `125 / 88 / 86 / 259` | `0 / 213 / 0 / 345` |

The held-out model improves PR-AUC over the majority prior baseline by about
21.1 percentage points, but the test set has only 558 customers and the source
is one historical UK retailer. Calibration deciles and test-set permutation
importance are preserved in the model metadata. Results do not establish
general retail performance or causal effects.

## Telecommunications

The existing C.R.A.M. champion and product behavior were preserved. No V4
training or model-artifact replacement was performed because the exact
training-file lineage and reuse rights for the current champion remain
unresolved. The original champion is not represented as a newly rights-cleared
V4 model. See the existing
[`V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md`](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md)
record for the prior lineage evidence. A separately licensed UCI Iranian Churn
dataset exists, but it has a different field schema and population from the
current champion; it was not silently substituted into the 13-field production
workflow.

## SaaS

Prediction remains unavailable. Several openly licensed synthetic SaaS
datasets exist, but they describe fictional businesses and do not establish a
real-world customer outcome distribution or industry performance. They were
not used to make customer-level SaaS predictions. The SaaS profile schema and
CSV analysis work; the registry returns a null model ID and an explicit
availability warning.

## Reproducibility and data handling

Run from the repository root after installing `requirements-training-v4.txt`:

```powershell
python scripts/train_v4_industry_models.py
```

The script uses fixed split and estimator seeds. It selects models on
validation PR-AUC, refits the selected pipeline on train plus validation, then
evaluates the held-out test once. Model JSON contains dataset provenance,
source hash, split sizes, candidate validation scores, test metrics,
calibration deciles, reference profile, and test permutation importance.
Every inference load rechecks the serialized artifact SHA-256 against its
metadata. The raw CSV/XLSX/ZIP files stay in ignored `data/raw/` and are not
committed. `openpyxl` is a training-only dependency.

CC BY 4.0 attribution for the two UCI source datasets is included above and in
the model metadata. No new model was trained from the unresolved production
champion dataset.
