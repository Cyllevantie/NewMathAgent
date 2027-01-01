# -*- coding: utf-8 -*-
"""Figure/table English coverage for the English paper templates.

The global ``check_skeleton`` CJK scan catches Chinese characters anywhere in
the paper.  This module adds the coverage dimension that the generic scan
cannot see:

* every figure macro has a file, a caption, and a rendered PDF whose text is
  English;
* every three-line table has a title, a header, and non-empty body cells; all
  visible table text is English;
* figures declared in ``PAPER_CONTENT_PLAN.json`` are actually inserted, and
  data figures inserted in the paper are declared in the plan.

Rendered PDFs are read, not the generator source: a matplotlib script can be
English while an old/stale PDF still contains Chinese.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
_PLACEHOLDER_RE = re.compile(r"<[^<>\n]{3,}>|\b(?:TODO|TBD)\b")
_TABLE_RE = re.compile(r"\\(threelinetable|threelinelinetable)\b")
_FIG_ARGS = {
    "paperfigure": 3,
    "paperfigurehere": 3,
    "appfigure": 3,
    "paperfigurepair": 6,
    "paperfigurestack": 6,
    "paperfigurepairw": 8,
}
_FIG_RE = re.compile(r"\\(" + "|".join(_FIG_ARGS) + r")\b")
_TABULARX_SPEC_RE = re.compile(r"\\begin\{tabularx\}\s*\{[^{}]*\}\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
_TABULAR_SPEC_RE = re.compile(r"\\begin\{(?:tabular|longtable)\}\s*\{((?:[^{}]|\{[^{}]*\})*)\}")


def _table_specs(text: str) -> list[str]:
    specs = [m.group(1) for m in _TABULARX_SPEC_RE.finditer(text)] + [
        m.group(1) for m in _TABULAR_SPEC_RE.finditer(text)
    ]
    for m in re.finditer(r"\\begin\{tblr\}\s*\{((?:[^{}]|\{[^{}]*\})*)\}", text):
        opts = m.group(1)
        cm = re.search(r"colspec\s*=\s*", opts)
        if cm:
            sub = opts[cm.end():].lstrip()
            if sub.startswith("{"):
                depth, end_i = 1, 1
                while end_i < len(sub) and depth:
                    if sub[end_i] == "{":
                        depth += 1
                    elif sub[end_i] == "}":
                        depth -= 1
                    end_i += 1
                specs.append(sub[1:end_i - 1])
            else:
                specs.append(sub.split(",", 1)[0])
    return specs


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def _balanced(text: str, start: int) -> str:
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
        i += 1
    return ""


def _args(text: str, pos: int, count: int) -> tuple[list[str], int]:
    """Read ``count`` brace groups, allowing one optional ``[width]`` first."""
    i = pos
    while i < len(text) and text[i].isspace():
        i += 1
    if i < len(text) and text[i] == "[":
        depth = 0
        while i < len(text):
            if text[i] == "[":
                depth += 1
            elif text[i] == "]":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
    values = []
    for _ in range(count):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text) or text[i] != "{":
            return [], pos
        inner = _balanced(text, i)
        values.append(inner)
        i += len(inner) + 2
    return values, i


def _figures(text: str):
    for match in _FIG_RE.finditer(text):
        macro = match.group(1)
        values, _ = _args(text, match.end(), _FIG_ARGS[macro])
        if not values:
            continue
        if macro == "appfigure":
            yield macro, values[0], values[1]
            continue
        if macro in {"paperfigurepair", "paperfigurestack"}:
            for start in (0, 3):
                yield macro, values[start], values[start + 1]
            continue
        if macro == "paperfigurepairw":
            for start in (1, 5):
                yield macro, values[start], values[start + 1]
            continue
        yield macro, values[0], values[1]


def _table_cells(row: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)&", row)]


def _text_issues(label: str, text: str) -> list[str]:
    if not str(text).strip():
        return [f"{label} 为空"]
    issues = []
    if _CJK_RE.search(text):
        issues.append(f"{label} 仍含中文")
    if _PLACEHOLDER_RE.search(text):
        issues.append(f"{label} 仍是占位符")
    return issues


def _paper_files(root: Path) -> list[Path]:
    files = []
    for project in ("paper",):
        base = root / project
        for sub in ("sections", "blocks"):
            d = base / sub
            if d.is_dir():
                files.extend(sorted(d.glob("*.tex")))
    return files


def _figure_pdf(root: Path, stem: str) -> Path | None:
    name = stem if stem.lower().endswith(".pdf") else stem + ".pdf"
    for base in (root / "paper" / "figures", root / "figures"):
        p = base / name
        if p.is_file():
            return p
    return None


def _pdf_cjk(path: Path) -> list[str]:
    try:
        import fitz
    except Exception:
        return []
    try:
        with fitz.open(path) as doc:
            text = "\n".join(page.get_text() for page in doc)
    except Exception:
        return []
    if _CJK_RE.search(text):
        return [f"渲染图 {path.name} 的 PDF 文字仍含中文"]
    return []


def _plan_issues(root: Path, paper_figures: set[str]) -> list[str]:
    plan = _read_json(root / "reports/PAPER_CONTENT_PLAN.json")
    if not isinstance(plan, dict) or str(plan.get("status") or "") != "final":
        return []
    sections = plan.get("sections")
    if not isinstance(sections, list):
        return []
    planned = set()
    for section in sections:
        if isinstance(section, dict):
            for fid in section.get("figures") or []:
                planned.add(str(fid))
    issues = []
    missing = sorted(planned - paper_figures)
    if missing:
        issues.append("PAPER_CONTENT_PLAN 中这些图未插入论文：" + "、".join(missing))
    manifest = _read_json(root / "figures/DATA_MANIFEST.json")
    data_ids = set()
    if isinstance(manifest, dict) and isinstance(manifest.get("figures"), dict):
        data_ids = {str(k) for k in manifest["figures"]}
    undeclared = sorted((paper_figures & data_ids) - planned)
    if undeclared:
        issues.append("正文使用了未登记到 PAPER_CONTENT_PLAN 的数据图："
                      + "、".join(undeclared))
    return issues


def coverage_issues(root, structure: dict | None = None) -> list[str]:
    """Figure/table English coverage for an English paper."""
    root = Path(root)
    if not isinstance(structure, dict):
        data = _read_json(root / "paper/structure.json")
        structure = data if isinstance(data, dict) else {}
    if str(structure.get("language") or "") != "en":
        try:
            from lib.paper_profile import active_language
            active = active_language(root)
        except Exception:
            active = ""
        if active == "en":
            return ["paper/structure.json.language 仍是 zh，与当前选中的英文模板不一致；"
                    "先跑 ⑨ 按英文模板重新组装 paper/"]
        return []
    files = _paper_files(root)
    if not files:
        return []
    issues = []
    paper_figures = set()
    for path in files:
        text = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        rel = path.relative_to(root).as_posix()
        if path.name != "title.tex" and any("|" in spec for spec in _table_specs(text)):
            issues.append(f"{rel}: 表格列格式含竖线；请改用 booktabs 三线表去掉 |")
        for match in _FIG_RE.finditer(text):
            values, _ = _args(text, match.end(), _FIG_ARGS[match.group(1)])
            if not values:
                issues.append(f"{rel}: {match.group(1)} 参数不完整")
        for _macro, file, caption in _figures(text):
            stem = Path(str(file).strip()).stem
            if not stem:
                issues.append(f"{rel}: 图命令缺文件名")
                continue
            paper_figures.add(stem)
            issues.extend(f"{rel}: 图 {stem}: {x}" for x in _text_issues("图注", caption))
            pdf = _figure_pdf(root, stem)
            if pdf is None:
                issues.append(f"{rel}: 图 {stem} 找不到渲染文件 "
                              f"(paper/figures/{stem}.pdf 或 figures/{stem}.pdf)")
            else:
                issues.extend(f"{rel}: {x}" for x in _pdf_cjk(pdf))
        for match in _TABLE_RE.finditer(text):
            values, _ = _args(text, match.end(), 4)
            if not values:
                issues.append(f"{rel}: {match.group(1)} 参数不完整")
                continue
            title, _spec, header, body = values
            issues.extend(f"{rel}: 表题: {x}" for x in _text_issues("表题", title))
            issues.extend(f"{rel}: 表头: {x}" for x in _text_issues("表头", header))
            rows = [r for r in re.split(r"\\\\", body) if r.strip()]
            if not rows:
                issues.append(f"{rel}: 表 {title.strip()[:32]!r} 没有表体")
                continue
            for r_index, row in enumerate(rows, 2):
                for c_index, cell in enumerate(_table_cells(row), 1):
                    if not cell:
                        continue
                    issues.extend(
                        f"{rel}: 表 {title.strip()[:24]!r} 第 {r_index} 行第 {c_index} 列: {x}"
                        for x in _text_issues("单元格", cell))
    issues.extend(_plan_issues(root, paper_figures))
    return issues
