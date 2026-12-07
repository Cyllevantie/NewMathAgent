#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Draft 3–4 panel compositions from atlas + adaptation recipes.

Two layers:

* the original custom-threshold pass adds ``custom:threshold_timeline`` /
  ``custom:ecdf`` where a D95 panel supplies series + level;
* the description-first pass (``_apply_intent``) reads the claim's purpose
  tags and asks ``adapt_recipes`` for a panel whose template grammar matches.
  A recipe may assemble a derived bundle (difference bars for D62, threshold
  front for D66, event times for D29, paired values for D07), replace a
  redundant encoding, or fill a table figure's empty quadrant.

It writes a draft; it never overwrites ``reports/figure_map.json``.  The
director reviews the draft, then promotes it through build_specs/panel_plan.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_DATA_SCRIPTS = HERE.parent / "data-figures" / "scripts"
if str(_DATA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_DATA_SCRIPTS))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import adapt_recipes  # noqa: E402
import derive_views  # noqa: E402
from check_common import applicable_level  # noqa: E402
from view_bind import infer_field_map, missing_fields  # noqa: E402
import synthesis_candidates as synth_candidates  # noqa: E402

PANEL_LETTERS = "abcdefgh"
VIEW_FAMILY = {"D96": "field3d", "D97": "field3d", "D37": "distribution"}
_ATLAS_FAMILY: dict[str, str] | None = None


def _family_of(atlas: str) -> str:
    global _ATLAS_FAMILY
    if _ATLAS_FAMILY is None:
        try:
            data = _load(HERE.parent / "atlas" / "taxonomy.json")
        except (OSError, ValueError):
            data = {}
        _ATLAS_FAMILY = {str(row.get("index")): str(row.get("family") or "")
                         for row in data.get("figures") or []
                         if isinstance(row, dict)}
    return _ATLAS_FAMILY.get(str(atlas), "") or VIEW_FAMILY.get(str(atlas), "")
DISTRIBUTION_ATLAS = {"D11", "D12", "D13", "D35", "D36", "D37", "D52",
                      "D54", "D58", "D59"}


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _rejections(root: Path | None) -> set[tuple[str, str]]:
    if root is None:
        return set()
    path = Path(root) / "config" / "panel_rejections.json"
    try:
        data = _load(path)
    except (OSError, ValueError):
        return set()
    out = set()
    for item in data.get("reject") or []:
        if not isinstance(item, dict):
            continue
        atlas = str(item.get("atlas") or "")
        claim = str(item.get("claim_id") or "")
        if atlas:
            out.add((atlas, claim))
    return out


def _frozen_figures(doc: dict, root: Path | None) -> set[str]:
    """Figures with an explicit no_replacement rejection.

    Removing a panel is a deliberate editorial decision; the intent layer must
    not fill the freed slot with a different template in the same draft.
    """
    if root is None:
        return set()
    try:
        data = _load(Path(root) / "config" / "panel_rejections.json")
    except (OSError, ValueError):
        return set()
    keys = set()
    for item in data.get("reject") or []:
        if not isinstance(item, dict) or not item.get("no_replacement"):
            continue
        atlas = str(item.get("atlas") or "")
        claim = str(item.get("claim_id") or "")
        if atlas:
            keys.add((atlas, claim))
    if not keys:
        return set()
    frozen = set()
    for figure in doc.get("figures") or []:
        for panel in figure.get("panels") or []:
            key = (str(panel.get("atlas") or ""),
                   str(panel.get("claim_id") or ""))
            if key in keys:
                frozen.add(str(figure.get("figure_id") or ""))
                break
    return frozen


def _drop_rejected(doc: dict, root: Path | None) -> dict:
    rejected = _rejections(root)
    if not rejected:
        return doc
    for figure in doc.get("figures") or []:
        panels = []
        for panel in figure.get("panels") or []:
            key = (str(panel.get("atlas") or ""),
                   str(panel.get("claim_id") or ""))
            if key in rejected:
                continue
            panels.append(panel)
        if len(panels) != len(figure.get("panels") or []):
            figure["panels"] = panels
            figure["layout"] = _layout_for(panels, figure.get("layout") or {})
            previous = str(figure.get("compose_note") or "").strip()
            note = "removed rejected panels, draft, 未改原 figure_map。"
            figure["compose_note"] = f"{previous} {note}".strip()
    return doc


