"""Train first AU -> valence baselines on the imported public child dataset."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
FEATURE_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_summary_v1.csv"
EXPERIMENT_ROOT = ROOT / "experiments" / "child_au_valence_baseline"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Baseline_Report.md"


def read_rows() -> list[dict[str, str]]:
    with FEATURE_PATH.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def valence_class(value: float) -> str:
    if value < -0.05:
        return "negative"
    if value > 0.05:
        return "positive"
    return "neutral"


def group_id(sequence_id: str) -> str:
    return sequence_id.split("_")[0]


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
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise SystemExit(f"Missing ML dependency: {exc}") from exc

    rows = read_rows()
    if len(rows) < 10:
        raise SystemExit(f"Not enough rows for baseline: {len(rows)}")

    feature_names = [
        name
        for name in rows[0]
        if name == "frame_count" or name.startswith("AU")
    ]
    X = np.array([[float(row[name] or 0.0) for name in feature_names] for row in rows], dtype=float)
    y_reg = np.array([float(row["valence_mean"]) for row in rows], dtype=float)
    y_cls = np.array([valence_class(value) for value in y_reg])
    groups = np.array([group_id(row["sequence_id"]) for row in rows])

    reg_models: dict[str, Any] = {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "random_forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=4,
            min_samples_leaf=2,
            random_state=42,
        ),
    }
    cls_models: dict[str, Any] = {
        "dummy_most_frequent": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=4,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
        ),
    }

    try:
        from xgboost import XGBRegressor

        reg_models["xgboost"] = XGBRegressor(
            n_estimators=80,
            max_depth=2,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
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
        for row, truth, pred in zip(rows, y_reg, preds):
            regression_predictions.append(
                {
                    "model": model_name,
                    "asset_id": row["asset_id"],
                    "sequence_id": row["sequence_id"],
                    "group_id": group_id(row["sequence_id"]),
                    "y_true_valence_mean": f"{truth:.6f}",
                    "y_pred_valence_mean": f"{pred:.6f}",
                }
            )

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
        for row, truth, pred in zip(rows, y_cls, preds):
            classification_predictions.append(
                {
                    "model": model_name,
                    "asset_id": row["asset_id"],
                    "sequence_id": row["sequence_id"],
                    "group_id": group_id(row["sequence_id"]),
                    "y_true_valence_class": truth,
                    "y_pred_valence_class": pred,
                }
            )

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
        "sample_count": len(rows),
        "group_count": len(set(groups)),
        "cv": f"GroupKFold(n_splits={n_splits}, group=sequence prefix)",
        "feature_count": len(feature_names),
        "target": "sequence-level valence_mean",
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

    top_features = feature_importance_rows[:10]
    reg_lines = "\n".join(
        f"| {name} | {values['mae']:.4f} | {values['rmse']:.4f} | {values['r2']:.4f} |"
        for name, values in sorted(regression_results.items(), key=lambda item: item[1]["mae"])
    )
    cls_lines = "\n".join(
        f"| {name} | {values['accuracy']:.4f} | {values['balanced_accuracy']:.4f} | {values['macro_f1']:.4f} |"
        for name, values in sorted(classification_results.items(), key=lambda item: item[1]["macro_f1"], reverse=True)
    )
    feature_lines = "\n".join(
        f"| {row['feature']} | {row['importance']} |" for row in top_features
    ) or "| N/A | N/A |"

    REPORT_PATH.write_text(
        f"""# Child AU -> Valence Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Samples: {len(rows)} paired AU/valence sequences
- Groups: {len(set(groups))} sequence prefixes, split with `{report['cv']}`
- Features: {len(feature_names)} sequence-level AU summary features
- Regression target: `valence_mean`
- Classification target: derived from `valence_mean`; {report['class_rule']}
- Class counts: {class_counts}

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

- Metrics: `experiments/child_au_valence_baseline/metrics.json`
- Regression CV predictions: `experiments/child_au_valence_baseline/regression_cv_predictions.csv`
- Classification CV predictions: `experiments/child_au_valence_baseline/classification_cv_predictions.csv`
- Feature importance: `experiments/child_au_valence_baseline/feature_importance.csv`
- Final regression model: `experiments/child_au_valence_baseline/final_regression_model.joblib`

## Interpretation

The sample size is small, so this baseline is useful for checking the AU feature pipeline and evaluation protocol rather than claiming strong generalization. The next step should use frame-level or window-level training while still grouping by sequence prefix.
""",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


