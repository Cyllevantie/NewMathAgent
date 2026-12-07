#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Validate the ②/④ method facts and ⑦'s single mechanism-figure decisions.

②/④ provide facts only; ⑦ owns draw/integrate/merge/skip.  The checker also
supports ``--stage analysis`` / ``--stage code`` for the two fact providers.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

METHODS_REL = "reports/METHODS.json"
NOTES_REL = "reports/IMPLEMENTATION_NOTES.json"
INVENTORY_REL = "reports/METHOD_INVENTORY.json"
DECISIONS_REL = "reports/MECHANISM_DECISIONS.json"
MANIFEST_REL = "figures/manifest.json"
FIGURE_MAP_REL = "reports/figure_map.json"
REPORT_REL = "reports/DRAWIO_REPORT.md"

# `kind` / `visual_kind` stay free text: a new problem may need a mechanism
# category or a diagram form this checker has never seen.  Only the decision
# vocabulary (`draw`/`integrate`/`merge`/`skip`) and the necessity scale are
# fixed, because those drive routing and anti-padding.
NOTE_STATUSES = {
    "implemented", "equivalent", "deviates", "not_implemented", "added_in_code",
}
NECESSITIES = {"high", "medium", "low"}
DECISION_FORBIDDEN = {
    "decision", "decisions", "draw", "skip", "merge", "integrate",
    "figure_id", "figure", "figures", "target", "necessity",
    "why_diagram", "visual_kind", "panel", "panels", "atlas", "layout",
    "compose",
}
_ID_RX = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{1,63}$")


def _issue(code: str, where: str, message: str, **extra) -> dict:
    out = {"code": code, "where": where, "message": message}
    out.update({key: value for key, value in extra.items() if value is not None})
    return out


def _text(value, minimum: int = 1) -> bool:
    if not isinstance(value, str):
        return False
    value = value.strip()
    return len(value) >= minimum and value.lower() not in {"none", "null", "nan"}


def _as_list(value) -> list:
    if isinstance(value, str):
        return [value]
    return list(value) if isinstance(value, (list, tuple)) else []


def _text_list(value, minimum: int = 1) -> list[str]:
    return [str(item).strip() for item in _as_list(value)
            if _text(item, minimum)]


def _norm(text: str) -> str:
    return re.sub(r"[\s，。；、：:,.!?！？（）()\-_/]+", "", str(text or "")).lower()


def _load(root: Path, rel: str) -> tuple[dict | None, list[dict]]:
    path = root / rel
    if not path.is_file():
        return None, []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return None, [_issue("json_unreadable", rel, f"`{rel}` 不是可读 JSON：{exc}")]
    if not isinstance(data, dict):
        return None, [_issue("json_not_object", rel,
                             f"`{rel}` 根节点必须是对象，实际是 {type(data).__name__}")]
    return data, []


