# SomaMind Subject-Level Baseline Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Status: `not_enough_data`
- Feature rows: 0
- Scale label rows: 0
- Expert rating rows: 0
- Trainable subject rows: 0
- Minimum sanity subjects: 2
- Recommended baseline subjects: 10-15

## Training Gates

| Gate | Passed |
|---|---:|
| has_subject_features | false |
| has_subject_id | false |
| has_psychological_labels | false |
| has_trainable_target | false |
| has_numeric_features | false |
| min_2_subjects_for_sanity_split | false |
| recommended_10_subjects_for_baseline | false |
| formal_15_subjects_for_reportable_baseline | false |

Blocking reasons:

- has_subject_features
- has_subject_id
- has_psychological_labels
- has_trainable_target
- has_numeric_features
- min_2_subjects_for_sanity_split

## Regression Results

No model was trained because the current SomaMind dataset does not meet the minimum training gates.


## Fixed Acceptance Criteria

- At least one row in `data/mvp/current/derived/subject_features_v1.csv`.
- Every training row must have `subject_id`.
- At least one SomaMind-owned psychological label source: `scale_scores.csv` or `expert_ratings.csv`.
- At least one numeric feature column.
- At least 2 labeled subjects for sanity training.
- Prefer 10-15+ subjects for a reportable baseline.
- All future train/validation/test splits must be by `subject_id`, never by video clip.

## Artifacts

- Manifest: `experiments/somamind_subject_baseline/training_manifest.json`
- Metrics: `experiments/somamind_subject_baseline/metrics.json`
- CV predictions: `experiments/somamind_subject_baseline/cv_predictions.csv`
- Feature importance: `experiments/somamind_subject_baseline/feature_importance.csv`
