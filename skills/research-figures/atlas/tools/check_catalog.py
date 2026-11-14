# -*- coding: utf-8 -*-
"""Check that every component folder has the files its kind promises."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["figure.py", "manifest.json", "example.png", "README.md"]


def main() -> int:
    problems = []
    entries = []
    for manifest in sorted((ROOT / "figures" / "data").glob("*/manifest.json")):
        folder = manifest.parent
        missing = [name for name in REQUIRED if not (folder / name).is_file()]
        if missing:
            problems.append((str(folder.relative_to(ROOT)), missing))
        entries.append(str(folder.relative_to(ROOT)))
    print(f"folders: {len(entries)}")
    if problems:
        print("problems:")
        for folder, missing in problems:
            print(" -", folder, "missing", ", ".join(missing))
    else:
        print("all required files present")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
