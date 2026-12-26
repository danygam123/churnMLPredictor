# V3.5 Dataset Provenance and Model Evaluation

**Decision:** retraining is blocked pending verifiable dataset rights. The existing champion remains unchanged.

## Local data inventory

Two local files were inspected without modifying them:

| File | Rows | Columns | Churn / no churn | Nulls | Duplicate rows | Bytes | SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| `data/raw/churn-80.csv` | 2,666 | 20 | 388 / 2,278 | 0 | 0 | 223,998 | `b8bbd0099748ba3b0f337538cfa5997b5255bdc23c35144ffabba3cafb192550` |
| `data/raw/churn-20.csv` | 667 | 20 | 95 / 572 | 0 | 0 | 56,329 | `c73bb8e7a47c8fced62ddef54741bbbc4005243fb40a65996360337844fd17f7` |

The files total 3,333 rows and match the split names and champion dataset metadata hashes. The record is a local integrity check, not a quality guarantee or rights determination.

## Provenance and rights

The apparent public lineage points to Kaggle's `becksddf/churn-in-telecoms-dataset`, with derivative descriptions referencing BigML and the book *Discovering Knowledge in Data*. A published paper also identifies a Kaggle source. The official KDD Cup 2009 data page describes a different competition dataset and does not itself establish rights for this 3,333-row derivative. The Kaggle owner page and original downloadable file were not accessible during this audit; the exact license and any downstream terms are therefore unverified.

Before training, obtain an accessible license or written permission from the rights holder that clearly permits downloading/reuse, modification, model training, and the intended distribution/commercial use of trained weights. Record attribution and any redistribution restrictions. If this cannot be established, select another dataset with documented compatible rights and redo the data validation.

References: [Kaggle dataset page](https://www.kaggle.com/datasets/becksddf/churn-in-telecoms-dataset), [published lineage discussion](https://www.mdpi.com/2076-3417/11/11/4742), [official KDD Cup data](https://kdd.org/kdd-cup/view/kdd-cup-2009/Data) and [competition rules](https://kdd.org/kdd-cup/view/kdd-cup-2009/Rules), [book companion description](https://www.oreilly.com/library/view/machine-learning-with/9781789345070/e677b162-b0b4-489e-b508-88e1c31fce19.xhtml).

### Direct license check and alternative dataset review (2026-12-26)

The public Kaggle metadata API for the exact `becksddf/churn-in-telecoms-dataset` source reports `licenseName: Unknown` and a last update of 2017-09-25. The Kaggle page does not expose a readable license statement in the available page response. The companion book page identifies the `churn-bigml-80.csv` and `churn-bigml-20.csv` files, but does not grant dataset or model-use rights. Public availability and research citations do not establish permission.

One legally licensed telecom-churn dataset was identified: [UCI Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset), licensed CC BY 4.0 with attribution. UCI describes 3,150 rows and 13 feature columns. Its features (call failures, SMS frequency, complaints, tariff plan, subscription length, and related fields) do not match C.R.A.M.'s existing 13 inputs (daily/evening/night/international calling and plan fields). It is not a drop-in retraining dataset and cannot serve as a like-for-like champion comparison without changing feature definitions and the product input schema. That work is outside the V3.5 preservation scope.

The current data-rights gate therefore remains **BLOCKED** for a V3.5 candidate retrain. No data were downloaded during this review, no training was run, and the production champion was not changed. If the original Orange/BigML usage rights cannot be established, the UCI dataset is a possible input to a separately scoped model/schema revision.

Additional reference: [Kaggle metadata for the exact source](https://www.kaggle.com/api/v1/datasets/view/becksddf/churn-in-telecoms-dataset) and [UCI dataset license and feature definitions](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset).

## Reproducible evaluation gate

After rights approval:

1. Preserve the current champion artifact and metadata as the fixed comparator.
2. Record source URL/version, license, download timestamp, raw SHA-256, schema, target definition, class balance, missingness, duplicates, and any transformations.
3. Use a fixed, stratified train/validation/test split with a recorded seed. Fit all preprocessing only on training data; avoid leakage across related customer records.
4. Train through the repository's documented workflow and log environment/dependency versions, code revision, data fingerprint, parameters, and metrics to the private MLflow service.
5. Compare on the same untouched test set: PR-AUC, ROC-AUC, churn precision/recall/F1, confusion matrix, calibration, subgroup behavior where support is adequate, and operational threshold behavior. Include uncertainty and class prevalence.
6. Review false-positive and false-negative examples and prediction distribution. Do not promote based on accuracy alone.
7. Promote only after a documented review finds material improvement without unacceptable regressions. The MLflow alias is not a production deployment; update the bundled artifact through code review and verify rollback.

No candidate has been trained or compared in this milestone. The production champion remains unchanged.
