# -*- coding: utf-8 -*-
"""Write a skeleton ``reports/VISUAL_REVIEW.md`` for ⑦ to fill.

The skeleton is deliberately marked ``_待填_``: ``check_visual_review.py`` will
fail until the agent replaces every placeholder with a concrete reason.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
TAXONOMY = HERE.parent / "atlas" / "taxonomy.json"
DEFAULT_FAMILIES = ("line", "distribution", "category", "matrix",
                    "field3d", "circular", "mechanism")


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _family_coverage(map_doc: dict) -> list[str]:
    """One row per visual family, including the ones this paper did not use."""
    try:
        tax = json.loads(TAXONOMY.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        tax = {}
    order = [str(item) for item in (tax.get("family_order") or [])]
    if not order:
        order = list(DEFAULT_FAMILIES)
    meta = tax.get("families") if isinstance(tax.get("families"), dict) else {}
    family_of = {str(f.get("index")): str(f.get("family") or "")
                 for f in (tax.get("figures") or []) if isinstance(f, dict)}
    used: dict[str, set[str]] = {family: set() for family in order}
    panels: dict[str, int] = {family: 0 for family in order}
    for figure in map_doc.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            atlas = str(panel.get("atlas") or "")
            family = family_of.get(atlas, "")
            if family in used:
                used[family].add(atlas)
                panels[family] += 1
    lines = ["## 家族覆盖", "",
             "> 113 型按 7 族组织。逐族写用/不用理由：未用族写 why_not，",
             "> 已用族写为什么没有选同族的其它型；不要为了凑型而硬换图。", "",
             "| 家族 | 已用图型 | 面板数 | 用/不用理由 |",
             "|---|---|---:|---|"]
    for family in order:
        label = str((meta.get(family) or {}).get("label") or family)
        used_text = "、".join(sorted(used[family])) or "—"
        lines.append(f"| {label} `{family}` | {used_text} | {panels[family]} | _待填_ |")
    lines.append("")
    return lines


def _claim_type_coverage(map_doc: dict, claims_doc: dict | None) -> list[str]:
    if not isinstance(claims_doc, dict):
        return []
    claims = [c for c in (claims_doc.get("claims") or []) if isinstance(c, dict)]
    if not claims:
        return []
    try:
        tax = json.loads(TAXONOMY.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        tax = {}
    family_of = {str(f.get("index")): str(f.get("family") or "")
                 for f in (tax.get("figures") or []) if isinstance(f, dict)}
    panel_families: dict[str, set[str]] = {}
    for figure in map_doc.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            cid = str(panel.get("claim_id") or "")
            family = family_of.get(str(panel.get("atlas") or ""), "")
            if cid and family:
                panel_families.setdefault(cid, set()).add(family)
    lines = ["## claim 类型覆盖", "",
             "> 12 类词表里实际出现的类型逐行写：落在哪个家族、为什么。",
             "> 未覆盖的类型写 diversity_exception。", "",
             "| claim | 类型/证据形态 | 面板家族 | 理由 |",
             "|---|---|---|---|"]
    for claim in claims:
        cid = str(claim.get("claim_id") or "")
        families = "、".join(sorted(panel_families.get(cid, set()))) or "—"
        lines.append(
            f"| `{cid}` | {claim.get('claim_type')}/{claim.get('evidence_shape')} | "
            f"{families} | _待填_ |")
    lines.append("")
    return lines


def _cell(value) -> str:
    text = str(value or "").replace("\\", "\\\\").replace("|", "\\|")
    return " ".join(text.split())


def _design_section(map_doc: dict, plan_doc: dict | None) -> list[str]:
    """Static design audit of scene panels, generated before rendering."""
    import design_review
    entries = design_review.scene_panels(map_doc, plan_doc)
    if not entries:
        return []
    rows = design_review.collect(map_doc, plan_doc)
    lines = ["## 设计检查", "",
             "> 渲染前静态审计：`compile_scene` → `geom_design.audit_spec`；"
             "宽度取 `panel_plan.json` 的 `rect_mm[2]`。",
             "> hard 会在 `figures/make_figures.py` 渲染时阻断；soft 不阻断，"
             "但必须留在此表。",
             "> 本表由 build_visual_review.py 生成，不要手改；改过 "
             "scene/synth.ir 后重跑本脚本刷新。", ""]
    if not rows:
        lines += [f"> 审计 {len(entries)} 个 scene/合成示意面板：无设计问题。", ""]
        return lines
    lines += ["| figure_id | panel_id | atlas | severity | code | detail |",
              "|---|---|---|---|---|---|"]
    for row in rows:
        lines.append("| " + " | ".join(
            _cell(row.get(key)) for key in
            ("figure_id", "panel_id", "atlas", "severity", "code", "detail"))
            + " |")
    lines.append("")
    return lines


DESIGN_HEADING = re.compile(r"^#{2,4}\s*设计检查")
OUTSIDE_HEADING = re.compile(r"^#{2,4}\s*框外警告")
ASPECT_HEADING = re.compile(r"^#{2,4}\s*宽高比提醒")
FAMILY_HEADING = re.compile(r"^#{2,4}\s*家族覆盖")
ANY_HEADING = re.compile(r"^#{1,4}\s+\S")


def _replace_section(existing: str, heading: re.Pattern, section: str,
                     *, before: re.Pattern | None = None) -> str:
    """Replace one generated block; keep the AI's prose intact."""
    lines = existing.splitlines()
    block = section.strip().splitlines()
    start = None
    for index, line in enumerate(lines):
        if heading.match(line.strip()):
            start = index
            break
    if start is not None:
        end = len(lines)
        for index in range(start + 1, len(lines)):
            if ANY_HEADING.match(lines[index].strip()):
                end = index
                break
        head, tail = lines[:start], lines[end:]
        if block:
            new = head + block + [""] + tail
        else:
            while head and not head[-1].strip():
                head.pop()
            new = head + ([""] if tail else []) + tail
    else:
        if not block:
            return existing
        insert_at = None
        if before is not None:
            for index, line in enumerate(lines):
                if before.match(line.strip()):
                    insert_at = index
                    break
        if insert_at is None:
            new = lines + ([""] if lines and lines[-1].strip() else []) + block
        else:
            new = lines[:insert_at] + block + [""] + lines[insert_at:]
    return "\n".join(new).rstrip() + "\n"


