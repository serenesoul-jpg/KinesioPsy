# Child AU/Valence Baseline Comparison

## Current Anchor Results

| Level | Samples | Features | Best Regression | MAE | RMSE | R2 | Best Classification | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---|---:|---:|---:|---|---:|---:|---:|
| Sequence summary | 50 | 61 | ridge | 0.1404 | 0.1724 | 0.3688 | logistic_regression | 0.6000 | 0.5222 | 0.5244 |
| Window W=5 | 621 | 72 | ridge | 0.2151 | 0.2696 | 0.1400 | logistic_regression | 0.5443 | 0.4824 | 0.4687 |
| TCN frame | 821 | 12 | tiny_tcn_regressor | 0.1772 | 0.2258 | 0.2587 | regression threshold | 0.5566 | 0.5222 | 0.5151 |

## Temporal Baseline Decision

- The TCN frame baseline meets the temporal acceptance target.
- Regression improvement over Window W=5 ridge: MAE improves by 0.0379 (0.2151 -> 0.1772).
- Classification improvement over Window W=5 logistic regression: Macro F1 improves by 0.0464 (0.4687 -> 0.5151).
- Fold 2 remains unstable, so the TCN should stay an experimental baseline until more sequences are available.

## Fixed Evaluation Protocol

- Dataset: `PUB_CHILD_AU_VALENCE`
- Split: `GroupKFold(n_splits=5, group=sequence prefix)`; TCN uses frozen folds from `sequence_group_folds_v1.json`
- No leakage: no valence-derived features are allowed as model inputs
- Regression target:
  - sequence level: `valence_mean`
  - window level: valence at window end
  - TCN level: frame-level valence with padding masked out
- Classification threshold: negative < -0.05, neutral [-0.05, 0.05], positive > 0.05

## Failure Modes To Watch

- Window-level windows are highly correlated inside each sequence, so metrics must stay grouped by sequence prefix.
- Neutral class is smaller than positive/negative in the window setup, so accuracy alone can be misleading.
- The sequence dataset has only 50 sequences; TCN/BiLSTM can overfit quickly.
- Fold-level variance is meaningful: the TCN has one weak fold and should not be treated as production-ready.

## Next Acceptance Target

The next temporal iteration should aim for at least one of:

- Regression MAE below 0.1700 on frame-level target under the same frozen group folds
- Classification Macro F1 above 0.5400 from regression thresholding or a dedicated temporal classifier
- Lower fold variance, especially improving fold 2 without weakening leakage controls

Artifacts:

- `experiments/child_au_valence_model_comparison/baseline_comparison.csv`
- `experiments/child_au_valence_tcn_baseline/metrics.json`
- `experiments/child_au_valence_tcn_baseline/frame_cv_predictions.csv`
