# -*- coding: utf-8 -*-
"""Check figure folders: files, static conventions, image health."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "figures" / "data"
PACKS = ROOT / "grammar" / "style_packs"
REQUIRED = ("figure.py", "manifest.json", "README.md", "example.png")

TITLE_RE = re.compile(
    r"(?:fig|plt|Figure)\.suptitle\s*\(|fig\.text\s*\(\s*[0-9.]+\s*,\s*0\.9[5-9]")
PANEL_LETTER_RE = re.compile(r"\bpanel_(?:letter|label)\b")
BAD_CMAP_RE = re.compile(r"cmap\s*=\s*['\"](jet|rainbow|hsv)['\"]", re.I)
INDEX_RE = re.compile(r'INDEX\s*=\s*"([^"]+)"')
NAME_RE = re.compile(r'NAME\s*=\s*"([^"]+)"')


def _image_stats(path: Path) -> tuple[list[str], list[str], dict]:
    issues: list[str] = []
    warnings: list[str] = []
    stats: dict = {}
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"))
    h, w = arr.shape[:2]
    nonwhite = np.any(arr < 245, axis=2)
    coverage = float(nonwhite.mean())
    stats.update(width=w, height=h, ink_coverage=round(coverage, 4))
    if coverage < 0.01:
        issues.append("图像几乎全白（ink coverage < 1%）")
        return issues, warnings, stats
    ys, xs = np.where(nonwhite)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bbox_frac = ((x1 - x0 + 1) * (y1 - y0 + 1)) / float(w * h)
    margin = min(x0, y0, w - 1 - x1, h - 1 - y1) / float(max(w, h))
    stats.update(content_bbox=round(bbox_frac, 4), margin=round(margin, 4))
    if bbox_frac < 0.25:
        warnings.append(f"内容包围盒只占画布 {bbox_frac:.0%}，可能一大片空白")
    if margin < 0.01:
        warnings.append("内容贴边，留白不足")
    pixels = arr[nonwhite][::7]
    if len(pixels):
        colors, counts = np.unique(pixels, axis=0, return_counts=True)
        top = float(counts.max() / counts.sum())
        stats.update(unique_colors=int(len(colors)), top_color_share=round(top, 3))
        if len(colors) < 20:
            warnings.append(f"非白像素只有 {len(colors)} 种颜色，可能过平")
        if top > 0.95:
            warnings.append(f"非白像素 {top:.0%} 是同一种颜色，可能近乎单色")
    return issues, warnings, stats


def _text_stats(folder: Path) -> tuple[list[str], list[str], dict]:
    """Render the figure and look for text-text overlap / clipped text."""
    import importlib.util
    from unittest.mock import patch

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure

    issues: list[str] = []
    warnings: list[str] = []
    stats: dict = {}
    path = folder / "figure.py"
    spec = importlib.util.spec_from_file_location(f"_check_{folder.name}", path)
    if spec is None or spec.loader is None:
        return issues, ["无法导入 figure.py"], stats
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not hasattr(module, "main"):
            return issues, ["没有 main()，跳过文字检查"], stats
        with patch.object(plt, "close", lambda *a, **k: None), \
                patch.object(Figure, "savefig", lambda *a, **k: None):
            module.main()
        fig = plt.gcf()
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    except Exception as exc:
        plt.close("all")
        return issues, [f"render 检查失败：{exc}"], stats

    texts = []
    for ax in fig.axes:
        candidates = list(ax.texts) + [ax.xaxis.label, ax.yaxis.label, ax.title]
        for text in candidates:
            if not text.get_visible():
                continue
            label = text.get_text().strip()
            if not label or text.get_alpha() == 0:
                continue
            try:
                bbox = text.get_window_extent(renderer)
            except Exception:
                continue
            if bbox.width <= 0 or bbox.height <= 0:
                continue
            texts.append((label, bbox))

    overlaps = []
    for i, (label_a, box_a) in enumerate(texts):
        for label_b, box_b in texts[i + 1:]:
            x0 = max(box_a.x0, box_b.x0)
            x1 = min(box_a.x1, box_b.x1)
            y0 = max(box_a.y0, box_b.y0)
            y1 = min(box_a.y1, box_b.y1)
            if x1 - x0 > 2 and y1 - y0 > 2:
                overlaps.append((label_a[:18], label_b[:18]))
    stats["text_count"] = len(texts)
    stats["text_overlaps"] = len(overlaps)
    if overlaps:
        warnings.append("文字互相压住：" + "；".join(
            f"{a} / {b}" for a, b in overlaps[:5]))
    frame = fig.bbox
    clipped = [label for label, bbox in texts
               if bbox.x0 < -1 or bbox.y0 < -1
               or bbox.x1 > frame.width + 1 or bbox.y1 > frame.height + 1]
    if clipped:
        warnings.append("文字超出画布：" + "、".join(clipped[:5]))
    plt.close(fig)
    return issues, warnings, stats


def check_folder(folder: Path, render: bool = False) -> dict:
    issues: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    stats: dict = {"folder": str(folder)}
    for name in REQUIRED:
        if not (folder / name).is_file():
            issues.append(f"缺少 {name}")
    figure = folder / "figure.py"
    if figure.is_file():
        src = figure.read_text(encoding="utf-8", errors="replace")
        if "STYLE" not in src:
            issues.append("figure.py 没有 STYLE 块")
        if TITLE_RE.search(src):
            issues.append("脚本里出现整图标题（fig.suptitle 或顶部 fig.text）；标题交 LaTeX")
        if PANEL_LETTER_RE.search(src):
            issues.append("脚本仍暴露 panel_letter/panel_label 接口；面板字母交 figure_text_guard 拦截")
        if BAD_CMAP_RE.search(src):
            issues.append("使用了 jet/rainbow/hsv 色阶")
        if "bbox_inches" in src and "tight" in src:
            info.append("example.png 用了 bbox_inches='tight'（预览裁边，不改交付宽度）")
        index = INDEX_RE.search(src)
        name = NAME_RE.search(src)
        stats["figure_index"] = index.group(1) if index else None
        stats["figure_name"] = name.group(1) if name else None
    manifest_path = folder / "manifest.json"
    manifest = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except ValueError as exc:
            issues.append(f"manifest.json 解析失败：{exc}")
        if manifest:
            stats["index"] = manifest.get("index")
            stats["style_pack"] = manifest.get("style_pack")
            if stats.get("figure_index") and stats["figure_index"] != manifest.get("index"):
                issues.append("figure.py 的 INDEX 与 manifest 的 index 不一致")
            if stats.get("figure_name") and stats["figure_name"] != manifest.get("name"):
                warnings.append("figure.py 的 NAME 与 manifest 的 name 不一致")
            pack = manifest.get("style_pack")
            if pack and not (PACKS / f"{pack}.json").is_file():
                issues.append(f"style_pack 不存在：{pack}")
    example = folder / "example.png"
    if example.is_file():
        img_issues, img_warnings, img_stats = _image_stats(example)
        issues += img_issues
        warnings += img_warnings
        stats.update(img_stats)
    if render and figure.is_file():
        text_issues, text_warnings, text_stats = _text_stats(folder)
        issues += text_issues
        warnings += text_warnings
        stats.update(text_stats)
    return {"issues": issues, "warnings": warnings, "info": info,
            "stats": stats}


def _iter_folders(args) -> list[Path]:
    if args.folder:
        return [Path(item).resolve() for item in args.folder]
    folders = []
    for manifest in sorted(DATA.glob("*/manifest.json")):
        if args.mechanism:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if data.get("family") != "mechanism":
                continue
        folders.append(manifest.parent)
    return folders


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder", action="append", default=None)
    ap.add_argument("--mechanism", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--render", action="store_true",
                    help="render each figure and check text overlap/clipping")
    ap.add_argument("--verbose", action="store_true",
                    help="show info-level notes (e.g. tight-bbox preview)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not (args.folder or args.mechanism or args.all):
        ap.error("give --folder, --mechanism or --all")

    results = [check_folder(folder, render=args.render)
               for folder in _iter_folders(args)]
    failed = [r for r in results if r["issues"]]
    warned = [r for r in results if r["warnings"]]
    informed = [r for r in results if r.get("info")]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for result in results:
            name = Path(result["stats"]["folder"]).name
            if result["issues"]:
                print(f"FAIL {name}")
                for item in result["issues"]:
                    print(f"  ! {item}")
            elif result["warnings"]:
                print(f"WARN {name}")
                for item in result["warnings"]:
                    print(f"  - {item}")
            else:
                print(f"OK   {name}")
            if args.verbose:
                for item in result.get("info", []):
                    print(f"  i {item}")
        print(f"\nchecked={len(results)} fail={len(failed)} "
              f"warn={len(warned)} info={len(informed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