def refresh_design(existing: str, section: str) -> str:
    """Replace only the ``## 设计检查`` block; keep the AI's prose intact.

    ``section`` is the freshly generated design section (empty when the
    workspace has no scene panels, in which case the old block is removed).
    """
    return _replace_section(existing, DESIGN_HEADING, section,
                            before=FAMILY_HEADING)


def refresh_outside(existing: str, section: str) -> str:
    """Replace the ``## 框外警告`` block generated from the warnings ledger."""
    return _replace_section(existing, OUTSIDE_HEADING, section,
                            before=FAMILY_HEADING)


def refresh_aspect(existing: str, section: str) -> str:
    """Replace the ``## 宽高比提醒`` block generated from ``check_panel_aspect``."""
    return _replace_section(existing, ASPECT_HEADING, section,
                            before=FAMILY_HEADING)


def _aspect_section(map_doc: dict, plan_doc: dict | None) -> list[str]:
    """Soft aspect advisories from ``check_panel_aspect`` (omitted when clean)."""
    if not isinstance(plan_doc, dict):
        return []
    try:
        tax = json.loads(TAXONOMY.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    family_of = {
        str(row.get("index")): str(row.get("family") or "")
        for row in (tax.get("figures") or [])
        if isinstance(row, dict) and row.get("index")
    }
    try:
        import check_panel_aspect
        result = check_panel_aspect.check(map_doc, plan_doc, family_of)
    except Exception:  # noqa: BLE001
        return []
    advisories = result.get("advisories") or []
    if not advisories:
        return []
    lines = [
        "## 宽高比提醒",
        "",
        "> 来自 `check_panel_aspect.py`：面板宽高比/表位占用的软提醒（不阻断，建议优先调小格或并排）。",
        "",
        "| where | code | message |",
        "|---|---|---|",
    ]
    for row in advisories:
        lines.append(
            "| " + " | ".join(_cell(row.get(k)) for k in ("where", "code", "message")) + " |"
        )
    lines.append("")
    return lines


def _warning_records(warnings_doc) -> list[dict]:
    """Accept both the canonical dict ledger and a bare list of records.

    ⑦-authored scripts have written both shapes; the consumer must not make
    the difference between an empty ledger and a crash.
    """
    if isinstance(warnings_doc, list):
        return [row for row in warnings_doc if isinstance(row, dict)]
    if isinstance(warnings_doc, dict):
        return [row for row in (warnings_doc.get("warnings") or [])
                if isinstance(row, dict)]
    return []


def _outside_section(warnings_doc) -> list[str]:
    """Render the soft canvas-overflow ledger for ⑧ to read."""
    if not isinstance(warnings_doc, (dict, list)):
        return []
    records = _warning_records(warnings_doc)
    lines = ["## 框外警告", "",
             "> 来自 `figures/OUTSIDE_WARNINGS.json`：单面板图例越出画布的软警告，"
             "不阻断渲染，但导出会被裁切。",
             "> 本表由 build_visual_review.py 生成；要消掉记录应给该 atlas 加"
             " `outside_mm` 预留或改 panel 尺寸，不要手删本表。", ""]
    if not records:
        lines += ["> 本工作区没有框外警告。", ""]
        return lines
    header = ["figure_id", "panel_id", "atlas", "kind", "overflow_mm"]
    lines += ["| " + " | ".join(header) + " |",
              "|" + "---|" * len(header)]
    for row in records:
        lines.append("| " + " | ".join(
            _cell(row.get(key)) for key in header) + " |")
    lines.append("")
    return lines


def build(map_doc: dict, plan_doc: dict | None = None,
          claims_doc: dict | None = None,
          warnings_doc: dict | None = None) -> str:
    plan_by_fid = {}
    if plan_doc:
        plan_by_fid = {str(f.get("figure_id")): f
                       for f in plan_doc.get("figures") or []
                       if isinstance(f, dict)}
    lines = ["# 视觉复核", "",
             "> 每张主图写：claim、面板角色、编码/颜色选择、重复理由。",
             "> 把 `_待填_` 全部替换成具体理由；⑧ 的 director gate 会检查。", ""]
    for figure in map_doc.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        if not fid:
            continue
        plan = plan_by_fid.get(fid) or {}
        panels = figure.get("panels") or []
        lines += [f"## {fid}", "",
                  f"- claim：{figure.get('primary_claim') or '_待填_'}",
                  f"- 图级：{figure.get('figure_level', 'main')}；"
                  f"尺寸 {figure.get('width_mm') or plan.get('width_mm') or 160:g}"
                  f"×{figure.get('height_mm') or plan.get('height_mm') or 100:g} mm",
                  f"- 面板：" + "；".join(
                      f"{p.get('panel_id')}={p.get('role')}/{p.get('atlas')}"
                      for p in panels if isinstance(p, dict)),
                  f"- 颜色：{figure.get('color_family') or '_待填_'}",
                  f"- 重复理由：{figure.get('why_repeated') or '无'}", "",
                  f"- 构图说明：_待填_", ""]
        if figure.get("explanation"):
            project = HERE.parents[2]
            if str(project) not in sys.path:
                sys.path.insert(0, str(project))
            from lib.visualization.explanation import report_lines
            lines += report_lines(figure)
    lines += _design_section(map_doc, plan_doc)
    lines += _outside_section(warnings_doc)
    lines += _aspect_section(map_doc, plan_doc)
    lines += _family_coverage(map_doc)
    lines += _claim_type_coverage(map_doc, claims_doc)
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--plan")
    ap.add_argument("--claims")
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--refresh-design", action="store_true",
                    help="只替换「## 设计检查」「## 框外警告」两节，"
                         "保留手写复核文字")
    args = ap.parse_args(argv)
    out = Path(args.out)
    try:
        map_doc = _load(Path(args.map_path))
        plan_doc = _load(Path(args.plan)) if args.plan else None
        claims_path = Path(args.claims) if args.claims else (
            Path(args.map_path).parent / "CLAIMS.json")
        claims_doc = _load(claims_path) if claims_path.is_file() else None
        warnings_path = (Path(args.map_path).parent.parent
                         / "figures" / "OUTSIDE_WARNINGS.json")
        warnings_doc = _load(warnings_path) if warnings_path.is_file() else None
        if out.exists() and args.refresh_design:
            design = "\n".join(_design_section(map_doc, plan_doc)).strip()
            outside = "\n".join(_outside_section(warnings_doc)).strip()
            aspect = "\n".join(_aspect_section(map_doc, plan_doc)).strip()
            existing = out.read_text(encoding="utf-8", errors="replace")
            existing = refresh_design(existing, design)
            existing = refresh_outside(existing, outside)
            out.write_text(refresh_aspect(existing, aspect), encoding="utf-8")
            print(out)
            return 0
        if out.exists() and not args.force:
            print(f"{out} 已存在；加 --force 才覆盖，或 --refresh-design 只刷设计表")
            return 1
        text = build(map_doc, plan_doc, claims_doc, warnings_doc)
    except (OSError, ValueError) as exc:
        print(f"visual review: {exc}")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
