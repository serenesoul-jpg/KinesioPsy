# Child AU -> Valence Frozen Temporal Baseline

## Scope

This document freezes the current three temporal anchors for `PUB_CHILD_AU_VALENCE`. Later calibration and validation experiments must compare against these values without overwriting them.

## Frozen Models

| Model | Task | Overall Metric | Fold 2 Metric | Note |
|---|---|---:|---:|---|
| tiny_tcn_regressor | regression | MAE 0.1772 | Fold 2 MAE 0.2213 | Original causal TCN |
| regularized_tcn_huber | regression | MAE 0.1757 | Fold 2 MAE 0.1871 | Stronger regularization and Huber loss |
| tcn_classifier | classification | Macro F1 0.5652 | Fold 2 Macro F1 0.4314 | Direct 3-class temporal classifier |

## Frozen Split

- Outer split: `data/mvp/public/derived/child_au_valence/sequence_group_folds_v1.json`
- Sequence count: 50
- Frame count: 821
- Group count: 19

## Integrity Manifest

- Manifest: `experiments/child_au_valence_frozen_temporal_baseline/manifest.json`
- Each frozen artifact has path, size, modification time, and SHA-256.

## Rules

- Do not overwrite these anchor metrics in follow-up experiments.
- All calibrated experiments must use the same outer folds.
- Outer test folds must never be used for early stopping or calibration.
- Public valence labels remain public-method labels, not SomaMind psychological labels.
