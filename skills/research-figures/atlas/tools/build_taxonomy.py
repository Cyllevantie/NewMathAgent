# -*- coding: utf-8 -*-
"""Build taxonomy.json and FAMILIES.md from the figure manifests."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAMILIES = {
    "line": {
        "label": "线点趋势",
        "desc": "连续或有序坐标上的线、点、散点与曲线：趋势、拟合、ROC、ECDF、剖面族。",
    },
    "distribution": {
        "label": "分布",
        "desc": "一组数值的分布与区间：箱线、小提琴、云雨、直方图、KDE、山脊、哑铃。",
    },
    "category": {
        "label": "类别比较",
        "desc": "离散类别之间的大小、构成与排序：柱、条形、堆叠、点区间、龙卷风、瀑布。",
    },
    "matrix": {
        "label": "矩阵相关",
        "desc": "二维网格与多特征关系：热图、相关矩阵、散点矩阵、气泡矩阵、SHAP、Mantel。",
    },
    "field3d": {
        "label": "场与三维",
        "desc": "连续空间与三维体：场热力、等高线、流线、相图、3D 曲面、3D 柱。",
    },
    "circular": {
        "label": "圆周与网络",
        "desc": "环、极坐标与节点连线：环形条形、环形热图、和弦、环形树、弧形/环形网络。",
    },
    "mechanism": {
        "label": "机理与几何",
        "desc": "物理受力/运动示意、实体关系、圆柱剖切、圆锥曲线/截面、3D 二次曲面。",
    },
}


def _weight_order(value: str) -> int:
    return {"heavy": 0, "medium": 1, "light": 2}.get(value, 9)


def main() -> int:
    figures = []
    for mf in sorted((ROOT / "figures" / "data").glob("*/manifest.json")):
        m = json.loads(mf.read_text(encoding="utf-8"))
        cap = m.get("label_capacity") or {}
        figures.append({
            "index": m["index"],
            "id": m.get("id") or mf.parent.name,
            "name": m.get("name") or mf.parent.name,
            "folder": mf.parent.relative_to(ROOT).as_posix(),
            "family": m.get("family", ""),
            "weight": m.get("weight", ""),
            "stitch_role": m.get("stitch_role", ""),
            "composition": m.get("composition", "atomic"),
            "drawing_mode": m.get("drawing_mode") or [],
            "view": m.get("view", ""),
            "primitives": m.get("primitives") or [],
            "style_pack": m.get("style_pack", ""),
            "label_capacity": {"min": cap.get("min", 0), "max": cap.get("max", 0)},
            "overlay_ok": m.get("overlay_ok") or [],
            "stitch_ok": m.get("stitch_ok") or [],
            "alternative_of": m.get("alternative_of") or [],
            "requires": m.get("requires") or [],
            "when": m.get("when", ""),
            "avoid": m.get("avoid", ""),
        })
    figures.sort(key=lambda x: int(x["index"][1:]))

    groups = {}
    for key, meta in FAMILIES.items():
        members = [f for f in figures if f["family"] == key]
        members.sort(key=lambda f: (_weight_order(f["weight"]), int(f["index"][1:])))
        groups[key] = {
            "label": meta["label"],
            "description": meta["desc"],
            "count": len(members),
            "members": members,
        }

    taxonomy = {
        "version": 1,
        "figure_count": len(figures),
        "family_order": list(FAMILIES),
        "families": groups,
        "figures": figures,
        "recipes": "recipes/compositions.json",
    }
    (ROOT / "taxonomy.json").write_text(
        json.dumps(taxonomy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 图型家族",
        "",
        f"共 {len(figures)} 个图型。家族按“视觉主形”分，用于先选族、再选型；"
        "视觉重量和拼接角色用于决定单图/叠加/拼接。",
        "",
        "| 家族 | key | 数量 | 用途 |",
        "|---|---|---|---|",
    ]
    for key in FAMILIES:
        g = groups[key]
        lines.append(f"| {g['label']} | `{key}` | {g['count']} | {g['description']} |")
    lines.append("")
    for key in FAMILIES:
        g = groups[key]
        lines += [
            f"## {g['label']} · `{key}`（{g['count']}）",
            "",
            "| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |",
            "|---|---|---|---|---|---|",
        ]
        for f in g["members"]:
            cap = f["label_capacity"]
            label = "-" if cap["max"] == 0 else f"{cap['min']}–{cap['max']}"
            lines.append(
                f"| {f['index']} | {f['name']} | {f['weight']} | "
                f"{f['stitch_role']} | {f['composition']} | {label} |")
        lines.append("")
    (ROOT / "FAMILIES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(figures)} figures, {len(FAMILIES)} families")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
