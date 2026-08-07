"""Train the first SomaMind subject-level baseline when data is ready.

This script intentionally supports the current zero-trainable-sample state. It
always writes a manifest/report, and only trains models when acceptance gates are
satisfied.

Inputs:
- data/mvp/current/derived/subject_features_v1.csv
- data/mvp/current/scale_scores.csv
- data/mvp/current/expert_ratings.csv

Outputs:
- experiments/somamind_subject_baseline/training_manifest.json
- experiments/somamind_subject_baseline/metrics.json
- experiments/somamind_subject_baseline/cv_predictions.csv
- experiments/somamind_subject_baseline/feature_importance.csv
- Document/SomaMind_Subject_Level_Baseline_Report.md
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CURRENT = ROOT / "data" / "mvp" / "current"
FEATURE_PATH = CURRENT / "derived" / "subject_features_v1.csv"
SCALE_PATH = CURRENT / "scale_scores.csv"
EXPERT_PATH = CURRENT / "expert_ratings.csv"
ELIGIBILITY_PATH = CURRENT / "quality_reports" / "train_eligibility_report.csv"
EXPERIMENT_ROOT = ROOT / "experiments" / "somamind_subject_baseline"
MANIFEST_PATH = EXPERIMENT_ROOT / "training_manifest.json"
METRICS_PATH = EXPERIMENT_ROOT / "metrics.json"
PREDICTIONS_PATH = EXPERIMENT_ROOT / "cv_predictions.csv"
FEATURE_IMPORTANCE_PATH = EXPERIMENT_ROOT / "feature_importance.csv"
REPORT_PATH = ROOT / "Document" / "SomaMind_Subject_Level_Baseline_Report.md"

MIN_SANITY_SUBJECTS = 2
RECOMMENDED_BASELINE_SUBJECTS = 10
FORMAL_BASELINE_SUBJECTS = 15
TARGET_PRIORITY = [
    ("scale_scores", "anxiety_score"),
    ("expert_ratings", "anxiety_level"),
    ("scale_scores", "impulse_control_score"),
    ("expert_ratings", "impulse_control"),
    ("scale_scores", "frustration_tolerance_score"),
    ("expert_ratings", "frustration_tolerance"),
]
NON_FEATURE_COLUMNS = {"subject_id", "feature_version"}


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [{k: "" if v is None else str(v).strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in fieldnames})


def as_float(value: str) -> float | None:
    if value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def numeric_feature_names(feature_rows: list[dict[str, str]]) -> list[str]:
    if not feature_rows:
        return []
    names: list[str] = []
    for name in feature_rows[0].keys():
        if name in NON_FEATURE_COLUMNS:
            continue
        values = [as_float(row.get(name, "")) for row in feature_rows]
        if any(value is not None for value in values):
            names.append(name)
    return names


def collect_labels(scale_rows: list[dict[str, str]], expert_rows: list[dict[str, str]]) -> dict[tuple[str, str, str], list[float]]:
    labels: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for row in scale_rows:
        subject_id = row.get("subject_id", "")
        if not subject_id:
            continue
        for source, target in TARGET_PRIORITY:
            if source != "scale_scores":
                continue
            value = as_float(row.get(target, ""))
            if value is not None:
                labels[(subject_id, source, target)].append(value)
    for row in expert_rows:
        subject_id = row.get("subject_id", "")
        if not subject_id:
            continue
        for source, target in TARGET_PRIORITY:
            if source != "expert_ratings":
                continue
            value = as_float(row.get(target, ""))
            if value is not None:
                labels[(subject_id, source, target)].append(value)
    return labels


def choose_target(subject_ids: set[str], labels: dict[tuple[str, str, str], list[float]]) -> dict[str, Any] | None:
    for source, target in TARGET_PRIORITY:
        y_by_subject: dict[str, float] = {}
        for subject_id in sorted(subject_ids):
            values = labels.get((subject_id, source, target), [])
            if values:
                y_by_subject[subject_id] = float(mean(values))
        if len(y_by_subject) >= MIN_SANITY_SUBJECTS:
            return {
                "source": source,
                "target": target,
                "subject_count": len(y_by_subject),
                "y_by_subject": y_by_subject,
            }
    return None


def build_training_rows(feature_rows: list[dict[str, str]], target: dict[str, Any] | None) -> list[dict[str, Any]]:
    if target is None:
        return []
    y_by_subject = target["y_by_subject"]
    rows: list[dict[str, Any]] = []
    for row in feature_rows:
        subject_id = row.get("subject_id", "")
        if subject_id in y_by_subject:
            out: dict[str, Any] = dict(row)
            out["target_value"] = y_by_subject[subject_id]
            rows.append(out)
    return rows


def acceptance_checks(
    feature_rows: list[dict[str, str]],
    scale_rows: list[dict[str, str]],
    expert_rows: list[dict[str, str]],
    train_rows: list[dict[str, Any]],
    feature_names: list[str],
    target: dict[str, Any] | None,
) -> dict[str, Any]:
    feature_subjects = {row.get("subject_id", "") for row in feature_rows if row.get("subject_id", "")}
    label_subjects = {
        row.get("subject_id", "") for row in scale_rows + expert_rows if row.get("subject_id", "")
    }
    checks = {
        "has_subject_features": len(feature_rows) > 0,
        "has_subject_id": bool(feature_subjects),
        "has_psychological_labels": bool(label_subjects),
        "has_trainable_target": target is not None,
        "has_numeric_features": len(feature_names) > 0,
        "min_2_subjects_for_sanity_split": len(train_rows) >= MIN_SANITY_SUBJECTS,
        "recommended_10_subjects_for_baseline": len(train_rows) >= RECOMMENDED_BASELINE_SUBJECTS,
        "formal_15_subjects_for_reportable_baseline": len(train_rows) >= FORMAL_BASELINE_SUBJECTS,
    }
    blocking = [
        name
        for name in [
            "has_subject_features",
            "has_subject_id",
            "has_psychological_labels",
            "has_trainable_target",
            "has_numeric_features",
            "min_2_subjects_for_sanity_split",
        ]
        if not checks[name]
    ]
    return {
        "checks": checks,
        "blocking_reasons": blocking,
        "status": "ready_for_training" if not blocking else "not_enough_data",
        "feature_subject_count": len(feature_subjects),
        "label_subject_count": len(label_subjects),
        "trainable_subject_count": len(train_rows),
    }


def train_regression_baselines(train_rows: list[dict[str, Any]], feature_names: list[str]) -> dict[str, Any]:
    try:
        import numpy as np
        from sklearn.base import clone
        from sklearn.dummy import DummyRegressor
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.linear_model import Ridge
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        from sklearn.model_selection import LeaveOneOut
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise SystemExit(f"Missing ML dependency for subject baseline: {exc}") from exc

    X = np.array([[float(row.get(name) or 0.0) for name in feature_names] for row in train_rows], dtype=float)
    y = np.array([float(row["target_value"]) for row in train_rows], dtype=float)
    subject_ids = np.array([row["subject_id"] for row in train_rows])
    cv = LeaveOneOut()

    models: dict[str, Any] = {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "random_forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=3,
            min_samples_leaf=1,
            random_state=42,
        ),
    }

    metrics: dict[str, dict[str, float]] = {}
    predictions: list[dict[str, Any]] = []
    for model_name, model in models.items():
        preds = np.zeros_like(y, dtype=float)
        for train_idx, test_idx in cv.split(X, y):
            fitted = clone(model)
            fitted.fit(X[train_idx], y[train_idx])
            preds[test_idx] = fitted.predict(X[test_idx])
        metrics[model_name] = {
            "mae": float(mean_absolute_error(y, preds)),
            "rmse": float(math.sqrt(mean_squared_error(y, preds))),
            "r2": float(r2_score(y, preds)) if len(y) > 2 else None,
        }
        for subject_id, truth, pred in zip(subject_ids, y, preds):
            predictions.append(
                {
                    "model": model_name,
                    "subject_id": subject_id,
                    "y_true": f"{truth:.6f}",
                    "y_pred": f"{pred:.6f}",
                }
            )

    best_model = min(metrics, key=lambda name: metrics[name]["mae"])
    feature_importance: list[dict[str, Any]] = []
    if best_model == "ridge":
        fitted = clone(models[best_model])
        fitted.fit(X, y)
        coefs = abs(fitted.named_steps["ridge"].coef_).ravel()
        feature_importance = [
            {"feature": name, "importance": f"{float(value):.8f}"}
            for name, value in sorted(zip(feature_names, coefs), key=lambda pair: float(pair[1]), reverse=True)
        ]
    elif best_model == "random_forest":
        fitted = clone(models[best_model])
        fitted.fit(X, y)
        feature_importance = [
            {"feature": name, "importance": f"{float(value):.8f}"}
            for name, value in sorted(zip(feature_names, fitted.feature_importances_), key=lambda pair: float(pair[1]), reverse=True)
        ]

    return {
        "cv": "LeaveOneOut by subject_id; one row per subject",
        "target_type": "regression",
        "metrics": metrics,
        "best_model": best_model,
        "predictions": predictions,
        "feature_importance": feature_importance,
    }


def render_report(manifest: dict[str, Any], metrics: dict[str, Any], acceptance: dict[str, Any]) -> str:
    checks = acceptance["checks"]
    check_lines = "\n".join(
        f"| {name} | {str(value).lower()} |" for name, value in checks.items()
    )
    blocking_lines = "\n".join(f"- {item}" for item in acceptance["blocking_reasons"]) or "- None"

    if metrics.get("status") == "trained":
        reg_lines = "\n".join(
            f"| {name} | {values['mae']:.4f} | {values['rmse']:.4f} | {values['r2']:.4f} |"
            for name, values in sorted(metrics["regression"].items(), key=lambda item: item[1]["mae"])
        )
        result_section = f"""## Regression Results

