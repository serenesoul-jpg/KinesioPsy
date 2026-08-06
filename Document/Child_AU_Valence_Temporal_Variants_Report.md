# Child AU -> Valence Temporal Variants Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Split: frozen GroupKFold by sequence prefix
- Sequences: 50
- Valid frames: 821
- Features: 12 AU channels
- Goal: reduce Fold 2 positive bias and test whether direct temporal classification helps.

## Variant Results

| Variant | Task | MAE | RMSE | R2 | Accuracy | Balanced Accuracy | Macro F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| regularized_tcn_huber | regression | 0.1757 | 0.2235 | 0.2740 | 0.5371 | 0.5038 | 0.4958 |
| tcn_classifier | classification |  |  |  | 0.6078 | 0.5640 | 0.5652 |

## Regularized TCN Fold Results

| Fold | Frames | MAE | RMSE | R2 |
|---:|---:|---:|---:|---:|
| 0 | 187 | 0.1576 | 0.1982 | 0.0321 |
| 1 | 176 | 0.1660 | 0.2138 | 0.0338 |
| 2 | 119 | 0.1871 | 0.2391 | -1.6460 |
| 3 | 189 | 0.1967 | 0.2494 | 0.2350 |
| 4 | 150 | 0.1738 | 0.2169 | 0.3135 |

## Temporal Classifier Fold Results

| Fold | Frames | Accuracy | Balanced Accuracy | Macro F1 |
|---:|---:|---:|---:|---:|
| 0 | 187 | 0.5775 | 0.5188 | 0.5229 |
| 1 | 176 | 0.6648 | 0.5836 | 0.5829 |
| 2 | 119 | 0.4286 | 0.4765 | 0.4314 |
| 3 | 189 | 0.6455 | 0.5902 | 0.5575 |
| 4 | 150 | 0.6733 | 0.5957 | 0.5435 |

## Method Notes

- Both variants use the exact same frozen group folds as the existing TCN baseline.
- The regularized regressor keeps frame-level valence regression but adds stronger regularization and Huber loss.
- The classifier trains directly on negative/neutral/positive frame labels and uses class weights from each train fold.
- These remain public-data method baselines and do not create SomaMind psychological labels.

## Artifacts

- Metrics: `experiments/child_au_valence_temporal_variants/metrics.json`
- Regularized regressor predictions: `experiments/child_au_valence_temporal_variants/regularized_tcn_huber_predictions.csv`
- Temporal classifier predictions: `experiments/child_au_valence_temporal_variants/tcn_classifier_predictions.csv`
