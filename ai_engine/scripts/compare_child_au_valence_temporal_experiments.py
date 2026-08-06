"""Compare child AU -> valence temporal experiments."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
BASELINE_METRICS = ROOT / "experiments" / "child_au_valence_tcn_baseline" / "metrics.json"
BASELINE_PRED = ROOT / "experiments" / "child_au_valence_tcn_baseline" / "frame_cv_predictions.csv"
VARIANT_METRICS = ROOT / "experiments" / "child_au_valence_temporal_variants" / "metrics.json"
REG_PRED = ROOT / "experiments" / "child_au_valence_temporal_variants" / "regularized_tcn_huber_predictions.csv"
CLS_PRED = ROOT / "experiments" / "child_au_valence_temporal_variants" / "tcn_classifier_predictions.csv"
OUT_DIR = ROOT / "experiments" / "child_au_valence_temporal_variants"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Temporal_Experiment_Comparison.md"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def class_summary(rows: list[dict[str, str]], fold_id: int | None = None) -> dict[str, Any]:
    if fold_id is not None:
        rows = [row for row in rows if int(row["fold_id"]) == fold_id]
    true_counts = Counter(row["y_true_class"] for row in rows)
    pred_counts = Counter(row["y_pred_class"] for row in rows)
    return {
        "frame_count": len(rows),
        "true_negative": true_counts["negative"],
        "true_neutral": true_counts["neutral"],
        "true_positive": true_counts["positive"],
        "pred_negative": pred_counts["negative"],
        "pred_neutral": pred_counts["neutral"],
        "pred_positive": pred_counts["positive"],
    }


def regression_group_summary(rows: list[dict[str, str]], fold_id: int) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        if int(row["fold_id"]) == fold_id:
            buckets[row["group_id"]].append(row)
    out = []
    for group_id, group_rows in sorted(buckets.items()):
        errors = [abs(float(row["y_pred_valence"]) - float(row["y_true_valence"])) for row in group_rows]
        bias = [float(row["y_pred_valence"]) - float(row["y_true_valence"]) for row in group_rows]
        cls = class_summary(group_rows)
        out.append({
            "group_id": group_id,
            "frame_count": len(group_rows),
            "mae": mean(errors),
            "bias": mean(bias),
            **cls,
        })
    return out


def fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join(["---"] * len(columns)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(fmt(row.get(col, "")) for col in columns) + " |")
    return "\n".join(lines)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    baseline = load_json(BASELINE_METRICS)
    variants = load_json(VARIANT_METRICS)["variants"]
    baseline_rows = read_rows(BASELINE_PRED)
    reg_rows = read_rows(REG_PRED)
    cls_rows = read_rows(CLS_PRED)

    base_fold2 = baseline["fold_metrics"][2]
    reg_fold2 = variants["regularized_tcn_huber"]["fold_metrics"][2]
    cls_fold2 = variants["tcn_classifier"]["fold_metrics"][2]

    rows = [
        {
            "model": "tiny_tcn_regressor",
            "task": "regression",
            "mae": baseline["regression"]["mae"],
            "rmse": baseline["regression"]["rmse"],
            "r2": baseline["regression"]["r2"],
            "accuracy": baseline["classification_from_regression"]["accuracy"],
            "balanced_accuracy": baseline["classification_from_regression"]["balanced_accuracy"],
            "macro_f1": baseline["classification_from_regression"]["macro_f1"],
            "fold2_mae": base_fold2["mae"],
            "fold2_macro_f1": "",
            "fold2_note": "Strong positive bias on E01/E09/E16",
        },
        {
            "model": "regularized_tcn_huber",
            "task": "regression",
            "mae": variants["regularized_tcn_huber"]["regression"]["mae"],
            "rmse": variants["regularized_tcn_huber"]["regression"]["rmse"],
            "r2": variants["regularized_tcn_huber"]["regression"]["r2"],
            "accuracy": variants["regularized_tcn_huber"]["classification_from_regression"]["accuracy"],
            "balanced_accuracy": variants["regularized_tcn_huber"]["classification_from_regression"]["balanced_accuracy"],
            "macro_f1": variants["regularized_tcn_huber"]["classification_from_regression"]["macro_f1"],
            "fold2_mae": reg_fold2["mae"],
            "fold2_macro_f1": "",
            "fold2_note": "Best Fold 2 regression improvement, but weaker class F1",
        },
        {
            "model": "tcn_classifier",
            "task": "classification",
            "mae": "",
            "rmse": "",
            "r2": "",
            "accuracy": variants["tcn_classifier"]["classification"]["accuracy"],
            "balanced_accuracy": variants["tcn_classifier"]["classification"]["balanced_accuracy"],
            "macro_f1": variants["tcn_classifier"]["classification"]["macro_f1"],
            "fold2_mae": "",
            "fold2_macro_f1": cls_fold2["macro_f1"],
            "fold2_note": "Best overall classifier, but Fold 2 still below baseline target",
        },
    ]
    write_csv(OUT_DIR / "temporal_experiment_comparison.csv", rows)

    base_fold2_class = class_summary(baseline_rows, fold_id=2)
    reg_fold2_class = class_summary(reg_rows, fold_id=2)
    cls_fold2_class = class_summary(cls_rows, fold_id=2)
    fold2_class_rows = [
        {"model": "tiny_tcn_regressor", **base_fold2_class},
        {"model": "regularized_tcn_huber", **reg_fold2_class},
        {"model": "tcn_classifier", **cls_fold2_class},
    ]
    base_groups = regression_group_summary(baseline_rows, fold_id=2)
    reg_groups = regression_group_summary(reg_rows, fold_id=2)

    report = f"""# Child AU -> Valence Temporal Experiment Comparison

