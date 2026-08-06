"""Compare frozen temporal anchors against calibrated inner-validation experiments."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "experiments" / "child_au_valence_frozen_temporal_baseline" / "manifest.json"
CAL = ROOT / "experiments" / "child_au_valence_calibrated_temporal" / "metrics.json"
OUT_DIR = ROOT / "experiments" / "child_au_valence_calibrated_temporal"
REPORT = ROOT / "Document" / "Child_AU_Valence_Calibrated_vs_Frozen_Comparison.md"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join(["---"] * len(columns)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(fmt(row.get(col, "")) for col in columns) + " |")
    return "\n".join(lines)


def main() -> int:
    frozen = load(FROZEN)
    cal = load(CAL)
    c_reg = cal["models"]["inner_validated_calibrated_tcn_huber"]
    c_cls = cal["models"]["inner_validated_calibrated_tcn_classifier"]
    models = frozen["models"]

    rows = [
        {
            "model": "tiny_tcn_regressor",
            "family": "frozen_anchor",
            "task": "regression",
            "mae": models["tiny_tcn_regressor"]["mae"],
            "macro_f1": models["tiny_tcn_regressor"]["macro_f1_from_threshold"],
            "fold2_mae": models["tiny_tcn_regressor"]["fold2_mae"],
            "fold2_macro_f1": "",
            "decision": "kept as original reference",
        },
        {
            "model": "regularized_tcn_huber",
            "family": "frozen_anchor",
            "task": "regression",
            "mae": models["regularized_tcn_huber"]["mae"],
            "macro_f1": models["regularized_tcn_huber"]["macro_f1_from_threshold"],
            "fold2_mae": models["regularized_tcn_huber"]["fold2_mae"],
            "fold2_macro_f1": "",
            "decision": "best frozen regression candidate",
        },
        {
            "model": "tcn_classifier",
            "family": "frozen_anchor",
            "task": "classification",
            "mae": "",
            "macro_f1": models["tcn_classifier"]["macro_f1"],
            "fold2_mae": "",
            "fold2_macro_f1": models["tcn_classifier"]["fold2_macro_f1"],
            "decision": "best frozen overall classifier",
        },
        {
            "model": "inner_validated_calibrated_tcn_huber",
            "family": "calibrated_experiment",
            "task": "regression",
            "mae": c_reg["regression"]["mae"],
            "macro_f1": c_reg["regression"]["macro_f1_from_threshold"],
            "fold2_mae": c_reg["fold_metrics"][2]["mae"],
            "fold2_macro_f1": "",
            "decision": "reject as regression replacement; calibration worsened MAE",
        },
        {
            "model": "inner_validated_calibrated_tcn_classifier",
            "family": "calibrated_experiment",
            "task": "classification",
            "mae": "",
            "macro_f1": c_cls["classification"]["macro_f1"],
            "fold2_mae": "",
            "fold2_macro_f1": c_cls["fold_metrics"][2]["macro_f1"],
            "decision": "promising for Fold 2 robustness; overall slightly below frozen classifier",
        },
    ]
    csv_path = OUT_DIR / "calibrated_vs_frozen_comparison.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    reg_delta = c_reg["regression"]["mae"] - models["regularized_tcn_huber"]["mae"]
    fold2_reg_delta = c_reg["fold_metrics"][2]["mae"] - models["regularized_tcn_huber"]["fold2_mae"]
    cls_delta = c_cls["classification"]["macro_f1"] - models["tcn_classifier"]["macro_f1"]
    fold2_cls_delta = c_cls["fold_metrics"][2]["macro_f1"] - models["tcn_classifier"]["fold2_macro_f1"]

    report = f"""# Child AU -> Valence Calibrated vs Frozen Comparison

## Decision

- Frozen baselines are now fixed in `experiments/child_au_valence_frozen_temporal_baseline/manifest.json` with SHA-256 integrity records.
- Inner group validation and train-only calibration were implemented without using outer test folds for early stopping or calibration.
- Calibrated regression is rejected as a replacement: MAE worsened by {reg_delta:.4f} overall and Fold 2 MAE worsened by {fold2_reg_delta:.4f} versus `regularized_tcn_huber`.
- Calibrated classification is useful for Fold 2 robustness: Fold 2 Macro F1 improved by {fold2_cls_delta:.4f}, from {models['tcn_classifier']['fold2_macro_f1']:.4f} to {c_cls['fold_metrics'][2]['macro_f1']:.4f}, while overall Macro F1 changed by {cls_delta:.4f}.

## Model Comparison

{table(rows, ['model', 'family', 'task', 'mae', 'macro_f1', 'fold2_mae', 'fold2_macro_f1', 'decision'])}

## Inner Validation Protocol

- Outer folds stay frozen from `sequence_group_folds_v1.json`.
- Inner validation groups are selected only from outer-train groups.
- Early stopping uses inner validation.
- Regression calibration uses group-balanced affine fitting on inner validation predictions.
- Classifier calibration searches temperature and class-logit bias on inner validation predictions.
- Outer test is evaluated once after training and calibration.

## Recommended Model State

- Regression candidate: keep frozen `regularized_tcn_huber` because calibrated regression overfits the small inner validation sets.
- Classification candidate: keep frozen `tcn_classifier` for best overall Macro F1, and retain `inner_validated_calibrated_tcn_classifier` as a Fold 2 robustness experiment.
- Next step: try less aggressive classifier calibration or group-aware threshold/bias search constrained by global validation stability.

## Artifacts

- Frozen manifest: `experiments/child_au_valence_frozen_temporal_baseline/manifest.json`
- Calibrated metrics: `experiments/child_au_valence_calibrated_temporal/metrics.json`
- Comparison CSV: `experiments/child_au_valence_calibrated_temporal/calibrated_vs_frozen_comparison.csv`
"""
    REPORT.write_text(report, encoding="utf-8")
    print(f"Wrote {csv_path}")
    print(f"Wrote {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
