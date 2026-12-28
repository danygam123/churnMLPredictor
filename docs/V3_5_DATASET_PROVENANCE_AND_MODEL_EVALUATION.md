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

### Historical source confirmation and downloaded-file verification (2026-12-27 UTC)

**Historical source identification:** the project owner confirms that the Mendeley v1 dataset below was used in the original C.R.A.M. project. The attached local CSV was independently hashed and matches the SHA-256 published for the Mendeley file exactly. This identifies the historical project dataset and binds the obtained bytes to the Mendeley v1 file. It does **not** establish that the current 3,333-row champion training files were derived from this CSV: their row counts, file hashes, and schemas differ, and no split or transformation chain connects them. Keep the original-project source and the current champion's training-data lineage as separate findings.

The [Mendeley Data record](https://data.mendeley.com/datasets/nrb55gr66h/1) identifies *Customer Churn Dataset containing real records from a leading Bulgarian telecom operator, specifically for business customers, including small, medium, and large companies*, contributor Dimitar Tokmakov, version 1, DOI `10.17632/nrb55gr66h.1`, published 2024-11-11. The [version-1 file listing](https://data.mendeley.com/public-api/datasets/nrb55gr66h/files?folder_id=root&version=1&%24start=0&%24limit=1000) and [per-file information page](https://data.mendeley.com/datasets/nrb55gr66h/1/files/b08ac481-bae7-4ea6-bfba-1cb2f920d4d9) report one CSV and display CC BY 4.0:

| File | Mendeley file ID | Published bytes | Published SHA-256 | Local bytes | Independently calculated SHA-256 | Result |
| --- | --- | ---: | --- | ---: | --- | --- |
| `Baza customer Telecom v2.csv` | `b08ac481-bae7-4ea6-bfba-1cb2f920d4d9` | 543,753 | `36509d631e29a70e4a6e01c0deef42f47d35c112ea29d94b21b67b0a2e26c523` | 543,753 | `36509d631e29a70e4a6e01c0deef42f47d35c112ea29d94b21b67b0a2e26c523` | **Exact match** |

The dataset page describes 8,454 instances and 14 attributes plus one target. The downloaded CSV parses as **8,453 data rows and 14 columns total**, including `CHURN`; that is 13 non-target columns plus the target. The row count and total-column description therefore differ from the actual file by one row and one column, and that discrepancy is retained as a data-quality note.

The actual header is `PID`, `CRM_PID_Value_Segment`, `EffectiveSegment`, `Billing_ZIP`, `KA_name`, `Active_subscribers`, `Not_Active_subscribers`, `Suspended_subscribers`, `Total_SUBs`, `AvgMobileRevenue ` (the header has a trailing space), `AvgFIXRevenue`, `TotalRevenue`, `ARPU`, and `CHURN`. CSV values are stored as text; semantic inspection shows identifiers/segments/name and target fields are categorical or identifier-like, while billing ZIP, subscriber counts, revenue, and ARPU are numeric-looking. All 8,453 rows parsed with 14 fields; there were no malformed rows or exact duplicate rows. Target counts are 7,904 `No` and 549 `Yes` (6.49% positive). `PID` has 8,436 distinct nonempty values, so 17 identifier appearances repeat; identifier values are not recorded here. `KA_name` has 12 distinct nonempty categories; names are intentionally not reproduced.

| Field | Missing cells |
| --- | ---: |
| `CRM_PID_Value_Segment` | 5 |
| `Billing_ZIP` | 2 |
| `Not_Active_subscribers` | 4,149 |
| `Suspended_subscribers` | 8,101 |
| `ARPU` | 1 |

All other columns have no missing cells. The three subscriber components sum to `Total_SUBs` on all 218 rows with all components present. Treating blanks as zero also makes the total match on all 8,453 rows, but the file does not define whether blanks mean zero or unknown, so no imputation is made. No negative subscriber counts were found. These checks do not validate the business meaning or accuracy of the source values.

### Licensing, attribution, privacy, and use gate

The Mendeley record and file view display **CC BY 4.0** for this CSV. If the file is reused or adapted, attribute Dimitar Tokmakov and the dataset title, link to the [Mendeley record](https://data.mendeley.com/datasets/nrb55gr66h/1) and [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/), identify changes, and do not imply endorsement. The license terms do not themselves establish that all underlying record, privacy, publicity, or other rights were available to the contributor. Mendeley's [dataset requirements](https://data.mendeley.com/faq) exclude sensitive information such as exact names. The actual CSV has a nonempty `KA_name` field, as well as business/CRM identifiers and billing ZIP information. Do not publish those values or use those fields as model inputs. The record's displayed license is evidence of the file-level license, but possible personal-data and underlying-rights issues remain unresolved; do not describe the dataset as cleared for C.R.A.M. model use.

For any separately approved research pipeline, exclude `PID`, `CRM_PID_Value_Segment` (ambiguous combined identifier/segment field), `KA_name`, and `Billing_ZIP`. Review `EffectiveSegment` and aggregated subscriber/revenue fields for business confidentiality and re-identification risk before use. Preserve the original file only in its authorized local location; it was not copied into or committed to Git. No retraining or derived-model upload was performed.

### Compatibility with the current champion

The current champion's local `churn-80.csv` and `churn-20.csv` files contain 2,666 and 667 rows respectively (3,333 total), have 20 columns, and match their separately recorded SHA-256 hashes. Their existing target counts total 483 churn rows. They are not byte-identical to the 8,453-row Mendeley CSV, and no row mapping, source hash, or reproducible Mendeley-to-split transformation exists. The train/test split cannot be reproduced from the Mendeley file with the evidence in this repository.

The current `INPUT_FEATURES` in `vercel-app/ml/preprocessing.py` are account length, international-plan and voicemail-plan indicators, voicemail message count, day/evening/night/international minutes and calls, and customer-service calls. The serving pipeline derives four charge features from minutes, producing 17 model features. The Mendeley file instead contains business account/CRM and location fields, subscriber counts, revenue and ARPU fields, and `CHURN`. Its target is described as whether a business customer churned to another telecom. None of the current 13 inputs or their corresponding call-usage fields appear in the Mendeley CSV. The population and target semantics also differ. The file is **not compatible with the current champion pipeline**, and the existing champion artifacts cannot be reproduced from it by the documented preprocessing and split. A separate business-customer pipeline, privacy review, and population-specific holdout evaluation would be required; its metrics would not be a like-for-like champion comparison. No production features, preprocessing, model behavior, or artifact was changed.

The Kaggle `Unknown` license investigation remains relevant to the separate 3,333-row files associated with the current champion. The Mendeley source identification does not clear those files or authorize new model training/weight distribution. Preserve the champion and both training guards. Before any future model work, resolve the current champion data rights, resolve Mendeley personal-data and underlying-rights questions with authoritative evidence, then obtain separate approval for a reproducible pipeline and evaluation plan.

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
