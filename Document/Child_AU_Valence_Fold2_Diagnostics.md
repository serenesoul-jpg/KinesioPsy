# Child AU -> Valence Fold 2 Diagnostics

## Summary

- Source model: `tiny_tcn_regressor`
- Overall MAE: 0.1772
- Fold 2 MAE: 0.2213
- Fold 2 RMSE: 0.2745
- Fold 2 R2: -2.4878
- Fold 2 test groups: `E01`, `E09`, `E16`
- Fold 2 frames: 119

## Fold-Level Comparison

| fold_id | frame_count | mae | rmse | bias_pred_minus_true | truth_mean | pred_mean | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 187 | 0.1772 | 0.2228 | 0.0449 | 0.0307 | 0.0756 | 54 | 44 | 89 | 37 | 45 | 105 |
| 1 | 176 | 0.1481 | 0.1950 | -0.0517 | 0.1229 | 0.0712 | 44 | 31 | 101 | 38 | 58 | 80 |
| 2 | 119 | 0.2213 | 0.2745 | 0.2138 | -0.0531 | 0.1606 | 59 | 31 | 29 | 6 | 32 | 81 |
| 3 | 189 | 0.1896 | 0.2392 | 0.0528 | -0.0954 | -0.0426 | 116 | 18 | 55 | 96 | 42 | 51 |
| 4 | 150 | 0.1609 | 0.2021 | -0.1138 | 0.2515 | 0.1377 | 13 | 29 | 108 | 30 | 21 | 99 |

## Fold 2 Group Breakdown

| group_id | frame_count | mae | rmse | bias_pred_minus_true | truth_mean | pred_mean | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E01 | 51 | 0.3206 | 0.3600 | 0.3175 | -0.0411 | 0.2764 | 26 | 9 | 16 | 1 | 5 | 45 |
| E09 | 34 | 0.1509 | 0.1951 | 0.1292 | -0.0548 | 0.0744 | 15 | 11 | 8 | 3 | 12 | 19 |
| E16 | 34 | 0.1428 | 0.1769 | 0.1428 | -0.0696 | 0.0732 | 18 | 11 | 5 | 2 | 15 | 17 |

## Fold 2 Sequence Breakdown

| sequence_id | group_id | frame_count | mae | rmse | bias_pred_minus_true | truth_mean | pred_mean | true_negative | true_neutral | true_positive | pred_negative | pred_neutral | pred_positive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E01_CT_N | E01 | 19 | 0.4174 | 0.4467 | 0.4151 | -0.1729 | 0.2423 | 18 | 1 | 0 | 1 | 2 | 16 |
| E01_CT_M | E01 | 14 | 0.2977 | 0.3310 | 0.2977 | -0.0721 | 0.2256 | 8 | 4 | 2 | 0 | 3 | 11 |
| E01_CT_P | E01 | 18 | 0.2362 | 0.2670 | 0.2297 | 0.1222 | 0.3519 | 0 | 4 | 14 | 0 | 0 | 18 |
| E09_CT_N | E09 | 10 | 0.2183 | 0.2655 | 0.2183 | -0.2238 | -0.0055 | 7 | 3 | 0 | 3 | 5 | 2 |
| E16_CT_M | E16 | 10 | 0.1945 | 0.2153 | 0.1945 | -0.0820 | 0.1125 | 7 | 3 | 0 | 0 | 3 | 7 |
| E16_CT_P | E16 | 11 | 0.1552 | 0.1949 | 0.1552 | -0.1563 | -0.0012 | 9 | 2 | 0 | 2 | 8 | 1 |
| E09_CT_P | E09 | 14 | 0.1284 | 0.1681 | 0.1019 | -0.0012 | 0.1007 | 6 | 4 | 4 | 0 | 4 | 10 |
| E09_CT_M | E09 | 10 | 0.1148 | 0.1392 | 0.0783 | 0.0392 | 0.1175 | 2 | 4 | 4 | 0 | 3 | 7 |
| E16_CT_N | E16 | 13 | 0.0926 | 0.1188 | 0.0926 | 0.0132 | 0.1058 | 2 | 6 | 5 | 0 | 4 | 9 |

## Worst Sequences Across All Folds

| fold_id | sequence_id | group_id | frame_count | mae | rmse | bias_pred_minus_true | truth_mean | pred_mean |
|---|---|---|---|---|---|---|---|---|
| 2 | E01_CT_N | E01 | 19 | 0.4174 | 0.4467 | 0.4151 | -0.1729 | 0.2423 |
| 1 | E17_CT_N | E17 | 20 | 0.2985 | 0.3380 | 0.2881 | -0.0652 | 0.2229 |
| 2 | E01_CT_M | E01 | 14 | 0.2977 | 0.3310 | 0.2977 | -0.0721 | 0.2256 |
| 3 | E07_CT_M | E07 | 18 | 0.2925 | 0.3251 | 0.2901 | -0.2794 | 0.0107 |
| 0 | E03_CT_M | E03 | 23 | 0.2912 | 0.3045 | 0.2912 | -0.2228 | 0.0684 |
| 0 | E03_CT_N | E03 | 17 | 0.2847 | 0.3404 | 0.2671 | -0.2212 | 0.0460 |
| 3 | E07_CT_P | E07 | 19 | 0.2742 | 0.3454 | -0.2674 | 0.0558 | -0.2116 |
| 0 | E05_CT_N | E05 | 10 | 0.2730 | 0.3151 | 0.1868 | 0.0675 | 0.2543 |
| 0 | E18_CT_M | E18 | 6 | 0.2708 | 0.3080 | -0.2708 | 0.0079 | -0.2629 |
| 3 | E07_CT_N | E07 | 29 | 0.2528 | 0.2984 | 0.2043 | -0.4121 | -0.2079 |

## Diagnosis

- Fold 2 is small and group-narrow: it tests only three groups, which makes the fold sensitive to group-specific valence distribution.
- Fold 2 class distribution is true negative=59, neutral=31, positive=29; predicted negative=6, neutral=32, positive=81.
- The largest practical question is whether the model is systematically biased toward/away from positive valence on `E01`, `E09`, or `E16`. Use `group_summary.csv` and `sequence_summary.csv` as the drill-down artifacts.

## Artifacts

- Fold summary: `experiments/child_au_valence_fold_diagnostics/fold_summary.csv`
- Group summary: `experiments/child_au_valence_fold_diagnostics/group_summary.csv`
- Sequence summary: `experiments/child_au_valence_fold_diagnostics/sequence_summary.csv`
