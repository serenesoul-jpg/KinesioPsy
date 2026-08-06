"""Train temporal AU -> valence variants on the frozen child AU/Valence folds.

Variants:
- regularized_tcn_huber: causal TCN regressor with stronger dropout, smaller hidden size,
  Huber loss, lower learning rate, and stronger weight decay.
- tcn_classifier: causal TCN frame classifier trained directly on valence classes.
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
TENSOR_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_tensors_v1.npz"
FOLDS_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_group_folds_v1.json"
EXPERIMENT_ROOT = ROOT / "experiments" / "child_au_valence_temporal_variants"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Temporal_Variants_Report.md"

CLASS_NAMES = ["negative", "neutral", "positive"]


def valence_class(value: float) -> str:
    if value < -0.05:
        return "negative"
    if value > 0.05:
        return "positive"
    return "neutral"


def class_index(value: float) -> int:
    return CLASS_NAMES.index(valence_class(value))


def main() -> int:
    try:
        import numpy as np
        import torch
        import torch.nn as nn
        import torch.nn.functional as F
        from sklearn.metrics import (
            accuracy_score,
            balanced_accuracy_score,
            f1_score,
            mean_absolute_error,
            mean_squared_error,
            r2_score,
        )
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise SystemExit(f"Missing temporal-model dependency: {exc}") from exc

    seed = 42
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)

    data = np.load(TENSOR_PATH, allow_pickle=True)
    X = data["X"].astype("float32")
    y = data["y"].astype("float32")
    mask = data["mask"].astype("float32")
    sequence_ids = [str(v) for v in data["sequence_ids"]]
    groups = [str(v) for v in data["groups"]]
    feature_names = [str(v) for v in data["feature_names"]]
    folds = json.loads(FOLDS_PATH.read_text(encoding="utf-8"))["folds"]
    y_cls = np.vectorize(class_index)(y).astype("int64")

    class CausalConv1d(nn.Module):
        def __init__(self, in_channels: int, out_channels: int, kernel_size: int, dilation: int) -> None:
            super().__init__()
            self.left_padding = (kernel_size - 1) * dilation
            self.conv = nn.Conv1d(in_channels, out_channels, kernel_size, dilation=dilation)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return self.conv(F.pad(values, (self.left_padding, 0)))

    class ResidualBlock(nn.Module):
        def __init__(self, channels: int, kernel_size: int, dilation: int, dropout: float) -> None:
            super().__init__()
            self.conv1 = CausalConv1d(channels, channels, kernel_size, dilation)
            self.conv2 = CausalConv1d(channels, channels, kernel_size, dilation)
            self.dropout = nn.Dropout(dropout)
            self.norm1 = nn.GroupNorm(1, channels)
            self.norm2 = nn.GroupNorm(1, channels)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            residual = values
            values = self.dropout(torch.relu(self.norm1(self.conv1(values))))
            values = self.dropout(torch.relu(self.norm2(self.conv2(values))))
            return values + residual

    class TinyTCNBackbone(nn.Module):
        def __init__(self, input_dim: int, hidden: int, dropout: float) -> None:
            super().__init__()
            self.input = nn.Conv1d(input_dim, hidden, kernel_size=1)
            self.blocks = nn.Sequential(
                ResidualBlock(hidden, kernel_size=3, dilation=1, dropout=dropout),
                ResidualBlock(hidden, kernel_size=3, dilation=2, dropout=dropout),
                ResidualBlock(hidden, kernel_size=3, dilation=4, dropout=dropout),
            )

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            values = values.transpose(1, 2)
            values = torch.relu(self.input(values))
            return self.blocks(values)

    class TCNRegressor(nn.Module):
        def __init__(self, input_dim: int) -> None:
            super().__init__()
            self.backbone = TinyTCNBackbone(input_dim=input_dim, hidden=16, dropout=0.30)
            self.output = nn.Conv1d(16, 1, kernel_size=1)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return self.output(self.backbone(values)).squeeze(1)

    class TCNClassifier(nn.Module):
        def __init__(self, input_dim: int) -> None:
            super().__init__()
            self.backbone = TinyTCNBackbone(input_dim=input_dim, hidden=16, dropout=0.30)
            self.output = nn.Conv1d(16, len(CLASS_NAMES), kernel_size=1)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return self.output(self.backbone(values)).transpose(1, 2)

    def standardize(train_idx: list[int], test_idx: list[int]) -> tuple[np.ndarray, np.ndarray]:
        train_mask = mask[train_idx].astype(bool)
        train_values = X[train_idx][train_mask]
        mean = train_values.mean(axis=0)
        std = train_values.std(axis=0)
        std[std < 1e-6] = 1.0
        return (X[train_idx] - mean) / std, (X[test_idx] - mean) / std

    def masked_huber(pred: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor) -> torch.Tensor:
        losses = F.smooth_l1_loss(pred, truth, beta=0.10, reduction="none")
        return (losses * valid).sum() / valid.sum().clamp_min(1.0)

    def masked_ce(logits: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
        losses = F.cross_entropy(logits.reshape(-1, len(CLASS_NAMES)), truth.reshape(-1), weight=weights, reduction="none")
        losses = losses.reshape_as(valid)
        return (losses * valid).sum() / valid.sum().clamp_min(1.0)

    def class_weights(train_idx: list[int]) -> torch.Tensor:
        labels = y_cls[train_idx][mask[train_idx].astype(bool)]
        counts = np.bincount(labels, minlength=len(CLASS_NAMES)).astype("float32")
        weights = counts.sum() / np.maximum(counts, 1.0)
        weights = weights / weights.mean()
        return torch.tensor(weights, dtype=torch.float32)

    def train_regressor() -> tuple[dict[str, Any], list[dict[str, Any]]]:
        all_predictions: list[dict[str, Any]] = []
        fold_metrics: list[dict[str, float]] = []
        for fold in folds:
            fold_id = int(fold["fold_id"])
            train_idx = [int(i) for i in fold["train_indices"]]
            test_idx = [int(i) for i in fold["test_indices"]]
            X_train, X_test = standardize(train_idx, test_idx)

            model = TCNRegressor(input_dim=X.shape[-1])
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.03)
            x_train_t = torch.tensor(X_train, dtype=torch.float32)
            y_train_t = torch.tensor(y[train_idx], dtype=torch.float32)
            mask_train_t = torch.tensor(mask[train_idx], dtype=torch.float32)

            best_loss = float("inf")
            best_state: dict[str, torch.Tensor] | None = None
            stale = 0
            for _epoch in range(700):
                model.train()
                optimizer.zero_grad()
                loss = masked_huber(model(x_train_t), y_train_t, mask_train_t)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 0.75)
                optimizer.step()
                current = float(loss.detach().cpu())
                if current + 1e-5 < best_loss:
                    best_loss = current
                    best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
                    stale = 0
                else:
                    stale += 1
                if stale >= 70:
                    break
            if best_state is not None:
                model.load_state_dict(best_state)

            model.eval()
            with torch.no_grad():
                pred_test = model(torch.tensor(X_test, dtype=torch.float32)).cpu().numpy()

            y_true_values: list[float] = []
            y_pred_values: list[float] = []
            for local_idx, seq_idx in enumerate(test_idx):
                valid_len = int(mask[seq_idx].sum())
                for frame_idx in range(valid_len):
                    truth = float(y[seq_idx, frame_idx])
                    pred = float(pred_test[local_idx, frame_idx])
                    y_true_values.append(truth)
                    y_pred_values.append(pred)
                    all_predictions.append({
                        "variant": "regularized_tcn_huber",
                        "fold_id": fold_id,
                        "sequence_id": sequence_ids[seq_idx],
                        "group_id": groups[seq_idx],
                        "frame_index": frame_idx,
                        "y_true_valence": f"{truth:.6f}",
                        "y_pred_valence": f"{pred:.6f}",
                        "y_true_class": valence_class(truth),
                        "y_pred_class": valence_class(pred),
                    })
            fold_metrics.append({
                "fold_id": fold_id,
                "mae": float(mean_absolute_error(y_true_values, y_pred_values)),
                "rmse": float(math.sqrt(mean_squared_error(y_true_values, y_pred_values))),
                "r2": float(r2_score(y_true_values, y_pred_values)),
                "frame_count": len(y_true_values),
            })

        y_true = [float(row["y_true_valence"]) for row in all_predictions]
        y_pred = [float(row["y_pred_valence"]) for row in all_predictions]
        y_true_cls = [row["y_true_class"] for row in all_predictions]
        y_pred_cls = [row["y_pred_class"] for row in all_predictions]
        metrics = {
            "model": "regularized_tcn_huber",
            "task": "regression",
            "regression": {
                "mae": float(mean_absolute_error(y_true, y_pred)),
                "rmse": float(math.sqrt(mean_squared_error(y_true, y_pred))),
                "r2": float(r2_score(y_true, y_pred)),
            },
            "classification_from_regression": {
                "accuracy": float(accuracy_score(y_true_cls, y_pred_cls)),
                "balanced_accuracy": float(balanced_accuracy_score(y_true_cls, y_pred_cls)),
                "macro_f1": float(f1_score(y_true_cls, y_pred_cls, average="macro")),
            },
            "fold_metrics": fold_metrics,
        }
        return metrics, all_predictions

    def train_classifier() -> tuple[dict[str, Any], list[dict[str, Any]]]:
        all_predictions: list[dict[str, Any]] = []
        fold_metrics: list[dict[str, float]] = []
        for fold in folds:
            fold_id = int(fold["fold_id"])
            train_idx = [int(i) for i in fold["train_indices"]]
            test_idx = [int(i) for i in fold["test_indices"]]
            X_train, X_test = standardize(train_idx, test_idx)

            model = TCNClassifier(input_dim=X.shape[-1])
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.03)
            weights = class_weights(train_idx)
            x_train_t = torch.tensor(X_train, dtype=torch.float32)
            y_train_t = torch.tensor(y_cls[train_idx], dtype=torch.long)
            mask_train_t = torch.tensor(mask[train_idx], dtype=torch.float32)

            best_loss = float("inf")
            best_state: dict[str, torch.Tensor] | None = None
            stale = 0
            for _epoch in range(700):
                model.train()
                optimizer.zero_grad()
                loss = masked_ce(model(x_train_t), y_train_t, mask_train_t, weights)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 0.75)
                optimizer.step()
                current = float(loss.detach().cpu())
                if current + 1e-5 < best_loss:
                    best_loss = current
                    best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
                    stale = 0
                else:
                    stale += 1
                if stale >= 70:
                    break
            if best_state is not None:
                model.load_state_dict(best_state)

            model.eval()
            with torch.no_grad():
                logits = model(torch.tensor(X_test, dtype=torch.float32)).cpu().numpy()
            pred_test = logits.argmax(axis=-1)

            y_true_values: list[int] = []
            y_pred_values: list[int] = []
            for local_idx, seq_idx in enumerate(test_idx):
                valid_len = int(mask[seq_idx].sum())
                for frame_idx in range(valid_len):
                    truth = int(y_cls[seq_idx, frame_idx])
                    pred = int(pred_test[local_idx, frame_idx])
                    y_true_values.append(truth)
                    y_pred_values.append(pred)
                    all_predictions.append({
                        "variant": "tcn_classifier",
                        "fold_id": fold_id,
                        "sequence_id": sequence_ids[seq_idx],
                        "group_id": groups[seq_idx],
                        "frame_index": frame_idx,
                        "y_true_class": CLASS_NAMES[truth],
                        "y_pred_class": CLASS_NAMES[pred],
                    })
            fold_metrics.append({
                "fold_id": fold_id,
                "accuracy": float(accuracy_score(y_true_values, y_pred_values)),
                "balanced_accuracy": float(balanced_accuracy_score(y_true_values, y_pred_values)),
                "macro_f1": float(f1_score(y_true_values, y_pred_values, average="macro")),
                "frame_count": len(y_true_values),
            })

        y_true_all = [CLASS_NAMES.index(row["y_true_class"]) for row in all_predictions]
        y_pred_all = [CLASS_NAMES.index(row["y_pred_class"]) for row in all_predictions]
        metrics = {
            "model": "tcn_classifier",
            "task": "classification",
            "classification": {
                "accuracy": float(accuracy_score(y_true_all, y_pred_all)),
                "balanced_accuracy": float(balanced_accuracy_score(y_true_all, y_pred_all)),
                "macro_f1": float(f1_score(y_true_all, y_pred_all, average="macro")),
            },
            "fold_metrics": fold_metrics,
        }
        return metrics, all_predictions

    EXPERIMENT_ROOT.mkdir(parents=True, exist_ok=True)
    reg_metrics, reg_predictions = train_regressor()
    cls_metrics, cls_predictions = train_classifier()

    metrics = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "level": "sequence_frame",
        "sequence_count": int(X.shape[0]),
        "frame_count": int(mask.sum()),
        "group_count": len(set(groups)),
        "feature_count": len(feature_names),
        "max_len": int(X.shape[1]),
        "cv": "frozen GroupKFold by sequence prefix from sequence_group_folds_v1.json",
        "variants": {
            "regularized_tcn_huber": reg_metrics,
            "tcn_classifier": cls_metrics,
        },
        "notes": {
            "regularized_tcn_huber": "Smaller hidden size, dropout 0.30, AdamW weight_decay 0.03, SmoothL1 beta 0.10.",
            "tcn_classifier": "Direct frame-level 3-class causal TCN with train-fold class weighting.",
        },
    }
    (EXPERIMENT_ROOT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    with (EXPERIMENT_ROOT / "regularized_tcn_huber_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(reg_predictions[0].keys()))
        writer.writeheader()
        writer.writerows(reg_predictions)
    with (EXPERIMENT_ROOT / "tcn_classifier_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(cls_predictions[0].keys()))
        writer.writeheader()
        writer.writerows(cls_predictions)

    reg_fold_lines = "\n".join(
        f"| {row['fold_id']} | {row['frame_count']} | {row['mae']:.4f} | {row['rmse']:.4f} | {row['r2']:.4f} |"
        for row in reg_metrics["fold_metrics"]
    )
    cls_fold_lines = "\n".join(
        f"| {row['fold_id']} | {row['frame_count']} | {row['accuracy']:.4f} | {row['balanced_accuracy']:.4f} | {row['macro_f1']:.4f} |"
        for row in cls_metrics["fold_metrics"]
    )
    report = f"""# Child AU -> Valence Temporal Variants Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Split: frozen GroupKFold by sequence prefix