Target: `{metrics['target']['source']}.{metrics['target']['target']}`

| Model | MAE | RMSE | R2 |
|---|---:|---:|---:|
{reg_lines}

Best model by MAE: `{metrics['best_model']}`.
"""
    else:
        result_section = """## Regression Results

No model was trained because the current SomaMind dataset does not meet the minimum training gates.
"""

    return f"""# SomaMind Subject-Level Baseline Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Status: `{metrics['status']}`
- Feature rows: {manifest['feature_row_count']}
- Scale label rows: {manifest['scale_label_row_count']}
- Expert rating rows: {manifest['expert_rating_row_count']}
- Trainable subject rows: {acceptance['trainable_subject_count']}
- Minimum sanity subjects: {MIN_SANITY_SUBJECTS}
- Recommended baseline subjects: {RECOMMENDED_BASELINE_SUBJECTS}-{FORMAL_BASELINE_SUBJECTS}

## Training Gates

| Gate | Passed |
|---|---:|
{check_lines}

Blocking reasons:

{blocking_lines}

{result_section}

## Fixed Acceptance Criteria

- At least one row in `data/mvp/current/derived/subject_features_v1.csv`.
- Every training row must have `subject_id`.
- At least one SomaMind-owned psychological label source: `scale_scores.csv` or `expert_ratings.csv`.
- At least one numeric feature column.
- At least {MIN_SANITY_SUBJECTS} labeled subjects for sanity training.
- Prefer {RECOMMENDED_BASELINE_SUBJECTS}-{FORMAL_BASELINE_SUBJECTS}+ subjects for a reportable baseline.
- All future train/validation/test splits must be by `subject_id`, never by video clip.

