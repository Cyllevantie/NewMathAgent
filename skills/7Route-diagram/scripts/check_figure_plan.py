# -*- coding: utf-8 -*-
"""Validate ``reports/FIGURE_PLAN.md`` against figures and the paper.

The plan is the contract between ⑦ (what exists), ⑨ (where it goes) and ⑭
(what may be moved to the appendix).  Without a machine check the three stages
can each hold a different belief: ⑦ renders eight figures, ⑨ inserts seven,
⑭ moves the roadmap to the appendix to save a page -- and every gate is green.

Checks
------
* Every included ``figures/manifest.json`` figure has a row; every
  ``figures/spec/*.json`` spec has a row (standalone or absorbed).
* ``placement`` is ``body`` / ``appendix``; ``body_must`` is ``true`` / ``false``.
* Roadmap, every ``figure_map`` main figure (and legacy ``*_plate``), and
  schematic/geometry figures are forced ``body_must=true`` and may not be
  placed in the appendix.
* An absorbed spec has ``absorbed_by=<rendered figure>``; a rendered figure
  cannot be absorbed; no self/cycle.
* Size matches the figure meta (rendered figures only).
* When the paper exists: every ``body_must`` figure appears in
  ``paper/sections`` and **not** in ``paper_appendix``.  A non-must figure may
  appear in either PDF (``placement`` is a recommendation, not a hard
  constraint), but not both; absorbed specs are not inserted as standalone
  figures; every inserted figure is in the plan.
* At ``write``: every appendix figure in ``WRITING_PLAN.md`` must declare its
  ``正文承载`` (body sentence/figure/table, or detail supplement); a limiting
  claim (不能把/不能当作/不足/方向相反/…) must cite a **verbatim** body sentence, so the
  conclusion cannot exist only in the appendix.

CLI
---
``python skills/7Route-diagram/scripts/check_figure_plan.py --root . \\
    --stage drawio|write|format|verify [--json]``

``drawio`` always allows a not-yet-written paper; ``write`` allows it only when
``paper/sections`` is absent (placement is then a warning).  Once the paper
exists, ``write`` / ``format`` / ``verify`` fail on placement mismatches.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PLAN_REL = "reports/FIGURE_PLAN.md"
WRITING_PLAN_REL = "reports/WRITING_PLAN.md"
# ⑨ 的图面预算表：附录图必须写“正文承载”，把“这张图的结论在正文哪里”留痕。
WRITING_COLUMNS = {
    "图 id": "id", "图id": "id", "id": "id",
    "正文/附录": "placement", "正文／附录": "placement",
    "放置": "placement", "placement": "placement",
    "正文承载": "carrier", "承载": "carrier", "body_carrier": "carrier",
    "备注": "note",
}
LIMITING_MARKERS = (
    # 不收泛化的“不能”（如“预测值不能超过 6”是方法约束，不是限制性结论）；
    # 只收明确的“不能把/不能当作/不能宣称…”这类结论性措辞。
    "不能把", "不能当作", "不能作为", "不能宣称", "不能据此", "不能作",
    "不足", "方向相反", "未达", "失效", "不可识别", "不成立",
    "负结果", "代价", "偏离", "未通过", "失败",
)
COLUMNS = ("id", "类型", "claim", "放置", "章节", "尺寸", "body_must",
           "absorbed_by", "备注")
COLUMN_ALIASES = {
    "id": "id", "编号": "id",
    "类型": "类型", "type": "类型",
    "claim": "claim", "主张": "claim",
    "放置": "放置", "placement": "放置",
    "章节": "章节", "section": "章节",
    "尺寸": "尺寸", "size": "尺寸",
    "body_must": "body_must", "正文必插": "body_must",
    "absorbed_by": "absorbed_by", "被吸收于": "absorbed_by",
    "备注": "备注", "notes": "备注", "note": "备注",
}
KINDS = {"main", "plate", "support", "roadmap", "schematic", "data"}
_MAIN_IDS: set[str] = set()
# ⑯ 的 headless 截图由 `lib/web/appendix_demo_figure.py` 直接插进附录，
# 不在根 `figures/manifest.json`（它是附录工程专有件），也不进 ⑦ 的图计划。
SPECIAL_APPENDIX_IDS = {"demo_shot"}
SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[×xX*]\s*(\d+(?:\.\d+)?)")
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _figure_map(root: Path) -> dict:
    """`reports/figure_map.json`, else the first sorted `reports/*/figure_map.json`."""
    direct = root / "reports" / "figure_map.json"
    if direct.is_file():
        return _load(direct, {}) or {}
    reports = root / "reports"
    if reports.is_dir():
        for path in sorted(reports.glob("*/figure_map.json")):
            data = _load(path, {})
            if data:
                return data
    return {}


def _load_check_mix(root: Path):
    """Load the shared duplicate detector; absent in a bare paper workspace."""
    for base in (Path(root), PROJECT_ROOT):
        path = (base / "skills" / "research-figures" / "data-figures" / "scripts"
                / "check_figure_mix.py")
        if not path.is_file():
            continue
        try:
            spec = importlib.util.spec_from_file_location(
                "fma_check_figure_mix_for_plan", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        except Exception:                # noqa: BLE001 - plan check still runs
            continue
    return None


def _full_duplicate_ids(root: Path) -> set[str] | None:
    """None means the detector is unavailable, not 'no duplicates'."""
    mix = _load_check_mix(root)
    if mix is None:
        return None
    try:
        return set(mix.duplicate_ids(root))
    except Exception:                    # noqa: BLE001 - fail open only here
        return None


def _is_forced_must(fid: str) -> bool:
    """Roadmap / figure_map main / schematic ids that may never be optional."""
    return (fid == "fig_roadmap" or fid in _MAIN_IDS or fid.endswith("_plate")
            or fid.startswith(("fig_geometry", "fig_flow", "fig_model",
                               "fig_pipeline", "fig_index", "fig_decision"))
            or fid.endswith("_material"))


def _split_row(line: str) -> list[str]:
    """Split a Markdown table row on unescaped ``|``; unescape ``\\|``."""
    cells: list[str] = []
    buf: list[str] = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "\\" and i + 1 < len(line):
            # Keep LaTeX backslashes (e.g. ``\alpha``) intact.
            buf.append(ch)
            i += 1
            continue
        if ch == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return cells


def _is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(set(c.replace(" ", "")) <= {"-", ":"} and c.strip()
                              for c in cells)


def parse_plan(text: str) -> tuple[list[dict], list[str]]:
    """Return (rows, issues).  Rows carry original line numbers."""
    rows: list[dict] = []
    issues: list[str] = []
    header: list[str] | None = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if header is None:
            mapped = [COLUMN_ALIASES.get(c.strip().strip("`").lower(), "")
                      for c in cells]
            if "id" in mapped and "body_must" in mapped:
                header = mapped
                missing = [c for c in COLUMNS if c not in header]
                if missing:
                    issues.append(f"表头缺列：{'、'.join(missing)}")
            continue
        if _is_separator(cells):
            continue
        if len(cells) != len(header):
            issues.append(f"第 {lineno} 行有 {len(cells)} 列，表头是 {len(header)} 列"
                          "（claim 里的 | 要写成 \\|）")
            continue
        row = {name: value for name, value in zip(header, cells)}
        row["_line"] = lineno
        rows.append(row)
    if header is None:
        issues.append("没有找到图计划表头（需要 | id | 类型 | claim | 放置 | 章节 | 尺寸 | "
                      "body_must | absorbed_by | 备注 |）")
    return rows, issues


def parse_writing_plan(text: str) -> tuple[list[dict], list[str]]:
    """Parse ⑨'s figure-budget table; requires the ``正文承载`` column."""
    rows: list[dict] = []
    issues: list[str] = []
    header: list[str] | None = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if header is None:
            mapped = [WRITING_COLUMNS.get(c.strip().strip("`").lower(), "")
                      for c in cells]
            if "id" in mapped and "placement" in mapped:
                header = mapped
                if "carrier" not in header:
                    issues.append(
                        f"{WRITING_PLAN_REL} 的图面预算表缺 `正文承载` 列："
                        "附录图要写正文句/正文图/正文表/细节补充，不能只写“附录”。")
            continue
        if _is_separator(cells):
            continue
        if len(cells) != len(header):
            issues.append(f"{WRITING_PLAN_REL} 第 {lineno} 行有 {len(cells)} 列，"
                          f"表头是 {len(header)} 列")
            continue
        row = {name: value for name, value in zip(header, cells)}
        row["_line"] = lineno
        rows.append(row)
    if header is None:
        issues.append(f"没有找到 {WRITING_PLAN_REL} 的图面预算表头"
                      "（需要 | 图 id | 正文/附录 | 章节 | 尺寸 | 图面 mm² | 正文承载 | 备注 |）")
    return rows, issues