## Decision

- Fold 2's main error source is a positive prediction bias, concentrated most strongly in group `E01`.
- The regularized TCN regressor is the best regression replacement: overall MAE improves from {baseline['regression']['mae']:.4f} to {variants['regularized_tcn_huber']['regression']['mae']:.4f}, and Fold 2 MAE improves from {base_fold2['mae']:.4f} to {reg_fold2['mae']:.4f}.
- The dedicated temporal classifier is the best classification experiment overall: Macro F1 improves from {baseline['classification_from_regression']['macro_f1']:.4f} to {variants['tcn_classifier']['classification']['macro_f1']:.4f}.
- The classifier does not solve Fold 2 yet: Fold 2 Macro F1 is {cls_fold2['macro_f1']:.4f}, so it should not replace the regression path for Fold 2-sensitive evaluation.

## Overall Comparison

{table(rows, ['model', 'task', 'mae', 'rmse', 'r2', 'accuracy', 'balanced_accuracy', 'macro_f1', 'fold2_mae', 'fold2_macro_f1', 'fold2_note'])}

## Fold 2 Class Distribution

{table(fold2_class_rows, ['model', 'frame_count', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Fold 2 Baseline Group Regression

{table(base_groups, ['group_id', 'frame_count', 'mae', 'bias', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Fold 2 Regularized TCN Group Regression

{table(reg_groups, ['group_id', 'frame_count', 'mae', 'bias', 'true_negative', 'true_neutral', 'true_positive', 'pred_negative', 'pred_neutral', 'pred_positive'])}

## Interpretation

- Original TCN over-predicts positive frames in Fold 2: only 29 true positive frames but 81 predicted positive frames.
- Stronger regularization reduces the Fold 2 positive collapse: predicted positives fall from {base_fold2_class['pred_positive']} to {reg_fold2_class['pred_positive']}, and predicted negatives rise from {base_fold2_class['pred_negative']} to {reg_fold2_class['pred_negative']}.
- Direct classification improves the global class objective, but still predicts too few negatives in Fold 2. This suggests the remaining issue is group/domain shift, not just regression-threshold mismatch.

## Recommended Next Step

Keep `regularized_tcn_huber` as the regression candidate and keep `tcn_classifier` as the classification candidate, but do not merge either into the production path. The next experiment should add group-aware calibration or fold-internal validation, then retest on the same frozen folds.

## Artifacts

- Comparison CSV: `experiments/child_au_valence_temporal_variants/temporal_experiment_comparison.csv`
- Variant metrics: `experiments/child_au_valence_temporal_variants/metrics.json`
- Baseline Fold 2 diagnostics: `Document/Child_AU_Valence_Fold2_Diagnostics.md`
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'temporal_experiment_comparison.csv'}")
    print(f"Wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