def _forbidden_paths(value, path: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            name = str(key)
            here = f"{path}.{name}" if path else name
            if name in DECISION_FORBIDDEN:
                out.append(here)
            out.extend(_forbidden_paths(item, here))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            out.extend(_forbidden_paths(item, f"{path}[{index}]"))
    return out


def _no_decisions(doc: dict, rel: str, issues: list[dict]) -> None:
    for path in _forbidden_paths(doc):
        issues.append(_issue(
            "decision_leaked_into_facts", rel,
            f"事实层出现图决策字段 `{path}`；draw/skip/integrate/merge 只能写在 "
            "reports/MECHANISM_DECISIONS.json。",
        ))


def _validate_method_row(row, label: str, issues: list[dict], *,
                         require_source: bool = False) -> str:
    if not isinstance(row, dict):
        issues.append(_issue("method_not_object", label, "方法条目必须是对象"))
        return ""
    mid = str(row.get("method_id") or "").strip()
    if not _ID_RX.match(mid):
        issues.append(_issue(
            "method_id_invalid", label,
            f"method_id 非法（须字母开头，2–64 位字母/数字/._-）：{mid!r}",
        ))
    for field, minimum in (("name", 2), ("problem", 1), ("statement", 8)):
        if not _text(row.get(field), minimum):
            issues.append(_issue("method_field_missing", label,
                                 f"`{field}` 必须是非空字符串（至少 {minimum} 字）"))
    if not _text(row.get("kind"), 2):
        issues.append(_issue("method_kind_missing", label,
                             "`kind` 必须写（如 model/mechanism/transformation/numerical/"
                             "algorithm/event/data/assumption；本题特有类型也可用）。"))
    objects = _text_list(row.get("objects"))
    relations = _text_list(row.get("relations"))
    equations = _text_list(row.get("equations"))
    if not (objects or relations or equations):
        issues.append(_issue(
            "method_relations_missing", label,
            "至少要写 `objects` / `relations` / `equations` 之一："
            "没有对象、关系或公式的方法无法判断是否需要图。",
        ))
    if not _text_list(row.get("where_used")):
        issues.append(_issue("method_where_missing", label,
                             "`where_used` 必须是非空列表（章节或子问题）"))
    if require_source and not _text_list(row.get("source")):
        issues.append(_issue("method_source_missing", label,
                             "合并清单必须写 `source`，指向 METHODS/implementation notes"))
    implementation = row.get("implementation")
    if implementation is not None:
        _validate_note_row(implementation, f"{label}.implementation", issues,
                           require_method=False)
    return mid


def _validate_note_row(row, label: str, issues: list[dict], *,
                       require_method: bool = True) -> str:
    if not isinstance(row, dict):
        issues.append(_issue("implementation_note_not_object", label,
                             "实现说明必须是对象"))
        return ""
    mid = str(row.get("method_id") or "").strip()
    if require_method:
        if not _ID_RX.match(mid):
            issues.append(_issue("method_id_invalid", label,
                                 f"method_id 非法：{mid!r}"))
    status = str(row.get("status") or "").strip()
    if status not in NOTE_STATUSES:
        issues.append(_issue(
            "implementation_status_invalid", label,
            f"`status` 非法：{status!r}（合法值 {sorted(NOTE_STATUSES)}）",
        ))
    if status in {"implemented", "equivalent", "deviates", "added_in_code"}:
        if not _text(row.get("implemented_as"), 4):
            issues.append(_issue("implementation_as_missing", label,
                                 "`implemented_as` 必须写代码实际怎么实现"))
        if not _text(row.get("where"), 3):
            issues.append(_issue("implementation_where_missing", label,
                                 "`where` 必须写代码位置（如 code/q1.py:solve）"))
    if status == "not_implemented" and not _text(row.get("note"), 8):
        issues.append(_issue("implementation_reason_missing", label,
                             "`not_implemented` 必须在 `note` 写原因（至少 8 字）"))
    return mid


def validate_methods(root: str | Path, *, required: bool = False) -> tuple[dict, list, list]:
    root = Path(root)
    issues: list[dict] = []
    advisories: list[dict] = []
    doc, load_issues = _load(root, METHODS_REL)
    issues.extend(load_issues)
    if doc is None:
        if required:
            issues.append(_issue("methods_missing", METHODS_REL,
                                 "缺方法事实清单：② 必须写 reports/METHODS.json"))
        elif not load_issues:
            advisories.append(_issue(
                "methods_absent", METHODS_REL,
                "没有 reports/METHODS.json；⑦ 将从建模报告补提并在 inventory 标记 fallback。",
            ))
        return {}, issues, advisories
    _no_decisions(doc, METHODS_REL, issues)
    if doc.get("schema_version") != 1:
        issues.append(_issue("schema_version_invalid", METHODS_REL,
                             "schema_version 必须为 1"))
    rows = doc.get("methods")
    if not isinstance(rows, list):
        issues.append(_issue("methods_not_list", METHODS_REL,
                             "`methods` 必须是数组"))
        return {}, issues, advisories
    if not rows:
        if not _text(doc.get("no_methods_reason"), 8):
            issues.append(_issue(
                "no_methods_reason_missing", METHODS_REL,
                "`methods` 为空时必须写 `no_methods_reason`（至少 8 字）",
            ))
        return {}, issues, advisories
    index: dict[str, dict] = {}
    for pos, row in enumerate(rows, 1):
        label = f"{METHODS_REL} / methods[{pos}]"
        mid = _validate_method_row(row, label, issues)
        if not mid:
            continue
        if mid in index:
            issues.append(_issue("method_id_duplicate", label,
                                 f"method_id 重复：{mid}"))
            continue
        index[mid] = row
    return index, issues, advisories


def _validate_added_methods(doc: dict, methods: dict, notes_index: dict,
                            issues: list[dict]) -> dict[str, dict]:
    raw = doc.get("added_methods")
    if raw is None:
        return {}
    if not isinstance(raw, list):
        issues.append(_issue("added_methods_not_list", NOTES_REL,
                             "`added_methods` 必须是数组"))
        return {}
    added: dict[str, dict] = {}
    for pos, row in enumerate(raw, 1):
        label = f"{NOTES_REL} / added_methods[{pos}]"
        mid = _validate_method_row(row, label, issues)
        if not mid:
            continue
        if mid in methods:
            issues.append(_issue("added_method_duplicate", label,
                                 f"added_methods 与 METHODS.json 重复：{mid}"))
            continue
        if mid in added:
            issues.append(_issue("method_id_duplicate", label,
                                 f"method_id 重复：{mid}"))
            continue
        note_row = notes_index.get(mid) or {}
        impl = row.get("implementation") if isinstance(row.get("implementation"), dict) else {}
        has_inline = _text(row.get("implemented_as"), 4) and _text(row.get("where"), 3)
        has_impl_obj = _text(impl.get("implemented_as"), 4) and _text(impl.get("where"), 3)
        has_note = (str(note_row.get("status") or "").strip() == "added_in_code"
                    and _text(note_row.get("implemented_as"), 4)
                    and _text(note_row.get("where"), 3))
        if not (has_inline or has_impl_obj or has_note):
            issues.append(_issue(
                "added_method_implementation_missing", label,
                "added_methods 必须写 `implemented_as` + `where`，"
                "或在 `notes` 配一条 `status=added_in_code` 的实现说明",
            ))
        added[mid] = row
    return added


def _added_methods_from_notes(root: Path) -> dict[str, dict]:
    doc, _ = _load(root, NOTES_REL)
    if not isinstance(doc, dict):
        return {}
    raw = doc.get("added_methods")
    if not isinstance(raw, list):
        return {}
    out: dict[str, dict] = {}
    for row in raw:
        if not isinstance(row, dict):
            continue
        mid = str(row.get("method_id") or "").strip()
        if mid and _ID_RX.match(mid):
            out[mid] = row
    return out


def validate_notes(root: str | Path, methods: dict, *,
                   required: bool = False) -> tuple[dict, list, list]:
    root = Path(root)
    issues: list[dict] = []
    advisories: list[dict] = []
    doc, load_issues = _load(root, NOTES_REL)
    issues.extend(load_issues)
    if doc is None:
        if required and methods:
            issues.append(_issue(
                "implementation_notes_missing", NOTES_REL,
                "缺 reports/IMPLEMENTATION_NOTES.json：④ 必须逐方法说明实际实现",
            ))
        elif not load_issues:
            advisories.append(_issue(
                "implementation_notes_absent", NOTES_REL,
                "没有实现说明；⑦ 将把 implementation 标为 unknown。",
            ))
        return {}, issues, advisories
    _no_decisions(doc, NOTES_REL, issues)
    if doc.get("schema_version") != 1:
        issues.append(_issue("schema_version_invalid", NOTES_REL,
                             "schema_version 必须为 1"))
    rows = doc.get("notes")
    if rows is None and doc.get("added_methods") is not None:
        rows = []
    if not isinstance(rows, list):
        issues.append(_issue("notes_not_list", NOTES_REL, "`notes` 必须是数组"))
        return {}, issues, advisories
    index: dict[str, dict] = {}
    for pos, row in enumerate(rows, 1):
        label = f"{NOTES_REL} / notes[{pos}]"
        mid = _validate_note_row(row, label, issues)
        if not mid:
            continue
        if mid in index:
            issues.append(_issue("implementation_note_duplicate", label,
                                 f"method_id 重复：{mid}"))
            continue
        index[mid] = row
    added = _validate_added_methods(doc, methods, index, issues)
    if methods or added:
        missing = sorted(set(methods) - set(index))
        extra = sorted(set(index) - set(methods) - set(added))
        if missing:
            issues.append(_issue(
                "implementation_coverage_missing", NOTES_REL,
                f"以下方法没有实现说明（用 status=not_implemented 写原因）：{missing}",
            ))
        if extra:
            issues.append(_issue(
                "implementation_unknown_method", NOTES_REL,
                f"实现说明引用了 METHODS.json / added_methods 里不存在的方法：{extra}",
            ))
    return index, issues, advisories


def validate_inventory(root: str | Path, methods: dict) -> tuple[dict, list, list]:
    root = Path(root)
    issues: list[dict] = []
    advisories: list[dict] = []
    doc, load_issues = _load(root, INVENTORY_REL)
    issues.extend(load_issues)
    if doc is None:
        if methods:
            issues.append(_issue(
                "method_inventory_missing", INVENTORY_REL,
                "有 METHODS.json 但没有 METHOD_INVENTORY.json：⑦ 必须先合并事实再决策",
            ))
        return {}, issues, advisories
    _no_decisions(doc, INVENTORY_REL, issues)
    if doc.get("schema_version") != 1:
        issues.append(_issue("schema_version_invalid", INVENTORY_REL,
                             "schema_version 必须为 1"))
    rows = doc.get("methods")
    if not isinstance(rows, list):
        issues.append(_issue("inventory_not_list", INVENTORY_REL,
                             "`methods` 必须是数组"))
        return {}, issues, advisories
    source_status = doc.get("source_status")
    if not isinstance(source_status, dict):
        source_status = {}
    if not methods and rows:
        mode = str(source_status.get("methods") or "").strip()
        if mode not in {"fallback_extracted", "report_fallback"}:
            issues.append(_issue(
                "inventory_fallback_unmarked", INVENTORY_REL,
                "没有 METHODS.json 时，inventory.source_status.methods 必须是 "
                "`fallback_extracted` 或 `report_fallback`。",
            ))
        if not _text(doc.get("fallback_reason"), 8):
            issues.append(_issue(
                "inventory_fallback_reason_missing", INVENTORY_REL,
                "没有 METHODS.json 时必须写 `fallback_reason`（至少 8 字）。",
            ))
    index: dict[str, dict] = {}
    for pos, row in enumerate(rows, 1):
        label = f"{INVENTORY_REL} / methods[{pos}]"
        mid = _validate_method_row(row, label, issues, require_source=True)
        if not mid:
            continue
        if mid in index:
            issues.append(_issue("method_id_duplicate", label,
                                 f"method_id 重复：{mid}"))
            continue
        index[mid] = row
    if methods:
        missing = sorted(set(methods) - set(index))
        extra = sorted(set(index) - set(methods))
        if missing:
            issues.append(_issue(
                "inventory_coverage_missing", INVENTORY_REL,
                f"METHOD_INVENTORY 漏了 METHODS.json 的方法：{missing}",
            ))
        if extra:
            mode = str(source_status.get("methods") or "").strip()
            supplement_ok = (
                mode == "supplemented"
                and _text(doc.get("fallback_reason"), 8)
                and all(
                    "reports/DRAWIO_REPORT.md" in _text_list(index[mid].get("source"))
                    or "figure_fallback" in _text_list(index[mid].get("source"))
                    for mid in extra
                )
            )
            if not supplement_ok:
                issues.append(_issue(
                    "inventory_unknown_method", INVENTORY_REL,
                    f"METHOD_INVENTORY 出现 METHODS.json 里不存在的方法：{extra}；"
                    "若它们来自已画出的图，写 source_status.methods=supplemented + "
                    "fallback_reason，并让 source 含 reports/DRAWIO_REPORT.md。",
                ))
    elif not rows and not _text(doc.get("no_methods_reason"), 8):
        issues.append(_issue(
            "no_methods_reason_missing", INVENTORY_REL,
            "`methods` 为空时必须写 `no_methods_reason`（至少 8 字）",
        ))
    return index, issues, advisories


def _parse_decision(raw: str) -> tuple[str, str]:
    text = str(raw or "").strip()
    for kind in ("integrate", "merge", "skip"):
        prefix = kind + ":"
        if text == kind or text.startswith(prefix):
            return kind, text[len(prefix):].strip()
    if text == "draw" or text.startswith("draw:"):
        return ("draw", text[5:].strip()) if text.startswith("draw:") else ("draw", "")
    return "unknown", text


def _read_plan_rows(root: Path) -> dict[str, dict]:
    try:
        from check_geometry_decisions import _read_plan  # noqa: PLC0415
    except ImportError:
        return {}
    return _read_plan(root)


def _read_report_rows(root: Path) -> list[dict]:
    try:
        from check_geometry_decisions import _read_table  # noqa: PLC0415
    except ImportError:
        return []
    rows, _ = _read_table(root)
    return rows


def _manifest_figures(root: Path) -> dict:
    doc, _ = _load(root, MANIFEST_REL)
    figures = (doc or {}).get("figures") or {}
    return figures if isinstance(figures, dict) else {}


def _figure_map_panels(root: Path) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    doc, _ = _load(root, FIGURE_MAP_REL)
    for figure in (doc or {}).get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "").strip()
        panels = [panel for panel in (figure.get("panels") or [])
                  if isinstance(panel, dict)]
        if fid:
            out.setdefault(fid, []).extend(panels)
    spec_dir = root / "figures" / "spec"
    for path in sorted(spec_dir.glob("*.json")) if spec_dir.is_dir() else []:
        spec, _ = _load(root, path.relative_to(root).as_posix())
        if not isinstance(spec, dict):
            continue
        fid = str(spec.get("figure_id") or path.stem).strip()
        panels = [panel for panel in (spec.get("panels") or [])
                  if isinstance(panel, dict)]
        if fid:
            out.setdefault(fid, []).extend(panels)
    return out


