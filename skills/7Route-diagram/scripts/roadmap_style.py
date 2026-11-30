# -*- coding: utf-8 -*-
"""路线图语义样式：颜色与图内语言只在这里定一次。

自定义 `figures/make_roadmap.py`（或 `flow1_roadmap.py`）**直接 import 本模块**，
不要再在生成器里手写第二套色值。这样下一轮生成就是对的，不需要等出图后再改：

* **灰色不是语义色**。有文字的节点只用下面这套语义色；灰色只允许出现在
  虚线容器/箭头/辅助线上。`check_roadmap_design.py` 会把灰色节点判 FAIL。
* **语言跟论文模板**。`T("中文", "English")` 读 `reports/FIGURE_CONTEXT.json`
  的 `language`；字体也从同一个文件取。题目专有文字仍要在生成时按模板语言写，
  但“输入 / 模型 / 检验 / 结果 / 开始”这类固定词不再各写一套。
* 问色仍取 `config/visualization.json` 的 `roadmap_question_palette`（低饱和问色，
  不是数据图的高饱和 `question_palette`）。

色值可以被 `config/visualization.json` 的 `roadmap_semantic_palette` 覆盖；
没有这个键时用本文件的默认值。默认值是暖/冷分离的浅底 + 饱和描边，
黑白打印靠明度也能分开。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_CONTEXT_PATH = PROJECT_ROOT / "reports" / "FIGURE_CONTEXT.json"
_CONFIG_PATH = PROJECT_ROOT / "config" / "visualization.json"


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


CTX = _read_json(_CONTEXT_PATH)
CFG = _read_json(_CONFIG_PATH)

LANGUAGE = str(CTX.get("language") or "")
FONT = str(CTX.get("font") or "sans-serif")

INK = "#1F2937"
MUTED = "#6B7280"
LINE = "#475569"
WHITE = "#FFFFFF"


def T(zh: str, en: str | None = None) -> str:
    """Pick the template-language string; never fall back across languages."""
    if LANGUAGE == "zh":
        return zh
    if LANGUAGE == "en":
        if en is None:
            raise ValueError("英文模板缺少英文图内文字；不要回退中文")
        return en
    raise RuntimeError(
        "reports/FIGURE_CONTEXT.json 缺 language；先跑 "
        "python skills/research-figures/data-figures/scripts/resolve_context.py --write")


def data_label(text: str) -> str:
    """Raw data label -> template-language display (reports/FIGURE_LABELS.json)."""
    value = str(text)
    try:
        data = json.loads((PROJECT_ROOT / "reports" / "FIGURE_LABELS.json")
                          .read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return value
    key = "labels_en" if LANGUAGE == "en" else "labels"
    labels = data.get(key) if isinstance(data, dict) else None
    if not isinstance(labels, dict):
        return value
    return str(labels.get(value, value))


# Vivid semantic nodes.  The fill is pale enough for dark text; the stroke is
# saturated enough to survive grayscale printing.  Keep `model`/`test` distinct
# by hue (violet vs teal), not by lightness only.
_DEFAULT_SEMANTIC = {
    "input": {"fill": "#DBEAFE", "stroke": "#2563EB", "text": "#1E3A8A"},
    "model": {"fill": "#EDE9FE", "stroke": "#7C3AED", "text": "#4C1D95"},
    "test": {"fill": "#CCFBF1", "stroke": "#0D9488", "text": "#134E4A"},
    "output": {"fill": "#DCFCE7", "stroke": "#16A34A", "text": "#14532D"},
    "decision": {"fill": "#FFF7E6", "stroke": "#B45309", "text": "#78350F"},
    "start_end": {"fill": "#DCFCE7", "stroke": "#15803D", "text": "#14532D"},
}

SEMANTIC = dict(_DEFAULT_SEMANTIC)
_override = CFG.get("roadmap_semantic_palette")
if isinstance(_override, dict):
    for key, value in _override.items():
        if isinstance(value, dict) and key in SEMANTIC:
            merged = dict(SEMANTIC[key])
            merged.update({k: str(v) for k, v in value.items() if k in merged})
            SEMANTIC[key] = merged

_DEFAULT_Q = {
    "Q1": {"fill": "#E8F5E9", "stroke": "#A5C9A7", "text": "#2E7D32"},
    "Q2": {"fill": "#E8F0FE", "stroke": "#A9C1ED", "text": "#1D4ED8"},
    "Q3": {"fill": "#FFF3E0", "stroke": "#E2C08D", "text": "#B45309"},
    "Q4": {"fill": "#F3E8FF", "stroke": "#C4B5FD", "text": "#6D28D9"},
}
QUESTION = dict(_DEFAULT_Q)
_q = CFG.get("roadmap_question_palette") or CFG.get("question_palette") or {}
if isinstance(_q, dict):
    for key, value in _q.items():
        if not isinstance(value, dict):
            continue
        merged = dict(QUESTION.get(key, _DEFAULT_Q["Q1"]))
        for k in ("fill", "stroke", "text", "label"):
            if value.get(k):
                merged[k] = str(value[k])
        QUESTION[key] = merged


def _style(shape: str, fill: str, stroke: str, text: str, fs: float,
           extra: str = "", stroke_width: float = 0.9) -> str:
    return (
        f"{shape}whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
        f"strokeWidth={stroke_width:g};fontColor={text};fontFamily={FONT};"
        f"fontSize={fs:g};{extra}"
    )


def input_box(fs: float = 12.2, slant: float = 10) -> str:
    """Parallelogram input chip.

    ``slant`` is the horizontal inset of the slanted edge.  A 10-unit slant
    eats 10 units at the top/bottom of a 132-wide card; cards whose second
    line is long (``231×231、44×50``) get clipped at the slanted edge, so the
    generator may pass a smaller slant instead of shrinking every card's font.
    """
    p = SEMANTIC["input"]
    return _style("shape=parallelogram;perimeter=parallelogramPerimeter;"
                  f"fixedSize=1;size={float(slant):g};", p["fill"], p["stroke"],
                  p["text"], fs)


def model_box(fs: float = 12.2) -> str:
    p = SEMANTIC["model"]
    return _style("rounded=1;arcSize=10;", p["fill"], p["stroke"], p["text"], fs)


def test_box(fs: float = 12.2) -> str:
    p = SEMANTIC["test"]
    return _style("rounded=1;arcSize=10;", p["fill"], p["stroke"], p["text"], fs)


def decision(fs: float = 12.2) -> str:
    p = SEMANTIC["decision"]
    return _style("rhombus;", p["fill"], p["stroke"], p["text"], fs,
                  stroke_width=1.2)


def start_end(fs: float = 12.2) -> str:
    p = SEMANTIC["start_end"]
    return _style("rounded=1;arcSize=50;", p["fill"], p["stroke"], p["text"], fs)


def output_box(q: str, fs: float = 12.2) -> str:
    """Result document: question-coloured so branch identity survives."""
    p = QUESTION.get(str(q), SEMANTIC["output"])
    return _style("shape=document;size=0.06;boundedLbl=1;",
                  p["fill"], p["stroke"], p["text"], fs)


def question_style(q: str, role: str = "proc", fs: float = 12.2) -> str:
    p = QUESTION.get(str(q), _DEFAULT_Q["Q1"])
    if role == "head":
        return _style("rounded=1;arcSize=14;", p["fill"], p["stroke"],
                      p["text"], fs, extra="fontStyle=1;")
    if role == "doc":
        return _style("shape=document;size=0.06;boundedLbl=1;",
                      p["fill"], p["stroke"], p["text"], fs)
    return _style("rounded=1;arcSize=10;", p["fill"], p["stroke"], INK, fs)


def frame(color: str) -> str:
    return ("rounded=1;whiteSpace=wrap;html=1;arcSize=6;dashed=1;dashPattern=4 4;"
            f"fillColor=none;strokeColor={color};strokeWidth=0.8;fontFamily={FONT};")


# Neutral slate/gray tokens that must not carry a labelled semantic node.
GRAY_FILLS = {
    "#eeeeee", "#f2f2f2", "#f3f4f6", "#f5f5f5", "#f8fafc", "#f9fafb",
    "#e2e8f0", "#e5e7eb", "#e6e6e6", "#eef2f7", "#f1f5f9",
    "#cbd5e1", "#cccccc", "#d1d5db", "#d9d9d9", "#dddddd",
}
_FILL = re.compile(r"fillColor=(#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}))")


def _norm_hex(value: str) -> str:
    value = str(value or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        return "#" + "".join(ch * 2 for ch in value[1:])
    return value


def _plain(text: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", str(text or ""), flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def validate_vertices(verts: list[tuple]) -> list[str]:
    """Generation-time check for roadmap nodes (call before writing the .drawio).

    ``flow1_roadmap.py`` calls it; custom generators should too.  It catches
    the same language/`=`/`·`/filename rules as the PDF checker plus gray
    labeled nodes, panel letters, ``Panel a:`` and source footnotes.
    """
    scripts = PROJECT_ROOT / "skills" / "research-figures" / "data-figures" / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import language_check
    rules = language_check.load_rules(PROJECT_ROOT)
    labels = language_check.data_labels(PROJECT_ROOT)
    raw_labels = language_check.data_labels_exact(PROJECT_ROOT)
    label_map = language_check.load_label_map(PROJECT_ROOT)
    problems: list[str] = []
    seen: set[str] = set()
    for _i, _x, _y, _w, _h, text, style in verts:
        text = str(text or "").strip()
        if not text:
            continue
        plain = _plain(text)
        letter = language_check.panel_letter_problem(plain, allow_uppercase=False)
        if letter:
            problems.append(f"{_i}: {letter}")
        for problem in language_check.span_problems(
                plain, LANGUAGE, rules, labels, raw_labels, label_map):
            key = f"{_i}: {problem}"
            if key not in seen:
                seen.add(key)
                problems.append(key)
        fill = _FILL.search(style or "")
        if (fill and "dashed=1" not in style
                and _norm_hex(fill.group(1)) in GRAY_FILLS):
            problems.append(f"{_i}: 有文字的节点用了灰色填充 {fill.group(1)}；"
                            f"改用 input_box/model_box/test_box/start_end")
    return problems


def assert_vertices(verts: list[tuple]) -> None:
    problems = validate_vertices(verts)
    if problems:
        raise ValueError("路线图节点不合规，生成前已拦截：\n- " +
                         "\n- ".join(problems[:16]))
