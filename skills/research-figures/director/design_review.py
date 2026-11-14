# -*- coding: utf-8 -*-
"""Static design audit for scene-bearing panels (no rendering, no pixels).

The review is generated before ``make_figures`` runs, so render-time
``design_issues`` are not available yet.  This module runs the same
``compile_scene`` + ``audit_spec`` pair the render path uses, with the panel
width from ``panel_plan.json``, and returns rows for ``VISUAL_REVIEW.md``.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def _panel_widths(plan_doc: dict | None) -> dict[tuple[str, str], float]:
    widths: dict[tuple[str, str], float] = {}
    for figure in (plan_doc or {}).get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            rect = panel.get("rect_mm") or []
            if isinstance(rect, list) and len(rect) == 4:
                widths[(fid, str(panel.get("panel_id") or ""))] = float(rect[2])
    return widths


def _scene_of(panel: dict) -> tuple[dict | None, str]:
    """Return (scene, atlas_kind) for literal or synth scene panels."""
    atlas = str(panel.get("atlas") or "")
    if atlas == "custom:scene" and isinstance(panel.get("scene"), dict):
        return panel["scene"], "custom:scene"
    synth = panel.get("synth")
    if not isinstance(synth, dict):
        return None, ""
    mark = (synth.get("ir") or {}).get("mark") or {}
    if mark.get("type") != "schematic" or mark.get("kind") != "scene":
        return None, ""
    params = dict(mark.get("params") or {})
    extra = synth.get("params")
    if isinstance(extra, dict) and extra:
        # build_specs merges synth.params into mark.params before writing the
        # spec; mirror that here so review and render audit the same scene.
        params = {**params, **extra}
    return params, atlas


def scene_panels(map_doc: dict, plan_doc: dict | None = None) -> list[dict]:
    """One entry per scene-bearing panel, with the width used for layout."""
    widths = _panel_widths(plan_doc)
    out = []
    for figure in (map_doc or {}).get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            scene, atlas = _scene_of(panel)
            if scene is None:
                continue
            pid = str(panel.get("panel_id") or "")
            width = widths.get((fid, pid))
            if width is None:
                options = panel.get("options") or {}
                width = float(options.get("width_mm")
                              or figure.get("width_mm") or 160.0)
            out.append({"figure_id": fid, "panel_id": pid,
                        "atlas": atlas, "scene": scene,
                        "width_mm": float(width)})
    return out


def collect(map_doc: dict, plan_doc: dict | None = None) -> list[dict]:
    """Audit every scene panel; rows are hard-first, then document order."""
    from geom_design import audit_spec
    from scene_compiler import compile_scene

    rows: list[dict] = []
    for entry in scene_panels(map_doc, plan_doc):
        try:
            spec = compile_scene(entry["scene"], width_mm=entry["width_mm"])
            issues = audit_spec(spec, width_mm=entry["width_mm"])
        except (KeyError, TypeError, ValueError) as exc:
            rows.append({
                "figure_id": entry["figure_id"],
                "panel_id": entry["panel_id"],
                "atlas": entry["atlas"],
                "severity": "hard",
                "code": "scene_compile_error",
                "detail": f"{type(exc).__name__}: {exc}",
            })
            continue
        for issue in issues:
            rows.append({
                "figure_id": entry["figure_id"],
                "panel_id": entry["panel_id"],
                "atlas": entry["atlas"],
                "severity": str(issue.get("severity") or "soft"),
                "code": str(issue.get("code") or ""),
                "detail": str(issue.get("detail") or ""),
            })
    order = {"hard": 0, "soft": 1}
    rows.sort(key=lambda row: order.get(row["severity"], 2))
    return rows
