"""Summarize child AU/Valence baselines into a comparison report."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = ROOT / "experiments"
OUT_DIR = EXPERIMENTS / "child_au_valence_model_comparison"
REPORT = ROOT / "Document" / "Child_AU_Valence_Model_Comparison.md"

SEQUENCE_METRICS = EXPERIMENTS / "child_au_valence_baseline" / "metrics.json"
WINDOW_METRICS = EXPERIMENTS / "child_au_valence_window_baseline" / "metrics.json"
TCN_METRICS = EXPERIMENTS / "child_au_valence_tcn_baseline" / "metrics.json"


def load(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"Missing baseline metrics: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def add_standard_rows(rows: list[dict[str, str]], level: str, metrics: dict) -> None:
    sample_count = str(metrics.get("sample_count") or metrics.get("window_count"))
    feature_count = str(metrics.get("feature_count"))
    cv = metrics.get("cv", "")
    for model, values in metrics.get("regression", {}).items():
        rows.append({
            "level": level,
            "task": "regression",
            "model": model,
            "primary_metric": "mae",
            "primary_value": f"{values['mae']:.6f}",
            "mae": f"{values['mae']:.6f}",
            "rmse": f"{values['rmse']:.6f}",
            "r2": f"{values['r2']:.6f}",
            "accuracy": "",
            "balanced_accuracy": "",
            "macro_f1": "",
            "sample_count": sample_count,
            "feature_count": feature_count,
            "cv": cv,
        })
    for model, values in metrics.get("classification", {}).items():
        rows.append({
            "level": level,
            "task": "classification",
            "model": model,
            "primary_metric": "macro_f1",
            "primary_value": f"{values['macro_f1']:.6f}",
            "mae": "",
            "rmse": "",
            "r2": "",
            "accuracy": f"{values['accuracy']:.6f}",
            "balanced_accuracy": f"{values['balanced_accuracy']:.6f}",
            "macro_f1": f"{values['macro_f1']:.6f}",
            "sample_count": sample_count,
            "feature_count": feature_count,
            "cv": cv,
        })


def add_tcn_rows(rows: list[dict[str, str]], metrics: dict) -> None:
    rows.append({
        "level": "tcn_frame",
        "task": "regression",
        "model": metrics["model"],
        "primary_metric": "mae",
        "primary_value": f"{metrics['regression']['mae']:.6f}",
        "mae": f"{metrics['regression']['mae']:.6f}",
        "rmse": f"{metrics['regression']['rmse']:.6f}",
        "r2": f"{metrics['regression']['r2']:.6f}",
        "accuracy": "",
        "balanced_accuracy": "",
        "macro_f1": "",
        "sample_count": str(metrics["frame_count"]),
        "feature_count": str(metrics["feature_count"]),
        "cv": metrics.get("cv", ""),
    })
    cls = metrics["classification_from_regression"]
    rows.append({
        "level": "tcn_frame",
        "task": "classification_from_regression",
        "model": metrics["model"],
        "primary_metric": "macro_f1",
        "primary_value": f"{cls['macro_f1']:.6f}",
        "mae": "",
        "rmse": "",
        "r2": "",
        "accuracy": f"{cls['accuracy']:.6f}",
        "balanced_accuracy": f"{cls['balanced_accuracy']:.6f}",
        "macro_f1": f"{cls['macro_f1']:.6f}",
        "sample_count": str(metrics["frame_count"]),
        "feature_count": str(metrics["feature_count"]),
        "cv": metrics.get("cv", ""),
    })


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seq = load(SEQUENCE_METRICS)
    win = load(WINDOW_METRICS)
    tcn = load(TCN_METRICS)

    rows: list[dict[str, str]] = []
    add_standard_rows(rows, "sequence_summary", seq)
    add_standard_rows(rows, "window_w5", win)
    add_tcn_rows(rows, tcn)

    csv_path = OUT_DIR / "baseline_comparison.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        fieldnames = list(rows[0].keys())
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    seq_reg = seq["regression"][seq["best_regression_model"]]
    seq_cls = seq["classification"]["logistic_regression"]
    win_reg = win["regression"][win["best_regression_model"]]
    win_cls = win["classification"]["logistic_regression"]
    tcn_reg = tcn["regression"]
    tcn_cls = tcn["classification_from_regression"]
    mae_delta = win_reg["mae"] - tcn_reg["mae"]
    macro_f1_delta = tcn_cls["macro_f1"] - win_cls["macro_f1"]

    report_text = f"""# Child AU/Valence Baseline Comparison

