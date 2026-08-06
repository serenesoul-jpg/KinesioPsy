# CAER Mapping

Dataset id: `PUB_CAER`

Official source: <https://caer-dataset.github.io/>

## Mapping

```text
CAER video or CAER-S image
  -> staging/caer/manifest.csv
  -> staging/caer/labels.csv
  -> data/mvp/public/assets.csv
  -> data/mvp/public/annotations.csv
  -> derived/face_features and derived/context_features
```

## Label namespace

Use only `caer`.

## Training target

- face-only emotion baseline
- context-only emotion baseline
- face + context late fusion
- video frame sampling and windowing

## Boundaries

- Not child-specific.
- Do not redistribute raw videos or images.
- Do not map CAER emotion labels into SomaMind psychological score fields.
- Verify current download terms before storing raw assets.
