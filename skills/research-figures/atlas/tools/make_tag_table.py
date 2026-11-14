# -*- coding: utf-8 -*-
"""Build tags.html: a filterable table of every figure's grammar tags."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAMILY_LABELS = {
    "line": "线点趋势", "distribution": "分布", "category": "类别比较",
    "matrix": "矩阵相关", "field3d": "场与三维", "circular": "圆周与网络",
    "mechanism": "机理与几何",
}
MODE_LABELS = {
    "line": "线点", "distribution": "分布", "category": "类别",
    "matrix": "矩阵", "field": "场", "surface3d": "三维曲面",
    "axonometric": "轴测", "wireframe": "线框", "section": "剖切",
    "solid": "实体", "polar_ring": "环形", "network": "网络",
    "schematic_2d": "示意", "construction_2d": "构造",
}
VIEW_LABELS = {
    "2d": "二维", "3d": "三维", "matrix": "矩阵", "radial": "环形",
    "network": "网络", "whole": "整体", "cutaway": "剖切", "section": "剖面",
}
PACK_LABELS = {
    "statistical": "统计", "mechanism_line": "线框",
    "mechanism_section": "剖面", "mechanism_solid": "实体",
    "mechanism_schematic": "示意",
}
WEIGHT_LABELS = {"heavy": "重", "medium": "中", "light": "轻"}
ASPECT_LABELS = {"flat": "扁平", "square": "方形", "tall": "竖长", "unknown": "未知"}
COLOR_LABELS = {"category": "大色块", "magnitude": "连续量", "series": "系列",
                "locked": "锁定", "fixed": "固定"}


def _load() -> list[dict]:
    grammar = json.loads(
        (ROOT / "grammar" / "index.json").read_text(encoding="utf-8"))
    tags = {item["index"]: item for item in grammar["figures"]}
    rows = []
    for manifest in (ROOT / "figures" / "data").glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        rel = manifest.parent.relative_to(ROOT).as_posix()
        item = tags.get(data["index"], {})
        rows.append({
            "index": data["index"],
            "name": data.get("name", ""),
            "id": data.get("id", ""),
            "family": data.get("family", ""),
            "example": f"{rel}/example.png",
            "drawing_mode": item.get("drawing_mode") or [],
            "view": item.get("view", ""),
            "style_pack": item.get("style_pack", ""),
            "weight": item.get("weight", ""),
            "aspect": item.get("aspect", ""),
            "aspect_ratio": item.get("aspect_ratio"),
            "min_panel_mm": item.get("min_panel_mm") or [],
            "color_scope": item.get("color_scope", ""),
            "color_families": item.get("color_families") or [],
            "primitives": item.get("primitives") or [],
            "overlay_ok": item.get("overlay_ok") or [],
            "stitch_ok": item.get("stitch_ok") or [],
            "alternative_of": item.get("alternative_of") or [],
        })
    rows.sort(key=lambda row: int(row["index"][1:]))
    return rows


def _options(values, labels: dict, ordered: bool = False) -> str:
    sequence = values if ordered else sorted(values)
    return "".join(
        f'<option value="{html.escape(value, quote=True)}">'
        f'{html.escape(labels.get(value, value))}</option>'
        for value in sequence)


def _row(row: dict) -> str:
    modes = " ".join(row["drawing_mode"])
    ratio = row.get("aspect_ratio")
    ratio_text = f"{ratio:.2f}" if isinstance(ratio, (int, float)) else "-"
    size_text = "×".join(str(x) for x in row.get("min_panel_mm") or []) or "—"
    search = html.escape(
        f"{row['index']} {row['name']} {row['id']} {row['family']} "
        f"{modes} {row['view']} {row['style_pack']} {row['weight']} "
        f"{row['aspect']} {ratio_text} {size_text} {row['color_scope']} "
        f"{' '.join(row['primitives'])} {' '.join(row['overlay_ok'])} "
        f"{' '.join(row['stitch_ok'])} {' '.join(row['alternative_of'])}",
        quote=True)
    mode_html = "".join(
        f'<span class="tag mode">{html.escape(MODE_LABELS.get(mode, mode))}</span>'
        for mode in row["drawing_mode"])
    weight_html = (
        f'<span class="tag weight {html.escape(row["weight"], quote=True)}">'
        f'{html.escape(WEIGHT_LABELS.get(row["weight"], row["weight"]))}</span>')
    aspect_html = (
        f'<span class="tag aspect {html.escape(row["aspect"], quote=True)}" '
        f'title="宽高比 {html.escape(ratio_text, quote=True)}">'
        f'{html.escape(ASPECT_LABELS.get(row["aspect"], row["aspect"]))}'
        f' · {html.escape(ratio_text)}</span>')
    color_html = (
        f'<span class="tag color {html.escape(row["color_scope"], quote=True)}" '
        f'title="颜色家族：{html.escape(",".join(row["color_families"]) or "无", quote=True)}">'
        f'{html.escape(COLOR_LABELS.get(row["color_scope"], row["color_scope"]))}</span>')
    rel = []
    if row["overlay_ok"]:
        rel.append("可叠：" + "、".join(row["overlay_ok"]))
    if row["stitch_ok"]:
        rel.append("可拼：" + "、".join(row["stitch_ok"]))
    if row["alternative_of"]:
        rel.append("替代：" + "、".join(row["alternative_of"]))
    return (
        f'<tr data-search="{search}" '
        f'data-family="{html.escape(row["family"], quote=True)}" '
        f'data-mode="{html.escape(modes, quote=True)}" '
        f'data-view="{html.escape(row["view"], quote=True)}" '
        f'data-pack="{html.escape(row["style_pack"], quote=True)}" '
        f'data-weight="{html.escape(row["weight"], quote=True)}" '
        f'data-aspect="{html.escape(row["aspect"], quote=True)}" '
        f'data-color="{html.escape(row["color_scope"], quote=True)}">'
        f'<td class="idx">{html.escape(row["index"])}</td>'
        f'<td><a href="{html.escape(row["example"])}" target="_blank">'
        f'<img loading="lazy" src="{html.escape(row["example"])}" '
        f'alt="{html.escape(row["id"])}"></a></td>'
        f'<td><b>{html.escape(row["name"])}</b><br>'
        f'<code>{html.escape(row["id"])}</code></td>'
        f'<td>{html.escape(FAMILY_LABELS.get(row["family"], row["family"]))}</td>'
        f'<td>{mode_html}</td>'
        f'<td><span class="tag view">{html.escape(VIEW_LABELS.get(row["view"], row["view"]))}</span></td>'
        f'<td><span class="tag pack">{html.escape(PACK_LABELS.get(row["style_pack"], row["style_pack"]))}</span></td>'
        f'<td>{weight_html} {aspect_html}</td>'
        f'<td>{color_html}</td>'
        f'<td class="prims">{html.escape(size_text)}{"" if size_text == "—" else " mm"}</td>'
        f'<td class="prims">{html.escape(" · ".join(row["primitives"]))}</td>'
        f'<td class="rel">{html.escape(" · ".join(rel))}</td>'
        f'</tr>')


def main() -> int:
    rows = _load()
    families = {row["family"] for row in rows}
    modes = {mode for row in rows for mode in row["drawing_mode"]}
    views = {row["view"] for row in rows if row["view"]}
    packs = {row["style_pack"] for row in rows if row["style_pack"]}
    weights = {row["weight"] for row in rows if row["weight"]}
    aspects = {row["aspect"] for row in rows if row["aspect"]}
    colors = {row["color_scope"] for row in rows if row["color_scope"]}
    body = "\n".join(_row(row) for row in rows)
    page = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>figure-lab · 标注表</title>
<style>
:root{{--bg:#f8fafc;--card:#fff;--ink:#111827;--muted:#6b7280;--line:#e5e7eb;--accent:#1d4ed8}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei",Arial,sans-serif}}
header{{padding:24px 28px 12px;border-bottom:1px solid var(--line);background:#fff}}
header h1{{margin:0 0 4px;font-size:22px}} header p{{margin:0;color:var(--muted);font-size:13px}}
.tools{{display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:12px 28px;background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}}
.tools input{{flex:1;min-width:240px;padding:8px 10px;border:1px solid #cbd5e1;border-radius:8px;font-size:13px}}
.tools select{{padding:8px 9px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;font-size:13px;color:#334155}}
.tools a{{font-size:13px;color:var(--accent);text-decoration:none;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:7px 10px}}
#count{{font-size:13px;color:var(--muted);white-space:nowrap}}
main{{padding:14px 28px 40px;overflow-x:auto}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden}}
th,td{{padding:8px 9px;border-bottom:1px solid #f1f5f9;text-align:left;vertical-align:top;font-size:12px}}
th{{background:#f8fafc;color:#334155;font-size:12px;position:sticky;top:58px;z-index:3}}
td img{{width:72px;height:54px;object-fit:contain;background:#fff;border:1px solid #f1f5f9;border-radius:6px}}
td.idx{{font-weight:600;color:#1d4ed8;white-space:nowrap}}
code{{font-size:11px;color:#475569}}
.tag{{display:inline-block;font-size:11px;line-height:17px;border-radius:999px;padding:0 7px;background:#f1f5f9;color:#334155;margin:1px 2px 1px 0}}
.tag.mode{{background:#eef2ff;color:#3730a3}}
.tag.view{{background:#ecfdf5;color:#047857}}
.tag.pack{{background:#fff7ed;color:#9a3412}}
.tag.weight{{background:#fdf2f8;color:#9d174d}}
.tag.weight.heavy{{background:#fee2e2;color:#991b1b}}
.tag.weight.medium{{background:#fef3c7;color:#92400e}}
.tag.weight.light{{background:#ecfccb;color:#3f6212}}
.tag.aspect{{background:#f5f3ff;color:#5b21b6}}
.tag.aspect.flat{{background:#e0f2fe;color:#075985}}
.tag.aspect.tall{{background:#fce7f3;color:#9d174d}}
.tag.color{{background:#f1f5f9;color:#334155}}
.tag.color.category{{background:#dcfce7;color:#166534}}
.tag.color.magnitude{{background:#dbeafe;color:#1e40af}}
.tag.color.series{{background:#fef3c7;color:#92400e}}
.tag.color.locked{{background:#e5e7eb;color:#4b5563}}
.prims,.rel{{font-size:11px;color:#475569;line-height:1.5}}
tr.hidden{{display:none}}
</style>
<header><h1>标注表</h1><p>每张图的 drawing_mode / view / style_pack / primitives / weight / aspect / 面板下限，以及 overlay_ok / stitch_ok / alternative_of。</p></header>
<div class="tools"><input id="q" type="search" placeholder="搜索索引 / 名称 / id / 画法 / 原语 / 组合关系…">
<select id="family"><option value="">全部家族</option>{_options(families, FAMILY_LABELS)}</select>
<select id="mode"><option value="">全部画法</option>{_options(modes, MODE_LABELS)}</select>
<select id="view"><option value="">全部视图</option>{_options(views, VIEW_LABELS)}</select>
<select id="pack"><option value="">全部样式</option>{_options(packs, PACK_LABELS)}</select>
<select id="weight"><option value="">全部重量</option>{_options(sorted(weights, key=lambda value: {"heavy": 0, "medium": 1, "light": 2}.get(value, 9)), WEIGHT_LABELS, ordered=True)}</select>
<select id="aspect"><option value="">全部比例</option>{_options(aspects, ASPECT_LABELS)}</select>
<select id="color"><option value="">全部颜色角色</option>{_options(colors, COLOR_LABELS)}</select>
<a href="index.html">卡片页</a><a href="colors.html">颜色</a><span id="count">显示 {len(rows)} / {len(rows)} 个</span></div>
<main><table><thead><tr><th>索引</th><th>图</th><th>名称 / id</th><th>家族</th><th>画法</th><th>视图</th><th>样式</th><th>重量 / 比例</th><th>颜色角色</th><th>尺寸下限</th><th>原语</th><th>组合关系</th></tr></thead>
<tbody>{body}</tbody></table></main>
<script>
const rows=[...document.querySelectorAll('tbody tr')],q=document.getElementById('q'),c=document.getElementById('count'),family=document.getElementById('family'),mode=document.getElementById('mode'),view=document.getElementById('view'),pack=document.getElementById('pack'),weight=document.getElementById('weight'),aspect=document.getElementById('aspect'),color=document.getElementById('color');
function apply(){{const t=q.value.trim().toLowerCase();let n=0;for(const x of rows){{const hit=(!t||x.dataset.search.toLowerCase().includes(t))&&(!family.value||x.dataset.family===family.value)&&(!mode.value||x.dataset.mode.split(' ').includes(mode.value))&&(!view.value||x.dataset.view===view.value)&&(!pack.value||x.dataset.pack===pack.value)&&(!weight.value||x.dataset.weight===weight.value)&&(!aspect.value||x.dataset.aspect===aspect.value)&&(!color.value||x.dataset.color===color.value);x.classList.toggle('hidden',!hit);if(hit)n++;}}c.textContent=`显示 ${{n}} / {len(rows)} 个`;}}
q.addEventListener('input',apply);family.addEventListener('change',apply);mode.addEventListener('change',apply);view.addEventListener('change',apply);pack.addEventListener('change',apply);weight.addEventListener('change',apply);aspect.addEventListener('change',apply);color.addEventListener('change',apply);
</script>
</html>"""
    (ROOT / "tags.html").write_text(page, encoding="utf-8")
    print(f"wrote {ROOT / 'tags.html'} rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
