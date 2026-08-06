"""Train frame/window-level AU -> valence baselines on the imported public child dataset.

Windows slide over each sequence with size W and step 1.
Features come only from AU values inside the window (no valence statistics).
Labels are the valence of the last frame in each window.
Cross-validation groups by sequence prefix so all windows from one sequence stay in one fold.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
RAW = PUBLIC_ROOT / "raw" / "child_au_valence"
EXPERIMENT_ROOT = ROOT / "experiments" / "child_au_valence_window_baseline"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Window_Baseline_Report.md"

WINDOW_SIZE = 5
AU_COLUMNS = [
    "AU01_r", "AU02_r", "AU04_r", "AU05_r", "AU06_r", "AU07_r",
    "AU12_r", "AU14_r", "AU15_r", "AU17_r", "AU20_r", "AU25_r",
]


def read_au_csv(path: Path) -> list[dict[str, float]]:
    frames: list[dict[str, float]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            frame: dict[str, float] = {}
            for col in AU_COLUMNS:
                try:
                    frame[col] = float(row.get(col, "0") or "0")
                except ValueError:
                    frame[col] = 0.0
            frames.append(frame)
    return frames


def read_valence_file(path: Path) -> list[float]:
    values: list[float] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for idx, line in enumerate(fh):
            value = line.strip()
            if not value:
                continue
            if idx == 0 and value.replace("_", "").isalnum():
                continue
            try:
                values.append(float(value))
            except ValueError:
                continue
    return values


def slope(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    xs = list(range(n))
    x_mean = sum(xs) / n
    y_mean = sum(values) / n
    num = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, values))
    den = sum((x - x_mean) ** 2 for x in xs)
    return 0.0 if den == 0 else num / den


def build_windows() -> tuple[list[dict[str, Any]], list[str]]:
    windows: list[dict[str, Any]] = []
    au_dir = RAW / "AUs"
    val_dir = RAW / "Valences"

    for au_path in sorted(au_dir.glob("*_aus.csv")):
        seq = au_path.name.replace("_aus.csv", "")
        val_path = val_dir / f"{seq}_valences.csv"
        if not val_path.exists():
            continue

        au_frames = read_au_csv(au_path)
        valences = read_valence_file(val_path)
        n = min(len(au_frames), len(valences))
        if n < WINDOW_SIZE:
            continue

        group = seq.split("_")[0]
        asset_id = f"PUB_CHILD_AU_VALENCE_{seq}"

        for end in range(WINDOW_SIZE - 1, n):
            start = end - WINDOW_SIZE + 1
            window_aus = au_frames[start : end + 1]
            window_valences = valences[start : end + 1]

            feature_row: dict[str, Any] = {
                "asset_id": asset_id,
                "sequence_id": seq,
                "group_id": group,
                "frame_index": end,
                "window_start": start,
                "window_end": end,
            }

            for col in AU_COLUMNS:
                col_values = [frame[col] for frame in window_aus]
                feature_row[f"{col}_current"] = window_aus[-1][col]
                feature_row[f"{col}_mean"] = sum(col_values) / len(col_values)
                feature_row[f"{col}_std"] = (
                    math.sqrt(sum((v - sum(col_values) / len(col_values)) ** 2 for v in col_values) / len(col_values))
                    if len(col_values) > 1
                    else 0.0
                )
                feature_row[f"{col}_min"] = min(col_values)
                feature_row[f"{col}_max"] = max(col_values)
                feature_row[f"{col}_slope"] = slope(col_values)

            feature_row["y_valence"] = valences[end]
            windows.append(feature_row)

    feature_names = [
        key
        for key in windows[0].keys()
        if key.startswith("AU")
    ]
    return windows, feature_names


def valence_class(value: float) -> str:
    if value < -0.05:
        return "negative"
    if value > 0.05:
        return "positive"
    return "neutral"


def main() -> int:
    try:
        import joblib
        import numpy as np
        from sklearn.base import clone
        from sklearn.dummy import DummyClassifier, DummyRegressor
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        from sklearn.linear_model import LogisticRegression, Ridge
        from sklearn.metrics import (
            accuracy_score,
            balanced_accuracy_score,
            f1_score,
            mean_absolute_error,
            mean_squared_error,
            r2_score,
        )
        from sklearn.model_selection import GroupKFold
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except Exception as exc:
        raise SystemExit(f"Missing ML dependency: {exc}") from exc

    windows, feature_names = build_windows()
    if len(windows) < 20:
        raise SystemExit(f"Not enough windows for baseline: {len(windows)}")

    X = np.array([[float(w[name]) for name in feature_names] for w in windows], dtype=float)
    y_reg = np.array([float(w["y_valence"]) for w in windows], dtype=float)
    y_cls = np.array([valence_class(v) for v in y_reg])
    groups = np.array([w["group_id"] for w in windows])

    reg_models: dict[str, Any] = {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "random_forest": RandomForestRegressor(
            n_estimators=300, max_depth=5, min_samples_leaf=3, random_state=42
        ),
    }
    cls_models: dict[str, Any] = {
        "dummy_most_frequent": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=5, min_samples_leaf=3,
            class_weight="balanced", random_state=42,
        ),
    }

    try:
        from xgboost import XGBRegressor, XGBClassifier

        reg_models["xgboost"] = XGBRegressor(
            n_estimators=100, max_depth=3, learning_rate=0.05,
            subsample=0.9, colsample_bytree=0.9,
            objective="reg:squarederror", random_state=42,
        )
        cls_models["xgboost"] = XGBClassifier(
            n_estimators=100, max_depth=3, learning_rate=0.05,
            subsample=0.9, colsample_bytree=0.9,
            objective="multi:softprob", random_state=42,
        )
        xgboost_available = True
    except Exception:
        xgboost_available = False

    n_splits = min(5, len(set(groups)))
    cv = GroupKFold(n_splits=n_splits)
    EXPERIMENT_ROOT.mkdir(parents=True, exist_ok=True)

    regression_results: dict[str, dict[str, float]] = {}
    regression_predictions: list[dict[str, Any]] = []
    for model_name, model in reg_models.items():
        preds = np.zeros_like(y_reg)
        for train_idx, test_idx in cv.split(X, y_reg, groups):
            fitted = clone(model)
            fitted.fit(X[train_idx], y_reg[train_idx])
            preds[test_idx] = fitted.predict(X[test_idx])
        regression_results[model_name] = {
            "mae": float(mean_absolute_error(y_reg, preds)),
            "rmse": float(math.sqrt(mean_squared_error(y_reg, preds))),
            "r2": float(r2_score(y_reg, preds)),
        }
        for w, truth, pred in zip(windows, y_reg, preds):
            regression_predictions.append({
                "model": model_name,
                "asset_id": w["asset_id"],
                "sequence_id": w["sequence_id"],
                "group_id": w["group_id"],
                "frame_index": w["frame_index"],
                "y_true_valence": f"{truth:.6f}",
                "y_pred_valence": f"{pred:.6f}",
            })

    classification_results: dict[str, dict[str, float]] = {}
    classification_predictions: list[dict[str, Any]] = []
    for model_name, model in cls_models.items():
        preds = np.empty_like(y_cls)
        for train_idx, test_idx in cv.split(X, y_cls, groups):
            fitted = clone(model)
            fitted.fit(X[train_idx], y_cls[train_idx])
            preds[test_idx] = fitted.predict(X[test_idx])
        classification_results[model_name] = {
            "accuracy": float(accuracy_score(y_cls, preds)),
            "balanced_accuracy": float(balanced_accuracy_score(y_cls, preds)),
            "macro_f1": float(f1_score(y_cls, preds, average="macro")),
        }
        for w, truth, pred in zip(windows, y_cls, preds):
            classification_predictions.append({
                "model": model_name,
                "asset_id": w["asset_id"],
                "sequence_id": w["sequence_id"],
                "group_id": w["group_id"],
                "frame_index": w["frame_index"],
                "y_true_valence_class": truth,
                "y_pred_valence_class": pred,
            })

    best_reg_name = min(regression_results, key=lambda name: regression_results[name]["mae"])
    final_reg_model = clone(reg_models[best_reg_name])
    final_reg_model.fit(X, y_reg)
    joblib.dump({"model": final_reg_model, "feature_names": feature_names}, EXPERIMENT_ROOT / "final_regression_model.joblib")

    feature_importance_rows: list[dict[str, Any]] = []
    if best_reg_name == "random_forest":
        importances = final_reg_model.feature_importances_
    elif best_reg_name == "xgboost":
        importances = final_reg_model.feature_importances_
    elif best_reg_name == "ridge":
        importances = abs(final_reg_model.named_steps["ridge"].coef_)
    else:
        importances = None
    if importances is not None:
        if hasattr(importances, "ravel"):
            importances = importances.ravel()
        for name, value in sorted(zip(feature_names, importances), key=lambda pair: float(pair[1]), reverse=True):
            feature_importance_rows.append({"feature": name, "importance": f"{float(value):.8f}"})

    with (EXPERIMENT_ROOT / "regression_cv_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(regression_predictions[0].keys()))
        writer.writeheader()
        writer.writerows(regression_predictions)
    with (EXPERIMENT_ROOT / "classification_cv_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(classification_predictions[0].keys()))
        writer.writeheader()
        writer.writerows(classification_predictions)
    with (EXPERIMENT_ROOT / "feature_importance.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["feature", "importance"])
        writer.writeheader()
        writer.writerows(feature_importance_rows)

    class_counts = {str(label): int((y_cls == label).sum()) for label in sorted(set(y_cls))}
    report = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "level": "frame_window",
        "window_size": WINDOW_SIZE,
        "window_step": 1,
        "window_count": len(windows),
        "group_count": len(set(groups)),
        "cv": f"GroupKFold(n_splits={n_splits}, group=sequence prefix)",
        "feature_count": len(feature_names),
        "target": "frame-level valence at window end",
        "class_rule": "negative < -0.05, neutral [-0.05, 0.05], positive > 0.05",
        "class_counts": class_counts,
        "xgboost_available": xgboost_available,
        "best_regression_model": best_reg_name,
        "regression": regression_results,
        "classification": classification_results,
        "artifacts": {
            "regression_predictions": str((EXPERIMENT_ROOT / "regression_cv_predictions.csv").relative_to(ROOT)),
            "classification_predictions": str((EXPERIMENT_ROOT / "classification_cv_predictions.csv").relative_to(ROOT)),
            "feature_importance": str((EXPERIMENT_ROOT / "feature_importance.csv").relative_to(ROOT)),
            "final_regression_model": str((EXPERIMENT_ROOT / "final_regression_model.joblib").relative_to(ROOT)),
        },
    }
    (EXPERIMENT_ROOT / "metrics.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    top_features = feature_importance_rows[:15]
    reg_lines = "\n".join(
        f"| {name} | {v['mae']:.4f} | {v['rmse']:.4f} | {v['r2']:.4f} |"
        for name, v in sorted(regression_results.items(), key=lambda item: item[1]["mae"])
    )
    cls_lines = "\n".join(
        f"| {name} | {v['accuracy']:.4f} | {v['balanced_accuracy']:.4f} | {v['macro_f1']:.4f} |"
        for name, v in sorted(classification_results.items(), key=lambda item: item[1]["macro_f1"], reverse=True)
    )
    feature_lines = "\n".join(
        f"| {row['feature']} | {row['importance']} |" for row in top_features
    ) or "| N/A | N/A |"

    REPORT_PATH.write_text(
        f"""# Child AU -> Valence Window-Level Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Level: frame/window
