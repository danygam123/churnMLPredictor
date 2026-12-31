# V4 dataset provenance and model cards

## Served sources

| Source | Evidence and attribution | Use |
| --- | --- | --- |
| [Iranian Churn](https://doi.org/10.24432/C5JW3Z) | Iranian Churn (2020), UCI Machine Learning Repository, CC BY 4.0 | Telecom churn research |
| [Bank Marketing](https://doi.org/10.24432/C5K306) | Moro, Rita and Cortez (2014), UCI Machine Learning Repository, CC BY 4.0 | Deposit campaign uptake |
| [Online Retail](https://doi.org/10.24432/C5BW33) | Chen (2015), UCI Machine Learning Repository, CC BY 4.0 | Repeat purchase and 90-day gross revenue |

The UCI source pages identify the license and provide citation information. The sample library contains 100 reproducibly selected rows per source or derived retail cohort. The extracts omit customer identifiers and use model feature names. The retail extract contains both documented 90-day outcomes. The selected task determines which outcome is mapped.

The sample builder reads the locally supplied source files and creates the extracts. Raw source files remain outside Git. Source hashes and split details are recorded in each model card under `vercel-app/models/industry`.

## Historical sources

The legacy telecom feature names resemble the public BigML churn example. [BigML's dataset documentation](https://static.bigml.com/static/pdf/BigML_Datasets.pdf) describes a 3,333-row telecom example. This does not establish the exact training file, its lineage, or reuse rights for the saved champion. The deployable artifact and associated example rows were removed from the V4 application and retained in a local historical backup.

The [Kaggle credit-card listing](https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers) identifies the uploader as Sakshi Goyal. Its metadata labels the upload CC0 and attributes the source to Analyttica LEAPS. A [published thesis](https://thesis.eur.nl/pub/59105/Emilia-Setyanda-447371-Master-s-Thesis.pdf) also attributes the data to Analyttica TreasureHunt LEAPS. Neither establishes the original institution, underlying license, or a dated prediction cutoff. The historical artifact is excluded from serving and training. No card-attrition sample is distributed.

## Held-out results

| Task | Test rows | PR-AUC | Positive rate | ROC-AUC | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Telecom churn | 630 | 0.8948 | 0.1571 | 0.9785 | 0.7692 | 0.9091 |
| Deposit uptake | 9,043 | 0.3799 | 0.1170 | 0.7577 | 0.6076 | 0.1815 |
| Repeat purchase | 558 | 0.8295 | 0.6183 | 0.7300 | 0.7464 | 0.7507 |

The 90-day revenue model achieved MAE £779.44 and R² 0.3971 on 558 customers. The median baseline MAE was £1,061.44. Large revenue values contribute to forecast errors.

The telecom model uses first-nine-month features and month-12 churn. The bank model predicts historical campaign subscription using campaign fields and excludes call duration. Retail models use a fixed historical snapshot, a prior 180-day observation window, and a following 90-day outcome window. The model cards describe the exact schemas, preprocessing, split methods, metrics, and limitations.

These evaluations concern distinct historical populations. They do not establish accuracy on a new institution or prove that an intervention changes outcomes.
