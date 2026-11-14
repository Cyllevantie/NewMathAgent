# -*- coding: utf-8 -*-
"""Apply a JSON tag list (index -> grammar fields) to manifests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"
FIELDS = ("drawing_mode", "view", "primitives", "style_pack")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tags", type=Path)
    args = ap.parse_args(argv)
    items = json.loads(args.tags.read_text(encoding="utf-8"))
    by_index = {}
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        by_index[data["index"]] = (manifest, data)
    changed = 0
    for item in items:
        index = item.get("index")
        if index not in by_index:
            raise SystemExit(f"unknown index: {index}")
        manifest, data = by_index[index]
        for field in FIELDS:
            if field in item:
                data[field] = item[field]
        manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        changed += 1
    print(f"applied tags to {changed} manifests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
