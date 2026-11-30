# -*- coding: utf-8 -*-
"""Generation-time text/style guard for matplotlib figures.

`studio.save_figure` and `plate_common.save` call this **before** writing the
PDF/PNG, so the generator cannot register a figure that would fail the later
`language_check` / `audit_studio` / `director.gate` pass.  The PDF/drawio
checks remain a backstop for language/text-shape rules; uppercase panel labels
are added by `render_panels`, and lowercase panel letters are rejected here and
in `check_roadmap_design`.

It checks the *text objects*, not the rendered bytes:

* template language and text shape (via `language_check.span_problems`):
  no ``x=y``, no ``·`` separators, no internal file names, no lowercase panel
  letters, no ``Panel a:`` sentences, no source/note footnotes;
* no whole-figure title: `fig.suptitle` or a top-edge `fig.text` (uppercase
  panel labels carry ``_fma_panel_letter`` and are not titles);
* static script hygiene: no ``bbox_inches='tight'`` on a deliverable, no
  ``cmap='jet'/'rainbow'``, no ``fig.suptitle(...)`` in the render script.
"""
from __future__ import annotations

import ast
from pathlib import Path

import matplotlib.text as mtext

import language_check


def _is_panel_corner(text, ax) -> bool:
    """True for an axes-coordinate label just outside the panel corner."""
    try:
        x, y = text.get_position()
        transform = text.get_transform()
    except (AttributeError, TypeError, ValueError):
        return False
    try:
        if not transform.contains_branch(ax.transAxes):
            return False
    except AttributeError:
        return False
    return float(x) < 0 or float(y) > 1


def _is_top_figure_text(text) -> bool:
    """True for a figure-level text placed in the title band.

    ``ax.set_title`` is a panel short description and stays allowed; only
    ``fig.text``/``fig.suptitle`` at the top is a whole-figure title.
    """
    if getattr(text, "axes", None) is not None:
        return False
    if getattr(text, "_fma_panel_letter", False):
        return False
    try:
        _x, y = text.get_position()
        return float(y) >= 0.95
    except (TypeError, ValueError):
        return False


def _subfigures(fig):
    for sub in getattr(fig, "subfigs", []):
        yield sub
        yield from _subfigures(sub)


def figure_texts(fig, *, artists=False):
    """Yield ``(location, text)`` for every visible text object.

    The structured pass names titles/legends/ticks so the panel-letter rule
    can stay object-aware.  A final ``findobj`` pass catches inset axes,
    SubFigure text and any custom artist the structured pass does not know;
    those are checked for language/text-shape problems only.
    """
    seen: set[int] = set()

    def emit(where, text):
        if text is None or id(text) in seen:
            return None
        seen.add(id(text))
        return where, text if artists else text.get_text()

    suptitle = getattr(fig, "_suptitle", None)
    item = emit("整图标题", suptitle)
    if item:
        yield item
    for i, t in enumerate(getattr(fig, "texts", [])):
        if t is suptitle:
            continue
        where = "整图标题" if _is_top_figure_text(t) else f"图文本 {i + 1}"
        item = emit(where, t)
        if item:
            yield item
    for li, legend in enumerate(getattr(fig, "legends", []), 1):
        for i, t in enumerate(legend.get_texts()):
            item = emit(f"图例 {li} 文本 {i + 1}", t)
            if item:
                yield item
        item = emit(f"图例 {li} 标题", legend.get_title())
        if item:
            yield item
    for ai, ax in enumerate(getattr(fig, "axes", []), 1):
        titles = [("轴标题", ax.title)]
        for attr, label in (("_left_title", "左标题"),
                            ("_right_title", "右标题")):
            title = getattr(ax, attr, None)
            if title is not None:
                titles.append((label, title))
        for label, t in titles:
            item = emit(f"面板 {ai} {label}", t)
            if item:
                yield item
        for label, t in (("x 轴标签", ax.xaxis.label),
                         ("y 轴标签", ax.yaxis.label)):
            item = emit(f"面板 {ai} {label}", t)
            if item:
                yield item
        for i, t in enumerate(ax.texts):
            where = (f"面板 {ai} 角标" if _is_panel_corner(t, ax)
                     else f"面板 {ai} 标注 {i + 1}")
            item = emit(where, t)
            if item:
                yield item
        for t in ax.get_xticklabels(minor=False) + ax.get_yticklabels(minor=False):
            item = emit(f"面板 {ai} 刻度", t)
            if item:
                yield item
        leg = ax.get_legend()
        if leg is not None:
            for i, t in enumerate(leg.get_texts()):
                item = emit(f"面板 {ai} 图例 {i + 1}", t)
                if item:
                    yield item
            item = emit(f"面板 {ai} 图例标题", leg.get_title())
            if item:
                yield item
        for ti, table in enumerate(getattr(ax, "tables", []), 1):
            for (row, col), cell in table.get_celld().items():
                item = emit(f"面板 {ai} 表格 {ti} 单元格 {row},{col}",
                            cell.get_text())
                if item:
                    yield item
    nested = list(fig.findobj(mtext.Text))
    for sub in _subfigures(fig):
        nested.extend(sub.findobj(mtext.Text))
    for t in nested:
        item = emit("嵌套文本", t)
        if item:
            yield item