def _norm_text(text: str) -> str:
    """Whitespace-insensitive comparison; keep LaTeX/标点原样。"""
    return re.sub(r"\s+", "", text)


def _body_text(root: Path) -> str:
    texts = []
    for path in sorted((root / "paper" / "sections").glob("*.tex")):
        texts.append(_strip_comments(path.read_text(encoding="utf-8", errors="replace")))
    return _norm_text(" ".join(texts))


def _writing_plan_carrier_issues(root: Path, by_id: dict[str, dict],
                                 body_ids: set[str], app_ids: set[str]) -> list[str]:
    """⑨'s appendix figures must declare where their conclusion lives in body.

    Only **appendix** figures need the declaration. Ordinary detail figures may
    say `细节补充：<section>`; a limiting/negative claim (`不能把/不能当作/不足/方向相反/…`)
    must cite a verbatim body sentence (`正文句：<section>｜<quote>`), otherwise
    the conclusion exists only in the appendix and the body reader cannot see it.
    """
    path = root / WRITING_PLAN_REL
    if not path.is_file():
        return [f"缺 `{WRITING_PLAN_REL}`：⑨ 必须先写图面预算（含 `正文承载` 列）"]
    rows, issues = parse_writing_plan(path.read_text(encoding="utf-8", errors="replace"))
    if issues:
        return issues
    body_text = _body_text(root)
    row_ids = {str(row.get("id") or "").strip().strip("`") for row in rows}
    # 以**论文实际附录**为准，不信 WRITING_PLAN 里手写的“正文/附录”标签：
    #   标签写错时不能成为绕过承载检查的后门。
    for fid in sorted((set(app_ids) & set(by_id))
                      - set(SPECIAL_APPENDIX_IDS) - row_ids):
        issues.append(f"{fid}: 出现在附录，但 {WRITING_PLAN_REL} 的图面预算表没有这一行")
    for row in rows:
        fid = str(row.get("id") or "").strip().strip("`")
        if not fid:
            issues.append(f"{WRITING_PLAN_REL} 第 {row['_line']} 行图 id 为空")
            continue
        if fid not in app_ids:
            continue
        plan = by_id.get(fid)
        if plan is None:
            issues.append(f"{fid}: WRITING_PLAN 里出现，但 {PLAN_REL} 没有这一行")
            continue
        if str(plan.get("body_must") or "").strip().lower() == "true":
            continue                         # 已由 body_must 规则拦截
        if str(plan.get("absorbed_by") or "").strip().strip("`") not in ("", "—", "-"):
            continue                         # 被吸收的 spec 不该单独排图
        carrier = str(row.get("carrier") or "").strip()
        if not carrier:
            issues.append(f"{fid}: 附录图缺 `正文承载` —— 写 `正文句：<章节>｜<正文原句>`、"
                          "`正文图：<正文图 id>`、`正文表：<表号>` 或 `细节补充：<章节>`")
            continue
        claim = str(plan.get("claim") or "")
        limiting = any(marker in claim for marker in LIMITING_MARKERS)
        prefix, _, payload = carrier.partition("：")
        if not _:
            prefix, _, payload = carrier.partition(":")
        prefix = prefix.strip()
        payload = payload.strip()
        if prefix not in {"正文句", "正文图", "正文表", "细节补充"}:
            issues.append(f"{fid}: `正文承载` 格式非法（{carrier!r}）——"
                          "用 正文句/正文图/正文表/细节补充 开头")
            continue
        if prefix == "细节补充":
            if limiting:
                issues.append(
                    f"{fid}: 这张图的 claim 含限制性结论（{'/'.join(m for m in LIMITING_MARKERS if m in claim)}），"
                    "不能只写 `细节补充`；必须在正文补一句结论，并写成 "
                    "`正文句：<章节>｜<正文原句>`")
            elif not payload:
                issues.append(f"{fid}: `细节补充` 没有写正文哪一节已有主结论")
            continue
        if prefix == "正文图":
            target = payload.strip().strip("`")
            target_row = by_id.get(target) or {}
            if not target:
                issues.append(f"{fid}: `正文图` 没有写目标图 id")
            elif str(target_row.get("放置") or "").strip().lower() != "body":
                issues.append(f"{fid}: `正文图：{target}` 不是正文图（计划放置不是 body）")
            elif target not in body_ids:
                issues.append(f"{fid}: `正文图：{target}` 没有真正插入正文")
            continue
        if prefix == "正文表":
            if not payload:
                issues.append(f"{fid}: `正文表` 没有写表号/章节")
            continue
        # 正文句：<位置>｜<逐字原句>
        loc, sep, quote = payload.partition("｜")
        if not sep:
            loc, sep, quote = payload.partition("|")
        loc, quote = loc.strip(), quote.strip()
        if not sep or not loc or len(quote) < 8:
            issues.append(f"{fid}: `正文句` 要写成 `正文句：<章节>｜<正文原句>`，"
                          "原句至少 8 字；不要只写“见正文”")
            continue
        if _norm_text(quote) not in body_text:
            issues.append(
                f"{fid}: `正文句` 的引文在 paper/sections 中找不到：{quote[:50]!r}。"
                "要么把该结论写进正文（逐字引它），要么把图改放正文；"
                "不能只在附录写结论。")
    return issues


