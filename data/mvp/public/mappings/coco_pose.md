# COCO-Pose Mapping

## Training target

- Pose keypoint parsing
- Keypoint coordinate normalization
- Visibility handling
- Pose baseline evaluation

## Mapping

```text
COCO image
  -> assets.csv
  -> annotations.csv: coco_keypoint
  -> derived/pose
  -> feature_manifests.csv
```

## SomaMind restrictions

- Do not create psychological labels
- Do not write COCO labels into `scale_scores.csv`
- Preserve the original 17-keypoint namespace

