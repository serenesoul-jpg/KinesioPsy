# Child AU -> Valence TCN Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Model: tiny causal TCN regressor
- Sequences: 50
- Valid frames: 821
- Max sequence length: 31
- Features: 12 AU channels
- CV: frozen GroupKFold by sequence prefix
- Target: frame-level valence

## Overall Results

| Task | Metric | Value |
|---|---|---:|
| Regression | MAE | 0.1772 |
| Regression | RMSE | 0.2258 |
| Regression | R2 | 0.2587 |
| Classification from regression | Accuracy | 0.5566 |
| Classification from regression | Balanced Accuracy | 0.5222 |
| Classification from regression | Macro F1 | 0.5151 |

## Fold Results

| Fold | Frames | MAE | RMSE | R2 |
|---:|---:|---:|---:|---:|
| 0 | 187 | 0.1772 | 0.2228 | -0.2224 |
| 1 | 176 | 0.1481 | 0.1950 | 0.1966 |
| 2 | 119 | 0.2213 | 0.2745 | -2.4878 |
| 3 | 189 | 0.1896 | 0.2392 | 0.2964 |
| 4 | 150 | 0.1609 | 0.2021 | 0.4039 |

## Method Notes

- The model is causal: each prediction only uses AU values from the current and previous frames within the receptive field.
- Padding is masked out of the loss and metrics.
- Splits are grouped by sequence prefix, matching previous baselines.
- This is still a public-data method baseline and does not create SomaMind psychological labels.

## Artifacts

- Metrics: `experiments/child_au_valence_tcn_baseline/metrics.json`
- Frame predictions: `experiments/child_au_valence_tcn_baseline/frame_cv_predictions.csv`
