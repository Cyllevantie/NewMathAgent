# -*- coding: utf-8 -*-
"""Render colour-family previews for a selected figure list.

Previews are written to assets/color_previews/<index>/<family>.png and
indexed in assets/color_previews/index.json + colors.html.  This is a
generation-time preview; library figure.py files are never modified.
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from apply_color_family import materialize  # noqa: E402
from color_family_lib import (  # noqa: E402
    get_family, get_profile, load_families,
)

DATA = ROOT / "figures" / "data"
OUT = ROOT / "assets" / "color_previews"

DEFAULT_FIGURES = [
    "D01", "D02", "D04", "D16", "D18", "D21", "D25", "D31", "D35",
    "D37", "D38", "D45", "D46", "D51", "D52", "D53", "D54", "D58",
    "D61", "D71", "D74", "D77",
]


def _folder(index: str) -> Path:
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("index") == index:
            return manifest.parent
    raise KeyError(index)


def render_one(index: str, family: str, work_root: Path) -> Path:
    source = _folder(index)
    out_dir = OUT / index
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{family}.png"
    if family == "C1":
        shutil.copy2(source / "example.png", target)
        return target
    work = work_root / index / family
    code = materialize(source, family, work, render=True)
    if code != 0:
        raise RuntimeError(f"render failed for {index} {family}")
    image = work / "example.png"
    if not image.is_file():
        raise RuntimeError(f"no example.png for {index} {family}")
    shutil.copy2(image, target)
    return target


def _swatches(family: dict) -> str:
    colors = family["categorical_line"]
    return "".join(
        f'<span class="swatch" style="background:{html.escape(color)}" '
        f'title="{html.escape(color)}"></span>' for color in colors)


def build_html(index: dict, families: dict) -> str:
    family_cards = []
    for family_id, family in sorted(
            families.items(),
            key=lambda item: (item[1].get("role") != "reference",
                              int(item[0][1:]) if item[0][1:].isdigit() else 9999)):
        family_cards.append(
            f'<article class="family"><h3>{html.escape(family_id)} · '
            f'{html.escape(family["label"])}</h3>'
            f'<div class="swatches">{_swatches(family)}</div>'
            f'<p>{html.escape(family.get("description", ""))}</p></article>')
    sections = []
    for index_id, item in index.items():
        cards = []
        for family, rel in item["images"].items():
            cards.append(
                f'<figure><a href="{html.escape(rel)}" target="_blank">'
                f'<img loading="lazy" src="{html.escape(rel)}" '
                f'alt="{html.escape(index_id)} {html.escape(family)}"></a>'
                f'<figcaption>{html.escape(family)}</figcaption></figure>')
        sections.append(
            f'<section data-scope="{html.escape(item["scope"])}">'
            f'<h2>{html.escape(index_id)} · {html.escape(item["name"])}'
            f'<span>{html.escape(item["scope"])}</span></h2>'
            f'<div class="grid">{"".join(cards)}</div></section>')
    page = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>figure-lab · 颜色家族预览</title>
<style>
body{{margin:0;padding:24px 32px 60px;background:#f8fafc;color:#111827;
font-family:"Microsoft YaHei",Arial,sans-serif}}
h1{{margin:0 0 4px;font-size:24px}} p.lead{{margin:0 0 20px;color:#6b7280;font-size:13px}}
p.lead a{{color:#1d4ed8;text-decoration:none;margin-right:8px}}
.families{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin-bottom:24px}}
.family{{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:10px}}
.family h3{{margin:0 0 6px;font-size:14px}} .family p{{margin:6px 0 0;font-size:11px;color:#64748b}}
.swatches{{display:flex;gap:3px}} .swatch{{width:18px;height:18px;border-radius:3px;border:1px solid #fff;box-shadow:0 0 0 1px #e5e7eb}}
section{{margin:0 0 26px}} section h2{{font-size:17px;margin:0 0 10px;border-bottom:1px solid #e5e7eb;padding-bottom:6px}}
section h2 span{{font-size:11px;color:#64748b;margin-left:8px;font-weight:400}}
.grid{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}}
figure{{margin:0;background:#fff;border:1px solid #e5e7eb;border-radius:8px;overflow:hidden}}
img{{display:block;width:100%;height:190px;object-fit:contain;background:#fff}}
figcaption{{padding:5px 8px;font-size:11px;color:#475569;border-top:1px solid #f1f5f9}}
@media(max-width:900px){{.families,.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
</style>
<h1>颜色家族预览</h1>
<p class="lead"><a href="index.html">卡片页</a><a href="tags.html">标注表</a>
category / series 图展示参考家族；magnitude 的顺序色阶由物理量决定，locked / fixed 不换色，这三类只展示 C1。</p>
<div class="families">{''.join(family_cards)}</div>
{''.join(sections)}
"""
    return page


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--figures", help="comma-separated D indices")
    ap.add_argument("--families",
                    default="C1,C2,C3,C4,C5,C6,C7,C8,C9,C10")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--replace-index", action="store_true",
                    help="discard entries from previous preview runs")
    ap.add_argument("--no-html", action="store_true")
    args = ap.parse_args(argv)
    indices = ([item.strip() for item in args.figures.split(",") if item.strip()]
               if args.figures else list(DEFAULT_FIGURES))
    if args.all:
        indices = []
        for path in sorted(DATA.iterdir()):
            manifest = path / "manifest.json"
            if not manifest.is_file():
                continue
            data = json.loads(manifest.read_text(encoding="utf-8"))
            indices.append(data.get("index") or path.name)
    family_ids = [item.strip() for item in args.families.split(",") if item.strip()]
    for family_id in family_ids:
        get_family(family_id)
    OUT.mkdir(parents=True, exist_ok=True)
    index_path = OUT / "index.json"
    if args.replace_index or not index_path.is_file():
        index = {}
    else:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="color_preview_") as tmp:
        work_root = Path(tmp)
        for index_id in indices:
            profile = get_profile(index_id)
            allowed = profile.get("families") or ["C1"]
            if profile.get("scope") in {"locked", "fixed", "magnitude"}:
                use = ["C1"]
            else:
                use = [family for family in family_ids if family in allowed]
            if not use:
                use = ["C1"]
            images = {}
            for family in use:
                target = render_one(index_id, family, work_root)
                images[family] = target.relative_to(ROOT).as_posix()
                print(f"{index_id} {family}: {images[family]}", flush=True)
            entry = index.setdefault(index_id, {"images": {}})
            entry.update({
                "name": profile.get("name", index_id),
                "scope": profile.get("scope"),
                "binding": profile.get("binding"),
            })
            entry.setdefault("images", {}).update(images)
    for index_id, entry in list(index.items()):
        entry["images"] = {
            family: rel for family, rel in entry.get("images", {}).items()
            if (ROOT / rel).is_file()
        }
        if not entry["images"]:
            del index[index_id]
    index = dict(sorted(index.items(),
                        key=lambda item: int(item[0][1:]) if item[0][1:].isdigit()
                        else 9999))
    index_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.no_html:
        page = build_html(index, load_families())
        (ROOT / "colors.html").write_text(page, encoding="utf-8")
        print("wrote", ROOT / "colors.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