## Artifacts

- Manifest: `experiments/somamind_subject_baseline/training_manifest.json`
- Metrics: `experiments/somamind_subject_baseline/metrics.json`
- CV predictions: `experiments/somamind_subject_baseline/cv_predictions.csv`
- Feature importance: `experiments/somamind_subject_baseline/feature_importance.csv`
"""


def main() -> int:
    EXPERIMENT_ROOT.mkdir(parents=True, exist_ok=True)
    feature_rows = read_csv(FEATURE_PATH)
    scale_rows = read_csv(SCALE_PATH)
    expert_rows = read_csv(EXPERT_PATH)
    eligibility_rows = read_csv(ELIGIBILITY_PATH)
    feature_names = numeric_feature_names(feature_rows)
    feature_subjects = {row.get("subject_id", "") for row in feature_rows if row.get("subject_id", "")}
    labels = collect_labels(scale_rows, expert_rows)
    target = choose_target(feature_subjects, labels)
    train_rows = build_training_rows(feature_rows, target)
    acceptance = acceptance_checks(feature_rows, scale_rows, expert_rows, train_rows, feature_names, target)

    manifest = {
        "dataset_id": "SOMAMIND_CURRENT_MVP",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": acceptance["status"],
        "feature_path": str(FEATURE_PATH.relative_to(ROOT)).replace("\\", "/"),
        "scale_scores_path": str(SCALE_PATH.relative_to(ROOT)).replace("\\", "/"),
        "expert_ratings_path": str(EXPERT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "eligibility_path": str(ELIGIBILITY_PATH.relative_to(ROOT)).replace("\\", "/"),
        "feature_row_count": len(feature_rows),
        "feature_count": len(feature_names),
        "feature_names": feature_names,
        "scale_label_row_count": len(scale_rows),
        "expert_rating_row_count": len(expert_rows),
        "eligibility_row_count": len(eligibility_rows),
        "acceptance": acceptance,
        "target_priority": [f"{source}.{target_name}" for source, target_name in TARGET_PRIORITY],
        "selected_target": None if target is None else {
            "source": target["source"],
            "target": target["target"],
            "subject_count": target["subject_count"],
        },
    }

    if acceptance["status"] != "ready_for_training":
        metrics: dict[str, Any] = {
            "dataset_id": "SOMAMIND_CURRENT_MVP",
            "status": "not_enough_data",
            "reason": "minimum training gates not satisfied",
            "blocking_reasons": acceptance["blocking_reasons"],
            "trainable_subject_count": acceptance["trainable_subject_count"],
            "regression": {},
            "classification": {},
        }
        write_csv(PREDICTIONS_PATH, ["model", "subject_id", "y_true", "y_pred"], [])
        write_csv(FEATURE_IMPORTANCE_PATH, ["feature", "importance"], [])
    else:
        trained = train_regression_baselines(train_rows, feature_names)
        metrics = {
            "dataset_id": "SOMAMIND_CURRENT_MVP",
            "status": "trained",
            "cv": trained["cv"],
            "target": {
                "source": target["source"],
                "target": target["target"],
                "subject_count": target["subject_count"],
            },
            "best_model": trained["best_model"],
            "regression": trained["metrics"],
            "classification": {},
        }
        write_csv(PREDICTIONS_PATH, ["model", "subject_id", "y_true", "y_pred"], trained["predictions"])
        write_csv(FEATURE_IMPORTANCE_PATH, ["feature", "importance"], trained["feature_importance"])

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    METRICS_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    REPORT_PATH.write_text(render_report(manifest, metrics, acceptance), encoding="utf-8")

    print(json.dumps({
        "status": metrics["status"],
        "trainable_subject_count": acceptance["trainable_subject_count"],
        "blocking_reasons": acceptance["blocking_reasons"],
        "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
        "metrics": str(METRICS_PATH.relative_to(ROOT)),
        "report": str(REPORT_PATH.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

