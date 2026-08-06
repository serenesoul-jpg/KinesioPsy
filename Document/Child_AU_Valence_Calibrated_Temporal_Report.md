# Child AU -> Valence Calibrated Temporal Report

## Protocol

- Outer folds: frozen `sequence_group_folds_v1.json`.
- Inner validation: group-disjoint split inside each outer train fold.
- Early stopping: inner validation only.
- Calibration: inner validation only.
- Outer test: used only once for final metrics.

## Overall Results

| Model | Task | MAE | RMSE | R2 | Accuracy | Balanced Accuracy | Macro F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| inner_validated_calibrated_tcn_huber | regression | 0.1867 | 0.2365 | 0.1871 | 0.4446 | 0.4320 | 0.4038 |
| inner_validated_calibrated_tcn_classifier | classification |  |  |  | 0.5810 | 0.5506 | 0.5624 |

## Calibrated Regressor Fold Results

| Fold | Frames | MAE | RMSE | R2 | Scale | Intercept |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 187 | 0.1536 | 0.1851 | 0.1556 | 0.7030 | -0.0535 |
| 1 | 176 | 0.1759 | 0.2091 | 0.0758 | 0.9901 | -0.0269 |
| 2 | 119 | 0.1986 | 0.2594 | -2.1139 | 0.8177 | -0.0194 |
| 3 | 189 | 0.2296 | 0.2850 | 0.0012 | 0.5445 | -0.0180 |
| 4 | 150 | 0.1772 | 0.2375 | 0.1771 | 1.1567 | 0.0391 |

## Calibrated Classifier Fold Results

| Fold | Frames | Accuracy | Balanced Accuracy | Macro F1 | Temperature | Logit Bias |
|---:|---:|---:|---:|---:|---:|---|
| 0 | 187 | 0.4920 | 0.4908 | 0.4823 | 0.60 | [-0.6, -0.3, -0.6] |
| 1 | 176 | 0.6420 | 0.5448 | 0.5465 | 2.50 | [0.3, -0.6, 0.3] |
| 2 | 119 | 0.5042 | 0.4988 | 0.5064 | 0.80 | [0.6, -0.6, -0.6] |
| 3 | 189 | 0.6455 | 0.6878 | 0.6281 | 1.00 | [0.0, -0.6, 0.0] |
| 4 | 150 | 0.6000 | 0.5927 | 0.5206 | 0.60 | [0.6, -0.6, 0.0] |

## Artifacts

- Metrics: `experiments/child_au_valence_calibrated_temporal/metrics.json`
- Regressor predictions: `experiments/child_au_valence_calibrated_temporal/calibrated_regressor_predictions.csv`
- Classifier predictions: `experiments/child_au_valence_calibrated_temporal/calibrated_classifier_predictions.csv`
