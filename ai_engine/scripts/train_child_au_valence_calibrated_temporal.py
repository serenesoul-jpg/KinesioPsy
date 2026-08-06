"""Train calibrated temporal child AU -> valence models with inner group validation.

Protocol:
- Outer folds are frozen from sequence_group_folds_v1.json.
- For each outer fold, split the outer-train groups into inner-train and inner-validation groups.
- Early stopping uses inner validation only.
- Calibration uses inner validation only.
- Outer test groups are untouched until final evaluation.
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
TENSOR_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_tensors_v1.npz"
FOLDS_PATH = PUBLIC_ROOT / "derived" / "child_au_valence" / "sequence_group_folds_v1.json"
OUT_DIR = ROOT / "experiments" / "child_au_valence_calibrated_temporal"
REPORT_PATH = ROOT / "Document" / "Child_AU_Valence_Calibrated_Temporal_Report.md"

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
    except Exception as exc:  # pragma: no cover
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

    class Backbone(nn.Module):
        def __init__(self, input_dim: int, hidden: int = 16, dropout: float = 0.30) -> None:
            super().__init__()
            self.input = nn.Conv1d(input_dim, hidden, kernel_size=1)
            self.blocks = nn.Sequential(
                ResidualBlock(hidden, 3, 1, dropout),
                ResidualBlock(hidden, 3, 2, dropout),
                ResidualBlock(hidden, 3, 4, dropout),
            )

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            values = values.transpose(1, 2)
            values = torch.relu(self.input(values))
            return self.blocks(values)

    class Regressor(nn.Module):
        def __init__(self, input_dim: int) -> None:
            super().__init__()
            self.backbone = Backbone(input_dim)
            self.output = nn.Conv1d(16, 1, kernel_size=1)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return self.output(self.backbone(values)).squeeze(1)

    class Classifier(nn.Module):
        def __init__(self, input_dim: int) -> None:
            super().__init__()
            self.backbone = Backbone(input_dim)
            self.output = nn.Conv1d(16, len(CLASS_NAMES), kernel_size=1)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return self.output(self.backbone(values)).transpose(1, 2)

    def split_inner(train_idx: list[int]) -> tuple[list[int], list[int], list[str]]:
        frame_by_group: dict[str, int] = defaultdict(int)
        indices_by_group: dict[str, list[int]] = defaultdict(list)
        for idx in train_idx:
            group = groups[idx]
            frame_by_group[group] += int(mask[idx].sum())
            indices_by_group[group].append(idx)
        ordered = sorted(frame_by_group.items(), key=lambda item: (-item[1], item[0]))
        target = sum(frame_by_group.values()) * 0.20
        val_groups: list[str] = []
        val_frames = 0
        for group, frames in ordered:
            if len(val_groups) < 3 or val_frames < target:
                val_groups.append(group)
                val_frames += frames
        val_group_set = set(val_groups)
        inner_train = [idx for idx in train_idx if groups[idx] not in val_group_set]
        inner_val = [idx for idx in train_idx if groups[idx] in val_group_set]
        if not inner_train or not inner_val:
            raise SystemExit("Failed to create non-empty inner train/validation split")
        return inner_train, inner_val, val_groups

    def standardize(train_idx: list[int], other_idx: list[int]) -> tuple[np.ndarray, np.ndarray]:
        train_mask = mask[train_idx].astype(bool)
        train_values = X[train_idx][train_mask]
        mean = train_values.mean(axis=0)
        std = train_values.std(axis=0)
        std[std < 1e-6] = 1.0
        return (X[train_idx] - mean) / std, (X[other_idx] - mean) / std

    def transform_with_train_stats(train_idx: list[int], idx: list[int]) -> np.ndarray:
        train_mask = mask[train_idx].astype(bool)
        train_values = X[train_idx][train_mask]
        mean = train_values.mean(axis=0)
        std = train_values.std(axis=0)
        std[std < 1e-6] = 1.0
        return (X[idx] - mean) / std

    def masked_huber(pred: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor) -> torch.Tensor:
        losses = F.smooth_l1_loss(pred, truth, beta=0.10, reduction="none")
        return (losses * valid).sum() / valid.sum().clamp_min(1.0)

    def masked_mse(pred: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor) -> torch.Tensor:
        return (((pred - truth) ** 2) * valid).sum() / valid.sum().clamp_min(1.0)

    def masked_ce(logits: torch.Tensor, truth: torch.Tensor, valid: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
        losses = F.cross_entropy(logits.reshape(-1, len(CLASS_NAMES)), truth.reshape(-1), weight=weights, reduction="none")
        return (losses.reshape_as(valid) * valid).sum() / valid.sum().clamp_min(1.0)

    def train_class_weights(train_idx: list[int]) -> torch.Tensor:
        labels = y_cls[train_idx][mask[train_idx].astype(bool)]
        counts = np.bincount(labels, minlength=len(CLASS_NAMES)).astype("float32")
        weights = counts.sum() / np.maximum(counts, 1.0)
        weights = weights / weights.mean()
        return torch.tensor(weights, dtype=torch.float32)

    def flat_reg(idx: list[int], preds: np.ndarray | None = None) -> tuple[list[float], list[float], list[str], list[str], list[int], list[int]]:
        truths: list[float] = []
        pred_values: list[float] = []
        seq_out: list[str] = []
        group_out: list[str] = []
        seq_indices: list[int] = []
        frame_indices: list[int] = []
        for local_i, seq_idx in enumerate(idx):
            valid_len = int(mask[seq_idx].sum())
            for frame_idx in range(valid_len):
                truths.append(float(y[seq_idx, frame_idx]))
                if preds is not None:
                    pred_values.append(float(preds[local_i, frame_idx]))
                seq_out.append(sequence_ids[seq_idx])
                group_out.append(groups[seq_idx])
                seq_indices.append(seq_idx)
                frame_indices.append(frame_idx)
        return truths, pred_values, seq_out, group_out, seq_indices, frame_indices

    def group_balanced_affine(truth: list[float], pred: list[float], group_out: list[str]) -> tuple[float, float]:
        grouped: dict[str, list[int]] = defaultdict(list)
        for i, group in enumerate(group_out):
            grouped[group].append(i)
        x_rows = []
        y_rows = []
        weights = []
        for indices in grouped.values():
            w = 1.0 / max(len(indices), 1)
            for i in indices:
                x_rows.append([pred[i], 1.0])
                y_rows.append(truth[i])
                weights.append(w)
        Xmat = np.asarray(x_rows, dtype="float64")
        yvec = np.asarray(y_rows, dtype="float64")
        wvec = np.asarray(weights, dtype="float64")
        ridge = np.eye(2) * 1e-3
        beta = np.linalg.solve(Xmat.T @ (Xmat * wvec[:, None]) + ridge, Xmat.T @ (yvec * wvec))
        return float(beta[0]), float(beta[1])

    def calibrate_logits(logits: np.ndarray, truth: np.ndarray, valid: np.ndarray, group_for_seq: list[str]) -> tuple[list[float], list[float]]:
        best_temp = 1.0
        best_bias = [0.0, 0.0, 0.0]
        best_score = -1.0
        temps = [0.6, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0]
        biases = [-0.6, -0.3, 0.0, 0.3, 0.6]
        flat_truth: list[int] = []
        flat_logits: list[np.ndarray] = []
        for local_i, group in enumerate(group_for_seq):
            valid_len = int(valid[local_i].sum())
            for frame_idx in range(valid_len):
                flat_truth.append(int(truth[local_i, frame_idx]))
                flat_logits.append(logits[local_i, frame_idx])
        truth_arr = np.asarray(flat_truth)
        logit_arr = np.asarray(flat_logits)
        for temp in temps:
            for neg_bias in biases:
                for neu_bias in biases:
                    for pos_bias in biases:
                        calibrated = logit_arr / temp + np.asarray([neg_bias, neu_bias, pos_bias])
                        pred = calibrated.argmax(axis=1)
                        score = f1_score(truth_arr, pred, average="macro")
                        if score > best_score:
                            best_score = float(score)
                            best_temp = float(temp)
                            best_bias = [float(neg_bias), float(neu_bias), float(pos_bias)]
        return [best_temp], best_bias

    def eval_regression_rows(variant: str, fold_id: int, idx: list[int], preds: np.ndarray, scale: float, intercept: float) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for local_i, seq_idx in enumerate(idx):
            valid_len = int(mask[seq_idx].sum())
            for frame_idx in range(valid_len):
                truth = float(y[seq_idx, frame_idx])
                raw = float(preds[local_i, frame_idx])
                pred = scale * raw + intercept
                rows.append({
                    "variant": variant,
                    "fold_id": fold_id,
                    "sequence_id": sequence_ids[seq_idx],
                    "group_id": groups[seq_idx],
                    "frame_index": frame_idx,
                    "y_true_valence": f"{truth:.6f}",
                    "y_pred_raw_valence": f"{raw:.6f}",
                    "y_pred_valence": f"{pred:.6f}",
                    "y_true_class": valence_class(truth),
                    "y_pred_class": valence_class(pred),
                })
        return rows

    def eval_classifier_rows(variant: str, fold_id: int, idx: list[int], logits: np.ndarray, temp: float, bias: list[float]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        bias_arr = np.asarray(bias, dtype="float32")
        for local_i, seq_idx in enumerate(idx):
            valid_len = int(mask[seq_idx].sum())
            for frame_idx in range(valid_len):
                truth = int(y_cls[seq_idx, frame_idx])
                pred = int((logits[local_i, frame_idx] / temp + bias_arr).argmax())
                rows.append({
                    "variant": variant,
                    "fold_id": fold_id,
                    "sequence_id": sequence_ids[seq_idx],
                    "group_id": groups[seq_idx],
                    "frame_index": frame_idx,
                    "y_true_class": CLASS_NAMES[truth],
                    "y_pred_class": CLASS_NAMES[pred],
                })
        return rows

    all_reg_rows: list[dict[str, Any]] = []
    all_cls_rows: list[dict[str, Any]] = []
    fold_splits: list[dict[str, Any]] = []
    reg_folds: list[dict[str, Any]] = []
    cls_folds: list[dict[str, Any]] = []

    for fold in folds:
        fold_id = int(fold["fold_id"])
        outer_train_idx = [int(i) for i in fold["train_indices"]]
        outer_test_idx = [int(i) for i in fold["test_indices"]]
        inner_train_idx, inner_val_idx, inner_val_groups = split_inner(outer_train_idx)
        fold_splits.append({
            "fold_id": fold_id,
            "outer_test_groups": fold["test_groups"],
            "inner_val_groups": inner_val_groups,
            "inner_train_sequence_count": len(inner_train_idx),
            "inner_val_sequence_count": len(inner_val_idx),
            "outer_test_sequence_count": len(outer_test_idx),
        })

        X_inner_train = transform_with_train_stats(inner_train_idx, inner_train_idx)
        X_inner_val = transform_with_train_stats(inner_train_idx, inner_val_idx)
        X_outer_test = transform_with_train_stats(inner_train_idx, outer_test_idx)

        # Regressor: inner-validation early stopping plus affine calibration.
        reg_model = Regressor(input_dim=X.shape[-1])
        reg_opt = torch.optim.AdamW(reg_model.parameters(), lr=0.003, weight_decay=0.03)
        x_train_t = torch.tensor(X_inner_train, dtype=torch.float32)
        y_train_t = torch.tensor(y[inner_train_idx], dtype=torch.float32)
        m_train_t = torch.tensor(mask[inner_train_idx], dtype=torch.float32)
        x_val_t = torch.tensor(X_inner_val, dtype=torch.float32)
        y_val_t = torch.tensor(y[inner_val_idx], dtype=torch.float32)
        m_val_t = torch.tensor(mask[inner_val_idx], dtype=torch.float32)
        best_val = float("inf")
        best_reg_state: dict[str, torch.Tensor] | None = None
        stale = 0
        for _epoch in range(700):
            reg_model.train()
            reg_opt.zero_grad()
            loss = masked_huber(reg_model(x_train_t), y_train_t, m_train_t)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(reg_model.parameters(), 0.75)
            reg_opt.step()
            reg_model.eval()
            with torch.no_grad():
                val_loss = float(masked_mse(reg_model(x_val_t), y_val_t, m_val_t).detach().cpu())
            if val_loss + 1e-5 < best_val:
                best_val = val_loss
                best_reg_state = {key: value.detach().cpu().clone() for key, value in reg_model.state_dict().items()}
                stale = 0
            else:
                stale += 1
            if stale >= 70:
                break
        if best_reg_state is not None:
            reg_model.load_state_dict(best_reg_state)
        reg_model.eval()
        with torch.no_grad():
            val_pred = reg_model(torch.tensor(X_inner_val, dtype=torch.float32)).cpu().numpy()
            test_pred = reg_model(torch.tensor(X_outer_test, dtype=torch.float32)).cpu().numpy()
        val_truth, val_preds, _seq, val_groups, _si, _fi = flat_reg(inner_val_idx, val_pred)
        scale, intercept = group_balanced_affine(val_truth, val_preds, val_groups)
        fold_reg_rows = eval_regression_rows("inner_validated_calibrated_tcn_huber", fold_id, outer_test_idx, test_pred, scale, intercept)
        all_reg_rows.extend(fold_reg_rows)
        yt = [float(row["y_true_valence"]) for row in fold_reg_rows]
        yp = [float(row["y_pred_valence"]) for row in fold_reg_rows]
        reg_folds.append({
            "fold_id": fold_id,
            "mae": float(mean_absolute_error(yt, yp)),
            "rmse": float(math.sqrt(mean_squared_error(yt, yp))),
            "r2": float(r2_score(yt, yp)),
            "frame_count": len(yt),
            "calibration_scale": scale,
            "calibration_intercept": intercept,
            "inner_val_mse": best_val,
        })

        # Classifier: inner-validation early stopping plus validation-only logit calibration.
        cls_model = Classifier(input_dim=X.shape[-1])
        cls_opt = torch.optim.AdamW(cls_model.parameters(), lr=0.003, weight_decay=0.03)
        weights = train_class_weights(inner_train_idx)
        y_cls_train_t = torch.tensor(y_cls[inner_train_idx], dtype=torch.long)
        y_cls_val_t = torch.tensor(y_cls[inner_val_idx], dtype=torch.long)
        best_val_score = -1.0
        best_cls_state: dict[str, torch.Tensor] | None = None
        stale = 0
        for _epoch in range(700):
            cls_model.train()
            cls_opt.zero_grad()
            loss = masked_ce(cls_model(x_train_t), y_cls_train_t, m_train_t, weights)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(cls_model.parameters(), 0.75)
            cls_opt.step()
            cls_model.eval()
            with torch.no_grad():
                val_logits_t = cls_model(x_val_t).detach().cpu().numpy()
            val_pred_flat = []
            val_truth_flat = []
            for local_i, seq_idx in enumerate(inner_val_idx):
                valid_len = int(mask[seq_idx].sum())
                val_truth_flat.extend([int(y_cls[seq_idx, frame_idx]) for frame_idx in range(valid_len)])
                val_pred_flat.extend([int(val_logits_t[local_i, frame_idx].argmax()) for frame_idx in range(valid_len)])
            val_score = float(f1_score(val_truth_flat, val_pred_flat, average="macro"))
            if val_score > best_val_score + 1e-5:
                best_val_score = val_score
                best_cls_state = {key: value.detach().cpu().clone() for key, value in cls_model.state_dict().items()}
                stale = 0
            else:
                stale += 1
            if stale >= 70:
                break
        if best_cls_state is not None:
            cls_model.load_state_dict(best_cls_state)
        cls_model.eval()
        with torch.no_grad():
            val_logits = cls_model(torch.tensor(X_inner_val, dtype=torch.float32)).cpu().numpy()
            test_logits = cls_model(torch.tensor(X_outer_test, dtype=torch.float32)).cpu().numpy()
        temp_list, bias = calibrate_logits(val_logits, y_cls[inner_val_idx], mask[inner_val_idx], [groups[idx] for idx in inner_val_idx])
        temp = temp_list[0]
        fold_cls_rows = eval_classifier_rows("inner_validated_calibrated_tcn_classifier", fold_id, outer_test_idx, test_logits, temp, bias)
        all_cls_rows.extend(fold_cls_rows)
        yt_cls = [CLASS_NAMES.index(row["y_true_class"]) for row in fold_cls_rows]
        yp_cls = [CLASS_NAMES.index(row["y_pred_class"]) for row in fold_cls_rows]
        cls_folds.append({
            "fold_id": fold_id,
            "accuracy": float(accuracy_score(yt_cls, yp_cls)),
            "balanced_accuracy": float(balanced_accuracy_score(yt_cls, yp_cls)),
            "macro_f1": float(f1_score(yt_cls, yp_cls, average="macro")),
            "frame_count": len(yt_cls),
            "temperature": temp,
            "logit_bias": bias,
            "inner_val_macro_f1": best_val_score,
        })

    def summarize_reg(rows: list[dict[str, Any]]) -> dict[str, float]:
        yt = [float(row["y_true_valence"]) for row in rows]
        yp = [float(row["y_pred_valence"]) for row in rows]
        yc = [row["y_true_class"] for row in rows]
        pc = [row["y_pred_class"] for row in rows]
        return {
            "mae": float(mean_absolute_error(yt, yp)),
            "rmse": float(math.sqrt(mean_squared_error(yt, yp))),
            "r2": float(r2_score(yt, yp)),
            "accuracy_from_threshold": float(accuracy_score(yc, pc)),
            "balanced_accuracy_from_threshold": float(balanced_accuracy_score(yc, pc)),
            "macro_f1_from_threshold": float(f1_score(yc, pc, average="macro")),
        }

    def summarize_cls(rows: list[dict[str, Any]]) -> dict[str, float]:
        yt = [CLASS_NAMES.index(row["y_true_class"]) for row in rows]
        yp = [CLASS_NAMES.index(row["y_pred_class"]) for row in rows]
        return {
            "accuracy": float(accuracy_score(yt, yp)),
            "balanced_accuracy": float(balanced_accuracy_score(yt, yp)),
            "macro_f1": float(f1_score(yt, yp, average="macro")),
        }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "calibrated_regressor_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_reg_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_reg_rows)
    with (OUT_DIR / "calibrated_classifier_predictions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_cls_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_cls_rows)

    metrics = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "protocol": "outer frozen GroupKFold; inner group-disjoint validation for early stopping and calibration",
        "sequence_count": int(X.shape[0]),
        "frame_count": int(mask.sum()),
        "group_count": len(set(groups)),
        "feature_count": len(feature_names),
        "fold_splits": fold_splits,
        "models": {
            "inner_validated_calibrated_tcn_huber": {
                "task": "regression",
                "regression": summarize_reg(all_reg_rows),
                "fold_metrics": reg_folds,
            },
            "inner_validated_calibrated_tcn_classifier": {
                "task": "classification",
                "classification": summarize_cls(all_cls_rows),
                "fold_metrics": cls_folds,
            },
        },
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    reg = metrics["models"]["inner_validated_calibrated_tcn_huber"]
    cls = metrics["models"]["inner_validated_calibrated_tcn_classifier"]
    reg_lines = "\n".join(
        f"| {row['fold_id']} | {row['frame_count']} | {row['mae']:.4f} | {row['rmse']:.4f} | {row['r2']:.4f} | {row['calibration_scale']:.4f} | {row['calibration_intercept']:.4f} |"
        for row in reg_folds
    )
    cls_lines = "\n".join(
        f"| {row['fold_id']} | {row['frame_count']} | {row['accuracy']:.4f} | {row['balanced_accuracy']:.4f} | {row['macro_f1']:.4f} | {row['temperature']:.2f} | {row['logit_bias']} |"
        for row in cls_folds
    )
    report = f"""# Child AU -> Valence Calibrated Temporal Report