def text_problems(fig, root: str | Path, language: str | None = None) -> list[str]:
    root = Path(root)
    rules = language_check.load_rules(root)
    labels = language_check.data_labels(root)
    raw_labels = language_check.data_labels_exact(root)
    label_map = language_check.load_label_map(root)
    language = language or language_check.context_language(root)
    problems: list[str] = []
    seen: set[str] = set()
    facts = language_check.render_facts
    for where, artist in figure_texts(fig, artists=True):
        text = str(artist.get_text() or "").strip()
        if not text:
            continue
        if where == "整图标题":
            problems.append(f"{where}: 图内不写整图标题（交 LaTeX）「{text[:24]}」")
            continue
        if (where.startswith("图文本") or where.endswith("标题")
                or where.endswith("角标")):
            problem = language_check.panel_letter_problem(text, allow_uppercase=True)
            if problem:
                problems.append(f"{where}: {problem}")
                continue
        annotation = facts.text_annotation(artist, root) if facts is not None else None
        for problem in language_check.span_problems(
                text, language, rules, labels, raw_labels, label_map,
                annotation=annotation, root=root):
            key = f"{where}:{problem}"
            if key not in seen:
                seen.add(key)
                problems.append(key)
    return problems


def _call_name(node) -> str:
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def script_problems(script: str | Path) -> list[str]:
    """Static checks on the render script itself (pre-export).

    AST-based: comments and docstrings cannot trip it, and a ``tmp/`` preview
    save may keep its ``bbox_inches='tight'`` (delivery figures may not).
    """
    path = Path(script)
    if not path.is_file():
        return []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return []
    problems: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node.func)
        if name == "suptitle":
            problems.append("渲染脚本用了 fig.suptitle；图内不写整图标题（交 LaTeX）")
        if name == "savefig":
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            bbox = kw.get("bbox_inches")
            if isinstance(bbox, ast.Constant) and bbox.value == "tight":
                first = node.args[0] if node.args else None
                literal = first.value if isinstance(first, ast.Constant) else ""
                if not (isinstance(literal, str) and "tmp" in literal.replace("\\", "/")):
                    problems.append(
                        "交付图 savefig 用了 bbox_inches='tight'；图宽是契约，"
                        "预览图才允许用它")
        cmap = None
        if name in {"imshow", "pcolormesh", "contourf", "scatter", "plot",
                    "bar", "barh", "hexbin", "set_cmap"}:
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            cmap = kw.get("cmap")
            if cmap is None and name == "set_cmap" and node.args:
                cmap = node.args[0]
        if isinstance(cmap, ast.Constant) and str(cmap.value).lower() in {"jet", "rainbow"}:
            problems.append("渲染脚本用了 cmap=jet/rainbow；改用 style.tokens 的色阶")
    return list(dict.fromkeys(problems))


def assert_clean(fig, root: str | Path, language: str | None = None,
                 where: str = "figure") -> None:
    problems = text_problems(fig, root, language)
    if problems:
        raise ValueError(f"{where} 图内文字不合规，生成前已拦截：\n- " +
                         "\n- ".join(problems[:12]))