def _strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        buf = []
        i = 0
        while i < len(line):
            if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
                break
            buf.append(line[i])
            i += 1
        out.append("".join(buf))
    return "\n".join(out)


def _brace_groups(text: str, start: int) -> list[tuple[str, str]]:
    """Read consecutive ``[...]`` / ``{...}`` arguments starting at ``start``.

    Return ``(open_char, value)``: an optional ``[width]`` and a mandatory
    ``{file}`` must not be confused.  The old string-only version made
    ``\\appfigure[0.92\\textwidth]{fig}{caption}`` read the width as the file.
    """
    groups: list[tuple[str, str]] = []
    i = start
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text) or text[i] not in "[{":
            break
        open_ch = text[i]
        close_ch = "]" if open_ch == "[" else "}"
        depth = 0
        j = i
        while j < len(text):
            # `\{`/`\}` are literal braces in a LaTeX caption (e.g.
            # `$\left\{x \mid ... \right.$`), not argument delimiters.
            if text[j] == "\\" and j + 1 < len(text):
                j += 2
                continue
            if text[j] == open_ch:
                depth += 1
            elif text[j] == close_ch:
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if j >= len(text):
            break
        groups.append((open_ch, text[i + 1:j]))
        i = j + 1
    return groups


_FIG_MACRO = re.compile(r"\\(paperfigurepairw|paperfigurestack|paperfigurepair|paperfigurehere|paperfigure)\b")
_APP_MACRO = re.compile(r"\\appfigure\b")


