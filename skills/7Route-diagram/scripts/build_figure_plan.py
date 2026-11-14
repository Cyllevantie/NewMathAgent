# -*- coding: utf-8 -*-
"""Build the first cut of ``reports/FIGURE_PLAN.md`` from the rendered figures.

Why this exists
---------------
The final figure plan is a ⑦ artifact (body/appendix placement, ``body_must``,
and which spec a figure_map main figure / composite absorbed).  Asking the
agent to hand-type every row makes the plan drift from
``figures/manifest.json`` and ``figures/spec/*.json``.
This script emits a deterministic draft; ⑦ then edits only the editorial
columns (``章节`` / ``放置`` / ``备注``) and runs ``check_figure_plan.py``.

Ownership
---------
* ``reports/FIGURE_TASKS.md`` is the ④ task list (what to draw, claims,
  candidates).  ⑦ reads it.
* ``reports/FIGURE_PLAN.md`` is the ⑦ final plan (what was actually rendered,
  what was absorbed by a main figure / composite, and where it belongs).
  ⑨/⑭ read it.

The script never overwrites an existing plan unless ``--force`` is passed:
the plan carries editorial judgement, not just machine facts.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[3]
PLAN_REL = "reports/FIGURE_PLAN.md"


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
    path = root / "skills" / "research-figures" / "data-figures" / "scripts" / "check_figure_mix.py"
    if not path.is_file():
        # Tests / a bare workspace may not carry skills/; the framework copy
        # still parses the workspace's plate scripts correctly.
        path = ROOT_DEFAULT / "skills" / "research-figures" / "data-figures" / "scripts" / "check_figure_mix.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("fma_figure_mix_for_plan", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _meta_size(root: Path, fid: str) -> tuple[float | None, float | None]:
    meta = _load(root / "figures" / f"{fid}.meta.json", {}) or {}
    try:
        return float(meta["width_mm"]), float(meta["height_mm"])
    except (KeyError, TypeError, ValueError):
        return None, None


def _spec_claim(spec: dict) -> str:
    for key in ("claim", "caption"):
        value = str(spec.get(key) or "").strip()
        if value:
            return value
    return ""


_MAIN_IDS: set[str] = set()
_MAP_SECTIONS: dict[str, str] = {}


def _kind(fid: str) -> str:
    if fid == "fig_roadmap":
        return "roadmap"
    if fid in _MAIN_IDS:
        return "main"
    if fid.endswith("_plate"):
        return "plate"
    if fid.startswith(("fig_geometry", "fig_flow", "fig_model", "fig_pipeline",
                       "fig_index", "fig_decision")) or fid.endswith("_material"):
        return "schematic"
    if fid.startswith("fig_data") or fid in ("fig_sensory_profile", "fig_data_quality"):
        return "data"
    return "support"


def _section(fid: str) -> str:
    if fid in _MAP_SECTIONS:
        return _MAP_SECTIONS[fid]
    if fid == "fig_roadmap":
        return "问题重述后、问题分析前"
    if fid.startswith("fig_q1"):
        return "问题一结果"
    if fid.startswith("fig_q2"):
        return "问题二结果"
    if fid.startswith("fig_q3"):
        return "问题三结果"
    if fid.startswith("fig_geometry"):
        return "模型建立"
    if fid.startswith(("fig_data", "fig_sensory")):
        return "数据预处理"
    return "结果分析"


def _body_must(fid: str, kind: str) -> bool:
    if kind in ("roadmap", "main", "plate", "schematic"):
        return True
    return False


def _escape_cell(text: str) -> str:
    # A claim copied from a JSON string may contain newlines; a raw newline
    # breaks the Markdown row and makes the checker see a 3-column line.
    return " ".join(str(text).split()).replace("|", r"\|")


def _row(fid: str, kind: str, claim: str, placement: str, section: str,
         size: str, body_must: bool, absorbed_by: str, note: str) -> str:
    return ("| " + " | ".join(_escape_cell(x) for x in (
        fid, kind, claim, placement, section, size,
        "true" if body_must else "false", absorbed_by, note)) + " |")


def build(root: Path) -> tuple[str, list[str]]:
    """Return (markdown, warnings)."""
    warnings: list[str] = []
    _MAIN_IDS.clear()
    _MAP_SECTIONS.clear()
    figure_map = _figure_map(root)
    for item in (figure_map.get("figures") or []) if isinstance(figure_map, dict) else []:
        if not isinstance(item, dict):
            continue
        fid = str(item.get("figure_id") or "").strip()
        if not fid:
            continue
        if str(item.get("figure_level") or "main") == "main":
            _MAIN_IDS.add(fid)
        section = str(item.get("section") or "").strip()
        if section:
            _MAP_SECTIONS[fid] = section
    manifest_path = root / "figures" / "manifest.json"
    manifest = _load(manifest_path, None)
    if manifest is None:
        warnings.append("figures/manifest.json 缺失或不可读")
        manifest = {}
    elif not isinstance(manifest, dict):
        warnings.append("figures/manifest.json 不是对象")
        manifest = {}
    figures = manifest.get("figures") or {}
    if not isinstance(figures, dict):
        warnings.append("figures/manifest.json 的 figures 不是对象")
        figures = {}
    included: dict[str, dict] = {}
    for fid, entry in figures.items():
        if not isinstance(entry, dict):
            warnings.append(f"{fid}: manifest 条目不是对象，跳过")
            continue
        if bool(entry.get("included", True)):
            included[fid] = entry
    specs = {}
    for path in sorted((root / "figures" / "spec").glob("*.json")):
        spec = _load(path, None)
        if not isinstance(spec, dict):
            warnings.append(f"{path.stem}: spec 不是对象，跳过")
            continue
        specs[str(spec.get("figure_id") or path.stem)] = spec
    composite_plan = _load(root / "figures" / "composite_plan.json", {}) or {}
    if not isinstance(composite_plan, dict):
        warnings.append("figures/composite_plan.json 不是对象，忽略")
        composite_plan = {}
    raw_absorbed = composite_plan.get("absorbed_bundles") or {}
    if not isinstance(raw_absorbed, dict):
        warnings.append("figures/composite_plan.json 的 absorbed_bundles 不是对象，忽略")
        raw_absorbed = {}
    absorbed_map = {str(k): str(v) for k, v in raw_absorbed.items()}
    # figure_map's absorbed_bundles are claim coverage declared by ⑦; a bundle
    # named here is carried by the main figure and must not become its own row.
    for item in (figure_map.get("figures") or []) if isinstance(figure_map, dict) else []:
        if not isinstance(item, dict):
            continue
        owner = str(item.get("figure_id") or "").strip()
        for bundle in item.get("absorbed_bundles") or []:
            if owner and str(bundle).strip():
                absorbed_map[str(bundle)] = owner
    for fid in sorted(_MAIN_IDS - set(included)):
        warnings.append(f"{fid}: figure_map 的 main 图没有登记到 figures/manifest.json")
    excluded = {fid for fid, entry in figures.items()
                if isinstance(entry, dict) and not bool(entry.get("included", True))}
    for fid in sorted(set(specs) & excluded):
        warnings.append(
            f"{fid}: 有 spec 的图不能 included=false；渲染并登记（正文/附录可选），"
            f"或由 ④ 删除 spec/bundle")
    for fid in sorted({str(fid) for fid in excluded
                       if _kind(str(fid)) in ("roadmap", "main", "plate", "schematic")}):
        warnings.append(f"{fid}: body_must 图不能 included=false（必须进正文）")

    mix = _load_check_mix(root)
    owners: dict[str, dict] = {}
    if mix is not None:
        try:
            owners = mix._plate_bundles(root)  # bundle name -> {plate, ...}
        except Exception as exc:  # noqa: BLE001 - a plan draft must still emit
            warnings.append(f"无法解析 plate 归属（{type(exc).__name__}: {exc}）")
    # `_plate_bundles` reports the script name (plate_q1.py); the manifest is
    # keyed by the rendered figure id (fig_q1_plate).  Map one to the other.
    script_to_fid: dict[str, str] = {}
    for fid, entry in included.items():
        script = Path(str((entry or {}).get("script") or "")).name
        if script:
            script_to_fid[script] = fid
    # A support figure that shares a bundle + fields with a plate is a second
    # view of the same claim.  Keep it as an appendix alternative by default;
    # ⑦ can promote it to body after visual review if it carries a distinct
    # claim the plate compresses.
    overlap_ids: set[str] = set()
    absorbed_ids: set[str] = set()
    if mix is not None:
        try:
            for note in mix._bundle_overlap_advisories(root):
                overlap_ids.add(str(note).split(":", 1)[0].strip())
            absorbed_ids = set(mix.duplicate_ids(root))
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"无法读取同源支撑图提示（{type(exc).__name__}: {exc}）")
    if absorbed_map:
        # A composite already carries these bundle claims; the bundle keeps its
        # spec/lock but is not a separate figure in the plan.
        absorbed_ids |= set(absorbed_map)

    rows: list[str] = []
    rendered_body = rendered_appendix = absorbed_count = 0
    area_mm2 = 0.0

    for fid in sorted(included):
        kind = _kind(fid)
        entry = included[fid] or {}
        claim = str(entry.get("claim") or "").strip()
        if not claim and fid in specs:
            claim = _spec_claim(specs[fid])
        w, h = _meta_size(root, fid)
        if w is None:
            try:
                w = float(entry.get("width_mm"))
            except (TypeError, ValueError):
                w = None
        if h is None:
            try:
                h = float(entry.get("height_mm"))
            except (TypeError, ValueError):
                h = None
        size = f"{w:g}×{h:g}" if (w is not None and h is not None) else "—"
        must = _body_must(fid, kind)
        placement = "body" if (must or fid not in overlap_ids) else "appendix"
        if placement == "body":
            rendered_body += 1
            if w is not None and h is not None:
                area_mm2 += w * h
        else:
            rendered_appendix += 1
        note = ("正文必插" if must else
                ("数据理解" if kind == "data" else
                 "支撑图；与主图同源，默认附录备选，⑦ 可按 claim 提升到正文"
                 if placement == "appendix" else
                 "支撑图；正文有空间则正文，否则可迁附录"))
        rows.append(_row(fid, kind, claim, placement, _section(fid), size,
                         must, "—", note))

    for fid in sorted(specs):
        if fid in included:
            continue
        spec = specs[fid]
        bundle = ""
        try:
            data = spec.get("data") or {}
            if isinstance(data, list):
                data = data[0] if data else {}
            bundle = Path(str((data or {}).get("path") or "")).stem
        except (AttributeError, IndexError, TypeError):
            bundle = ""
        # absorbed_bundles is keyed by bundle id, while the spec may use a
        # different figure id and point at that bundle through ``data.path``.
        absorbed_key = fid if fid in absorbed_ids else (
            bundle if bundle in absorbed_ids else None)
        if absorbed_key is None:
            # Not rendered, but not a full duplicate either: the spec has at
            # least one panel no main figure covers.  Do not silently call it
            # absorbed; ⑦ must render it (or ④ split it).
            warnings.append(
                f"{fid}: spec 没有对应成品图，且不是全量重复 —— 它有 panel 未被主图/合成图覆盖，"
                "⑦ 必须渲染它（或 ④ 把重复 panel 拆掉后重出 spec）")
            rows.append(_row(
                fid, "support", _spec_claim(spec), "body", _section(fid),
                "—", False, "—",
                "未渲染且非全量重复：保留其独立 panel；⑦ 渲染或 ④ 拆分"))
            continue
        plan_owner = absorbed_map.get(fid) or absorbed_map.get(bundle, "")
        if plan_owner and not plan_owner.endswith(".py"):
            owner = plan_owner            # composite id
        else:
            owner = ""
        owner_script = ((owners.get(bundle) or {}).get("plate")
                        if bundle else None) or plan_owner
        if not owner:
            owner = script_to_fid.get(str(owner_script or "").strip(), "")
        if not owner and owner_script:
            # Fallback for a plate registered without a script field:
            # plate_q1.py -> fig_q1_plate.
            stem = Path(str(owner_script)).stem
            if stem.startswith("plate_"):
                owner = f"fig_{stem[len('plate_'):]}_plate"
        if owner not in included:
            owner = ""
        elif _kind(owner) not in ("main", "plate", "support"):
            warnings.append(f"{fid}: 承载者 {owner} 既不是主图也不是合成图；"
                            f"absorbed_by 只能指向主图/合成图")
            owner = ""
        if not owner:
            warnings.append(f"{fid}: 没找到承载它的主图（absorbed_by 先写 —，⑦ 需补）")
        else:
            absorbed_count += 1
        placement = "body"
        rows.append(_row(
            fid, "support", _spec_claim(spec), placement,
            _section(owner or fid), "—", False, owner or "—",
            f"由 {owner or '（待补）'} 承载；不单独出图"))

    rendered = rendered_body + rendered_appendix
    header = [
        "# 图计划（⑦ 产）",
        "",
        "> 由 `build_figure_plan.py` 生成初稿；⑦ 按视觉复核结果修 `章节` / `放置` / `备注`。",
        "> `absorbed_by` 非 `—` 表示该 spec 不单独出图，claim 由对应主图或合成图承载，不要把它的 PDF 再插进论文。",
        "> `body_must: true` 的图（路线图、每问主图、题意/几何示意图）**必须出现在正文、永远不能**迁进附录；"
        "`body_must=false` 的可选图正文/附录都可以（同一张不能两边各放一次）。",
        "",
        f"- 成品图：{rendered}（正文 {rendered_body} / 附录 {rendered_appendix}）；"
        f"被吸收 spec：{absorbed_count}（不单独出图）",
        f"- 正文图面（按 placement=body 估算）：{area_mm2:,.0f} mm² ≈ "
        f"{area_mm2 / (163.2 * 259.3):.2f} 个版心页"
        "（按版心 163.2×259.3 mm；图注与上下留白另计；可选图实际放正文/附录由 ⑨ 定）",
        "",
        "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    return "\n".join(header + rows) + "\n", warnings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build a draft reports/FIGURE_PLAN.md")
    ap.add_argument("--root", default=str(ROOT_DEFAULT))
    ap.add_argument("--write", action="store_true", help="write the plan file")
    ap.add_argument("--force", action="store_true", help="overwrite an existing plan")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    plan = root / PLAN_REL
    if plan.exists() and not args.force:
        data = {"ok": True, "path": PLAN_REL, "written": False,
                "reason": "plan exists; pass --force to overwrite"}
        print(json.dumps(data, ensure_ascii=False) if args.json else
              f"{PLAN_REL} 已存在；保留原计划（要重生成加 --force）")
        return 0
    text, warnings = build(root)
    if args.write:
        plan.parent.mkdir(parents=True, exist_ok=True)
        plan.write_text(text, encoding="utf-8")
    if args.json:
        print(json.dumps({"ok": True, "path": PLAN_REL, "written": bool(args.write),
                          "warnings": warnings, "text": None if args.write else text},
                         ensure_ascii=False))
    else:
        if args.write:
            print(f"wrote {PLAN_REL} ({len(text.splitlines())} lines)")
        else:
            print(text)
        for warning in warnings:
            print(f"WARN: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