def _is_mechanism_panel(panel: dict) -> bool:
    if str(panel.get("role") or "") in {"mechanism", "inset"}:
        return True
    if str(panel.get("atlas") or "") == "custom:scene":
        return True
    options = panel.get("options")
    if panel.get("inset") or (isinstance(options, dict) and options.get("mechanism_inset")):
        return True
    synth = panel.get("synth")
    if isinstance(synth, dict):
        ir = synth.get("ir")
        mark = ir.get("mark") if isinstance(ir, dict) else None
        if isinstance(mark, dict) and mark.get("type") == "schematic":
            return True
    return False


def _plan_body(plan: dict, fid: str) -> bool:
    row = plan.get(fid) or {}
    return str(row.get("放置") or "").strip().lower() == "body"


def _plan_absorbed(plan: dict, fid: str) -> bool:
    """An absorbed spec has no standalone figure; it cannot be a draw target."""
    row = plan.get(fid) or {}
    return str(row.get("absorbed_by") or "").strip() not in {"", "—", "-"}


def _manifest_excluded(manifest: dict, fid: str) -> bool:
    entry = manifest.get(fid)
    return isinstance(entry, dict) and entry.get("included") is False


def _report_draw_rows(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for row in rows:
        fid = str(row.get("id") or "").strip().strip("`")
        if not fid or fid.startswith("—") or fid == "-":
            continue
        kind, _ = _parse_decision(str(row.get("决策") or ""))
        if kind == "draw":
            out.setdefault(fid, []).append(row)
    return out


def _report_non_data_ids(root: Path) -> set[str]:
    """Read the report's non-data list so flow/schematic draws count too."""
    path = root / REPORT_REL
    if not path.is_file():
        return set()
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    start = next((i for i, line in enumerate(lines)
                  if line.strip().startswith("#")
                  and "非数据图示清单" in line), None)
    if start is None:
        return set()
    level = len(re.match(r"^#+", lines[start].strip()).group(0))
    ids: set[str] = set()
    header = False
    for line in lines[start + 1:]:
        heading = re.match(r"^(#+)\s", line.strip())
        if heading and len(heading.group(1)) <= level:
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not header:
            if any("文件" in str(cell) for cell in cells):
                header = True
                continue
            # A header may be named 名称/Figure; fall through and parse this
            # row as data if it carries a file path.
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        for cell in cells:
            text = cell.strip("`")
            match = re.search(r"(?:^|/)figures/([A-Za-z0-9_.-]+?)"
                              r"\.(?:drawio|pdf|png|svg)", text)
            if not match:
                # A file cell may be a bare `fig_x.pdf` rather than a
                # workspace-relative path; both are valid report spellings.
                match = re.search(r"([A-Za-z][A-Za-z0-9_.-]*?)"
                                  r"\.(?:drawio|pdf|png|svg)", text)
            if match:
                ids.add(match.group(1))
                break
    return ids


def validate_decisions(root: str | Path, inventory: dict) -> tuple[dict, list, list]:
    root = Path(root)
    issues: list[dict] = []
    advisories: list[dict] = []
    doc, load_issues = _load(root, DECISIONS_REL)
    issues.extend(load_issues)
    if doc is None:
        if inventory:
            issues.append(_issue(
                "mechanism_decisions_missing", DECISIONS_REL,
                "有 METHOD_INVENTORY.json 但没有 MECHANISM_DECISIONS.json："
                "⑦ 必须给每个方法一条 draw/integrate/merge/skip。",
            ))
        return {}, issues, advisories
    if doc.get("schema_version") != 1:
        issues.append(_issue("schema_version_invalid", DECISIONS_REL,
                             "schema_version 必须为 1"))
    rows = doc.get("decisions")
    if not isinstance(rows, list):
        issues.append(_issue("decisions_not_list", DECISIONS_REL,
                             "`decisions` 必须是数组"))
        return {}, issues, advisories
    if not inventory:
        if rows:
            issues.append(_issue(
                "decisions_without_inventory", DECISIONS_REL,
                "没有方法清单却写了机理图决策；先写 METHOD_INVENTORY.json。",
            ))
        return {}, issues, advisories
    plan = _read_plan_rows(root)
    manifest = _manifest_figures(root)
    report_rows = _read_report_rows(root)
    draw_rows = _report_draw_rows(report_rows)
    non_data_ids = _report_non_data_ids(root)
    panels = _figure_map_panels(root)
    index: dict[str, dict] = {}
    materialized: list[dict] = []
    draw_by_figure: dict[str, list[dict]] = {}
    for pos, row in enumerate(rows, 1):
        label = f"{DECISIONS_REL} / decisions[{pos}]"
        if not isinstance(row, dict):
            issues.append(_issue("decision_not_object", label, "决策必须是对象"))
            continue
        mid = str(row.get("method_id") or "").strip()
        if mid not in inventory:
            issues.append(_issue(
                "decision_unknown_method", label,
                f"决策引用了清单里不存在的方法：{mid!r}",
            ))
            continue
        if mid in index:
            issues.append(_issue("decision_duplicate_method", label,
                                 f"同一方法出现多条决策：{mid}"))
            continue
        index[mid] = row
        kind, target = _parse_decision(str(row.get("decision") or ""))
        if kind == "unknown":
            issues.append(_issue(
                "decision_invalid", label,
                f"决策必须为 draw / integrate:<figure_id> / merge:<figure_id> / "
                f"skip:<reason>，实际 {row.get('decision')!r}",
            ))
            continue
        necessity = str(row.get("necessity") or "").strip()
        if necessity not in NECESSITIES:
            issues.append(_issue("necessity_invalid", label,
                                 f"`necessity` 必须是 {sorted(NECESSITIES)} 之一"))
        if not _text(row.get("why_diagram"), 8):
            issues.append(_issue("why_diagram_missing", label,
                                 "`why_diagram` 必须写为什么需要/不需要图（至少 8 字）"))
        if not _text(row.get("loss_if_skipped"), 8):
            issues.append(_issue("loss_if_skipped_missing", label,
                                 "`loss_if_skipped` 必须写不画会失去什么（至少 8 字）"))
        if kind == "skip":
            reason = target
            if len(reason) < 8:
                issues.append(_issue(
                    "skip_reason_short", label,
                    "skip 必须写清不画的代价（至少 8 字），不能只写“不画”。",
                ))
            for key in ("figure_id", "target", "where_in_figure"):
                if str(row.get(key) or "").strip():
                    issues.append(_issue(
                        "skip_has_figure_target", label,
                        f"skip 不应再写 `{key}`；它不产出/合并任何图。",
                    ))
            continue
        if necessity == "low":
            issues.append(_issue(
                "materialized_low_necessity", label,
                "necessity=low 不得 draw/integrate/merge；低必要性就写 skip。",
            ))
        for field, minimum in (("view", 2), ("question", 6), ("answers", 6),
                               ("complements", 2), ("claim", 2)):
            if not _text(row.get(field), minimum):
                issues.append(_issue("decision_field_missing", label,
                                     f"`{field}` 必须写清（至少 {minimum} 字）"))
        visual_kind = str(row.get("visual_kind") or "").strip()
        if not _text(visual_kind, 2) or visual_kind.lower() == "none":
            issues.append(_issue(
                "visual_kind_missing", label,
                "`visual_kind` 必须写实际画法（physical3d/scene2d/flow/inset/…），"
                "不能写 none；不出图就改走 skip。",
            ))
        materialized.append({**row, "_kind": kind, "_target": target, "_label": label})
        if kind == "draw":
            explicit = str(row.get("figure_id") or "").strip()
            fid = explicit or target
            if explicit and target and explicit != target:
                issues.append(_issue(
                    "decision_target_mismatch", label,
                    f"`decision` 里的目标 {target!r} 与 `figure_id` {explicit!r} 不一致",
                ))
            if not fid:
                issues.append(_issue("draw_figure_missing", label,
                                     "draw 必须写 `figure_id`"))
                continue
            if not _ID_RX.match(fid):
                issues.append(_issue("draw_figure_invalid", label,
                                     f"figure_id 非法：{fid!r}"))
            if fid not in plan:
                issues.append(_issue("draw_not_in_plan", label,
                                     f"draw 的图 {fid!r} 不在 FIGURE_PLAN.md"))
            elif _plan_absorbed(plan, fid):
                issues.append(_issue(
                    "draw_target_absorbed", label,
                    f"draw 的图 {fid!r} 被别的图 absorbed_by 吸收了，没有独立成品；"
                    "要么改成独立图，要么改写成 merge/integrate。",
                ))
            if fid not in manifest:
                issues.append(_issue("draw_not_in_manifest", label,
                                     f"draw 的图 {fid!r} 不在 figures/manifest.json"))
            elif _manifest_excluded(manifest, fid):
                issues.append(_issue(
                    "draw_manifest_excluded", label,
                    f"draw 的图 {fid!r} 在 manifest 里 included=false，不会进论文。",
                ))
            if fid not in draw_rows and fid not in non_data_ids:
                issues.append(_issue(
                    "report_row_missing", label,
                    f"DRAWIO_REPORT 没有 {fid!r} 的 draw 记录；"
                    "几何/机理表或非数据图示清单至少要有一处。",
                ))
            draw_by_figure.setdefault(fid, []).append(row)
        elif kind in {"integrate", "merge"}:
            target = target or str(row.get("target") or "").strip()
            explicit = str(row.get("target") or "").strip()
            if explicit and target and explicit != target:
                issues.append(_issue(
                    "decision_target_mismatch", label,
                    f"`decision` 里的目标 {target!r} 与 `target` {explicit!r} 不一致",
                ))
            if not target:
                issues.append(_issue("decision_target_missing", label,
                                     f"{kind} 必须写 `{kind}:<figure_id>`"))
                continue
            if target not in plan:
                issues.append(_issue("decision_target_unknown", label,
                                     f"{kind} 目标 {target!r} 不在 FIGURE_PLAN.md"))
            else:
                if _plan_absorbed(plan, target):
                    issues.append(_issue(
                        "decision_target_absorbed", label,
                        f"{kind} 目标 {target!r} 被别的图 absorbed_by 吸收了，"
                        "没有独立成品；不能当并入目标。",
                    ))
                if not _plan_body(plan, target):
                    issues.append(_issue("decision_target_not_body", label,
                                         f"{kind} 目标 {target!r} 不在正文；"
                                         "机理证据不能只落附录。"))
            if target not in manifest:
                issues.append(_issue("decision_target_not_manifest", label,
                                     f"{kind} 目标 {target!r} 不在 figures/manifest.json"))
            elif _manifest_excluded(manifest, target):
                issues.append(_issue(
                    "decision_target_excluded", label,
                    f"{kind} 目标 {target!r} 在 manifest 里 included=false，不会进论文。",
                ))
            if kind == "integrate":
                if not _text(row.get("where_in_figure"), 3):
                    issues.append(_issue(
                        "integrate_where_missing", label,
                        "integrate 必须写 `where_in_figure`（面板/inset 位置）。",
                    ))
                if not any(_is_mechanism_panel(panel) for panel in panels.get(target, [])):
                    issues.append(_issue(
                        "integrate_not_materialized", label,
                        f"integrate 目标 {target!r} 没有 mechanism 面板/Scene IR；"
                        "只写 JSON 不算真的并进图。",
                    ))
    missing = sorted(set(inventory) - set(index))
    extra = sorted(set(index) - set(inventory))
    if missing:
        issues.append(_issue(
            "decision_coverage_missing", DECISIONS_REL,
            f"以下方法没有图决策（不画也要写 skip:<reason>）：{missing}",
        ))
    if extra:
        issues.append(_issue("decision_unknown_extra", DECISIONS_REL,
                             f"决策出现清单里不存在的方法：{extra}"))
    # Different methods may share a multi-view figure, but not the same question.
    seen_questions: dict[str, str] = {}
    for row in materialized:
        question = _norm(str(row.get("question") or ""))
        if not question:
            continue
        owner = seen_questions.get(question)
        if owner and owner != str(row.get("method_id") or ""):
            issues.append(_issue(
                "duplicate_question", row["_label"],
                f"与 {owner!r} 回答同一个问题；同题只画一次，改用 merge/skip。",
            ))
        else:
            seen_questions[question] = str(row.get("method_id") or "")
    for fid, group in draw_by_figure.items():
        if len(group) <= 1:
            continue
        chains = {str(row.get("chain") or "").strip() for row in group}
        if not any(chains):
            issues.append(_issue(
                "multi_view_chain_missing", DECISIONS_REL,
                f"{fid!r} 有多个 draw 视图但没有 `chain`；"
                "写一句“整体→截面→…”说明为什么这些视图在一起。",
            ))
    # The human-readable geometry table must not keep drawing a figure the
    # machine-readable decisions dropped, and vice versa.
    json_draw = set(draw_by_figure)
    table_draw = set(draw_rows)
    if table_draw - json_draw:
        issues.append(_issue(
            "report_row_unmapped", REPORT_REL,
            f"几何/机理表里的 draw 行没有对应的 MECHANISM_DECISIONS："
            f"{sorted(table_draw - json_draw)}",
        ))
    for fid in sorted(non_data_ids):
        if fid.startswith(("fig_geometry", "fig_mechanism")) and fid not in json_draw:
            issues.append(_issue(
                "report_non_data_unmapped", REPORT_REL,
                f"非数据图示清单里的 {fid!r} 没有对应的 MECHANISM_DECISIONS draw；"
                "已有几何/机理图必须有方法主。",
            ))
    if json_draw and not report_rows and not non_data_ids:
        issues.append(_issue(
            "report_table_missing", REPORT_REL,
            "有 draw 决策但 DRAWIO_REPORT 既没有几何/机理图决策表，"
            "也没有非数据图示清单。",
        ))
    return index, issues, advisories


def check(root: str | Path, stage: str = "drawio") -> dict:
    root = Path(root)
    methods, methods_issues, methods_advisories = validate_methods(
        root, required=stage == "analysis")
    issues = list(methods_issues)
    advisories = list(methods_advisories)
    counts = {"methods": len(methods), "decisions": 0, "draw": 0,
              "integrate": 0, "merge": 0, "skip": 0}
    if stage == "analysis":
        return {"checker": "mechanism_decisions", "issues": issues,
                "advisories": advisories, "counts": counts,
                "issue_count": len(issues), "ok": not issues}
    notes, note_issues, note_advisories = validate_notes(
        root, methods, required=stage == "code")
    issues.extend(note_issues)
    advisories.extend(note_advisories)
    if stage == "code":
        return {"checker": "mechanism_decisions", "issues": issues,
                "advisories": advisories, "counts": counts,
                "issue_count": len(issues), "ok": not issues}
    added_methods = _added_methods_from_notes(root)
    expected_methods = {**methods, **added_methods}
    inventory_path = root / INVENTORY_REL
    decisions_path = root / DECISIONS_REL
    if not expected_methods and not inventory_path.is_file() and not decisions_path.is_file():
        advisories.append(_issue(
            "mechanism_inventory_absent", INVENTORY_REL,
            "没有方法清单/机理图决策；legacy 工作区或本题确实没有方法级图。",
        ))
        return {"checker": "mechanism_decisions", "issues": issues,
                "advisories": advisories, "counts": counts,
                "issue_count": len(issues), "ok": not issues}
    inventory, inv_issues, inv_advisories = validate_inventory(root, expected_methods)
    issues.extend(inv_issues)
    advisories.extend(inv_advisories)
    decisions, dec_issues, dec_advisories = validate_decisions(root, inventory)
    issues.extend(dec_issues)
    advisories.extend(dec_advisories)
    counts.update(methods=len(inventory), decisions=len(decisions))
    for row in decisions.values():
        kind, _ = _parse_decision(str(row.get("decision") or ""))
        if kind in counts:
            counts[kind] += 1
    return {"checker": "mechanism_decisions", "issues": issues,
            "advisories": advisories, "counts": counts,
            "issue_count": len(issues), "ok": not issues}


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--stage", choices=("analysis", "code", "drawio"),
                        default="drawio")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    result = check(Path(args.root), args.stage)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    if not args.json:
        print(f"机理图决策检查（{args.stage}）："
              f"{'PASS' if result['ok'] else 'FAIL'}")
        for item in result["issues"]:
            print(f"  FAIL {item['where']}: {item['message']}")
        for item in result["advisories"]:
            print(f"  WARN {item['where']}: {item['message']}")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
