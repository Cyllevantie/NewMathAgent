# -*- coding: utf-8 -*-
"""Rebuild INDEX.md from manifests; warn on duplicate indexes."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"

FAMILY_LABEL = {
    "line": "线点趋势",
    "distribution": "分布",
    "category": "类别比较",
    "matrix": "矩阵相关",
    "field3d": "场与三维",
    "circular": "圆周与网络",
    "mechanism": "机理与几何",
}


def main() -> int:
    entries = []
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        entries.append((data.get("index", ""), data.get("name", ""),
                        data.get("family", ""), data.get("id", ""),
                        manifest.parent.name))
    entries.sort(key=lambda row: int(row[0][1:]))
    indexes = [int(row[0][1:]) for row in entries]
    duplicates = [n for n, count in Counter(indexes).items() if count > 1]
    rows = ["| 索引 | 名称 | 家族 | id | 文件夹 |", "|---|---|---|---|---|"]
    for index, name, family, fig_id, folder in entries:
        rows.append(
            f"| {index} | {name} | {FAMILY_LABEL.get(family, family)} | "
            f"`{fig_id}` | `figures/data/{folder}` |")
    top = max(indexes) if indexes else 0
    page = (
        "# 图型索引\n\n"
        f"每个图有一个稳定的索引（D01–D{top:02d}）和一个名字；"
        f"索引只用于追踪，不是分类。当前 {len(entries)} 个，未使用的编号保留为空位。\n\n"
        "家族（7 族）用于先选族、再选型；完整分组见 [`FAMILIES.md`](FAMILIES.md)。\n\n"
        + "\n".join(rows) + "\n\n"
        "别名见 `aliases.json`；机器可读索引见 `catalog.json`、`taxonomy.json`。\n")
    (ROOT / "INDEX.md").write_text(page, encoding="utf-8")
    print(f"wrote {ROOT / 'INDEX.md'} count={len(entries)} range=D01-D{top:02d}")
    if duplicates:
        print("duplicate indexes:", duplicates)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