- Sequences: {int(X.shape[0])}
- Valid frames: {int(mask.sum())}
- Features: {len(feature_names)} AU channels
- Goal: reduce Fold 2 positive bias and test whether direct temporal classification helps.

## Variant Results

| Variant | Task | MAE | RMSE | R2 | Accuracy | Balanced Accuracy | Macro F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| regularized_tcn_huber | regression | {reg_metrics['regression']['mae']:.4f} | {reg_metrics['regression']['rmse']:.4f} | {reg_metrics['regression']['r2']:.4f} | {reg_metrics['classification_from_regression']['accuracy']:.4f} | {reg_metrics['classification_from_regression']['balanced_accuracy']:.4f} | {reg_metrics['classification_from_regression']['macro_f1']:.4f} |
| tcn_classifier | classification |  |  |  | {cls_metrics['classification']['accuracy']:.4f} | {cls_metrics['classification']['balanced_accuracy']:.4f} | {cls_metrics['classification']['macro_f1']:.4f} |

## Regularized TCN Fold Results

| Fold | Frames | MAE | RMSE | R2 |
|---:|---:|---:|---:|---:|
{reg_fold_lines}

## Temporal Classifier Fold Results

| Fold | Frames | Accuracy | Balanced Accuracy | Macro F1 |
|---:|---:|---:|---:|---:|
{cls_fold_lines}

## Method Notes

- Both variants use the exact same frozen group folds as the existing TCN baseline.
- The regularized regressor keeps frame-level valence regression but adds stronger regularization and Huber loss.
- The classifier trains directly on negative/neutral/positive frame labels and uses class weights from each train fold.
- These remain public-data method baselines and do not create SomaMind psychological labels.

## Artifacts

- Metrics: `experiments/child_au_valence_temporal_variants/metrics.json`
- Regularized regressor predictions: `experiments/child_au_valence_temporal_variants/regularized_tcn_huber_predictions.csv`
- Temporal classifier predictions: `experiments/child_au_valence_temporal_variants/tcn_classifier_predictions.csv`
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
