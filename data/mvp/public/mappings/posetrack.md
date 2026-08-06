# PoseTrack Mapping

## Training target

- Multi-person pose tracking
- Track ID continuity
- Occlusion and re-entry handling
- Temporal pose quality metrics

## Mapping

```text
PoseTrack video
  -> assets.csv
  -> annotations.csv: posetrack_keypoint + track_id
  -> derived/pose_features
  -> feature_manifests.csv
```

## Required derived fields

- `track_id`
- `frame_index`
- keypoint coordinates
- visibility/occlusion
- track interruption length

