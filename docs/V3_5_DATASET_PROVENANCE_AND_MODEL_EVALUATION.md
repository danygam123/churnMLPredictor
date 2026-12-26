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

The candidate Kaggle distribution record is `becksddf/churn-in-telecoms-dataset`. Kaggle's public metadata identifies the title as “Churn in Telecom's dataset,” but its description is empty. The historical root `train_model.py` also names opaque Google Drive IDs for the splits: `churn-20.csv` → `1rNbCnwc4RfNxcZZfMuWjJPK8QSivVumx` and `churn-80.csv` → `1wsx-kXJVImWHaTpRjXsFPU5UU1lWAvKZ`. Metadata-only HTTP `HEAD` checks returned 56,329 and 223,998 bytes respectively, matching the local file lengths; this does not prove byte identity, uploader authority, or a license. The script's old download path is now blocked.

The 2019 O'Reilly book companion calls a similarly named Orange Telecom dataset and links to `churn-bigml-80.csv` and `churn-bigml-20.csv` on BigML's S3 bucket. This is a documented candidate lineage, not proof that the local files are byte-identical to those S3 objects or that the uploader had rights to redistribute the data. A published paper also identifies a Kaggle source. The official KDD Cup 2009 pages describe a larger competition dataset; they do not establish rights for this 3,333-row, 20-column derivative.

Before any new training, obtain an accessible license or written permission from the rights holder that clearly permits downloading/reuse, modification, model training, and the intended distribution of trained weights. Record attribution and any redistribution restrictions. If this cannot be established, the dataset remains blocked for retraining; any replacement data/model work requires its own approved scope and rights review.

