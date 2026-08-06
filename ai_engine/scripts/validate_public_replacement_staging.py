"""Validate replacement public dataset staging folders."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGING_ROOT = ROOT / "data" / "mvp" / "public" / "staging"

REQUIRED = {
    "child_au_valence": ["README.md", "manifest.csv", "labels.csv", "splits.csv", "schema.md"],
    "caer": ["README.md", "manifest.csv", "labels.csv", "splits.csv"],
    "fer2013": ["README.md", "manifest.csv", "labels.csv", "splits.csv"],
}


def main() -> int:
    issues: list[str] = []
    for folder, names in REQUIRED.items():
        base = STAGING_ROOT / folder
        if not base.is_dir():
            issues.append(f"missing staging folder: {folder}")
            continue
        for name in names:
            if not (base / name).is_file():
                issues.append(f"{folder}: missing {name}")

    if issues:
        print("Replacement public dataset staging validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Replacement public dataset staging validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
