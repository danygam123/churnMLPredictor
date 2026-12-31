# V4 dataset provenance and model cards

The JSON files in `vercel-app/models/industry/` contain source hashes, artifact hashes, feature lists, split details, metrics, calibration bins and permutation importance. All results below describe the recorded historical test splits.

## Telecommunications

[UCI Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset), DOI `10.24432/C5JW3Z`, is distributed under CC BY 4.0. The 3,150 rows contain 495 positive churn labels. The source describes attributes from months 1–9 and churn status at month 12. The model uses service usage, complaints, tenure, charge band and tariff. Age, age group, status and customer value are excluded. The source CSV SHA-256 is `90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`.

The new model is a separate research task. The existing champion uses a different 13-field schema and its exact training source and reuse rights remain unresolved. The UCI dataset cannot support a same-record comparison with that champion. Its result is a separate held-out benchmark, and the existing champion was preserved. The new model's artifact hash is `93e8b63d406182d56b97f55bf14398d90c9dbd91a9143e3d5e6c76d1a823bbcf`.

## Banking and financial services

[Credit Card customers](https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers), Kaggle dataset 982921 version 1, is marked CC0 in the uploader's metadata. Sakshi Goyal attributes the file to Analyttica LEAPS. The original institution, collection dates and underlying source terms are undisclosed. The 10,127 rows include 1,627 `Attrited Customer` labels. This supports a retrospective benchmark of the recorded label. It lacks a dated prediction point for prospective validation. The model excludes client IDs, source prediction columns, demographics, balances and credit limits. The CSV SHA-256 is `c91b525a2a6755a1b0b80dad1d0d008ca97ec4df34552c8f47ffa12b6184b779`. The artifact hash is `0f7e27dd906cc7fd97b6943a8386177f5417a1e58b8653387c5e306074b1f735`.

[UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing), DOI `10.24432/C5K306`, is CC BY 4.0. S. Moro, P. Rita and P. Cortez provide 45,211 campaign records, including 5,289 subscriptions. The separate task predicts term-deposit uptake. It excludes contact duration and demographic and credit fields. The CSV hash is `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d` and the artifact hash is `8ce615e789a4dd959c4d81b1267376655b43084a21da3e2e3a6988744a685667`.

## E-commerce and retail

[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), Daqing Chen, DOI `10.24432/C5BW33`, is CC BY 4.0. The workbook has 541,909 lines, including 135,080 without customer IDs. A fixed snapshot on 2011-09-10 creates 2,787 customers with a completed purchase in the preceding 180 days. The following 90 days define repeat purchase and gross completed-purchase revenue in GBP. Cancellation lines are excluded from revenue and counted separately in the lookback. Customer IDs are used for aggregation and excluded from model features.

The repeat task predicts at least one completed purchase, with 1,721 positive customers. The revenue task estimates gross purchase-line revenue in the defined window. It excludes costs, future periods, discounting and profit. A lifetime-value estimate requires a longer observation design and defensible assumptions about future margins and retention. One retailer and one snapshot limit generalization.

The workbook SHA-256 is `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`. The repeat artifact hash is `e841a43a7169965be959c7b62f0516a83c10e4233d9f72ad6bab478b6525ac77` and the revenue artifact hash is `a0e6d3280b22bf52e3598e7792818649785274b71bbb95e159da3883876cdb46`.

## SaaS

No suitable real-world customer-level SaaS outcome dataset with documented reuse rights was verified. Synthetic practice datasets do not establish real-world predictive validity. The studio provides schema validation and descriptive analysis. The model registry reports prediction as unavailable.

## Evaluation

Classification uses fixed-seed stratified 60/20/20 splits, selection by validation PR-AUC and a final fit on train plus validation. Retail splits are by customer. Metrics use the held-out test split and a 0.5 threshold for precision, recall and F1. The bank attrition source lacks a temporal cutoff. No model has external prospective validation.

| Task | Test rows | Positive rate | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Telecom churn | 630 | 0.1571 | 0.8948 | 0.9785 | 0.7692 | 0.9091 | 0.8333 | 0.0464 |
| Card attrition | 2,026 | 0.1604 | 0.9245 | 0.9823 | 0.8418 | 0.8677 | 0.8545 | 0.0354 |
| Deposit uptake | 9,043 | 0.1170 | 0.3799 | 0.7577 | 0.6076 | 0.1815 | 0.2795 | 0.0881 |
| Repeat purchase | 558 | 0.6183 | 0.8295 | 0.7300 | 0.7464 | 0.7507 | 0.7486 | 0.1985 |

The constant prior's PR-AUC equals the positive rate shown. The selected models are balanced random forests for telecom and card attrition, and logistic regression for uptake and repeat purchase. The uptake model has low recall at the displayed threshold.

Revenue uses a customer split stratified by zero versus positive future revenue. Candidate selection uses validation MAE. On 558 held-out customers the selected random forest had MAE £779.44, RMSE £5,022.62 and R² 0.3971. The median baseline had MAE £1,061.44 and RMSE £6,522.48. Large revenue outliers contribute to the high RMSE.

## Rebuilding

Install `requirements-training-v4.txt` and obtain the source files from the records above. Place them under `data/raw/iranian-churn/unpacked/Customer Churn.csv`, `data/raw/bank-churners/unpacked/BankChurners.csv`, `data/raw/bank-marketing/bank-full.csv` and `data/raw/online-retail/Online Retail.xlsx`. Run `python scripts/train_v4_industry_models.py` from the repository root. Raw files remain outside Git. The script records dates and hashes in the generated metadata. Library and platform versions can affect serialized artifact bytes.
