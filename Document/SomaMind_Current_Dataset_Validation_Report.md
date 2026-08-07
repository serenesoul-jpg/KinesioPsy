# SomaMind Current Dataset Validation Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Status: `passed_with_warnings`
- Subjects: 0
- Sessions: 1
- Videos: 1
- Train-eligible videos: 0
- Smoke-test-only videos: 1
- Blocked videos: 0

## Errors

- None

## Warnings

- No split column found yet; subject-level leakage check will become active once split/dataset_split is added.
- No train-eligible SomaMind samples yet; current dataset can validate pipeline only.

## Train Eligibility

| video_id | session_id | subject_id | status | train_eligible | smoke_test_only | reasons |
|---|---|---|---|---|---|---|
| V0_SMOKE_001 | SE_V0_SMOKE_001 |  | smoke_test_only | false | true | missing_behavior_annotations;missing_phase_annotations;missing_psychological_labels;missing_subject_id;quality_reject:duration_at_least_30_sec;quality_reject:has_behavior_annotations;quality_reject:has_consent_status;quality_reject:has_phase_annotations;quality_reject:has_psychological_labels;quality_reject:has_subject_id;video_status_is_smoke_test_only |

## Validation Scope

- Schema checks for all current MVP CSV files.
- Foreign-key checks across subjects, sessions, videos, labels, and annotations.
- Annotation time-bound checks against video duration.
- Quality report existence and `accepted_for_training` checks.
- Subject-level split leakage check when `split` or `dataset_split` columns are present.

## Artifacts

- JSON report: `data/mvp/current/quality_reports/current_dataset_validation_report.json`
- Eligibility CSV: `data/mvp/current/quality_reports/train_eligibility_report.csv`