## Protocol

- Outer folds: frozen `sequence_group_folds_v1.json`.
- Inner validation: group-disjoint split inside each outer train fold.
- Early stopping: inner validation only.
- Calibration: inner validation only.
- Outer test: used only once for final metrics.

## Overall Results

| Model | Task | MAE | RMSE | R2 | Accuracy | Balanced Accuracy | Macro F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| inner_validated_calibrated_tcn_huber | regression | {reg['regression']['mae']:.4f} | {reg['regression']['rmse']:.4f} | {reg['regression']['r2']:.4f} | {reg['regression']['accuracy_from_threshold']:.4f} | {reg['regression']['balanced_accuracy_from_threshold']:.4f} | {reg['regression']['macro_f1_from_threshold']:.4f} |
| inner_validated_calibrated_tcn_classifier | classification |  |  |  | {cls['classification']['accuracy']:.4f} | {cls['classification']['balanced_accuracy']:.4f} | {cls['classification']['macro_f1']:.4f} |

## Calibrated Regressor Fold Results

| Fold | Frames | MAE | RMSE | R2 | Scale | Intercept |
|---:|---:|---:|---:|---:|---:|---:|
{reg_lines}

## Calibrated Classifier Fold Results

| Fold | Frames | Accuracy | Balanced Accuracy | Macro F1 | Temperature | Logit Bias |
|---:|---:|---:|---:|---:|---:|---|
{cls_lines}

## Artifacts

- Metrics: `experiments/child_au_valence_calibrated_temporal/metrics.json`
- Regressor predictions: `experiments/child_au_valence_calibrated_temporal/calibrated_regressor_predictions.csv`
- Classifier predictions: `experiments/child_au_valence_calibrated_temporal/calibrated_classifier_predictions.csv`
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