References: [Kaggle dataset page](https://www.kaggle.com/datasets/becksddf/churn-in-telecoms-dataset), [published lineage discussion](https://www.mdpi.com/2076-3417/11/11/4742), [official KDD Cup data](https://kdd.org/kdd-cup/view/kdd-cup-2009/Data) and [competition rules](https://kdd.org/kdd-cup/view/kdd-cup-2009/Rules), [book companion description](https://www.oreilly.com/library/view/machine-learning-with/9781789345070/e677b162-b0b4-489e-b508-88e1c31fce19.xhtml).

### Direct license check and alternative dataset review (2026-12-26)

The public Kaggle metadata API for the exact `becksddf/churn-in-telecoms-dataset` source was queried on 2026-12-26. It returned `licenseName: Unknown`, owner reference `becksddf`, version 1, last update `2017-09-25T03:27:24.953Z`, `totalBytes: 310007`, an empty description, and an empty file list. The local uncompressed CSV files total 280,327 bytes; the API's total size and empty file list do not provide per-file identity or hashes. The public Kaggle page did not expose a readable dataset-specific license statement. No accessible uploader statement or rights-holder permission was found in the reviewed sources.

Kaggle's [Terms of Use](https://www.kaggle.com/terms) are effective June 22, 2025. They describe platform licenses for public user submissions and require users to respect restrictions and the rights of content owners. Kaggle's [Community Guidelines](https://www.kaggle.com/community-guidelines) prohibit misrepresenting or violating a source's license or terms. Those platform rules do not identify a license for this dataset, verify that this uploader could grant downstream rights, or clearly resolve the intended model training and distribution rights. They do not clear the dataset for this project.

The [O'Reilly book companion page](https://www.oreilly.com/library/view/machine-learning-with/9781789345070/e677b162-b0b4-489e-b508-88e1c31fce19.xhtml) names the Orange Telecom dataset and links to the two similarly named BigML S3 files, but gives no dataset license or model-use grant. Metadata-only HTTP `HEAD` requests to both linked S3 objects returned `403 Forbidden` on 2026-12-26. No file was downloaded. The [KDD Cup 2009 rules](https://kdd.org/kdd-cup/view/kdd-cup-2009/Rules) state that its competition data were available to registered participants and describe small/large versions with 230/15,000 variables; the [KDD data page](https://kdd.org/kdd-cup/view/kdd-cup-2009/Data) does not supply a license for this cleaned 20-column dataset. These sources do not prove that the local files are the same data or grant rights to reuse the derivative.

**Rights result: BLOCKED / unresolved.** There is no basis to claim this dataset is cleared for use. Do not retrain from it or publish/upload derived model artifacts while these rights remain unresolved. The current champion is retained as an existing artifact; its presence does not establish permission for new training or redistribution. No remote dataset content was downloaded in this review; existing local CSVs were read by the verifier, and the Drive/S3 checks were `HEAD` requests only.

One legally licensed telecom-churn dataset was identified: [UCI Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset), licensed CC BY 4.0 with attribution. UCI describes 3,150 rows and 13 feature columns. Its features (call failures, SMS frequency, complaints, tariff plan, subscription length, and related fields) do not match C.R.A.M.'s existing 13 inputs (daily/evening/night/international calling and plan fields). It is not a drop-in retraining dataset and cannot serve as a like-for-like champion comparison without changing feature definitions and the product input schema. That work is outside the V3.5 preservation scope.

The current data-rights gate therefore remains **BLOCKED** for a V3.5 candidate retrain. No data were downloaded during this review, no training was run, and the production champion was not changed. UCI Iranian Churn remains a distinct, differently structured dataset and is not a V3.5 substitute.

Additional reference: [Kaggle metadata for the exact source](https://www.kaggle.com/api/v1/datasets/view/becksddf/churn-in-telecoms-dataset) and [UCI dataset license and feature definitions](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset).

### Local verification run and known feature discrepancy

The local-only verifier is `scripts/verify_dataset_provenance.py`. Run it from the repository root with `python scripts/verify_dataset_provenance.py`. It does not access the network, print data rows, download data, or train a model. It checks the recorded per-file SHA-256 hashes and byte lengths, exact raw column order, row counts, nulls, duplicate rows, target counts, metadata counts/rate, serving input/feature definitions, charge rates, and known raw-to-serving charge differences. Missing files or unexpected changes return a nonzero exit code.

The 2026-12-26 run passed the two file hashes, row counts, 20-column schema, no-null/no-duplicate checks, combined counts, and metadata/serving feature consistency. It also confirmed a known discrepancy: raw charge values are exactly $0.01 above the serving formula in 84 day-charge, 62 evening-charge, 58 night-charge, and 13 international-charge cells. The reason is not established. The source files were not changed. The verifier records those counts as an invariant so future changes are visible; this is a documented feature consistency limitation, not a rights finding.

The verification results establish local file integrity and internal consistency only. They do not establish upstream identity, lawful source, license compatibility, permission to train, or permission to distribute trained weights.

## Reproducible evaluation gate

After rights approval:

1. Preserve the current champion artifact and metadata as the fixed comparator.
2. Record source URL/version, license, download timestamp, raw SHA-256, schema, target definition, class balance, missingness, duplicates, and any transformations.
3. Use a fixed, stratified train/validation/test split with a recorded seed. Fit all preprocessing only on training data; avoid leakage across related customer records.
4. Train through the reviewed repository workflow and log environment/dependency versions, code revision, data fingerprint, parameters, and metrics to local MLflow. Hosted MLflow is optional and must meet the $0/no-payment-method and authorized-account constraints before use.
5. Compare on the same untouched test set: PR-AUC, ROC-AUC, churn precision/recall/F1, confusion matrix, calibration, subgroup behavior where support is adequate, and operational threshold behavior. Include uncertainty and class prevalence.
6. Review false-positive and false-negative examples and prediction distribution. Do not promote based on accuracy alone.
7. Promote only after a documented review finds material improvement without unacceptable regressions. The MLflow alias is not a production deployment; update the bundled artifact through code review and verify rollback.

No candidate has been trained or compared in this milestone. The production champion remains unchanged.
