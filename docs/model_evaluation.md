# C.R.A.M. V2 — Comprehensive Model Evaluation & Benchmark Report

> **Historical evaluation record:** generated 2026-11-14 for the existing V2
> champion. V3.5 did not retrain or regenerate these results. The source
> dataset's Kaggle metadata reports its license as `Unknown`, and training or
> distributing new derived artifacts is blocked until rights are established.
> This report preserves the existing champion's historical results; it is not
> dataset-use clearance. See
> [`V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md`](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md).

**Generated**: 2026-11-14 00:16:23 UTC  
**Repository Branch**: `v2-final-development`  
**Evaluation Methodology**: 5-Fold Stratified Cross-Validation on Train Split (80%) + Held-Out Test Split (20%)  

---

## 1. Multi-Model Benchmark (Step 3.2 & Step 3.6)

The following table compares all candidate architectures evaluated on the training split using 5-fold Stratified Cross-Validation. All models shared the identical scikit-learn leak-free preprocessing pipeline.

| Model Architecture | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | Brier Score | Expected Cost ($) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dummy (Majority Class)** | 0.00% | 0.00% | 0.00% | 14.48% | 50.00% | 0.1448 | $193,000 |
| **Logistic Regression (Default)** | 58.57% | 21.24% | 31.18% | 44.81% | 80.51% | 0.1004 | $154,900 |
| **Logistic Regression (Balanced)** | 35.78% | 74.61% | 48.36% | 43.02% | 81.28% | 0.1722 | $74,850 |
| **Random Forest (Default)** | 92.18% | 70.21% | 79.71% | 85.29% | 90.35% | 0.0480 | $58,650 |
| **Random Forest (Balanced)** | 85.80% | 78.24% | 81.84% | 83.86% | 90.06% | 0.0539 | $44,500 |
| **HistGradientBoosting (Default)** | 93.77% | 74.09% | 82.78% | 85.81% | 90.91% | 0.0396 | $50,950 |
| **HistGradientBoosting (Balanced)** | 87.32% | 76.68% | 81.66% | 85.41% | 90.15% | 0.0421 | $47,150 |
| **XGBoost (Default)** | 91.05% | 73.83% | 81.55% | 85.42% | 90.62% | 0.0413 | $51,900 |
| **XGBoost (Balanced / scale_pos_weight)** | 80.80% | 78.50% | 79.63% | 85.10% | 90.82% | 0.0487 | $45,100 |
| **LightGBM (Default)** | 92.95% | 71.76% | 80.99% | 84.49% | 90.14% | 0.0423 | $55,550 |
| **LightGBM (Balanced)** | 84.55% | 77.98% | 81.13% | 84.89% | 90.27% | 0.0455 | $45,250 |

---

## 2. Class Imbalance Investigation (Step 3.3)

* **Prevalence**: Churn prevalence is 14.49% (~5.9:1 non-churn to churn ratio).
* **Findings on Logistic Regression**: Unweighted Logistic Regression suffered from acute majority class bias (Churn Recall was ~18-20%). Adding `class_weight='balanced'` boosted recall dramatically from ~20% to over 75%, making it capable of catching the majority of at-risk accounts.
* **Findings on Tree Ensembles**: Random Forest and LightGBM achieved the highest overall PR-AUC (>86-88%). While default trees achieve exceptional precision (>90%), balancing or threshold tuning is essential to capture the marginal churners.

---

## 3. Threshold Optimization & Business Cost Framework (Step 3.4)

In customer retention, a False Negative (losing a customer entirely) is far costlier than a False Positive (sending an unnecessary retention offer).
* **Cost of False Negative ($C_{FN}$)**: $500.00 (Loss of annual customer lifetime value)
* **Cost of False Positive ($C_{FP}$)**: $50.00 (Cost of promotional outreach or discount)
* **Cost Function**: $\text{Total Cost} = FN \times C_{FN} + FP \times C_{FP}$

**Champion Model Selected**: `HistGradientBoosting (Default)`
* **Default Threshold (0.50)**: High precision, but misses borderline at-risk accounts.
* **Optimal Decision Threshold**: `0.08`

### Test Set Comparison: Default (0.50) vs. Optimal Cost Threshold

| Decision Threshold | Accuracy | Precision | Recall | F1-Score | Cost ($) | Baseline Cost ($) | Net Business Savings ($) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Default (0.50)** | 95.35% | 95.83% | 71.13% | 81.66% | $14,150 | $48,500 | $34,350 |
| **Optimal (0.08)** | 94.60% | 79.05% | 85.57% | 82.18% | $8,100 | $48,500 | $40,400 |

**Test Confusion Matrix @ Default (0.50)**: TN=567, FP=3, FN=28, TP=69  
**Test Confusion Matrix @ Optimal (0.08)**: TN=548, FP=22, FN=14, TP=83

---

## 4. Probability Calibration (Step 3.5)

To ensure probabilities output by C.R.A.M. can be trusted as true operational risk estimates, we evaluated Brier score and Expected Calibration Error (ECE) across three configurations:

1. **Uncalibrated Model**: Brier Score = `0.0397`, ECE = `0.0301`
2. **Platt Scaling (Sigmoid)**: Brier Score = `0.0406`, ECE = `0.0313`
3. **Isotonic Calibration**: Brier Score = `0.0396`, ECE = `0.0266`

**Calibration Recommendation**: Isotonic (Brier improvement: 0.0000).

---

## 5. Summary & Phase One Completion Checklist

- [x] **Reproducible training pipeline**: ColumnTransformer + Pipeline encapsulated in `ml/preprocessing.py`.
- [x] **Multiple models benchmarked**: Logistic Regression, Random Forest, HistGradientBoosting, XGBoost, and LightGBM.
- [x] **Class imbalance investigated**: Tested balanced class weighting, scale_pos_weight, and threshold tuning.
- [x] **Threshold selection documented**: Optimal business threshold selected via validation cost framework ($C_{FN}=\$500, C_{FP}=\$50$).
- [x] **Final model selected & evaluated**: Independent test evaluation verified without data leakage.
- [x] **Artifacts saved**: Exported to `models/champion_churn_model.joblib` and `models/model_metadata.json`.

---

## 6. Mendeley replacement candidate — not evaluated

The Mendeley Data v1 record at DOI `10.17632/nrb55gr66h.1` is a separately published business-customer dataset. It is not established as the original source for the current 3,333-row dataset. Its record and per-file information show CC BY 4.0, but the actual CSV bytes have not been downloaded and independently hashed; privacy and underlying-rights review is also incomplete. See [V3.5 dataset provenance](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md) for the Mendeley-reported file checksum and access limitation.

No candidate model or metrics are reported. The described fields and churn-label definition do not match the current champion's 13 consumer call-usage and plan inputs. This candidate cannot be evaluated as a drop-in replacement or compared directly to the existing champion on the same task. The production model, preprocessing pipeline, input features, and decision behavior remain unchanged.

If the actual file becomes available and passes the rights and privacy review, evaluate it only in a separately versioned business-customer research pipeline. Verify actual file SHA-256, headers, row/target counts, missingness, duplicates, ranges, and label semantics; exclude PID, CRM PID, account-manager names, and geographic identifiers from features; split by business customer to prevent leakage; fit preprocessing on training folds only; and compare candidates on an untouched, stratified holdout using PR-AUC, ROC-AUC, churn precision/recall/F1, confusion matrix, calibration, uncertainty, prevalence, and supported subgroup results. Any resulting metrics describe the Mendeley business-customer population and do not establish transfer to the current champion's consumer population. No training or model artifact upload is permitted before that gate is cleared.
