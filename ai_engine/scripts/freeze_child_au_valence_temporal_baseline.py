"""Freeze current child AU/Valence temporal comparison anchors."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "experiments" / "child_au_valence_frozen_temporal_baseline"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Frozen_Temporal_Baseline.md"

FILES = [
    ROOT / "data" / "mvp" / "public" / "derived" / "child_au_valence" / "sequence_tensors_v1.npz",
    ROOT / "data" / "mvp" / "public" / "derived" / "child_au_valence" / "sequence_group_folds_v1.json",
    ROOT / "experiments" / "child_au_valence_tcn_baseline" / "metrics.json",
    ROOT / "experiments" / "child_au_valence_tcn_baseline" / "frame_cv_predictions.csv",
    ROOT / "experiments" / "child_au_valence_temporal_variants" / "metrics.json",
    ROOT / "experiments" / "child_au_valence_temporal_variants" / "regularized_tcn_huber_predictions.csv",
    ROOT / "experiments" / "child_au_valence_temporal_variants" / "tcn_classifier_predictions.csv",
    ROOT / "ai_engine" / "scripts" / "train_child_au_valence_tcn.py",
    ROOT / "ai_engine" / "scripts" / "train_child_au_valence_temporal_variants.py",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for path in FILES:
        if not path.exists():
            raise SystemExit(f"Missing file to freeze: {path}")
        stat = path.stat()
        files.append({
            "path": rel(path),
            "size_bytes": stat.st_size,
            "mtime_utc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "sha256": sha256(path),
        })

    base = load_json(ROOT / "experiments" / "child_au_valence_tcn_baseline" / "metrics.json")
    variants = load_json(ROOT / "experiments" / "child_au_valence_temporal_variants" / "metrics.json")["variants"]
    manifest = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen_temporal_comparison_anchor",
        "split": "sequence_group_folds_v1.json; outer GroupKFold by sequence prefix",
        "frame_count": base["frame_count"],
        "sequence_count": base["sequence_count"],
        "group_count": base["group_count"],
        "models": {
            "tiny_tcn_regressor": {
                "task": "regression",
                "mae": base["regression"]["mae"],
                "rmse": base["regression"]["rmse"],
                "r2": base["regression"]["r2"],
                "macro_f1_from_threshold": base["classification_from_regression"]["macro_f1"],
                "fold2_mae": base["fold_metrics"][2]["mae"],
            },
            "regularized_tcn_huber": {
                "task": "regression",
                "mae": variants["regularized_tcn_huber"]["regression"]["mae"],
                "rmse": variants["regularized_tcn_huber"]["regression"]["rmse"],
                "r2": variants["regularized_tcn_huber"]["regression"]["r2"],
                "macro_f1_from_threshold": variants["regularized_tcn_huber"]["classification_from_regression"]["macro_f1"],
                "fold2_mae": variants["regularized_tcn_huber"]["fold_metrics"][2]["mae"],
            },
            "tcn_classifier": {
                "task": "classification",
                "accuracy": variants["tcn_classifier"]["classification"]["accuracy"],
                "balanced_accuracy": variants["tcn_classifier"]["classification"]["balanced_accuracy"],
                "macro_f1": variants["tcn_classifier"]["classification"]["macro_f1"],
                "fold2_macro_f1": variants["tcn_classifier"]["fold_metrics"][2]["macro_f1"],
            },
        },
        "files": files,
        "rules": [
            "Do not overwrite these anchor metrics in follow-up experiments.",
            "All calibrated experiments must use the same outer folds.",
            "Outer test folds must never be used for early stopping or calibration.",
            "Public valence labels remain public-method labels, not SomaMind psychological labels.",
        ],
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    rows = manifest["models"]
    report = f"""# Child AU -> Valence Frozen Temporal Baseline

## Scope

This document freezes the current three temporal anchors for `PUB_CHILD_AU_VALENCE`. Later calibration and validation experiments must compare against these values without overwriting them.

## Frozen Models

| Model | Task | Overall Metric | Fold 2 Metric | Note |
|---|---|---:|---:|---|
| tiny_tcn_regressor | regression | MAE {rows['tiny_tcn_regressor']['mae']:.4f} | Fold 2 MAE {rows['tiny_tcn_regressor']['fold2_mae']:.4f} | Original causal TCN |
| regularized_tcn_huber | regression | MAE {rows['regularized_tcn_huber']['mae']:.4f} | Fold 2 MAE {rows['regularized_tcn_huber']['fold2_mae']:.4f} | Stronger regularization and Huber loss |
| tcn_classifier | classification | Macro F1 {rows['tcn_classifier']['macro_f1']:.4f} | Fold 2 Macro F1 {rows['tcn_classifier']['fold2_macro_f1']:.4f} | Direct 3-class temporal classifier |

## Frozen Split

- Outer split: `data/mvp/public/derived/child_au_valence/sequence_group_folds_v1.json`
- Sequence count: {manifest['sequence_count']}
- Frame count: {manifest['frame_count']}
- Group count: {manifest['group_count']}

## Integrity Manifest

- Manifest: `experiments/child_au_valence_frozen_temporal_baseline/manifest.json`
- Each frozen artifact has path, size, modification time, and SHA-256.

## Rules

- Do not overwrite these anchor metrics in follow-up experiments.
- All calibrated experiments must use the same outer folds.
- Outer test folds must never be used for early stopping or calibration.
- Public valence labels remain public-method labels, not SomaMind psychological labels.
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'manifest.json'}")
    print(f"Wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
