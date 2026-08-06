# EmoReact Mapping

## Training target

- Child-video face detection
- Temporal feature aggregation
- Face/pose late fusion
- Multi-label affect recognition baseline

## Mapping

```text
EmoReact clip
  -> assets.csv
  -> annotations.csv: emoreact
  -> derived/face_features
  -> derived/pose_features
  -> feature_manifests.csv
```

## SomaMind restrictions

- Preserve the original emotion labels
- Do not map `anxiety` or `frustration` directly to SomaMind psychological scores
- Do not write EmoReact labels into `scale_scores.csv`
- Respect the dataset EULA and research access requirements