def _level(panel: dict):
    reference = (panel.get("options") or {}).get("reference")
    if isinstance(reference, dict) and reference.get("y") is not None:
        return float(reference["y"])
    level = (panel.get("field_map") or {}).get("level")
    if isinstance(level, dict) and "literal" in level:
        return float(level["literal"])
    if isinstance(level, (int, float)):
        return float(level)
    return None


def _series(panel: dict) -> dict | None:
    series = (panel.get("field_map") or {}).get("series")
    if not isinstance(series, dict):
        return None
    y = series.get("y")
    if not isinstance(y, list) or not y:
        return None
    return series


def _new_panel(existing: dict, atlas: str, field_map: dict, options: dict,
               why: str, family: str, panel_id: str) -> dict:
    return {
        "panel_id": panel_id,
        "role": "support",
        "claim_id": existing["claim_id"],
        "atlas": atlas,
        "bundle": existing.get("bundle"),
        "fields": list(existing.get("fields") or []),
        "field_map": field_map,
        "options": options,
        "why": why,
        "family": family,
    }


def _layout(n: int, existing: dict) -> dict:
    if n <= 2:
        return existing
    margins = existing.get("margin_mm") or {"left": 16, "right": 16,
                                            "top": 12, "bottom": 14}
    gap = existing.get("gap_mm", 10)
    if n == 3:
        return {"mode": "mosaic", "columns": 2, "rows": 2,
                "row_heights": [0.55, 0.45],
                "slots": [[0, 0, 1, 2], [1, 0, 1, 1], [1, 1, 1, 1]],
                "margin_mm": margins, "gap_mm": gap}
    return {"mode": "mosaic", "columns": 2, "rows": 2,
            "slots": [[0, 0, 1, 1], [0, 1, 1, 1],
                      [1, 0, 1, 1], [1, 1, 1, 1]],
            "margin_mm": margins, "gap_mm": gap}


def _grid_fields(panel: dict):
    fm = panel.get("field_map") or {}
    bundle = str(panel.get("bundle") or "")
    x, y, z = fm.get("x"), fm.get("y"), fm.get("z")
    if bundle and isinstance(x, str) and isinstance(y, str) and isinstance(z, str):
        return bundle, x, y, z
    return None


def _derived_view(root: Path, panel: dict, op: str, atlas: str,
                  name: str, panel_id: str) -> dict | None:
    grid = _grid_fields(panel)
    if grid is None:
        return None
    bundle, x, y, z = grid
    params = {"x": f"{bundle}:{x}"}
    if op == "profiles":
        params.update({"y": f"{bundle}:{y}", "n": 4})
    elif op == "points":
        params.update({"n": 1500})
    elif op == "groups":
        params.update({"axis": 0, "n": 3, "labels": f"{bundle}:{y}"})
    try:
        entry = derive_views.derive(root, name, op, f"{bundle}:{z}", params)
        with derive_views.open_npz(root, root / entry["path"]) as npz:
            fields = list(npz.files)
            labels = ([str(v) for v in npz["label"]]
                      if "label" in npz.files else [])
        field_map = infer_field_map(root, atlas, fields)
    except (OSError, ValueError):
        return None
    if missing_fields(root, atlas, fields):
        return None
    if atlas in {"D96"} and "series" in field_map and labels:
        field_map["series"]["label"] = labels
    options = {}
    if atlas == "D96":
        options = {"xlabel": str((panel.get("options") or {}).get("xlabel")
                                 or "位置"),
                   "batch_label": "批次",
                   "value_label": str((panel.get("options") or {}).get("ylabel")
                                      or "值")}
    elif atlas == "D97":
        options = {"xlabel": str((panel.get("options") or {}).get("xlabel")
                                 or "位置"),
                   "ylabel": str((panel.get("options") or {}).get("ylabel")
                                 or "值")}
    elif atlas == "D37":
        options = {"bins": 24,
                   "xlabel": str((panel.get("options") or {}).get("ylabel")
                                 or "值")}
    return {
        "panel_id": panel_id,
        "role": "support",
        "claim_id": panel.get("claim_id"),
        "atlas": atlas,
        "bundle": f"derived/{name}",
        "fields": fields,
        "field_map": field_map,
        "options": options,
        "family": VIEW_FAMILY[atlas],
        "why": (f"由 {panel.get('atlas')} 的 {z} 派生 {op} 视图，"
                "补充同一份数据的另一种编码。"),
    }


