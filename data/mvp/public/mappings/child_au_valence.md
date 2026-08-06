# Children's AU/Valence Mapping

Dataset id: `PUB_CHILD_AU_VALENCE`

Official source: <https://data.mendeley.com/datasets/3fgwr2bwc9/1>

## Mapping

```text
raw AU/valence CSV
  -> staging/child_au_valence/manifest.csv
  -> staging/child_au_valence/labels.csv
  -> data/mvp/public/annotations.csv
  -> data/mvp/public/derived/face_features/child_au_valence/
  -> data/mvp/public/feature_manifests.csv
```

## Label namespace

Use only `child_au_valence`.

Allowed public labels:

- `valence_positive`
- `valence_neutral`
- `valence_negative`

## Training target

- AU frame sequence cleaning
- AU window statistics
- AU-to-valence classification
- optional TCN/BiLSTM sequence baselines after parser validation

## Boundaries

- Do not write valence labels to `scale_scores.csv`.
- Do not write valence labels to `expert_ratings.csv`.
- Do not treat public valence as anxiety, impulsivity, resilience, or any SomaMind psychological construct.
