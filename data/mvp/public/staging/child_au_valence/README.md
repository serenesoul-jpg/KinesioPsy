# Children's AU/Valence Staging Workspace

This folder stages the Mendeley dataset "Children's Emotional Expression Dataset: Action Units and Valence Time Series".

Official source: <https://data.mendeley.com/datasets/3fgwr2bwc9/1>
DOI: 10.17632/3fgwr2bwc9.1
Version: 1
License: CC BY 4.0

## Intended Use

- child facial Action Unit time-series baseline
- AU windowing and quality checks
- valence classification in the public label namespace only
- small-model and sequence-model benchmarking

## Boundaries

- No SomaMind psychological labels are created from this dataset.
- Public valence labels stay in `annotations.csv` or this staging `labels.csv` only.
- Raw CSV files should be stored under `data/mvp/public/raw/child_au_valence/` and not committed if size becomes large.
