"""Validate public dataset registry consistency."""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"


def read_rows(name: str) -> list[dict[str, str]]:
    path = PUBLIC_ROOT / name
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def ids(rows: list[dict[str, str]]) -> set[str]:
    return {row["dataset_id"] for row in rows if row.get("dataset_id")}


def main() -> int:
    datasets = read_rows("datasets.csv")
    queue = read_rows("download_queue.csv")
    license_review = read_rows("license_review.csv")

    dataset_ids = ids(datasets)
    queue_ids = ids(queue)
    license_ids = ids(license_review)

    issues: list[str] = []
    for label, values in (("download_queue", queue_ids), ("license_review", license_ids)):
        missing = sorted(dataset_ids - values)
        extra = sorted(values - dataset_ids)
        if missing:
            issues.append(f"{label}: missing dataset ids {missing}")
        if extra:
            issues.append(f"{label}: unknown dataset ids {extra}")

    priorities = [row.get("priority", "") for row in queue]
    if any(not value.isdigit() for value in priorities):
        issues.append("download_queue: priority must be numeric")

    if issues:
        print("Public dataset registry validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Public dataset registry validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
