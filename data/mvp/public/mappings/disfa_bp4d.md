# DISFA / BP4D+ Mapping

## Training target

- Facial action unit detection
- Action unit intensity estimation
- Face quality filtering
- Temporal face-feature aggregation

## Mapping

```text
face video
  -> assets.csv
  -> annotations.csv: au_presence / au_intensity
  -> derived/face_features
  -> feature_manifests.csv
```

## SomaMind restrictions

- Keep AU labels in their original namespace
- Do not convert AU labels into anxiety, impulse control, or frustration tolerance
- Use only after data access and research-use terms are confirmed
