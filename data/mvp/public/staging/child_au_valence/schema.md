# Children's AU/Valence Schema

Expected raw fields are frame-level Action Units `AU01` through `AU25` plus aligned valence labels.

Normalized label namespace: `child_au_valence`.

Allowed normalized labels:

- `valence_positive`
- `valence_neutral`
- `valence_negative`

Derived feature family:

- `face_au_timeseries_v1`
- `face_au_window_stats_v1`

Do not map these labels into SomaMind psychological scale fields.
