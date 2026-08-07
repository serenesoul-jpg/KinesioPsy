# SomaMind Subject Feature Extraction Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Feature version: `subject_features_v1`
- Videos in registry: 1
- Train-eligible videos: 0
- Processed videos: 0
- Skipped videos: 1
- Failed videos: 0
- Subject feature rows: 0

## Eligibility Behavior

The script reads `data/mvp/current/quality_reports/train_eligibility_report.csv` and processes only `train_eligible=true` videos. Smoke-test-only samples are explicitly skipped.

## Skipped Videos

| video_id | status | train_eligible | smoke_test_only | skip_reason |
|---|---|---|---|---|
| V0_SMOKE_001 | smoke_test_only | false | true | smoke_test_only;missing_behavior_annotations;missing_phase_annotations;missing_psychological_labels;missing_subject_id;quality_reject:duration_at_least_30_sec;quality_reject:has_behavior_annotations;quality_reject:has_consent_status;quality_reject:has_phase_annotations;quality_reject:has_psychological_labels;quality_reject:has_subject_id;video_status_is_smoke_test_only |

## Errors

- None

## Artifacts

- Subject features: `data/mvp/current/derived/subject_features_v1.csv`
- Video motion features: `data/mvp/current/derived/video_motion_features_v1.csv`
- Skipped samples: `data/mvp/current/derived/feature_extraction_skipped_v1.csv`
- JSON report: `data/mvp/current/derived/subject_feature_extraction_report_v1.json`
