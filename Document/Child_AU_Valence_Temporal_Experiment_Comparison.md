# Child AU -> Valence Temporal Experiment Comparison

## Decision

- Fold 2's main error source is a positive prediction bias, concentrated most strongly in group `E01`.
- The regularized TCN regressor is the best regression replacement: overall MAE improves from 0.1772 to 0.1757, and Fold 2 MAE improves from 0.2213 to 0.1871.
- The dedicated temporal classifier is the best classification experiment overall: Macro F1 improves from 0.5151 to 0.5652.
- The classifier does not solve Fold 2 yet: Fold 2 Macro F1 is 0.4314, so it should not replace the regression path for Fold 2-sensitive evaluation.

## Overall Comparison

| model | task | mae | rmse | r2 | accuracy | balanced_accuracy | macro_f1 | fold2_mae | fold2_macro_f1 | fold2_note |
|---|---|---|---|---|---|---|---|---|---|---|
| tiny_tcn_regressor | regression | 0.1772 | 0.2258 | 0.2587 | 0.5566 | 0.5222 | 0.5151 | 0.2213 |  | Strong positive bias on E01/E09/E16 |
| regularized_tcn_huber | regression | 0.1757 | 0.2235 | 0.2740 | 0.5371 | 0.5038 | 0.4958 | 0.1871 |  | Best Fold 2 regression improvement, but weaker class F1 |
| tcn_classifier | classification |  |  |  | 0.6078 | 0.5640 | 0.5652 |  | 0.4314 | Best overall classifier, but Fold 2 still below baseline target |

## Fold 2 Class Distribution

| model | frame_count | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|
| tiny_tcn_regressor | 119 | 59 | 31 | 29 | 6 | 32 | 81 |
| regularized_tcn_huber | 119 | 59 | 31 | 29 | 13 | 47 | 59 |
| tcn_classifier | 119 | 59 | 31 | 29 | 28 | 30 | 61 |

## Fold 2 Baseline Group Regression

| group_id | frame_count | mae | bias | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|---|---|
| E01 | 51 | 0.3206 | 0.3175 | 26 | 9 | 16 | 1 | 5 | 45 |
| E09 | 34 | 0.1509 | 0.1292 | 15 | 11 | 8 | 3 | 12 | 19 |
| E16 | 34 | 0.1428 | 0.1428 | 18 | 11 | 5 | 2 | 15 | 17 |

## Fold 2 Regularized TCN Group Regression

| group_id | frame_count | mae | bias | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|---|---|
| E01 | 51 | 0.2916 | 0.2893 | 26 | 9 | 16 | 0 | 3 | 48 |
| E09 | 34 | 0.1365 | 0.0895 | 15 | 11 | 8 | 3 | 20 | 11 |
| E16 | 34 | 0.0811 | 0.0442 | 18 | 11 | 5 | 10 | 24 | 0 |

## Interpretation

- Original TCN over-predicts positive frames in Fold 2: only 29 true positive frames but 81 predicted positive frames.
- Stronger regularization reduces the Fold 2 positive collapse: predicted positives fall from 81 to 59, and predicted negatives rise from 6 to 13.
- Direct classification improves the global class objective, but still predicts too few negatives in Fold 2. This suggests the remaining issue is group/domain shift, not just regression-threshold mismatch.

## Recommended Next Step

Keep `regularized_tcn_huber` as the regression candidate and keep `tcn_classifier` as the classification candidate, but do not merge either into the production path. The next experiment should add group-aware calibration or fold-internal validation, then retest on the same frozen folds.

## Artifacts

- Comparison CSV: `experiments/child_au_valence_temporal_variants/temporal_experiment_comparison.csv`
- Variant metrics: `experiments/child_au_valence_temporal_variants/metrics.json`
- Baseline Fold 2 diagnostics: `Document/Child_AU_Valence_Fold2_Diagnostics.md`