def _layout_for(panels: list[dict], existing: dict) -> dict:
    margins = existing.get("margin_mm") or {"left": 16, "right": 16,
                                            "top": 12, "bottom": 14}
    if isinstance(margins, dict) and any(
            str(p.get("atlas")) == "D46" for p in panels):
        # Tornado parameter names are long; reserve a real left margin.
        margins = dict(margins)
        margins["left"] = max(46.0, float(margins.get("left") or 16))
    gap = existing.get("gap_mm", 10)
    n = len(panels)
    if n <= 2:
        if existing.get("mode") in ("stack", "side_by_side"):
            return existing
        return {"mode": "stack", "gap_mm": gap, "margin_mm": margins}
    if n == 3:
        mechanism = any(str(p.get("role")) == "mechanism" for p in panels)
        if not mechanism and existing.get("mode") == "stack":
            # Three wide panels with long category labels need three rows;
            # a bottom two-column row would overlap the y labels.
            tall = any(str(p.get("atlas")) == "D46" for p in panels)
            return {"mode": "stack", "gap_mm": max(gap, 16 if tall else 10),
                    "margin_mm": margins}
        if not mechanism and existing.get("mode") == "side_by_side":
            # The first panel was a tall side-by-side hero; keep it tall and
            # put the two additions in a right-hand column instead of
            # flattening the hero into a wide strip.
            return {"mode": "mosaic", "columns": 2, "rows": 2,
                    "column_widths": [0.52, 0.48],
                    "slots": [[0, 0, 2, 1], [0, 1, 1, 1], [1, 1, 1, 1]],
                    "margin_mm": margins, "gap_mm": gap}
        slots = ([[0, 0, 1, 1], [0, 1, 1, 1], [1, 0, 1, 2]]
                 if mechanism else [[0, 0, 1, 2], [1, 0, 1, 1], [1, 1, 1, 1]])
        return {"mode": "mosaic", "columns": 2, "rows": 2,
                "row_heights": [0.5, 0.5], "slots": slots,
                "margin_mm": margins,
                "gap_mm": max(gap, 12) if mechanism else gap}
    table = any(str((p.get("options") or {}).get("kind") or "") == "table"
                for p in panels)
    return {"mode": "mosaic", "columns": 2, "rows": 2,
            "slots": [[0, 0, 1, 1], [0, 1, 1, 1],
                      [1, 0, 1, 1], [1, 1, 1, 1]],
            "margin_mm": margins,
            # The right-column y label sits in the inter-column gap; a table
            # figure's four equal cells need a little more of it.
            "gap_mm": max(gap, 16) if table else gap}


