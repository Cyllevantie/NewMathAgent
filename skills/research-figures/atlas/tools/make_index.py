# -*- coding: utf-8 -*-
"""Build a browsable index.html for the figure lab."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAMILY_LABELS = {
    "line": "线点趋势",
    "distribution": "分布",
    "category": "类别比较",
    "matrix": "矩阵相关",
    "field3d": "场与三维",
    "circular": "圆周与网络",
    "mechanism": "机理与几何",
}

SECTIONS = [
    ("figures/data", "全部图型", "figures"),
]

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


def _grammar_tags() -> dict:
    path = ROOT / "grammar" / "index.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item["index"]: item for item in data.get("figures", [])}


def card(folder: Path, tags: dict) -> str:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    fid = manifest.get("id") or folder.name
    idx = manifest.get("index") or ""
    name = manifest.get("name") or fid
    desc = manifest.get("description") or manifest.get("when") or ""
    fam = manifest.get("family") or ""
    fam_label = FAMILY_LABELS.get(fam, fam)
    rel = folder.relative_to(ROOT).as_posix()
    example = f"{rel}/example.png"
    links = [f'<a href="{rel}/manifest.json" target="_blank">契约</a>']
    if (folder / "figure.py").is_file():
        links.insert(0, f'<a href="{rel}/figure.py" target="_blank">脚本</a>')
    links.append(f'<a href="{rel}/README.md" target="_blank">说明</a>')
    item_tags = tags.get(idx, {})
    modes = " ".join(item_tags.get("drawing_mode") or [])
    view = item_tags.get("view") or ""
    pack = item_tags.get("style_pack") or ""
    prims = item_tags.get("primitives") or []
    overlay_ok = item_tags.get("overlay_ok") or []
    stitch_ok = item_tags.get("stitch_ok") or []
    alternatives = item_tags.get("alternative_of") or []
    weight = item_tags.get("weight") or ""
    aspect = item_tags.get("aspect") or ""
    aspect_ratio = item_tags.get("aspect_ratio")
    min_mm = item_tags.get("min_panel_mm") or []
    color_scope = item_tags.get("color_scope") or ""
    color_families = item_tags.get("color_families") or []
    search = html.escape(
        f"{idx} {name} {fid} {fam} {fam_label} {desc} {modes} {view} {pack} "
        f"{weight} {aspect} {aspect_ratio} {color_scope} {' '.join(prims)} "
        f"{' '.join(overlay_ok)} {' '.join(stitch_ok)} "
        f"{' '.join(alternatives)}",
        quote=True)
    mode_badges = "".join(
        f'<span class="tag mode" title="{html.escape(mode, quote=True)}">'
        f'{html.escape(MODE_LABELS.get(mode, mode))}</span>'
        for mode in item_tags.get("drawing_mode") or [])
    ratio_text = f" · {aspect_ratio:.2f}" if isinstance(aspect_ratio, (int, float)) else ""
    size_text = "×".join(str(x) for x in min_mm) if len(min_mm) == 2 else ""
    badges = (f'<span class="fam">{html.escape(fam_label)}</span>'
              f'{mode_badges}'
              f'<span class="tag view" title="{html.escape(view, quote=True)}">'
              f'{html.escape(VIEW_LABELS.get(view, view))}</span>'
              f'<span class="tag pack" title="{html.escape(pack, quote=True)}">'
              f'{html.escape(PACK_LABELS.get(pack, pack))}</span>'
              f'<span class="tag weight {html.escape(weight, quote=True)}" '
              f'title="视觉重量">{html.escape(WEIGHT_LABELS.get(weight, weight))}</span>'
              f'<span class="tag aspect {html.escape(aspect, quote=True)}" '
              f'title="图宽高比{html.escape(ratio_text, quote=True)}">'
              f'{html.escape(ASPECT_LABELS.get(aspect, aspect))}</span>'
              f'<span class="tag color {html.escape(color_scope, quote=True)}" '
              f'title="颜色家族：{html.escape(",".join(color_families) or "无", quote=True)}">'
              f'{html.escape(COLOR_LABELS.get(color_scope, color_scope))}</span>')
    prims_html = (f'<div class="prims">原语：{html.escape(" · ".join(prims))}</div>'
                  if prims else "")
    size_html = (f'<div class="prims">面板下限：{html.escape(size_text)} mm</div>'
                 if size_text else "")
    relations = []
    if overlay_ok:
        relations.append("可叠：" + "、".join(overlay_ok))
    if stitch_ok:
        relations.append("可拼：" + "、".join(stitch_ok))
    if alternatives:
        relations.append("替代：" + "、".join(alternatives))
    relations_html = (f'<div class="rel">{" · ".join(relations)}</div>'
                      if relations else "")
    return (f'<article class="card" data-search="{search}" '
            f'data-mode="{html.escape(modes, quote=True)}" '
            f'data-view="{html.escape(view, quote=True)}" '
            f'data-pack="{html.escape(pack, quote=True)}" '
            f'data-weight="{html.escape(weight, quote=True)}" '
            f'data-aspect="{html.escape(aspect, quote=True)}" '
            f'data-color="{html.escape(color_scope, quote=True)}">'
            f'<a href="{html.escape(example)}" target="_blank"><img loading="lazy" '
            f'src="{html.escape(example)}" alt="{html.escape(fid)}"></a>'
            f'<div class="body">'
            f'<h3>{html.escape(idx)} · {html.escape(name)}</h3>'
            f'<div class="tags">{badges}</div>'
            f'{prims_html}{size_html}{relations_html}'
            f'<p><code>{html.escape(fid)}</code> · {html.escape(desc)}</p>'
            f'<div class="links">{" · ".join(links)}</div></div></article>')


def main():
    base = ROOT / "figures/data"
    manifests = []
    for mf in base.glob("*/manifest.json"):
        data = json.loads(mf.read_text(encoding="utf-8-sig"))
        manifests.append((data.get("index", "Z99"), data.get("family", "other"), mf))
    def _index_key(item):
        index = item[0] or "Z999"
        try:
            number = int(index[1:])
        except ValueError:
            number = 999
        return ({"D": 0, "T": 1, "N": 2, "C": 3}.get(index[0], 9), number)

    manifests.sort(key=_index_key)

    buckets = {}
    for _, fam, mf in manifests:
        buckets.setdefault(fam, []).append(mf.parent)

    tags = _grammar_tags()
    mode_values, view_values, pack_values = set(), set(), set()
    weight_values, aspect_values, color_values = set(), set(), set()
    for item in tags.values():
        mode_values.update(item.get("drawing_mode") or [])
        if item.get("view"):
            view_values.add(item["view"])
        if item.get("style_pack"):
            pack_values.add(item["style_pack"])
        if item.get("weight"):
            weight_values.add(item["weight"])
        if item.get("aspect"):
            aspect_values.add(item["aspect"])
        if item.get("color_scope"):
            color_values.add(item["color_scope"])

    def _options(values, labels, ordered: bool = False) -> str:
        sequence = values if ordered else sorted(values)
        return "".join(
            f'<option value="{html.escape(value, quote=True)}">'
            f'{html.escape(labels.get(value, value))}</option>'
            for value in sequence)

    sections, nav, total = [], [], 0
    order = [k for k in FAMILY_LABELS if k in buckets]
    order += [k for k in sorted(buckets) if k not in FAMILY_LABELS]
    for key in order:
        cards = [card(folder, tags) for folder in buckets[key]]
        if not cards:
            continue
        total += len(cards)
        label = FAMILY_LABELS.get(key, key)
        sid = f"f-{key}"
        sections.append(
            f'<section id="{sid}"><h2>{html.escape(label)} · <code>{html.escape(key)}</code>'
            f'<span>{len(cards)}</span></h2><div class="grid">{"".join(cards)}</div></section>')
        nav.append(f'<a href="#{sid}">{html.escape(label)} <em>{len(cards)}</em></a>')

    page = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>figure-lab · {total} 个组件</title>
<style>
:root{{--bg:#f8fafc;--card:#fff;--ink:#111827;--muted:#6b7280;--line:#e5e7eb;--accent:#1d4ed8;--soft:#eff6ff}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei",Arial,sans-serif}}
header{{padding:26px 32px 14px;background:linear-gradient(120deg,#eff6ff,#f8fafc 60%);border-bottom:1px solid var(--line)}}
header h1{{margin:0 0 4px;font-size:26px}} header p{{margin:0;color:var(--muted);font-size:14px}}
.tools{{position:sticky;top:0;z-index:20;display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 32px;background:rgba(248,250,252,.96);border-bottom:1px solid var(--line)}}
.tools input{{flex:1;max-width:520px;padding:9px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:14px;outline:none}}
.tools input:focus{{border-color:var(--accent);box-shadow:0 0 0 3px #dbeafe}}
.tools select{{padding:9px 10px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;font-size:13px;color:#334155}}
.tool-link{{font-size:13px;color:#1d4ed8;text-decoration:none;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:8px 10px;white-space:nowrap}}
#count{{font-size:13px;color:var(--muted);white-space:nowrap}}
nav{{display:flex;gap:8px;flex-wrap:wrap;padding:12px 32px 0}} nav a{{font-size:13px;color:#334155;text-decoration:none;background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 11px}} nav a:hover{{border-color:#93c5fd;color:var(--accent)}} nav em{{font-style:normal;color:var(--muted);font-size:11px;margin-left:3px}}
main{{padding:10px 32px 50px}} section{{margin-top:32px;scroll-margin-top:80px}}
section h2{{font-size:20px;margin:0 0 14px;border-bottom:2px solid #dbeafe;padding-bottom:6px}} section h2 span{{font-size:12px;color:var(--muted);margin-left:10px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden;transition:.15s}} .card:hover{{transform:translateY(-2px);box-shadow:0 8px 20px rgba(15,23,42,.08);border-color:#bfdbfe}}
.card img{{display:block;width:100%;height:190px;object-fit:contain;background:#fff}}
.body{{padding:10px 12px 12px;border-top:1px solid #f1f5f9}} .badge{{display:inline-block;font-size:11px;color:#1e40af;background:var(--soft);border-radius:999px;padding:2px 8px;margin-bottom:5px}}
.fam{{display:inline-block;font-size:11px;color:#1d4ed8;background:#eff6ff;border-radius:999px;padding:1px 7px}}
.tags{{display:flex;flex-wrap:wrap;gap:4px;margin:4px 0 5px}}
.tag{{display:inline-block;font-size:10px;line-height:16px;border-radius:999px;padding:0 6px;background:#f1f5f9;color:#334155}}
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
.prims{{font-size:11px;color:#64748b;line-height:1.5;margin:0 0 3px}}
.rel{{font-size:11px;color:#475569;line-height:1.5;margin:0 0 3px}}
.card h3{{font-size:14px;margin:0 0 3px;word-break:break-all}} .card p{{margin:0 0 8px;font-size:12px;color:var(--muted);min-height:18px}}
.links{{font-size:12px}} .links a{{color:var(--accent);text-decoration:none;margin-right:4px}} .links a:hover{{text-decoration:underline}}
.hidden{{display:none}}
@media(max-width:700px){{header,.tools,nav,main{{padding-left:16px;padding-right:16px}} .card img{{height:150px}}}}
</style>
<header><h1>figure-lab</h1><p>一图一文件夹，按 7 个图型家族分组；家族用于先选族、再选型，视觉重量 / 宽高比 / 面板下限 / 拼接关系见卡片角标。</p></header>
<div class="tools"><input id="q" type="search" placeholder="搜索索引 / 名称 / id / 家族 / 用途…">
<select id="mode"><option value="">全部画法</option>{_options(mode_values, MODE_LABELS)}</select>
<select id="view"><option value="">全部视图</option>{_options(view_values, VIEW_LABELS)}</select>
<select id="pack"><option value="">全部样式</option>{_options(pack_values, PACK_LABELS)}</select>
<select id="weight"><option value="">全部重量</option>{_options(sorted(weight_values, key=lambda value: {"heavy": 0, "medium": 1, "light": 2}.get(value, 9)), WEIGHT_LABELS, ordered=True)}</select>
<select id="aspect"><option value="">全部比例</option>{_options(aspect_values, ASPECT_LABELS)}</select>
<select id="color"><option value="">全部颜色角色</option>{_options(color_values, COLOR_LABELS)}</select>
<a class="tool-link" href="tags.html">标注表</a>
<a class="tool-link" href="colors.html">颜色</a>
<span id="count">显示 {total} / {total} 个</span></div>
<nav>{''.join(nav)}</nav>
<main>{''.join(sections)}</main>
<script>
const cards=[...document.querySelectorAll('.card')],q=document.getElementById('q'),c=document.getElementById('count'),mode=document.getElementById('mode'),view=document.getElementById('view'),pack=document.getElementById('pack'),weight=document.getElementById('weight'),aspect=document.getElementById('aspect'),color=document.getElementById('color');
function apply(){{
  const t=q.value.trim().toLowerCase();let n=0;
  for(const x of cards){{
    const hit=(!t||x.dataset.search.toLowerCase().includes(t))
      &&(!mode.value||x.dataset.mode.split(' ').includes(mode.value))
      &&(!view.value||x.dataset.view===view.value)
      &&(!pack.value||x.dataset.pack===pack.value)
      &&(!weight.value||x.dataset.weight===weight.value)
      &&(!aspect.value||x.dataset.aspect===aspect.value)
      &&(!color.value||x.dataset.color===color.value);
    x.classList.toggle('hidden',!hit);if(hit)n++;
  }}
  c.textContent=`显示 ${{n}} / {total} 个`;
  for(const s of document.querySelectorAll('section')){{s.classList.toggle('hidden',!s.querySelector('.card:not(.hidden)'));}}
}}
q.addEventListener('input',apply);mode.addEventListener('change',apply);view.addEventListener('change',apply);pack.addEventListener('change',apply);weight.addEventListener('change',apply);aspect.addEventListener('change',apply);color.addEventListener('change',apply);
</script>
</html>"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print("wrote", ROOT / "index.html", "components", total)


if __name__ == "__main__":
    main()