def _figure_ids_from_tex(text: str) -> set[str]:
    text = _strip_comments(text)
    out: set[str] = set()
    for m in _FIG_MACRO.finditer(text):
        groups = _brace_groups(text, m.end())
        braces = [value for kind, value in groups if kind == "{"]
        macro = m.group(1)
        if macro in ("paperfigure", "paperfigurehere") and len(braces) >= 3:
            # `[width]` is optional; the first {..} is always the file.
            files = [braces[0]]
        elif macro in ("paperfigurepair", "paperfigurestack") and len(braces) >= 6:
            files = [braces[0], braces[3]]
        elif macro == "paperfigurepairw" and len(braces) >= 8:
            # {left width}{left file}{left caption}{left label}...
            files = [braces[1], braces[5]]
        else:
            continue
        for value in files:
            name = Path(value.strip()).name
            out.add(Path(name).stem)
    return out


def _appendix_ids(root: Path) -> set[str]:
    out: set[str] = set()
    base = root / "paper_appendix"
    if not base.is_dir():
        return out
    for path in sorted(base.rglob("*.tex")):
        text = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        for m in _APP_MACRO.finditer(text):
            groups = _brace_groups(text, m.end())
            braces = [value for kind, value in groups if kind == "{"]
            if braces:
                # \appfigure[width]{file}{caption}; [width] must be skipped.
                out.add(Path(Path(braces[0].strip()).name).stem)
    return out


def _body_ids(root: Path) -> set[str]:
    out: set[str] = set()
    base = root / "paper" / "sections"
    if not base.is_dir():
        return out
    for path in sorted(base.glob("*.tex")):
        out |= _figure_ids_from_tex(path.read_text(encoding="utf-8", errors="replace"))
    return out