def _replace_sensitivity_pair(figure: dict, root: Path,
                              uses: Counter) -> bool:
    panels = figure.get("panels") or []
    d71 = [p for p in panels if str(p.get("atlas")) == "D71"]
    if len(d71) != 2 or uses.get("D68", 0) >= 2:
        return False
    bundle = str(d71[0].get("bundle") or "")
    values = [(p.get("field_map") or {}).get("values") for p in d71]
    if not bundle or not all(isinstance(v, str) for v in values):
        return False
    name = f"view_{figure.get('figure_id')}_sens".replace("-", "_")
    try:
        manifest = json.loads((root / "figures" / "DATA_MANIFEST.json")
                              .read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        manifest = {}
    meta = ((manifest.get("figures") or {}).get(bundle) or {})
    label_sources = [f"{bundle}:{adapt_recipes._sensitivity_label(meta, v)}"
                     for v in values]
    try:
        entry = derive_views.derive(
            root, name, "panels", f"{bundle}:{values[0]}",
            {"sources": [f"{bundle}:{v}" for v in values],
             "labels": label_sources})
        with derive_views.open_npz(root, root / entry["path"]) as npz:
            fields = list(npz.files)
        field_map = infer_field_map(root, "D68", fields)
    except (OSError, ValueError):
        return False
    if missing_fields(root, "D68", fields):
        return False
    keep = [p for p in panels if str(p.get("atlas")) != "D71"]
    keep.append({
        "panel_id": d71[0].get("panel_id"),
        "role": "comparison",
        "claim_id": d71[0].get("claim_id"),
        "atlas": "D68",
        "bundle": f"derived/{name}",
        "fields": fields,
        "field_map": field_map,
        "options": {"xlabel": "相对变化 / %", "ncols": 2},
        "family": "category",
        "why": "各组变体并排的小倍图，一个面板同时比较多组敏感性。",
    })
    figure["panels"] = keep
    figure["layout"] = _layout_for(keep, figure.get("layout") or {})
    uses["D71"] -= 2
    uses["D68"] += 1
    return True


def _apply_views(doc: dict, root: Path, frozen: set[str] | None = None) -> dict:
    out = copy.deepcopy(doc)
    uses = Counter(p.get("atlas") for f in out.get("figures") or []
                   for p in f.get("panels") or [])
    for figure in out.get("figures") or []:
        if str(figure.get("figure_id") or "") in (frozen or set()):
            continue
        if _replace_sensitivity_pair(figure, root, uses):
            continue
        # D37 histograms need a dedicated small slot and no 3-D subfigure
        # nearby; keep them off until the layout pass can guarantee that.
        continue
        panels = figure.get("panels") or []
        if len(panels) >= effective_max or explicit_compact:
            continue
        if uses.get("D37", 0) >= 2:
            continue
        if any(str(p.get("atlas")) in DISTRIBUTION_ATLAS for p in panels):
            continue
        source = next((p for p in panels if _grid_fields(p)), None)
        if source is None:
            continue
        used_ids = {str(p.get("panel_id")) for p in panels}
        pid = next((c for c in PANEL_LETTERS if c not in used_ids), None)
        if pid is None:
            continue
        name = f"view_{figure.get('figure_id')}_{pid}".replace("-", "_")
        derived = _derived_view(root, source, "groups", "D37", name, pid)
        if derived is None:
            continue
        panels.append(derived)
        uses["D37"] += 1
        figure["panels"] = panels
        figure["layout"] = _layout_for(panels, figure.get("layout") or {})
    return out


def _synth_candidates(figure: dict, claims: dict, manifest: dict,
                      used_atlas: set[str]) -> list[dict]:
    """Opt-in synthesis candidates for one figure (P3.2)."""
    figures = manifest.get("figures") or {}
    primary = str(figure.get("primary_claim") or "")
    existing = {str(p.get("atlas")) for p in figure.get("panels") or []
                if isinstance(p, dict)}
    out = []
    for cid in [primary] + [str(x) for x in
                            (figure.get("supporting_claim_ids") or [])]:
        claim = claims.get(cid)
        if not isinstance(claim, dict):
            continue
        for item in synth_candidates.candidates_for_claim(
                claim, figures, preferred_families=[]):
            atlas = str(item.get("atlas") or "")
            if not atlas or atlas in existing:
                continue
            level = str(item.get("applicable") or "")
            if level not in {"hero", "support"}:
                level = ""
            score = float(item.get("score") or 0.0)
            if cid == primary:
                score += 2.5
            if atlas in used_atlas:
                score -= 0.8
            panel = dict(item)
            template = str((item.get("synth") or {}).get("template") or "")
            panel.update({
                "claim_id": cid,
                "role": "hero" if level == "hero" else "support",
                "_score": round(score, 3),
                "_recipe": f"synth:{template}",
                "_hits": [],
                "_level": level,
                "why": (f"合成临时模板 {template}：{item.get('purpose') or ''}；"
                        "由 P1 计划生成，待 ⑦ 复核。"),
            })
            out.append(panel)
    return out


def _apply_intent(doc: dict, root: Path, claims_doc: dict,
                  manifest: dict, *, min_score: float = 3.0,
                  frozen: set[str] | None = None,
                  max_panels: int | None = None) -> dict:
    """Add or replace one panel using purpose-matched adaptation plans.

    Full figures only consider the existing custom-timeline replacement.
    """
    effective_max = 4 if max_panels is None else max(1, int(max_panels))
    claims = {str(c.get("claim_id")): c for c in claims_doc.get("claims") or []
              if isinstance(c, dict) and c.get("claim_id")}
    uses = Counter(p.get("atlas") for f in doc.get("figures") or []
                   for p in f.get("panels") or [])
    for figure in doc.get("figures") or []:
        if str(figure.get("figure_id") or "") in (frozen or set()):
            continue
        panels = list(figure.get("panels") or [])
        layout_mode = str((figure.get("layout") or {}).get("mode") or "")
        explicit_compact = layout_mode in {"single", "side_by_side"}
        has_timeline = any(str(panel.get("atlas")) == "custom:threshold_timeline"
                           for panel in panels)
        if (len(panels) >= effective_max or explicit_compact) and not has_timeline:
            continue
        has_table = any(str((p.get("options") or {}).get("kind") or "") == "table"
                        for p in panels)
        raw_candidates = adapt_recipes.candidates(
            root, figure, claims, manifest, used_atlas=set(uses))
        if synth_candidates.pool_enabled():
            raw_candidates += _synth_candidates(
                figure, claims, manifest, set(uses))
            raw_candidates.sort(
                key=lambda p: (-float(p.get("_score") or 0),
                               str(p.get("atlas") or ""),
                               str(p.get("claim_id") or "")))
        # A custom event timeline and D29 encode the same scale.  When D29
        # has several events to order, use the atlas grammar and keep the
        # custom primitive for the figure that only has two events.
        custom_index = next(
            (i for i, p in enumerate(panels)
             if str(p.get("atlas")) == "custom:threshold_timeline"), None)
        if custom_index is not None:
            event_panel = next(
                (c for c in raw_candidates
                 if c["atlas"] == "D29" and int(c.get("_events") or 0) >= 3),
                None)
            if event_panel is not None:
                old = panels[custom_index]
                chosen = dict(event_panel)
                chosen["panel_id"] = old.get("panel_id")
                chosen["role"] = old.get("role") or "support"
                recipe = str(chosen.pop("_recipe", "") or "event_timeline")
                chosen.pop("_score", None)
                chosen.pop("_hits", None)
                chosen.pop("_events", None)
                chosen.pop("_level", None)
                chosen["why"] = (f"{chosen['why']}（按用途描述替换 "
                                 f"{old.get('atlas')} → D29，{recipe}）")
                panels[custom_index] = chosen
                figure["panels"] = panels
                bundle = str(chosen.get("bundle") or "")
                absorbed = [str(x) for x in (figure.get("absorbed_bundles") or [])]
                if bundle and bundle not in absorbed:
                    absorbed.append(bundle)
                if absorbed:
                    figure["absorbed_bundles"] = absorbed
                figure["compose_note"] = (
                    f"按用途描述替换 {old.get('atlas')} → D29；"
                    "draft，未改原 figure_map。")
                uses["D29"] += 1
                continue
        if len(panels) >= effective_max or explicit_compact:
            continue
        candidates = [c for c in raw_candidates
                      if float(c.get("_score") or 0) >= min_score]
        if not candidates:
            continue
        existing = {str(p.get("atlas")) for p in panels}
        chosen = None
        replace_index = None
        primary = str(figure.get("primary_claim") or "")
        if has_table:
            # A 3-panel table figure has an empty quadrant; fill it with one
            # new visual family and switch to 2x2.  Do not replace the table
            # itself or add a second panel from an existing family.
            if len(panels) != 3:
                continue
            existing_families = {_family_of(p.get("atlas")) for p in panels}
            chosen = next(
                (c for c in candidates
                 if c["atlas"] not in existing
                 and str(c.get("family") or "") not in existing_families),
                None)
            if chosen is None:
                continue
        else:
            existing_families = {_family_of(p.get("atlas")) for p in panels}
            # Fill a 2-panel figure from its primary claim first; a supporting
            # claim's hero encoding used to win on raw score and could put a
            # moisture panel into a temperature figure.
            ordered_candidates = (
                [c for c in candidates if str(c.get("claim_id")) == primary]
                + [c for c in candidates if str(c.get("claim_id")) != primary])
            for candidate in ordered_candidates:
                if candidate["atlas"] in existing:
                    continue
                # D69 already is the multi-series convergence curve; D28
                # adds a single-curve reference line of the same data.
                if candidate["atlas"] == "D28" and "D69" in existing:
                    continue
                # Only a field-front recipe replaces an existing panel: it is
                # the same field, redrawn with the threshold boundary, so
                # keeping the old contour would duplicate the view.  A
                # line/event recipe adds a different scale and stays beside it.
                match = None
                if candidate.get("_recipe") == "field_front":
                    for index, panel in enumerate(panels):
                        if str(panel.get("claim_id")) != candidate["claim_id"]:
                            continue
                        claim = claims.get(str(candidate["claim_id"])) or {}
                        level = applicable_level(
                            candidate["atlas"],
                            str(claim.get("claim_type") or ""))
                        if panel.get("role") == "hero" and level != "hero":
                            continue
                        match = index
                        break
                if match is not None:
                    chosen, replace_index = candidate, match
                    break
                # A new panel is only added to a small figure and only for
                # the figure's primary claim; this keeps a 3-panel figure
                # from becoming a pile of supporting views.
                if len(panels) <= 2 and len(panels) < effective_max and not explicit_compact:
                    if str(candidate.get("claim_id")) == primary:
                        chosen = candidate
                        break
                    # A supporting claim may add a second encoding of the
                    # same visual family (e.g. D46 beside D68) when the
                    # candidate is a hero for that claim.
                    if str(candidate.get("_level") or "") == "hero" \
                            and str(candidate.get("family") or "") in existing_families:
                        chosen = candidate
                        break
        if chosen is None:
            continue
        chosen = dict(chosen)
        recipe = str(chosen.pop("_recipe", "") or chosen["atlas"])
        chosen.pop("_score", None)
        chosen.pop("_hits", None)
        chosen.pop("_level", None)
        chosen["why"] = (f"{chosen['why']}（按用途描述自动适配：{recipe}）")
        if replace_index is not None:
            old = panels[replace_index]
            chosen["panel_id"] = old.get("panel_id")
            if old.get("role") == "hero":
                chosen["role"] = "hero"
            elif chosen.get("role") == "hero":
                chosen["role"] = "comparison"
            panels[replace_index] = chosen
            note = (f"按用途描述替换 {old.get('atlas')} → {chosen['atlas']}"
                    f"（{recipe}）；draft，未改原 figure_map。")
        else:
            used_ids = {str(p.get("panel_id")) for p in panels}
            pid = next((c for c in PANEL_LETTERS if c not in used_ids), None)
            if pid is None:
                continue
            if chosen.get("role") == "hero" \
                    and any(p.get("role") == "hero" for p in panels):
                chosen["role"] = "comparison"
            chosen["panel_id"] = pid
            panels.append(chosen)
            note = (f"按用途描述自动补 1 个适配面板（{chosen['atlas']}，"
                    f"{recipe}）；draft，未改原 figure_map。")
        figure["panels"] = panels
        figure["layout"] = _layout_for(panels, figure.get("layout") or {})
        bundle = str(chosen.get("bundle") or "")
        absorbed = [str(x) for x in (figure.get("absorbed_bundles") or [])]
        if bundle and bundle not in absorbed:
            absorbed.append(bundle)
        if absorbed:
            figure["absorbed_bundles"] = absorbed
        figure["compose_note"] = note
        uses[chosen["atlas"]] += 1
    return doc


def _reduce_d95(doc: dict) -> dict:
    """Multi-series D95 panels become D69; D95 keeps the annotated single cases.

    D95's reference/band/turning-point annotation is most valuable on one
    series.  When a panel already has two or more series, D69's colour/marker/
    line-style separation is the better grammar and keeps D95 from carrying
    every threshold story in the report.
    """
    for figure in doc.get("figures") or []:
        panels = list(figure.get("panels") or [])
        existing = {str(panel.get("atlas")) for panel in panels}
        if "D69" in existing:
            continue
        changed = 0
        for index, panel in enumerate(panels):
            if str(panel.get("atlas")) != "D95":
                continue
            series = (panel.get("field_map") or {}).get("series")
            if not isinstance(series, dict):
                continue
            y = series.get("y")
            if not isinstance(y, (list, tuple)) or len(y) < 2:
                continue
            x_name = str(series.get("x") or "")
            if x_name.startswith("t_zoom") or "zoom" in x_name:
                continue
            options = dict(panel.get("options") or {})
            reference = options.pop("reference", None)
            if isinstance(reference, dict):
                if "y" in reference:
                    options["reference"] = reference["y"]
                if reference.get("label"):
                    options["reference_label"] = reference["label"]
            elif reference is not None:
                options["reference"] = reference
            for key in ("markers", "bands", "annotations", "xlim", "ylim"):
                options.pop(key, None)
            options.setdefault("legend_loc", "upper right")
            replacement = dict(panel)
            replacement["atlas"] = "D69"
            replacement["field_map"] = {
                "series": {"x": series.get("x"), "y": list(y),
                           "label": list(series.get("label") or y)}}
            replacement["options"] = options
            replacement["why"] = (
                f"{panel.get('why', '')}（多序列改用 D69 多序列折线；"
                "D95 只保留单序列/缩放面板）")
            panels[index] = replacement
            changed += 1
        if changed:
            figure["panels"] = panels
            previous = str(figure.get("compose_note") or "").strip()
            note = f"{changed} 个多序列 D95 → D69，降低 D95 复用；draft，未改原 figure_map。"
            figure["compose_note"] = f"{previous} {note}".strip()
    return doc


def _compose(map_doc: dict, root: str | Path | None = None,
            use_views: bool = True, claims_doc: dict | None = None,
            manifest_doc: dict | None = None, intent: bool = True,
            max_panels: int | None = None) -> dict:
    out = copy.deepcopy(map_doc)
    effective_max = 4 if max_panels is None else max(1, int(max_panels))
    root_path = Path(root) if root is not None else None
    frozen = _frozen_figures(out, root_path)
    out = _drop_rejected(out, root_path)
    if use_views and root is not None:
        out = _apply_views(out, Path(root), frozen=frozen)
    if intent and root is not None and claims_doc is not None \
            and manifest_doc is not None:
        out = _apply_intent(out, Path(root), claims_doc, manifest_doc,
                            frozen=frozen, max_panels=max_panels)
    for figure in out.get("figures") or []:
        if str(figure.get("figure_id") or "") in frozen:
            continue
        layout_mode = str((figure.get("layout") or {}).get("mode") or "")
        if layout_mode in {"single", "side_by_side"}:
            continue
        panels = figure.get("panels") or []
        if len(panels) >= effective_max:
            continue
        existing_ids = {str(p.get("panel_id")) for p in panels}
        # A zoom panel is already the event-scale view; adding an ECDF/timeline
        # to the same figure duplicates the threshold story and crowds labels.
        has_zoom = any(
            "zoom" in str(((p.get("field_map") or {}).get("series") or {}).get("x") or "")
            for p in panels)
        if has_zoom:
            continue
        added = 0
        for panel in list(panels):
            if str(panel.get("atlas") or "") != "D95":
                continue
            series = _series(panel)
            level = _level(panel)
            if series is None or level is None:
                continue
            claim_id = str(panel.get("claim_id") or "")
            if not claim_id:
                continue
            x_name = str(series.get("x") or "")
            is_zoom = x_name.startswith("t_zoom") or "zoom" in x_name
            y = series.get("y") or []
            label = series.get("label") or [str(v) for v in y]
            series_map = {"x": series.get("x"), "y": list(y),
                          "label": list(label)}
            xlabel = str((panel.get("options") or {}).get("xlabel") or "时间 / h")
            source_label = str((panel.get("options") or {}).get("ylabel") or "值")
            # A multi-series threshold claim gets an event timeline; a single
            # full-time series gets an ECDF.  The zoom panel of Q3.2 is not a
            # full distribution, so it is left alone.
            if len(y) >= 2 and len(panels) < effective_max:
                pid = next((c for c in PANEL_LETTERS if c not in existing_ids), "e")
                existing_ids.add(pid)
                panels.append(_new_panel(
                    panel, "custom:threshold_timeline",
                    {"series": series_map, "level": {"literal": level}},
                    {"xlabel": xlabel},
                    "把各序列首次穿越判据的时刻单独列为事件时间轴，"
                    "与曲线面板互为尺度。", "line", pid))
                added += 1
            if not is_zoom and len(panels) < effective_max:
                pid = next((c for c in PANEL_LETTERS if c not in existing_ids), "e")
                existing_ids.add(pid)
                panels.append(_new_panel(
                    panel, "custom:ecdf",
                    {"series": series_map},
                    {"level": level, "xlabel": source_label,
                     "ylabel": "累计比例"},
                    "经验累计分布给出低于判据的比例，作阈值判断的分布补充。",
                    "distribution", pid))
                added += 1
        if added:
            figure["panels"] = panels
            figure["layout"] = _layout(len(panels), figure.get("layout") or {})
            figure["compose_note"] = (
                f"由 D95 的 series/level 自动补 {added} 个 custom 阈值面板；"
                "draft，未改原 figure_map。")
    out = _reduce_d95(out)
    return out


def compose(map_doc: dict, root: str | Path | None = None,
            use_views: bool = True, claims_doc: dict | None = None,
            manifest_doc: dict | None = None, intent: bool = True,
            materialize: bool = False, max_panels: int | None = None) -> dict:
    """Return a pure draft; explicitly materialize its selected derived inputs."""
    if root is None:
        return _compose(map_doc, None, use_views, claims_doc, manifest_doc,
                        intent, max_panels=max_panels)
    with derive_views.planning(root) as plan:
        out = _compose(map_doc, root, use_views, claims_doc, manifest_doc,
                       intent, max_panels=max_panels)
        bundles = [str(panel.get("bundle") or "")
                   for figure in out.get("figures") or []
                   for panel in figure.get("panels") or []]
        payload = plan.export(bundles)
    out["derivation_plan"] = payload
    if materialize:
        derive_views.materialize(root, payload)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--root", default=".")
    ap.add_argument("--claims", default="reports/CLAIMS.json")
    ap.add_argument("--manifest", default="figures/DATA_MANIFEST.json")
    ap.add_argument("--out", required=True)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--materialize", action="store_true",
                      help="显式写出草稿选中的派生依赖；默认只规划、不写数据")
    mode.add_argument("--execute-plan", action="store_true",
                      help="校验 --map 中已有 derivation_plan 并执行，不重新选图")
    ap.add_argument("--no-intent", action="store_true",
                    help="只跑原有的 custom/D68 组合，不按用途描述补面板")
    ap.add_argument("--max-panels", type=int, default=2,
                    help="每张图自动补面板的上限（默认 2，禁止自动扩成 4 合 1 仪表盘）")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    def input_path(value):
        path = Path(value)
        return path if path.is_absolute() else root / path

    try:
        if args.execute_plan:
            draft = _load(input_path(args.map_path))
            derive_views.materialize(root, draft.get("derivation_plan"))
        else:
            draft = compose(_load(input_path(args.map_path)), root=root,
                            claims_doc=_load(input_path(args.claims)),
                            manifest_doc=_load(input_path(args.manifest)),
                            intent=not args.no_intent, materialize=args.materialize,
                            max_panels=args.max_panels)
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}")
        return 2
    out = input_path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
