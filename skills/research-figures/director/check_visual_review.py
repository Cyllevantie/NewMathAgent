# -*- coding: utf-8 -*-
"""Check the AI's ``reports/VISUAL_REVIEW.md`` covers every figure.

Hard: the file exists and each figure has its own section with prose (no
``_待填_`` / TODO placeholders); in a claim-first workspace the ``## 家族覆盖``
table must list every atlas family and give a filled reason.  Soft: repeated
layouts should mention ``layout_exception`` / ``why_repeated``.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PLACEHOLDER = re.compile(r"_待填_|\bTODO\b|\bTBD\b", re.IGNORECASE)
PANEL_ENTRY = re.compile(r"([A-Za-z][A-Za-z0-9_]*)=[^/；;\s]+/(D\d+|custom:[A-Za-z0-9_:]+)")
FAMILY_HEADING = re.compile(r"^#{2,4}\s*家族覆盖")
TYPE_HEADING = re.compile(r"^#{2,4}\s*claim 类型覆盖")
DESIGN_HEADING = re.compile(r"^#{2,4}\s*设计检查")
OUTSIDE_HEADING = re.compile(r"^#{2,4}\s*框外警告")
FAMILY_ORDER = ("line", "distribution", "category", "matrix",
                "field3d", "circular", "mechanism")
REASON_MIN_CHARS = 6
TAXONOMY = Path(__file__).resolve().parent.parent / "atlas" / "taxonomy.json"


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _sections(text: str) -> dict[str, str]:
    """Map figure id -> section body for ``## F1`` / ``### F1`` headings.

    Any other heading (``## 家族覆盖``, ``## 全篇目检``, a prose heading) ends
    the current figure section.  Without this, text appended after the last
    figure leaks into that figure's body and can hide an empty section.
    """
    out: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        m = re.match(r"^#{2,4}\s+([A-Za-z0-9_.-]+)\s*$", stripped)
        if m:
            if current:
                out[current] = "\n".join(buf).strip()
            current = m.group(1)
            buf = []
        elif re.match(r"^#{1,4}\s+\S", stripped):
            if current:
                out[current] = "\n".join(buf).strip()
            current = None
            buf = []
        elif current:
            buf.append(line)
    if current:
        out[current] = "\n".join(buf).strip()
    return out


def _panel_atlas(body: str) -> dict[str, str]:
    """Read ``- 面板：a=hero/D02；b=...`` into {panel_id: atlas}."""
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("- 面板：") or stripped.startswith("面板："):
            return {m.group(1): m.group(2)
                    for m in PANEL_ENTRY.finditer(line)}
    return {}


def _families() -> tuple[str, ...]:
    """Taxonomy family order, with a fixed fallback for old installs."""
    try:
        data = _load(TAXONOMY)
        order = tuple(str(x) for x in (data.get("family_order") or []))
        if order:
            return order
    except (OSError, ValueError, TypeError):
        pass
    return FAMILY_ORDER


def _family_section(text: str) -> str:
    """Body of ``## 家族覆盖`` (accepts ``## 家族覆盖（v3）`` too)."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if FAMILY_HEADING.match(line.strip()):
            start = index + 1
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        if re.match(r"^#{1,4}\s+\S", line.strip()):
            break
        body.append(line)
    return "\n".join(body).strip()


def _type_section(text: str) -> str:
    """Body of ``## claim 类型覆盖``."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if TYPE_HEADING.match(line.strip()):
            start = index + 1
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        if re.match(r"^#{1,4}\s+\S", line.strip()):
            break
        body.append(line)
    return "\n".join(body).strip()


def _design_section(text: str) -> str:
    """Body of ``## 设计检查``."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if DESIGN_HEADING.match(line.strip()):
            start = index + 1
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        if re.match(r"^#{1,4}\s+\S", line.strip()):
            break
        body.append(line)
    return "\n".join(body).strip()


def _warning_records(warnings_doc) -> list[dict]:
    """Accept the dict ledger and the bare-list form a ⑦ script may write."""
    if isinstance(warnings_doc, list):
        return [row for row in warnings_doc if isinstance(row, dict)]
    if isinstance(warnings_doc, dict):
        return [row for row in (warnings_doc.get("warnings") or [])
                if isinstance(row, dict)]
    return []


def _outside_section(text: str) -> str:
    """Body of ``## 框外警告``."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if OUTSIDE_HEADING.match(line.strip()):
            start = index + 1
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        if re.match(r"^#{1,4}\s+\S", line.strip()):
            break
        body.append(line)
    return "\n".join(body).strip()


def _table_cells(line: str) -> list[str]:
    """Split a markdown row on unescaped pipes; keep the escaped pipe text."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    cells: list[str] = []
    buf: list[str] = []
    escaped = False
    for char in text:
        if escaped:
            buf.append(char)
            escaped = False
        elif char == "\\":
            buf.append(char)
            escaped = True
        elif char == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(char)
    if buf:
        cells.append("".join(buf).strip())
    return cells


def _design_rows(section: str) -> list[dict]:
    """Parse the six-column design table; escaped pipes stay in the cell."""
    header = ["figure_id", "panel_id", "atlas", "severity", "code", "detail"]
    rows: list[dict] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = _table_cells(stripped)
        if len(cells) != len(header) or cells == header:
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append({key: value.replace("\\|", "|").replace("\\\\", "\\")
                     for key, value in zip(header, cells)})
    return rows


def _family_reasons(section: str) -> dict[str, str]:
    """Parse the four-column family table into ``{family: reason}``."""
    known = set(_families())
    out: dict[str, str] = {}
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = _table_cells(stripped)
        if len(cells) < 4:
            continue
        first = cells[0]
        match = re.search(r"`([a-z0-9_]+)`", first)
        family = match.group(1) if match else first.strip().lower()
        if family in known:
            out[family] = cells[-1]
    return out


def _reason_filled(reason: str) -> bool:
    """A real reason, not a placeholder / dash / short brush-off."""
    text = reason.strip()
    core = text.strip("— -_")
    return (bool(core) and not PLACEHOLDER.search(core)
            and len(core) >= REASON_MIN_CHARS
            and any(char.isalpha() for char in core))


def _outside_rows(section: str) -> list[dict]:
    """Parse the five-column canvas-overflow table."""
    header = ["figure_id", "panel_id", "atlas", "kind", "overflow_mm"]
    rows: list[dict] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = _table_cells(stripped)
        if len(cells) != len(header) or cells == header:
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append({key: value for key, value in zip(header, cells)})
    return rows


def check(map_doc: dict, review_path: Path, plan_doc: dict | None = None,
          warnings_doc: dict | None = None) -> dict:
    issues: list[str] = []
    advisories: list[str] = []
    figures = [f for f in map_doc.get("figures") or [] if isinstance(f, dict)]
    expected = [str(f.get("figure_id")) for f in figures if f.get("figure_id")]
    if not review_path.is_file():
        return {"checker": "check_visual_review",
                "issues": [f"缺 {review_path} —— ⑦ 必须写 VISUAL_REVIEW.md"],
                "advisories": [], "counts": {}, "ok": False}
    text = review_path.read_text(encoding="utf-8", errors="replace")
    sections = _sections(text)
    for fid in expected:
        body = sections.get(fid, "")
        if not body:
            issues.append(f"{fid}: VISUAL_REVIEW.md 缺该图小节")
        elif PLACEHOLDER.search(body):
            issues.append(f"{fid}: VISUAL_REVIEW.md 仍有占位符（_待填_/TODO）")
        elif len(body) < 20:
            advisories.append(f"{fid}: VISUAL_REVIEW 小节过短，补构图/配色理由")
    for figure in figures:
        fid = str(figure.get("figure_id") or "")
        body = sections.get(fid, "")
        if not fid or not body:
            continue
        listed = _panel_atlas(body)
        mapped = {str(panel.get("panel_id")): str(panel.get("atlas"))
                  for panel in figure.get("panels") or []
                  if isinstance(panel, dict)}
        for pid, atlas in listed.items():
            if pid in mapped and mapped[pid] and atlas != mapped[pid]:
                issues.append(
                    f"{fid}: VISUAL_REVIEW 面板 {pid} 写 {atlas}，"
                    f"figure_map 是 {mapped[pid]}")
        missing = [pid for pid in mapped if pid not in listed]
        if listed and missing:
            advisories.append(
                f"{fid}: VISUAL_REVIEW 未列面板 {', '.join(missing)}")
    claim_first = any(
        str(panel.get("atlas") or "").strip()
        for figure in figures
        for panel in figure.get("panels") or []
        if isinstance(panel, dict))
    family_section = _family_section(text)
    family_reasons = _family_reasons(family_section) if family_section else {}
    if claim_first:
        if not family_section:
            issues.append(
                "VISUAL_REVIEW.md 缺「## 家族覆盖」表 —— claim-first 必须逐族写"
                "用/不用理由（build_visual_review.py 只给 _待填_ 骨架）")
        else:
            for family in _families():
                if family not in family_reasons:
                    issues.append(f"家族覆盖缺 `{family}` 行")
                elif not _reason_filled(family_reasons[family]):
                    issues.append(
                        f"家族覆盖 `{family}` 的理由仍是占位符/空话，"
                        f"写清为什么用/不用")
    elif family_section:
        for family, reason in family_reasons.items():
            if PLACEHOLDER.search(reason):
                advisories.append(
                    f"家族覆盖 `{family}` 仍是占位符（当前工作区不硬拦，但建议补理由）")
    type_section = _type_section(text)
    if claim_first:
        if not type_section:
            issues.append(
                "VISUAL_REVIEW.md 缺「## claim 类型覆盖」表 —— claim-first 必须逐类型写"
                "落在哪个家族、为什么")
        elif PLACEHOLDER.search(type_section):
            issues.append("claim 类型覆盖表仍有占位符（_待填_/TODO）")
        elif "|" not in type_section:
            issues.append("claim 类型覆盖表缺表格行")
    design_counts: dict = {}
    try:
        import design_review
        scene_entries = design_review.scene_panels(map_doc, plan_doc)
        expected_design = design_review.collect(map_doc, plan_doc) if scene_entries else []
    except (ImportError, OSError, ValueError) as exc:
        scene_entries, expected_design = [], []
        issues.append(f"设计检查生成失败：{type(exc).__name__}: {exc}")
    if scene_entries:
        design_counts["design_scene_panels"] = len(scene_entries)
        design_counts["design_issues"] = len(expected_design)
        design_body = _design_section(text)
        if not design_body:
            issues.append(
                "VISUAL_REVIEW.md 缺「## 设计检查」表 —— 有 scene 面板时必须"
                "列出渲染前静态审计结果（build_visual_review.py 自动生成）")
        else:
            table = [line.strip() for line in design_body.splitlines()
                     if line.strip().startswith("|")]
            header = ["figure_id", "panel_id", "atlas", "severity", "code",
                      "detail"]
            if table and _table_cells(table[0]) != header:
                issues.append(
                    "设计检查表头必须是 figure_id | panel_id | atlas | "
                    "severity | code | detail")
            rows = _design_rows(design_body)
            for row in rows:
                if row["severity"] not in {"hard", "soft"}:
                    issues.append(
                        f"设计检查行 severity={row['severity']!r} 不合法")
                if not row["code"] or not row["detail"]:
                    issues.append("设计检查行缺 code/detail")
            expected_counter = Counter(
                (row["figure_id"], row["panel_id"], row["severity"],
                 row["code"]) for row in expected_design)
            got_counter = Counter(
                (row["figure_id"], row["panel_id"], row["severity"],
                 row["code"]) for row in rows)
            for (fid, pid, severity, code), count in (
                    expected_counter - got_counter).items():
                issues.append(
                    f"设计检查缺 {fid}/{pid} {severity}/{code}（出现 {count} 次）")
            for (fid, pid, severity, code), count in (
                    got_counter - expected_counter).items():
                advisories.append(
                    f"设计检查多出 {fid}/{pid} {severity}/{code}（出现 {count} 次）；"
                    "改过 scene 后重跑 build_visual_review.py")
    outside_records = _warning_records(warnings_doc)
    outside_counts: dict = {}
    if outside_records:
        outside_counts["outside_warnings"] = len(outside_records)
        outside_body = _outside_section(text)
        if not outside_body:
            issues.append(
                "VISUAL_REVIEW.md 缺「## 框外警告」表 —— "
                "figures/OUTSIDE_WARNINGS.json 有记录时必须列出")
        else:
            header = ["figure_id", "panel_id", "atlas", "kind", "overflow_mm"]
            table = [line.strip() for line in outside_body.splitlines()
                     if line.strip().startswith("|")]
            if table and _table_cells(table[0]) != header:
                issues.append(
                    "框外警告表头必须是 figure_id | panel_id | atlas | "
                    "kind | overflow_mm")
            rows = _outside_rows(outside_body)
            expected = Counter(
                (str(row.get("figure_id") or ""),
                 str(row.get("panel_id") or ""),
                 str(row.get("atlas") or ""),
                 str(row.get("kind") or "")) for row in outside_records)
            got = Counter(
                (row["figure_id"], row["panel_id"], row["atlas"], row["kind"])
                for row in rows)
            for key, count in (expected - got).items():
                issues.append(
                    f"框外警告表缺 {key[0]}/{key[1]} {key[3]}（出现 {count} 次）")
            for key, count in (got - expected).items():
                advisories.append(
                    f"框外警告表多出 {key[0]}/{key[1]} {key[3]}（出现 {count} 次）；"
                    "重跑 figures/make_figures.py 后刷新 VISUAL_REVIEW")
    layout_reason = {}
    sig_counts: dict[str, int] = {}
    if plan_doc:
        for figure in plan_doc.get("figures") or []:
            if isinstance(figure, dict):
                fid = str(figure.get("figure_id"))
                layout_reason[fid] = str(figure.get("layout_exception") or "")
                sig = str(figure.get("layout_signature") or "").strip()
                if sig:
                    sig_counts[sig] = sig_counts.get(sig, 0) + 1
        for figure in plan_doc.get("figures") or []:
            if not isinstance(figure, dict):
                continue
            fid = str(figure.get("figure_id"))
            sig = str(figure.get("layout_signature") or "").strip()
            if not sig or sig_counts.get(sig, 0) <= 1 or layout_reason.get(fid):
                continue
            body = sections.get(fid, "")
            if body and not any(k in body for k in
                                ("why_repeated", "layout_exception", "重复理由", "布局例外")):
                advisories.append(
                    f"{fid}: 布局与其他图重复，在 VISUAL_REVIEW 写 why_repeated/layout_exception")
    return {"checker": "check_visual_review", "issues": issues,
            "advisories": advisories,
            "counts": {"figures": len(expected), "sections": len(sections),
                       "family_rows": len(family_reasons),
                       "families": len(_families()), **design_counts,
                       **outside_counts},
            "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--review", required=True)
    ap.add_argument("--plan")
    ap.add_argument("--warnings")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        plan_doc = _load(Path(args.plan)) if args.plan else None
        warnings_path = (Path(args.warnings) if args.warnings else
                         Path(args.map_path).parent.parent
                         / "figures" / "OUTSIDE_WARNINGS.json")
        warnings_doc = _load(warnings_path) if warnings_path.is_file() else None
        result = check(_load(Path(args.map_path)), Path(args.review), plan_doc,
                       warnings_doc)
    except (OSError, ValueError) as exc:
        result = {"checker": "check_visual_review", "issues": [str(exc)],
                  "advisories": [], "counts": {}, "ok": False}
    text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
