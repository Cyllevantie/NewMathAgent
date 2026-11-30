#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Guard against submitting the reference roadmap skeleton as the final figure.

The template is a grammar/style reference, not a fixed layout.  Running
``figures/make_roadmap.py`` produces a valid *reference* composition, but if
that exact node skeleton is submitted unchanged for every problem the stage
stops designing.  This check compares the node ids in the drawio with the ids
declared by the reference implementation; a high overlap means "still the
reference skeleton" and the stage must re-lay it out for this problem.

It also requires ``reports/ROADMAP_DESIGN.md`` (question count, real branches,
steps per branch, result documents) so the layout decision is written down
before drawing.

Usage:
    python skills/7Route-diagram/scripts/check_roadmap_design.py --root .
    python skills/7Route-diagram/scripts/check_roadmap_design.py --root . --json
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

STUDIO_SCRIPTS = Path(__file__).resolve().parents[2] / "research-figures" / "data-figures" / "scripts"
if str(STUDIO_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(STUDIO_SCRIPTS))
import language_check  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def _reference_ids(root: Path) -> set[str]:
    src = root / "skills" / "7Route-diagram" / "scripts" / "flow1_roadmap.py"
    try:
        text = src.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    ids = set(re.findall(r'(?:V|T)\("([A-Za-z][A-Za-z0-9_]*)"', text))
    return {i for i in ids if not i.startswith(("l_", "e_"))}


def _plain(value: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", value or "", flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _infer_page(tree) -> tuple[float, float]:
    max_x = max_y = 1.0
    for cell in tree.iter("mxCell"):
        if cell.get("vertex") != "1":
            continue
        g = cell.find("mxGeometry")
        if g is None:
            continue
        try:
            max_x = max(max_x, float(g.get("x", 0)) + float(g.get("width", 0)))
            max_y = max(max_y, float(g.get("y", 0)) + float(g.get("height", 0)))
        except (TypeError, ValueError):
            continue
    return max_x, max_y


def _boxes(path: Path):
    tree = ET.parse(path)
    model = next(tree.iter("mxGraphModel"))
    pw = float(model.get("pageWidth", 0) or 0)
    ph = float(model.get("pageHeight", 0) or 0)
    if not pw or not ph:
        # The SKILL's own minimal template omits pageWidth/pageHeight; infer
        # the content extent instead of silently disabling the anti-copy check.
        pw, ph = _infer_page(tree)
    out = []
    for cell in tree.iter("mxCell"):
        if cell.get("vertex") != "1":
            continue
        style = cell.get("style") or ""
        if ("strokeColor=none" in style or "dashed=1;fillColor=none" in style
                or "shape=document" not in style and "rhombus" not in style
                and "rounded=1" not in style and "parallelogram" not in style):
            continue
        g = cell.find("mxGeometry")
        if g is None:
            continue
        try:
            x, y = float(g.get("x", 0)), float(g.get("y", 0))
            w, h = float(g.get("width", 0)), float(g.get("height", 0))
        except (TypeError, ValueError):
            continue
        text = _plain(cell.get("value"))
        if len(text) < 2:
            continue
        out.append((text, (x + w / 2) / pw, (y + h / 2) / ph))
    return out


def _reference_boxes(root: Path):
    src = root / "skills" / "7Route-diagram" / "scripts" / "flow1_roadmap.py"
    if not src.is_file():
        return []
    code = src.read_text(encoding="utf-8", errors="replace")
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "ref.drawio"
        code = re.sub(r'OUT\s*=\s*PROJECT_ROOT\s*/\s*"figures"\s*/\s*"fig_roadmap\.drawio"',
                      f'OUT = Path(r"{out.as_posix()}")', code, count=1)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(code, str(src), "exec"),
                     {"__name__": "__main__", "__file__": str(src)})
            return _boxes(out)
        except Exception:
            return []


def _layout_copy_hits(root: Path, drawio: Path) -> list[str]:
    ref = _reference_boxes(root)
    cur = _boxes(drawio)
    if len(ref) < 8 or not cur:
        return []
    used = set()
    hits = 0
    for text, nx, ny in ref:
        best = None
        for i, (ctext, cx, cy) in enumerate(cur):
            if i in used or ctext != text:
                continue
            d = abs(cx - nx) + abs(cy - ny)
            if best is None or d < best[0]:
                best = (d, i)
        if best is not None and best[0] <= 0.08:
            used.add(best[1]); hits += 1
    if hits >= max(8, int(len(ref) * 0.6)):
        return [f"{hits}/{len(ref)} 个框的文字+归一化位置与参考实现重合"]
    return []




