"""Diagnose fold-level errors for the child AU -> valence TCN baseline."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[2]
PRED_PATH = ROOT / "experiments" / "child_au_valence_tcn_baseline" / "frame_cv_predictions.csv"
METRICS_PATH = ROOT / "experiments" / "child_au_valence_tcn_baseline" / "metrics.json"
OUT_DIR = ROOT / "experiments" / "child_au_valence_fold_diagnostics"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Fold2_Diagnostics.md"


def mae(rows: list[dict]) -> float:
    return mean(abs(row["truth"] - row["pred"]) for row in rows)


def rmse(rows: list[dict]) -> float:
    return (mean((row["truth"] - row["pred"]) ** 2 for row in rows)) ** 0.5


def summarize(rows: list[dict], keys: list[str]) -> list[dict[str, object]]:
    buckets: dict[tuple[str, ...], list[dict]] = defaultdict(list)
    for row in rows:
        buckets[tuple(str(row[key]) for key in keys)].append(row)

    summaries = []
    for key_values, bucket in buckets.items():
        true_classes = Counter(row["true_class"] for row in bucket)
        pred_classes = Counter(row["pred_class"] for row in bucket)
        row_out: dict[str, object] = {key: value for key, value in zip(keys, key_values)}
        row_out.update({
            "frame_count": len(bucket),
            "mae": mae(bucket),
            "rmse": rmse(bucket),
            "bias_pred_minus_true": mean(row["pred"] - row["truth"] for row in bucket),
            "truth_mean": mean(row["truth"] for row in bucket),
            "pred_mean": mean(row["pred"] for row in bucket),
            "true_negative": true_classes["negative"],
            "true_neutral": true_classes["neutral"],
            "true_positive": true_classes["positive"],
            "pred_negative": pred_classes["negative"],
            "pred_neutral": pred_classes["neutral"],
            "pred_positive": pred_classes["positive"],
        })
        summaries.append(row_out)
    summaries.sort(key=lambda item: (int(item.get("fold_id", 0)), -float(item["mae"]), str(item)))
    return summaries


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def table(rows: list[dict[str, object]], columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join(["---"] * len(columns)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(fmt(row[col]) for col in columns) + " |")
    return "\n".join(lines)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    rows = []
    with PRED_PATH.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for raw in reader:
            rows.append({
                "fold_id": int(raw["fold_id"]),
                "sequence_id": raw["sequence_id"],
                "group_id": raw["group_id"],
                "frame_index": int(raw["frame_index"]),
                "truth": float(raw["y_true_valence"]),
                "pred": float(raw["y_pred_valence"]),
                "true_class": raw["y_true_class"],
                "pred_class": raw["y_pred_class"],
            })

    by_fold = summarize(rows, ["fold_id"])
    by_group = summarize(rows, ["fold_id", "group_id"])
    by_sequence = summarize(rows, ["fold_id", "sequence_id", "group_id"])
    fold2 = [row for row in rows if row["fold_id"] == 2]
    fold2_groups = [row for row in by_group if int(row["fold_id"]) == 2]
    fold2_sequences = [row for row in by_sequence if int(row["fold_id"]) == 2]
    worst_sequences = sorted(by_sequence, key=lambda item: float(item["mae"]), reverse=True)[:10]

    write_csv(OUT_DIR / "fold_summary.csv", by_fold)
    write_csv(OUT_DIR / "group_summary.csv", by_group)
    write_csv(OUT_DIR / "sequence_summary.csv", by_sequence)

    fold2_true = Counter(row["true_class"] for row in fold2)
    fold2_pred = Counter(row["pred_class"] for row in fold2)
    report = f"""# Child AU -> Valence Fold 2 Diagnostics

## Summary

- Source model: `tiny_tcn_regressor`
- Overall MAE: {metrics['regression']['mae']:.4f}
- Fold 2 MAE: {metrics['fold_metrics'][2]['mae']:.4f}
- Fold 2 RMSE: {metrics['fold_metrics'][2]['rmse']:.4f}
- Fold 2 R2: {metrics['fold_metrics'][2]['r2']:.4f}
- Fold 2 test groups: `E01`, `E09`, `E16`
- Fold 2 frames: {len(fold2)}

## Fold-Level Comparison

{table(by_fold, ['fold_id', 'frame_count', 'mae', 'rmse', 'bias_pred_minus_true', 'truth_mean', 'pred_mean', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Fold 2 Group Breakdown

{table(fold2_groups, ['group_id', 'frame_count', 'mae', 'rmse', 'bias_pred_minus_true', 'truth_mean', 'pred_mean', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Fold 2 Sequence Breakdown

{table(fold2_sequences, ['sequence_id', 'group_id', 'frame_count', 'mae', 'rmse', 'bias_pred_minus_true', 'truth_mean', 'pred_mean', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Worst Sequences Across All Folds

{table(worst_sequences, ['fold_id', 'sequence_id', 'group_id', 'frame_count', 'mae', 'rmse', 'bias_pred_minus_true', 'truth_mean', 'pred_mean'])}

## Diagnosis

- Fold 2 is small and group-narrow: it tests only three groups, which makes the fold sensitive to group-specific valence distribution.
- Fold 2 class distribution is true negative={fold2_true['negative']}, neutral={fold2_true['neutral']}, positive={fold2_true['positive']}; predicted negative={fold2_pred['negative']}, neutral={fold2_pred['neutral']}, positive={fold2_pred['positive']}.
- The largest practical question is whether the model is systematically biased toward/away from positive valence on `E01`, `E09`, or `E16`. Use `group_summary.csv` and `sequence_summary.csv` as the drill-down artifacts.

## Artifacts

- Fold summary: `experiments/child_au_valence_fold_diagnostics/fold_summary.csv`
- Group summary: `experiments/child_au_valence_fold_diagnostics/group_summary.csv`
- Sequence summary: `experiments/child_au_valence_fold_diagnostics/sequence_summary.csv`
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")
    print(f"Wrote {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