def _size_of(root: Path, fid: str, entry: dict) -> tuple[float | None, float | None]:
    meta = _load(root / "figures" / f"{fid}.meta.json", {}) or {}
    w = h = None
    try:
        w = float(meta["width_mm"])
    except (KeyError, TypeError, ValueError):
        pass
    try:
        h = float(meta["height_mm"])
    except (KeyError, TypeError, ValueError):
        pass
    if w is None:
        try:
            w = float(entry.get("width_mm"))
        except (TypeError, ValueError):
            pass
    if h is None:
        try:
            h = float(entry.get("height_mm"))
        except (TypeError, ValueError):
            pass
    return w, h


def _geometry_checks(root: Path) -> tuple[list[str], list[str]]:
    """Run geometry applicability checks even when either report is absent."""
    try:
        import check_geometry_decisions as geometry_decisions
        result = geometry_decisions.check(root)
        issues = [f"几何决策：{item['message']}（{item['where']}）"
                  for item in result.get("issues") or []]
        warnings = [f"几何决策：{item['message']}（{item['where']}）"
                    for item in result.get("advisories") or []]
        return issues, warnings
    except Exception as exc:  # noqa: BLE001 - missing coverage is not a pass
        return [f"几何决策检查失败：{type(exc).__name__}: {exc}"], []


def _mechanism_checks(root: Path) -> tuple[list[str], list[str]]:
    """Run ⑦'s mechanism-decision chain alongside the geometry view table.

    The geometry checker owns the human-readable table; this one owns the
    single machine-readable decision table and its coverage of ②/④ facts.
    """
    try:
        import check_mechanism_decisions as mechanism_decisions
        result = mechanism_decisions.check(root, "drawio")
        issues = [f"机理决策：{item['message']}（{item['where']}）"
                  for item in result.get("issues") or []]
        warnings = [f"机理决策：{item['message']}（{item['where']}）"
                    for item in result.get("advisories") or []]
        return issues, warnings
    except Exception as exc:  # noqa: BLE001 - missing coverage is not a pass
        return [f"机理决策检查失败：{type(exc).__name__}: {exc}"], []


