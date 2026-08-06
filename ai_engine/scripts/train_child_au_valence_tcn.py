"""Train a lightweight TCN AU -> valence temporal baseline."""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
TENSOR_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_tensors_v1.npz"
FOLDS_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_group_folds_v1.json"
EXPERIMENT_ROOT = ROOT / "experiments" / "child_au_valence_tcn_baseline"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_TCN_Baseline_Report.md"


def valence_class(value: float) -> str:
    if value < -0.05:
        return "negative"
    if value > 0.05:
        return "positive"
    return "neutral"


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

    class TinyTCN(nn.Module):
        def __init__(self, input_dim: int) -> None:
            super().__init__()
            hidden = 24
            self.input = nn.Conv1d(input_dim, hidden, kernel_size=1)
            self.blocks = nn.Sequential(
                ResidualBlock(hidden, kernel_size=3, dilation=1, dropout=0.10),
                ResidualBlock(hidden, kernel_size=3, dilation=2, dropout=0.10),
                ResidualBlock(hidden, kernel_size=3, dilation=4, dropout=0.10),
            )
            self.output = nn.Conv1d(hidden, 1, kernel_size=1)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            # [batch, time, features] -> [batch, time]
            values = values.transpose(1, 2)
            values = torch.relu(self.input(values))
            values = self.blocks(values)
            return self.output(values).squeeze(1)

    def masked_mse(pred: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor) -> torch.Tensor:
        return (((pred - truth) ** 2) * valid).sum() / valid.sum().clamp_min(1.0)

    def standardize(train_idx: list[int], test_idx: list[int]) -> tuple[np.ndarray, np.ndarray]:
        train_mask = mask[train_idx].astype(bool)
        train_values = X[train_idx][train_mask]
        mean = train_values.mean(axis=0)
        std = train_values.std(axis=0)
        std[std < 1e-6] = 1.0
        return (X[train_idx] - mean) / std, (X[test_idx] - mean) / std

    EXPERIMENT_ROOT.mkdir(parents=True, exist_ok=True)
    all_predictions: list[dict[str, Any]] = []
    fold_metrics: list[dict[str, float]] = []

    for fold in folds:
        fold_id = int(fold["fold_id"])
        train_idx = [int(i) for i in fold["train_indices"]]
        test_idx = [int(i) for i in fold["test_indices"]]
        X_train, X_test = standardize(train_idx, test_idx)

        model = TinyTCN(input_dim=X.shape[-1])
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.01, weight_decay=1e-3)

        x_train_t = torch.tensor(X_train, dtype=torch.float32)
        y_train_t = torch.tensor(y[train_idx], dtype=torch.float32)
        mask_train_t = torch.tensor(mask[train_idx], dtype=torch.float32)

        best_loss = float("inf")
        best_state: dict[str, torch.Tensor] | None = None
        patience = 50
        stale = 0
        for epoch in range(500):
            model.train()
            optimizer.zero_grad()
            pred = model(x_train_t)
            loss = masked_mse(pred, y_train_t, mask_train_t)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            current = float(loss.detach().cpu())
            if current + 1e-5 < best_loss:
                best_loss = current
                best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
                stale = 0
            else:
                stale += 1
            if stale >= patience:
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
                all_predictions.append(
                    {
                        "fold_id": fold_id,
                        "sequence_id": sequence_ids[seq_idx],
                        "group_id": groups[seq_idx],
                        "frame_index": frame_idx,
                        "y_true_valence": f"{truth:.6f}",
                        "y_pred_valence": f"{pred:.6f}",
                        "y_true_class": valence_class(truth),
                        "y_pred_class": valence_class(pred),
                    }
                )

        fold_metrics.append(
            {
                "fold_id": fold_id,
                "mae": float(mean_absolute_error(y_true_values, y_pred_values)),
                "rmse": float(math.sqrt(mean_squared_error(y_true_values, y_pred_values))),
                "r2": float(r2_score(y_true_values, y_pred_values)),
                "frame_count": len(y_true_values),
            }
        )

    y_true = [float(row["y_true_valence"]) for row in all_predictions]
    y_pred = [float(row["y_pred_valence"]) for row in all_predictions]
    y_true_cls = [row["y_true_class"] for row in all_predictions]
    y_pred_cls = [row["y_pred_class"] for row in all_predictions]

    metrics = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "model": "tiny_tcn_regressor",
        "level": "sequence_frame",
        "sequence_count": int(X.shape[0]),
        "frame_count": len(y_true),
        "group_count": len(set(groups)),
        "feature_count": len(feature_names),
        "max_len": int(X.shape[1]),
        "cv": "frozen GroupKFold by sequence prefix from sequence_group_folds_v1.json",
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
        "artifacts": {
            "predictions": str((EXPERIMENT_ROOT / "frame_cv_predictions.csv").relative_to(ROOT)),
            "metrics": str((EXPERIMENT_ROOT / "metrics.json").relative_to(ROOT)),
        },
    }

    with (EXPERIMENT_ROOT / "frame_cv_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_predictions[0].keys()))
        writer.writeheader()
        writer.writerows(all_predictions)
    (EXPERIMENT_ROOT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    fold_lines = "\n".join(
        f"| {row['fold_id']} | {row['frame_count']} | {row['mae']:.4f} | {row['rmse']:.4f} | {row['r2']:.4f} |"
        for row in fold_metrics
    )
    REPORT_PATH.write_text(
        f"""# Child AU -> Valence TCN Baseline Report

## Summary

- Dataset: `PUB_CHILD_AU_VALENCE`
- Model: tiny causal TCN regressor
- Sequences: {int(X.shape[0])}
- Valid frames: {len(y_true)}
- Max sequence length: {int(X.shape[1])}
- Features: {len(feature_names)} AU channels
- CV: frozen GroupKFold by sequence prefix
- Target: frame-level valence

## Overall Results

| Task | Metric | Value |
|---|---|---:|
| Regression | MAE | {metrics['regression']['mae']:.4f} |
| Regression | RMSE | {metrics['regression']['rmse']:.4f} |
| Regression | R2 | {metrics['regression']['r2']:.4f} |
| Classification from regression | Accuracy | {metrics['classification_from_regression']['accuracy']:.4f} |
| Classification from regression | Balanced Accuracy | {metrics['classification_from_regression']['balanced_accuracy']:.4f} |
| Classification from regression | Macro F1 | {metrics['classification_from_regression']['macro_f1']:.4f} |

## Fold Results

| Fold | Frames | MAE | RMSE | R2 |
|---:|---:|---:|---:|---:|
{fold_lines}

## Method Notes

- The model is causal: each prediction only uses AU values from the current and previous frames within the receptive field.
- Padding is masked out of the loss and metrics.
- Splits are grouped by sequence prefix, matching previous baselines.
- This is still a public-data method baseline and does not create SomaMind psychological labels.

## Artifacts

- Metrics: `experiments/child_au_valence_tcn_baseline/metrics.json`
- Frame predictions: `experiments/child_au_valence_tcn_baseline/frame_cv_predictions.csv`
""",
        encoding="utf-8",
    )

    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
