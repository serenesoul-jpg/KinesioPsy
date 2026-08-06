"""Prepare fixed sequence tensors and group folds for child AU/Valence temporal models."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
RAW = PUBLIC_ROOT / "raw" / "child_au_valence"
DERIVED = PUBLIC_ROOT / "derived" / "child_au_valence"

AU_COLUMNS = [
    "AU01_r", "AU02_r", "AU04_r", "AU05_r", "AU06_r", "AU07_r",
    "AU12_r", "AU14_r", "AU15_r", "AU17_r", "AU20_r", "AU25_r",
]


def read_au_csv(path: Path) -> list[list[float]]:
    frames: list[list[float]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            values = []
            for col in AU_COLUMNS:
                try:
                    values.append(float(row.get(col, "0") or "0"))
                except ValueError:
                    values.append(0.0)
            frames.append(values)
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


def main() -> int:
    try:
        import numpy as np
        from sklearn.model_selection import GroupKFold
    except Exception as exc:
        raise SystemExit(f"Missing dependency: {exc}") from exc

    DERIVED.mkdir(parents=True, exist_ok=True)
    sequences: list[dict] = []
    au_dir = RAW / "AUs"
    val_dir = RAW / "Valences"

    for au_path in sorted(au_dir.glob("*_aus.csv")):
        sequence_id = au_path.name.replace("_aus.csv", "")
        val_path = val_dir / f"{sequence_id}_valences.csv"
        if not val_path.exists():
            continue
        x = read_au_csv(au_path)
        y = read_valence_file(val_path)
        length = min(len(x), len(y))
        if length == 0:
            continue
        sequences.append({
            "sequence_id": sequence_id,
            "asset_id": f"PUB_CHILD_AU_VALENCE_{sequence_id}",
            "group_id": sequence_id.split("_")[0],
            "x": x[:length],
            "y": y[:length],
            "length": length,
        })

    if not sequences:
        raise SystemExit("No sequences found")

    max_len = max(seq["length"] for seq in sequences)
    n = len(sequences)
    feature_count = len(AU_COLUMNS)
    X = np.zeros((n, max_len, feature_count), dtype=np.float32)
    y = np.zeros((n, max_len), dtype=np.float32)
    mask = np.zeros((n, max_len), dtype=np.float32)
    sequence_ids: list[str] = []
    asset_ids: list[str] = []
    groups: list[str] = []
    lengths: list[int] = []

    for idx, seq in enumerate(sequences):
        length = seq["length"]
        X[idx, :length, :] = np.array(seq["x"], dtype=np.float32)
        y[idx, :length] = np.array(seq["y"], dtype=np.float32)
        mask[idx, :length] = 1.0
        sequence_ids.append(seq["sequence_id"])
        asset_ids.append(seq["asset_id"])
        groups.append(seq["group_id"])
        lengths.append(length)

    tensor_path = DERIVED / "sequence_tensors_v1.npz"
    np.savez_compressed(
        tensor_path,
        X=X,
        y=y,
        mask=mask,
        sequence_ids=np.array(sequence_ids),
        asset_ids=np.array(asset_ids),
        groups=np.array(groups),
        lengths=np.array(lengths),
        feature_names=np.array(AU_COLUMNS),
    )

    cv = GroupKFold(n_splits=min(5, len(set(groups))))
    folds = []
    indexes = np.arange(n)
    dummy_y = np.zeros(n)
    for fold_id, (train_idx, test_idx) in enumerate(cv.split(indexes, dummy_y, np.array(groups))):
        folds.append({
            "fold_id": fold_id,
            "train_indices": train_idx.tolist(),
            "test_indices": test_idx.tolist(),
            "train_groups": sorted(set(groups[i] for i in train_idx)),
            "test_groups": sorted(set(groups[i] for i in test_idx)),
        })

    split_path = DERIVED / "sequence_group_folds_v1.json"
    split_path.write_text(json.dumps({
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "tensor_path": "data/mvp/public/derived/child_au_valence/sequence_tensors_v1.npz",
        "split": "GroupKFold by sequence prefix",
        "folds": folds,
    }, indent=2), encoding="utf-8")

    report = {
        "dataset_id": "PUB_CHILD_AU_VALENCE",
        "sequence_count": n,
        "max_len": int(max_len),
        "feature_count": feature_count,
        "frame_count_total": int(sum(lengths)),
        "frame_count_min": int(min(lengths)),
        "frame_count_max": int(max(lengths)),
        "frame_count_mean": float(sum(lengths) / len(lengths)),
        "group_count": len(set(groups)),
        "tensor_path": str(tensor_path.relative_to(ROOT)).replace("\\", "/"),
        "split_path": str(split_path.relative_to(ROOT)).replace("\\", "/"),
    }
    (DERIVED / "sequence_tensors_v1_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
