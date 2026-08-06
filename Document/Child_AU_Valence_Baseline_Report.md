# Child AU -> Valence Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Samples: 50 paired AU/valence sequences
- Groups: 19 sequence prefixes, split with `GroupKFold(n_splits=5, group=sequence prefix)`
- Features: 61 sequence-level AU summary features
- Regression target: `valence_mean`
- Classification target: derived from `valence_mean`; negative < -0.05, neutral [-0.05, 0.05], positive > 0.05
- Class counts: {'negative': 15, 'neutral': 10, 'positive': 25}

This is a public-data method baseline only. It does not create SomaMind psychological labels.

## Regression Results

| Model | MAE | RMSE | R2 |
|---|---:|---:|---:|
| ridge | 0.1404 | 0.1724 | 0.3688 |
| random_forest | 0.1591 | 0.1938 | 0.2027 |
| dummy_mean | 0.1821 | 0.2326 | -0.1491 |

Best regression model by MAE: `ridge`.

## Classification Results

| Model | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---:|
| logistic_regression | 0.6000 | 0.5222 | 0.5244 |
| random_forest | 0.4600 | 0.4000 | 0.4061 |
| dummy_most_frequent | 0.5000 | 0.3333 | 0.2222 |

## Top Features

Feature importance is reported as absolute standardized coefficients for `ridge`, or model-provided feature importances for tree models.

| Feature | Importance |
|---|---:|
| AU12_r_mean | 0.15913345 |
| AU04_r_max | 0.10061083 |
| AU07_r_mean | 0.09549095 |
| AU04_r_std | 0.08530216 |
| AU14_r_min | 0.08445559 |
| AU07_r_max | 0.07840035 |
| AU06_r_min | 0.06741691 |
| AU07_r_min | 0.04725238 |
| AU06_r_std | 0.04515523 |
| AU07_r_last | 0.04311026 |

## Artifacts

- Metrics: `experiments/child_au_valence_baseline/metrics.json`
- Regression CV predictions: `experiments/child_au_valence_baseline/regression_cv_predictions.csv`
- Classification CV predictions: `experiments/child_au_valence_baseline/classification_cv_predictions.csv`
- Feature importance: `experiments/child_au_valence_baseline/feature_importance.csv`
- Final regression model: `experiments/child_au_valence_baseline/final_regression_model.joblib`

## Interpretation

The sample size is small, so this baseline is useful for checking the AU feature pipeline and evaluation protocol rather than claiming strong generalization. The next step should use frame-level or window-level training while still grouping by sequence prefix.
