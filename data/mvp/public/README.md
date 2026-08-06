# Public Dataset Workspace

This folder stores public-dataset metadata, mappings, derived features, and quality reports.

## Important boundary

Public datasets are for:

- pose and tracking baselines
- face feature baselines
- temporal window and fusion experiments
- parser and feature engineering validation

Public datasets are not used as SomaMind psychological ground truth.

## No raw data in Git

Keep downloaded images and videos under local `raw/` storage. Only commit:

- dataset registry
- asset manifests
- normalized metadata
- annotation mappings
- derived feature manifests
- quality reports

## Recommended first downloads

1. COCO Keypoints / COCO-Pose: pose baseline
2. EmoReact: child-video temporal and multimodal baseline
3. PoseTrack: tracking and occlusion baseline after access review


## Operational files

- `datasets.csv`: dataset registry
- `download_queue.csv`: download and access queue
- `license_review.csv`: license and redistribution notes
- `assets.csv`: sample-level metadata after download
- `annotations.csv`: normalized labels
- `feature_manifests.csv`: derived features and extractor versions
