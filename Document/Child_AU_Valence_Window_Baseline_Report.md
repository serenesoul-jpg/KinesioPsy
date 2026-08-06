# Child AU -> Valence Window-Level Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Level: frame/window
- Window size: 5 frames, step 1
- Windows: 621 sliding windows from 19 sequences
- CV: `GroupKFold(n_splits=5, group=sequence prefix)`
- Features: 72 window-level AU features (current/mean/std/min/max/slope per AU)
- Regression target: valence at window end frame
- Classification target: derived from valence; negative < -0.05, neutral [-0.05, 0.05], positive > 0.05
- Class counts: {'negative': 234, 'neutral': 62, 'positive': 325}

Features use only AU values inside the window. No valence statistics are used as input, so there is no label leakage.

This is a public-data method baseline only. It does not create SomaMind psychological labels.

## Regression Results

| Model | MAE | RMSE | R2 |
|---|---:|---:|---:|
| ridge | 0.2151 | 0.2696 | 0.1400 |
| random_forest | 0.2380 | 0.2886 | 0.0146 |
| dummy_mean | 0.2404 | 0.2970 | -0.0435 |

Best regression model by MAE: `ridge`.

## Classification Results

| Model | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---:|
| logistic_regression | 0.5443 | 0.4824 | 0.4687 |
| random_forest | 0.5717 | 0.4646 | 0.4631 |
| dummy_most_frequent | 0.5233 | 0.3333 | 0.2290 |

## Top Features

Feature importance is reported as absolute standardized coefficients for `ridge`, or model-provided feature importances for tree models.

| Feature | Importance |
|---|---:|
| AU12_r_mean | 0.21929626 |
| AU07_r_std | 0.12256593 |
| AU04_r_max | 0.12188930 |
| AU07_r_mean | 0.11253922 |
| AU04_r_std | 0.10085309 |
| AU12_r_std | 0.08838498 |
| AU12_r_min | 0.07404135 |
| AU12_r_max | 0.05120238 |
| AU07_r_max | 0.04001498 |
| AU14_r_mean | 0.03899579 |
| AU07_r_min | 0.03649665 |
| AU06_r_slope | 0.03456203 |
| AU06_r_min | 0.03394801 |
| AU06_r_mean | 0.03267163 |
| AU14_r_max | 0.03103260 |

## Artifacts

- Metrics: `experiments/child_au_valence_window_baseline/metrics.json`
- Regression CV predictions: `experiments/child_au_valence_window_baseline/regression_cv_predictions.csv`
- Classification CV predictions: `experiments/child_au_valence_window_baseline/classification_cv_predictions.csv`
- Feature importance: `experiments/child_au_valence_window_baseline/feature_importance.csv`
- Final regression model: `experiments/child_au_valence_window_baseline/final_regression_model.joblib`

## Interpretation

Window-level training increases sample count compared to the sequence-level baseline. Features now include temporal dynamics (slope, std) within each window. The next step could try larger windows, overlapping vs non-overlapping splits, or lightweight sequence models (TCN/BiLSTM) while still grouping by sequence prefix.
