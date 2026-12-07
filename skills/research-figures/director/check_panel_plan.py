# -*- coding: utf-8 -*-
"""Check ``reports/panel_plan.json`` against ``figure_map.json``.

Hard rules:
* every figure_map figure/panel has exactly one plan entry, and vice versa;
* panel role / claim_id / atlas / fields stay aligned;
* each panel rectangle is inside its figure's millimetre canvas;
* two main figures may not share the exact same axes_mm signature unless
  ``layout_exception`` explains it.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from director.check_common import PANEL_ROLES
    from director import build_panel_plan as _plan
except ModuleNotFoundError:  # script mode
    from check_common import PANEL_ROLES
    import build_panel_plan as _plan


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _signature(rects: list[list[float]]) -> str:
    ordered = sorted((tuple(float(v) for v in rect) for rect in rects))
    return "|".join(",".join(f"{v:.1f}" for v in rect) for rect in ordered)


def check(map_doc: dict, plan_doc: dict) -> dict:
    issues: list[str] = []
    advisories: list[str] = []
    counts = {"figures": 0, "panels": 0, "layouts": 0}

    figures = [f for f in map_doc.get("figures") or [] if isinstance(f, dict)]
    plans = [f for f in plan_doc.get("figures") or [] if isinstance(f, dict)]
    plan_by_fid = {str(f.get("figure_id")): f for f in plans if f.get("figure_id")}
    map_ids = {str(f.get("figure_id")) for f in figures if f.get("figure_id")}

    for fid in sorted(set(plan_by_fid) - map_ids):
        issues.append(f"{fid}: panel_plan 有图，但 figure_map 没有")

    signatures: dict[str, list[str]] = {}
    for figure in figures:
        fid = str(figure.get("figure_id") or "")
        if not fid:
            continue
        counts["figures"] += 1
        plan = plan_by_fid.get(fid)
        if plan is None:
            issues.append(f"{fid}: 缺 panel_plan 条目")
            continue
        width = float(plan.get("width_mm") or figure.get("width_mm") or 160.0)
        height = float(plan.get("height_mm") or figure.get("height_mm") or 100.0)
        raw_panels = figure.get("panels") or []
        panel_map = {str(p.get("panel_id")): p for p in raw_panels
                     if isinstance(p, dict) and p.get("panel_id")}
        plan_panels = [p for p in plan.get("panels") or [] if isinstance(p, dict)]
        plan_panel_map = {str(p.get("panel_id")): p for p in plan_panels
                          if p.get("panel_id")}
        for pid in sorted(set(panel_map) - set(plan_panel_map)):
            issues.append(f"{fid}/{pid}: 缺 panel_plan 面板")
        for pid in sorted(set(plan_panel_map) - set(panel_map)):
            issues.append(f"{fid}/{pid}: panel_plan 有面板，但 figure_map 没有")

        rects = []
        for pid, panel in sorted(panel_map.items()):
            counts["panels"] += 1
            planned = plan_panel_map.get(pid) or {}
            role = planned.get("role")
            if role not in PANEL_ROLES:
                issues.append(f"{fid}/{pid}: role {role!r} 非法")
            if str(planned.get("claim_id") or "") != str(panel.get("claim_id") or ""):
                issues.append(f"{fid}/{pid}: claim_id 与 figure_map 不一致")
            if str(planned.get("atlas") or "") != str(panel.get("atlas") or ""):
                issues.append(f"{fid}/{pid}: atlas 与 figure_map 不一致")
            if list(planned.get("fields") or []) != list(panel.get("fields") or []):
                issues.append(f"{fid}/{pid}: fields 与 figure_map 不一致")
            if not str(planned.get("why") or "").strip():
                issues.append(f"{fid}/{pid}: why 不能为空")
            rect = planned.get("rect_mm") or []
            if len(rect) != 4:
                advisories.append(f"{fid}/{pid}: rect_mm 未填（>4 面板时由 ⑦ 自定）")
                continue
            try:
                x, y, w, h = (float(v) for v in rect)
            except (TypeError, ValueError):
                issues.append(f"{fid}/{pid}: rect_mm 必须是四个数字")
                continue
            if w <= 0 or h <= 0:
                issues.append(f"{fid}/{pid}: rect_mm 宽高必须为正")
            if x < -1e-6 or y < -1e-6 or x + w > width + 1e-6 or y + h > height + 1e-6:
                issues.append(f"{fid}/{pid}: rect_mm 超出 {width:g}×{height:g} mm 画布")
            rects.append([x, y, w, h])

        if rects:
            counts["layouts"] += 1
            sig = _signature(rects)
            stored = str(plan.get("layout_signature") or "")
            if stored and stored != sig:
                issues.append(f"{fid}: layout_signature 与 rect_mm 不一致")
            layout = figure.get("layout") if isinstance(figure.get("layout"), dict) else {}
            if str(layout.get("mode") or "") == "stack":
                medium, cache = _plan._medium_map(), {}
                edges = []
                for pid, panel in sorted(panel_map.items()):
                    planned = (plan_panel_map.get(pid) or {}).get("rect_mm") or []
                    if len(planned) != 4:
                        continue
                    l, _b, w, _h = _plan._axes_fraction(
                        _plan.ATLAS, str(panel.get("atlas") or ""), medium, cache)
                    left = float(planned[0]) + l * float(planned[2])
                    edges.append((left, left + w * float(planned[2])))
                if len(edges) > 1:
                    lefts = {round(e[0], 3) for e in edges}
                    rights = {round(e[1], 3) for e in edges}
                    if max(lefts) - min(lefts) > 0.5 or max(rights) - min(rights) > 0.5:
                        issues.append(
                            f"{fid}: stack 布局的 axes 左/右边未对齐"
                            f"（left {sorted(lefts)}，right {sorted(rights)}）")
            layout_mode = str(layout.get("mode") or "")
            if (str(plan.get("figure_level") or figure.get("figure_level") or "main") == "main"
                    and len(rects) > 1
                    and layout_mode not in {"single", "side_by_side", "stack"}):
                signatures.setdefault(sig, []).append(fid)
        elif str(plan.get("figure_level") or figure.get("figure_level") or "main") == "main":
            advisories.append(f"{fid}: main 图没有完整 rect_mm，无法比较布局签名")

    for sig, fids in signatures.items():
        if len(fids) <= 1:
            continue
        for fid in fids:
            plan = plan_by_fid.get(fid) or {}
            if not str(plan.get("layout_exception") or "").strip():
                issues.append(
                    f"{fid}: 与 {', '.join(x for x in fids if x != fid)} "
                    "的 axes_mm 布局签名完全相同；要么改布局，要么写 layout_exception")

    return {"checker": "check_panel_plan", "issues": issues,
            "advisories": advisories, "counts": counts,
            "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        result = check(_load(Path(args.map_path)), _load(Path(args.plan)))
    except (OSError, ValueError) as exc:
        result = {"checker": "check_panel_plan", "issues": [str(exc)],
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
