# Child AU -> Valence Calibrated vs Frozen Comparison

## Decision

- Frozen baselines are now fixed in `experiments/child_au_valence_frozen_temporal_baseline/manifest.json` with SHA-256 integrity records.
- Inner group validation and train-only calibration were implemented without using outer test folds for early stopping or calibration.
- Calibrated regression is rejected as a replacement: MAE worsened by 0.0111 overall and Fold 2 MAE worsened by 0.0114 versus `regularized_tcn_huber`.
- Calibrated classification is useful for Fold 2 robustness: Fold 2 Macro F1 improved by 0.0750, from 0.4314 to 0.5064, while overall Macro F1 changed by -0.0028.

## Model Comparison

| model | family | task | mae | macro_f1 | fold2_mae | fold2_macro_f1 | decision |
|---|---|---|---|---|---|---|---|
| tiny_tcn_regressor | frozen_anchor | regression | 0.1772 | 0.5151 | 0.2213 |  | kept as original reference |
| regularized_tcn_huber | frozen_anchor | regression | 0.1757 | 0.4958 | 0.1871 |  | best frozen regression candidate |
| tcn_classifier | frozen_anchor | classification |  | 0.5652 |  | 0.4314 | best frozen overall classifier |
| inner_validated_calibrated_tcn_huber | calibrated_experiment | regression | 0.1867 | 0.4038 | 0.1986 |  | reject as regression replacement; calibration worsened MAE |
| inner_validated_calibrated_tcn_classifier | calibrated_experiment | classification |  | 0.5624 |  | 0.5064 | promising for Fold 2 robustness; overall slightly below frozen classifier |

## Inner Validation Protocol

- Outer folds stay frozen from `sequence_group_folds_v1.json`.
- Inner validation groups are selected only from outer-train groups.
- Early stopping uses inner validation.
- Regression calibration uses group-balanced affine fitting on inner validation predictions.
- Classifier calibration searches temperature and class-logit bias on inner validation predictions.
- Outer test is evaluated once after training and calibration.

## Recommended Model State

- Regression candidate: keep frozen `regularized_tcn_huber` because calibrated regression overfits the small inner validation sets.
- Classification candidate: keep frozen `tcn_classifier` for best overall Macro F1, and retain `inner_validated_calibrated_tcn_classifier` as a Fold 2 robustness experiment.
- Next step: try less aggressive classifier calibration or group-aware threshold/bias search constrained by global validation stability.

## Artifacts

- Frozen manifest: `experiments/child_au_valence_frozen_temporal_baseline/manifest.json`
- Calibrated metrics: `experiments/child_au_valence_calibrated_temporal/metrics.json`
- Comparison CSV: `experiments/child_au_valence_calibrated_temporal/calibrated_vs_frozen_comparison.csv`