- Window size: {WINDOW_SIZE} frames, step 1
- Windows: {len(windows)} sliding windows from {len(set(groups))} sequences
- CV: `{report['cv']}`
- Features: {len(feature_names)} window-level AU features (current/mean/std/min/max/slope per AU)
- Regression target: valence at window end frame
- Classification target: derived from valence; {report['class_rule']}
- Class counts: {class_counts}

Features use only AU values inside the window. No valence statistics are used as input, so there is no label leakage.

This is a public-data method baseline only. It does not create SomaMind psychological labels.

## Regression Results

| Model | MAE | RMSE | R2 |
|---|---:|---:|---:|
{reg_lines}

Best regression model by MAE: `{best_reg_name}`.

## Classification Results

| Model | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---:|
{cls_lines}

## Top Features

Feature importance is reported as absolute standardized coefficients for `ridge`, or model-provided feature importances for tree models.

| Feature | Importance |
|---|---:|
{feature_lines}

## Artifacts

- Metrics: `experiments/child_au_valence_window_baseline/metrics.json`
- Regression CV predictions: `experiments/child_au_valence_window_baseline/regression_cv_predictions.csv`
- Classification CV predictions: `experiments/child_au_valence_window_baseline/classification_cv_predictions.csv`
- Feature importance: `experiments/child_au_valence_window_baseline/feature_importance.csv`
- Final regression model: `experiments/child_au_valence_window_baseline/final_regression_model.joblib`

## Interpretation

Window-level training increases sample count compared to the sequence-level baseline. Features now include temporal dynamics (slope, std) within each window. The next step could try larger windows, overlapping vs non-overlapping splits, or lightweight sequence models (TCN/BiLSTM) while still grouping by sequence prefix.
""",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