def _load_context(root: Path) -> dict:
    try:
        return json.loads((root / "reports" / "FIGURE_CONTEXT.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        try:
            return json.loads((root / "config" / "visualization.json").read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return {}


def _palette(root: Path) -> dict:
    try:
        c = json.loads((root / "config" / "visualization.json").read_text(encoding="utf-8-sig"))
        return {"question_palette": c.get("question_palette") or {},
                "roadmap_question_palette": c.get("roadmap_question_palette") or {}}
    except (OSError, ValueError):
        return {}

def _style_value(style: str, key: str) -> str:
    m = re.search(r"(?:^|;)" + re.escape(key) + r"=([^;]+)", style or "")
    return (m.group(1).strip().lower() if m else "")


# Neutral slate/gray tokens that should never carry a labelled semantic node.
# Containers (dashed frames) and arrows may be gray; the check below skips them.
_GRAY_FILLS = {
    "#eeeeee", "#f2f2f2", "#f3f4f6", "#f5f5f5", "#f8fafc", "#f9fafb",
    "#e2e8f0", "#e5e7eb", "#e6e6e6", "#eef2f7", "#f1f5f9",
    "#cbd5e1", "#cccccc", "#d1d5db", "#d9d9d9", "#dddddd",
}


def _norm_hex(value: str) -> str:
    value = str(value or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        return "#" + "".join(ch * 2 for ch in value[1:])
    return value


def _text_and_color_issues(root: Path, tree) -> list[str]:
    """Chinese template must not keep English explanatory labels; decisions stay amber."""
    issues: list[str] = []
    ctx = _load_context(root)
    language = str(ctx.get("language") or "")
    rules = language_check.load_rules(root)
    labels = language_check.data_labels(root)
    raw_labels = language_check.data_labels_exact(root)
    label_map = language_check.load_label_map(root)
    palette = _palette(root)
    # The high-saturation rule only applies when the low-saturation roadmap
    # palette exists.  Without it, question_palette is the documented fallback,
    # so flagging its strokes would make the generator and checker contradict.
    saturated = set()
    if palette.get("roadmap_question_palette"):
        saturated = {str(v.get("stroke", "")).lower()
                     for v in (palette.get("question_palette") or {}).values()
                     if isinstance(v, dict)}
    seen: set[str] = set()
    for cell in tree.iter("mxCell"):
        if cell.get("vertex") != "1":
            continue
        style = cell.get("style") or ""
        text = _plain(cell.get("value"))
        if text:
            letter = language_check.panel_letter_problem(text, allow_uppercase=False)
            if letter and letter not in seen:
                seen.add(letter)
                issues.append(f"fig_roadmap: {letter}")
            for problem in language_check.span_problems(
                    text, language, rules, labels, raw_labels, label_map):
                if problem in seen:
                    continue
                seen.add(problem)
                issues.append(f"fig_roadmap: {problem}")
        fill = _style_value(style, "fillColor")
        stroke = _style_value(style, "strokeColor")
        if "rhombus" in style and stroke in {"#ef4444", "#dc2626", "#b91c1c"}:
            issues.append(
                f"fig_roadmap: 判断菱形「{text}」用了红色描边；决策不是失败/告警，"
                f"改用琥珀色 #B45309（填充 #FFF7E6）")
        if text and "rhombus" not in style and stroke in saturated and fill:
            issues.append(
                f"fig_roadmap: 方框「{text}」用了高饱和 question_palette 描边；"
                f"路线图改用 config.visualization.roadmap_question_palette 的低饱和描边")
        if (text and "rhombus" not in style and "dashed=1" not in style
                and fill not in {"", "none"} and _norm_hex(fill) in _GRAY_FILLS):
            issues.append(
                f"fig_roadmap: 方框「{text}」用了灰色填充 {fill}；流程图节点必须是"
                f"语义色（灰只留给虚线容器/箭头）。改用 scripts/roadmap_style.py 的 "
                f"input_box / model_box / test_box / start_end / question_style")
    return issues

def check(root: Path) -> list[str]:
    root = root.resolve()
    drawio = root / "figures" / "fig_roadmap.drawio"
    if not drawio.is_file():
        return []
    issues: list[str] = []
    design = root / "reports" / "ROADMAP_DESIGN.md"
    if not design.is_file():
        issues.append(
            "fig_roadmap: 缺 reports/ROADMAP_DESIGN.md（先写本题问数/真实分支/"
            "支链步数/结果文档数，再画；不要直接跑参考生成器）")
    try:
        tree = ET.parse(drawio)
    except Exception as exc:                 # noqa: BLE001
        return [f"fig_roadmap: drawio 无法解析：{exc}"]
    issues.extend(_text_and_color_issues(root, tree))
    ids = {c.get("id") for c in tree.iter("mxCell") if c.get("id")}
    ref = _reference_ids(root)
    hits = sorted(ids & ref)
    if ref and len(hits) >= max(8, int(len(ref) * 0.6)):
        sample = "、".join(hits[:8])
        issues.append(
            f"fig_roadmap: 仍是参考实现的节点骨架（命中 {len(hits)}/{len(ref)} 个 id："
            f"{sample}…）——模板只给语法/比例，本题的列数、层数、支链和结果文档要重排；"
            f"请按 reports/ROADMAP_DESIGN.md 重新构图或另写生成器，不要只改画布/字号")
    else:
        overlap = _layout_copy_hits(root, drawio)
        if overlap:
            issues.append(
                "fig_roadmap: 换了节点 id 但布局仍是参考实现（" + overlap[0] +
                "）——不要只重命名，按本题结构重新排列；模板只给语法/比例")
    return issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        problems = check(args.root)
    except Exception as exc:                 # noqa: BLE001
        problems = [f"check_roadmap_design 运行失败：{type(exc).__name__}: {exc}"]
    if args.json:
        print(json.dumps({"status": "FAIL" if problems else "PASS",
                          "issues": problems}, ensure_ascii=False, indent=2))
    else:
        print("PASS" if not problems else "FAIL")
        for p in problems:
            print(" -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