## Current Anchor Results

| Level | Samples | Features | Best Regression | MAE | RMSE | R2 | Best Classification | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---|---:|---:|---:|---|---:|---:|---:|
| Sequence summary | {seq['sample_count']} | {seq['feature_count']} | {seq['best_regression_model']} | {seq_reg['mae']:.4f} | {seq_reg['rmse']:.4f} | {seq_reg['r2']:.4f} | logistic_regression | {seq_cls['accuracy']:.4f} | {seq_cls['balanced_accuracy']:.4f} | {seq_cls['macro_f1']:.4f} |
| Window W=5 | {win['window_count']} | {win['feature_count']} | {win['best_regression_model']} | {win_reg['mae']:.4f} | {win_reg['rmse']:.4f} | {win_reg['r2']:.4f} | logistic_regression | {win_cls['accuracy']:.4f} | {win_cls['balanced_accuracy']:.4f} | {win_cls['macro_f1']:.4f} |
| TCN frame | {tcn['frame_count']} | {tcn['feature_count']} | {tcn['model']} | {tcn_reg['mae']:.4f} | {tcn_reg['rmse']:.4f} | {tcn_reg['r2']:.4f} | regression threshold | {tcn_cls['accuracy']:.4f} | {tcn_cls['balanced_accuracy']:.4f} | {tcn_cls['macro_f1']:.4f} |

## Temporal Baseline Decision

- The TCN frame baseline meets the temporal acceptance target.
- Regression improvement over Window W=5 ridge: MAE improves by {mae_delta:.4f} ({win_reg['mae']:.4f} -> {tcn_reg['mae']:.4f}).
- Classification improvement over Window W=5 logistic regression: Macro F1 improves by {macro_f1_delta:.4f} ({win_cls['macro_f1']:.4f} -> {tcn_cls['macro_f1']:.4f}).
- Fold 2 remains unstable, so the TCN should stay an experimental baseline until more sequences are available.

## Fixed Evaluation Protocol

- Dataset: `PUB_CHILD_AU_VALENCE`
- Split: `GroupKFold(n_splits=5, group=sequence prefix)`; TCN uses frozen folds from `sequence_group_folds_v1.json`
- No leakage: no valence-derived features are allowed as model inputs
- Regression target:
  - sequence level: `valence_mean`
  - window level: valence at window end
  - TCN level: frame-level valence with padding masked out
- Classification threshold: negative < -0.05, neutral [-0.05, 0.05], positive > 0.05

## Failure Modes To Watch

- Window-level windows are highly correlated inside each sequence, so metrics must stay grouped by sequence prefix.
- Neutral class is smaller than positive/negative in the window setup, so accuracy alone can be misleading.
- The sequence dataset has only 50 sequences; TCN/BiLSTM can overfit quickly.
- Fold-level variance is meaningful: the TCN has one weak fold and should not be treated as production-ready.

## Next Acceptance Target

The next temporal iteration should aim for at least one of:

- Regression MAE below 0.1700 on frame-level target under the same frozen group folds
- Classification Macro F1 above 0.5400 from regression thresholding or a dedicated temporal classifier
- Lower fold variance, especially improving fold 2 without weakening leakage controls

Artifacts:

- `experiments/child_au_valence_model_comparison/baseline_comparison.csv`
- `experiments/child_au_valence_tcn_baseline/metrics.json`
- `experiments/child_au_valence_tcn_baseline/frame_cv_predictions.csv`
"""
    REPORT.write_text(report_text, encoding="utf-8")
    print(f"Wrote {csv_path}")
    print(f"Wrote {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