def check(root: Path, stage: str = "drawio") -> dict:
    root = root.resolve()
    _MAIN_IDS.clear()
    figure_map = _figure_map(root)
    for item in (figure_map.get("figures") or []) if isinstance(figure_map, dict) else []:
        if isinstance(item, dict) and str(item.get("figure_level") or "main") == "main":
            fid = str(item.get("figure_id") or "").strip()
            if fid:
                _MAIN_IDS.add(fid)
    issues, warnings = _geometry_checks(root)
    mechanism_issues, mechanism_warnings = _mechanism_checks(root)
    issues.extend(mechanism_issues)
    warnings.extend(mechanism_warnings)
    plan_path = root / PLAN_REL
    if not plan_path.is_file():
        issues.append(f"缺 {PLAN_REL} —— ⑦ 必须用 "
                      "`python skills/7Route-diagram/scripts/"
                      "build_figure_plan.py --root . --write` 生成并定稿")
        return {"status": "FAIL", "issues": issues, "warnings": warnings, "rows": 0}

    text = plan_path.read_text(encoding="utf-8-sig", errors="replace")
    rows, parse_issues = parse_plan(text)
    issues.extend(parse_issues)
    if not rows:
        issues.append(f"{PLAN_REL} 没有数据行")
        return {"status": "FAIL", "issues": issues, "warnings": warnings, "rows": 0}

    plan_ids = {str(row.get("id") or "").strip().strip("`") for row in rows}
    missing_main = sorted(fid for fid in _MAIN_IDS if fid not in plan_ids)
    if missing_main:
        issues.append("figure_map 的 main 图没有 FIGURE_PLAN 行："
                      + "、".join(missing_main))

    manifest_path = root / "figures" / "manifest.json"
    if not manifest_path.is_file():
        issues.append("缺 figures/manifest.json —— ⑦ 必须先登记成品图")
    manifest = _load(manifest_path, None)
    if manifest is None:
        if manifest_path.is_file():
            issues.append("figures/manifest.json 不可读")
        manifest = {}
    elif not isinstance(manifest, dict):
        issues.append("figures/manifest.json 不是对象")
        manifest = {}
    figures = manifest.get("figures") or {}
    if not isinstance(figures, dict):
        issues.append("figures/manifest.json 的 figures 不是对象")
        figures = {}
    included: dict[str, dict] = {}
    for fid, entry in figures.items():
        if not isinstance(entry, dict):
            issues.append(f"{fid}: manifest 条目不是对象")
            continue
        if bool(entry.get("included", True)):
            included[fid] = entry
    composite_plan = _load(root / "figures" / "composite_plan.json", {}) or {}
    if not isinstance(composite_plan, dict):
        issues.append("figures/composite_plan.json 不是对象")
        composite_plan = {}
    composites_raw = composite_plan.get("composites") or []
    if not isinstance(composites_raw, list):
        issues.append("figures/composite_plan.json 的 composites 不是数组")
        composites_raw = []
    composite_ids = {str(c.get("id")) for c in composites_raw
                     if isinstance(c, dict) and c.get("id")}
    absorbed_raw = composite_plan.get("absorbed_bundles") or {}
    if not isinstance(absorbed_raw, dict):
        issues.append("figures/composite_plan.json 的 absorbed_bundles 不是对象")
        absorbed_raw = {}
    composite_absorbed = {str(k): str(v) for k, v in absorbed_raw.items()}
    for fig in (figure_map.get("figures") or []) if isinstance(figure_map, dict) else []:
        if not isinstance(fig, dict):
            continue
        owner = str(fig.get("figure_id") or "").strip()
        for bundle in fig.get("absorbed_bundles") or []:
            if owner and str(bundle).strip():
                composite_absorbed.setdefault(str(bundle), owner)
    specs = {}
    for path in sorted((root / "figures" / "spec").glob("*.json")):
        spec = _load(path, None)
        fid = str(spec.get("figure_id") or path.stem) if isinstance(spec, dict) else path.stem
        if not isinstance(spec, dict):
            issues.append(f"{fid}: spec 不是对象（应为 JSON object）")
            specs[fid] = {}
            continue
        specs[fid] = spec
    full_dupes = _full_duplicate_ids(root)

    by_id: dict[str, dict] = {}
    for row in rows:
        fid = str(row.get("id") or "").strip().strip("`")
        row["id"] = fid
        if not fid:
            issues.append(f"第 {row['_line']} 行 id 为空")
            continue
        if fid in by_id:
            issues.append(f"{fid}: 在计划里出现了两次（第 {by_id[fid]['_line']} / "
                          f"{row['_line']} 行）")
        by_id[fid] = row

    for fid in sorted(set(included) - set(by_id)):
        issues.append(f"{fid}: 已登记在 figures/manifest.json，但 {PLAN_REL} 没有它的行")
    for fid in sorted(set(specs) - set(by_id)):
        issues.append(f"{fid}: 有 spec，但 {PLAN_REL} 没有它的行（独立图或 absorbed_by）")
    for fid in sorted(set(by_id) - set(figures) - set(specs)):
        issues.append(f"{fid}: 计划里有，但 manifest/spec 都找不到")

    forced_all = {fid for fid in figures if _is_forced_must(str(fid))}
    excluded = {fid for fid, entry in figures.items()
                if isinstance(entry, dict) and not bool(entry.get("included", True))}
    for fid in sorted(forced_all & excluded):
        issues.append(f"{fid}: body_must 图（主图/路线图/示意图）不能 included=false —— "
                      f"必须出现在正文")
    for fid in sorted(set(specs) & excluded):
        issues.append(f"{fid}: 有 spec 的图不能 included=false —— 渲染并登记"
                      f"（正文/附录可选），或由 ④ 删除 spec/bundle")

    body_must_ids: list[str] = []
    absorbed_ids: list[str] = []
    for fid, row in by_id.items():
        kind = str(row.get("类型") or "").strip().lower()
        placement = str(row.get("放置") or "").strip().lower()
        must_raw = str(row.get("body_must") or "").strip().lower()
        absorbed = str(row.get("absorbed_by") or "").strip().strip("`")
        claim = str(row.get("claim") or "").strip()
        section = str(row.get("章节") or "").strip()
        note = str(row.get("备注") or "").strip()
        size = str(row.get("尺寸") or "").strip()

        if kind not in KINDS:
            issues.append(f"{fid}: 类型 `{kind}` 非法（用 {'/'.join(sorted(KINDS))}）")
        if placement not in ("body", "appendix"):
            issues.append(f"{fid}: 放置 `{placement}` 非法（body/appendix）")
        if must_raw not in ("true", "false"):
            issues.append(f"{fid}: body_must 必须是 true/false，当前 `{must_raw}`")
        must = must_raw == "true"
        if not claim or claim == "—":
            issues.append(f"{fid}: claim 不能为空")
        if not section or section == "—":
            issues.append(f"{fid}: 章节不能为空")
        if not note:
            issues.append(f"{fid}: 备注不能为空（写清为什么在正文/附录/被吸收）")

        forced = (_is_forced_must(fid)
                  or kind in ("roadmap", "main", "plate", "schematic"))

        if forced:
            if not must:
                issues.append(f"{fid}: 路线图/主图/示意图必须 body_must=true")
            if placement != "body":
                issues.append(f"{fid}: body_must 图必须放正文，不能放附录")

        if must:
            body_must_ids.append(fid)
            if placement != "body":
                issues.append(f"{fid}: body_must=true 但放置是 `{placement}`")

        if fid in included:
            if absorbed not in ("", "—", "-"):
                issues.append(f"{fid}: 已渲染的图不能再写 absorbed_by=`{absorbed}`")
            entry = included[fid]
            if "artifacts" in entry:
                artifacts = [str(x) for x in (entry.get("artifacts") or [])]
                if not artifacts:
                    issues.append(f"{fid}: manifest artifacts 为空 —— 没有成品图，"
                                  f"不能算已渲染")
                else:
                    missing = [x for x in artifacts if not (root / x).is_file()]
                    if missing:
                        issues.append(f"{fid}: manifest 登记的产物不存在："
                                      f"{'、'.join(missing[:3])}")
            else:
                issues.append(f"{fid}: manifest 未写 artifacts —— 没有成品图，"
                              f"不能算已渲染")
            w, h = _size_of(root, fid, included[fid])
            m = SIZE_RE.search(size)
            if not m:
                issues.append(f"{fid}: 尺寸要写成 `W×H`（如 160×108），当前 `{size}`")
            elif w is None:
                issues.append(f"{fid}: 缺 width_mm/meta 宽度，无法核对计划尺寸")
            elif h is None:
                issues.append(f"{fid}: 缺 height_mm/meta 高度，无法核对计划高度")
            elif abs(float(m.group(1)) - w) > 0.6:
                issues.append(f"{fid}: 计划宽 {m.group(1)} 与 meta {w:g} 不一致")
            elif abs(float(m.group(2)) - h) > 0.6:
                issues.append(f"{fid}: 计划高 {m.group(2)} 与 meta {h:g} 不一致")
        else:
            # spec-only row: absorbed by a figure_map main figure (every panel
            # covered) or by a registered composite that reads this bundle
            # (the composite is the
            # figure; the bundle keeps only its spec/lock).
            spec = specs.get(fid) or {}
            bundle = ""
            try:
                data = spec.get("data") or {}
                if isinstance(data, list):
                    data = data[0] if data else {}
                bundle = Path(str((data or {}).get("path") or "")).stem
            except (AttributeError, IndexError, TypeError):
                bundle = ""
            # absorbed_bundles is keyed by bundle id; the spec may use a
            # different figure id and point at that bundle through data.path.
            by_composite = (
                (composite_absorbed.get(fid) == absorbed
                 or composite_absorbed.get(bundle) == absorbed)
                and absorbed in composite_ids)
            # ``composite_plan.json`` / figure_map is the absorption record:
            # every bundle it lists has its claim carried elsewhere, even when
            # the AST duplicate detector only sees a partial field overlap.
            declared = fid in composite_absorbed or bundle in composite_absorbed
            is_full = (declared or by_composite or full_dupes is None
                       or fid in full_dupes)
            if is_full:
                absorbed_ids.append(fid)
            else:
                issues.append(
                    f"{fid}: spec 还有未被主图/合成图覆盖的 panel，不能整张写 "
                    f"absorbed_by —— 先渲染保留的 panel，或交 ④ 拆分 spec")
            if absorbed in ("", "—", "-"):
                if is_full:
                    issues.append(f"{fid}: 没有单独出图，必须写 absorbed_by=<主图或合成图>")
            elif absorbed == fid:
                issues.append(f"{fid}: absorbed_by 不能指向自己")
            elif absorbed not in included:
                issues.append(f"{fid}: absorbed_by=`{absorbed}` 不在已登记图里")
            else:
                owner = by_id.get(absorbed) or {}
                owner_kind = str(owner.get("类型") or "").strip().lower()
                if owner_kind not in ("main", "plate") and not by_composite:
                    issues.append(f"{fid}: absorbed_by 必须指向主图或已登记的合成图，"
                                  f"当前 `{absorbed}` 类型是 `{owner_kind or '?'}`")
                owner_abs = str(owner.get("absorbed_by") or "").strip().strip("`")
                if owner_abs not in ("", "—", "-"):
                    issues.append(f"{fid}: absorbed_by 链式指向 `{absorbed}`，"
                                  "承载者本身又被吸收；只允许一层")
            if must:
                issues.append(f"{fid}: 被吸收的 spec 不是独立图，body_must 必须 false")
            if size not in ("", "—", "-"):
                warnings.append(f"{fid}: 被吸收的 spec 尺寸写 `—` 即可（当前 `{size}`）")

    # paper placement (only when the paper has been written)
    body_ids = _body_ids(root)
    app_ids = _appendix_ids(root)
    paper_exists = (root / "paper" / "sections").is_dir()
    # `write` 只有在**正文还未生成**时才允许把放置当 warning；⑨ 写完正文再跑时，
    # `body_must` 缺失/计划外插图就是硬错误（SKILL 明写 body_must 不能缺）。
    strict = stage in ("format", "verify") or (stage == "write" and paper_exists)
    if not paper_exists:
        if strict:
            issues.append("找不到 paper/sections/ —— 无法核对正文/附录放置")
        else:
            warnings.append("正文尚未生成；本次只核对计划与 manifest/spec 的一致性")
    else:
        for fid, row in by_id.items():
            absorbed = str(row.get("absorbed_by") or "").strip().strip("`")
            placement = str(row.get("放置") or "").strip().lower()
            must = str(row.get("body_must") or "").strip().lower() == "true"
            if absorbed not in ("", "—", "-"):
                if fid in body_ids or fid in app_ids:
                    issues.append(f"{fid}: 已由 {absorbed} 承载，却仍以独立图出现在论文里")
                continue
            in_body = fid in body_ids
            in_app = fid in app_ids
            if must:
                # The only hard placement rule: body_must must be in the body,
                # never in the appendix.
                if in_app:
                    issues.append(f"{fid}: body_must 图出现在附录 —— 必须放回正文")
                if not in_body:
                    msg = f"{fid}: body_must 图没有插入正文"
                    (issues if strict else warnings).append(msg)
            else:
                # `placement` is only the default; optional figures may be in
                # either PDF.  They may not be duplicated across both, and a
                # planned figure should appear somewhere.
                if in_body and in_app:
                    issues.append(f"{fid}: 同一张图同时出现在正文和附录（重复）")
                if not in_body and not in_app:
                    msg = f"{fid}: 计划里有这张图，但正文和附录都没插入"
                    (issues if strict else warnings).append(msg)
        for fid in sorted((body_ids | (app_ids - SPECIAL_APPENDIX_IDS)) - set(by_id)):
            msg = f"{fid}: 论文里出现了计划外的图（先在 {PLAN_REL} 登记）"
            (issues if strict else warnings).append(msg)

    # ⑨ 专用：附录图的“正文承载”必须留痕；限制性结论必须有正文原句。
    # 只在 write 阶段跑：format/verify 可能面对旧工作区（没有 WRITING_PLAN 的新列），
    #   不让这条写作期规则去拦版式/终验。
    if stage == "write" and paper_exists:
        issues += _writing_plan_carrier_issues(root, by_id, body_ids, app_ids)

    area = 0.0
    for fid in included:
        w, h = _size_of(root, fid, included[fid])
        if w is not None and h is not None:
            area += w * h

    return {
        "status": "FAIL" if issues else "PASS",
        "issues": issues,
        "warnings": warnings,
        "rows": len(rows),
        "body_must": sorted(body_must_ids),
        "absorbed": sorted(absorbed_ids),
        "body_figures": sorted(body_ids),
        "appendix_figures": sorted(app_ids),
        "area_mm2": round(area, 1),
        "area_pages": round(area / (163.2 * 259.3), 2),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate reports/FIGURE_PLAN.md")
    ap.add_argument("--root", default=".")
    ap.add_argument("--stage", default="drawio",
                    choices=("drawio", "write", "format", "verify"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = check(Path(args.root), args.stage)
    except Exception as exc:            # noqa: BLE001 - a crash must stay a FAIL
        result = {"status": "FAIL",
                  "issues": [f"check_figure_plan 运行失败："
                             f"{type(exc).__name__}: {exc}"],
                  "warnings": [], "rows": 0}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"图计划检查：{result['status']}")
        for issue in result.get("issues") or []:
            print(f"  FAIL {issue}")
        for warning in result.get("warnings") or []:
            print(f"  WARN {warning}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
