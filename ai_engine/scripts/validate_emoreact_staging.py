"""Validate the EmoReact staging workspace skeleton."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGING = ROOT / "data" / "mvp" / "public" / "staging" / "emoreact"


REQUIRED = [
    "README.md",
    "access_request.md",
    "manifest.csv",
    "splits.csv",
    "labels.csv",
]


def main() -> int:
    missing = [name for name in REQUIRED if not (STAGING / name).is_file()]
    if missing:
        print("EmoReact staging validation failed:")
        for name in missing:
            print(f"- missing {name}")
        return 1

    print("EmoReact staging validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
