# -*- coding: utf-8 -*-
"""Write catalog.json from the component folders."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
entries = []
for base in (ROOT / "figures/data",):
    for manifest in sorted(base.glob("*/manifest.json")):
        folder = manifest.parent
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        rel = folder.relative_to(ROOT).as_posix()
        entry = {
            "index": data.get("index", ""),
            "name": data.get("name", ""),
            "id": data.get("id") or folder.name,
            "kind": data.get("kind", base.name),
            "family": data.get("family", ""),
            "weight": data.get("weight", ""),
            "composition": data.get("composition", "atomic"),
            "description": data.get("description") or data.get("when") or "",
            "folder": rel,
            "manifest": f"{rel}/manifest.json",
            "example": f"{rel}/example.png",
        }
        if (folder / "figure.py").is_file():
            entry["figure"] = f"{rel}/figure.py"
        entries.append(entry)
_order = {"D": 0, "T": 1, "N": 2, "C": 3}


def _index_key(entry):
    index = entry.get("index") or "Z999"
    try:
        number = int(index[1:])
    except ValueError:
        number = 999
    return (_order.get(index[0], 9), number)


entries.sort(key=_index_key)
(ROOT / "catalog.json").write_text(
    json.dumps({"schema_version": 1, "components": entries}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8")
print(f"wrote {len(entries)} components")
