# -*- coding: utf-8 -*-
"""Build ``reports/panel_plan.json`` from CLAIMS + figure_map.

The panel plan is the per-panel contract between the argument map and the
renderer: role, claim, atlas template, fields, evidence, annotations and the
millimetre rectangle.  It is generated as a starter; ⑦ may edit annotations or
rectangles, but panel_id/role/claim_id/atlas must stay aligned with figure_map.
Starter rectangles are assigned by role/atlas weight: a hero or a medium/heavy
mechanism anchor gets the large slot; an explicit ``layout_priority`` on a
panel overrides that order.  The result is deterministic, so two figures with
the same composition share a layout signature and the duplicate-layout check
can ask for a different composition or a ``layout_exception``.

A figure may instead declare ``layout``:

* ``{"mode": "single", "margin_mm": ...}`` — one panel fills the content box.
* ``{"mode": "side_by_side", "gap_mm": ..., "margin_mm": ...}``.
* ``{"mode": "grid", "columns": 2, "last_row_full": true, ...}`` — equal
  cells in row-major order; a short last row spans the content width.  With
  ``last_row_full: false`` the short row keeps one cell width and is centred
  as a block (a 2+1 figure reads as two over a centred one, not a left L).
* ``{"mode": "mosaic", "columns": 2, "rows": 2, "column_widths": [0.62, 0.38],
  "slots": [[0,0,2,1],[0,1,1,1],[1,1,1,1]], ...}`` — arbitrary row/column
  spans.  This is how left-1/right-2, left-2/right-1 and 2×2 are expressed;
  slots are ``[row, col, rowspan, colspan]`` per panel, top-left origin.
* ``{"mode": "stack", ...}`` — rows share one axes box.  The generator reads
  each template's internal ``STYLE["axes_rect"]`` and compensates the rect, so
  every row's plot frame has the same left and right edge (and the x labels
  share one centre) even when a panel template and a subfigure template are
  mixed.  ``margin_mm`` may be a number or ``{left,bottom,right,top}``.
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "atlas"
TAXONOMY = ATLAS / "taxonomy.json"
# Templates that can draw their key above the panel.  A bottom-row key needs
# room in the row gap; a top-row key needs a little more page margin.
LEGEND_UP_ATLASES = {
    "D14", "D16", "D37", "D45", "D55", "D59", "D61", "D72", "D74", "D95",
    "D111", "D121", "D122", "D138", "D140", "D141",
}
for _path in (str(ROOT), str(ATLAS)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from atlas_runtime.panel_layout import boxes  # noqa: E402


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _atlas_meta() -> dict[str, dict]:
    try:
        data = _load(TAXONOMY)
    except (OSError, ValueError):
        data = {}
    meta = {str(member.get("index")): member
            for member in data.get("figures") or []
            if isinstance(member, dict) and member.get("index")}
    # Custom evidence panels have no taxonomy entry; mirror their weight so the
    # starter layout does not treat a full table as a light strip.
    try:
        from custom_panels import PRIMITIVES
    except ModuleNotFoundError:
        try:
            from director.custom_panels import PRIMITIVES
        except ModuleNotFoundError:
            PRIMITIVES = {}
    for name, spec in PRIMITIVES.items():
        meta[f"custom:{name}"] = {
            "family": spec.get("family") or "",
            "weight": spec.get("weight") or "light",
            "medium": spec.get("medium") or "panel",
        }
    return meta


def _medium_map() -> dict[str, str]:
    try:
        data = _load(ATLAS / "panel_registry.json")
    except (OSError, ValueError):
        return {}
    return {str(entry.get("index")): str(entry.get("medium") or "")
            for entry in data.values() if isinstance(entry, dict)}


def _axes_fraction(project: Path, atlas: str, medium: dict[str, str],
                   cache: dict[str, tuple[float, float, float, float]]
                   ) -> tuple[float, float, float, float]:
    """The template's axes box as fractions of its panel rect.

    Panel templates draw into the rect itself.  Subfigure templates create
    their own axes at ``STYLE["axes_rect"]``; the inset is what makes stacked
    rows look offset even when the rects share an x.
    """
    key = str(atlas)
    if key in cache:
        return cache[key]
    if medium.get(key) != "subfigure":
        cache[key] = (0.0, 0.0, 1.0, 1.0)
        return cache[key]
    folder = _atlas_meta().get(key, {}).get("folder")
    path = ATLAS / str(folder) / "figure.py"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        cache[key] = (0.0, 0.0, 1.0, 1.0)
        return cache[key]
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "STYLE" for t in node.targets):
            continue
        try:
            style = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            break
        rect = (style or {}).get("axes_rect")
        if isinstance(rect, (list, tuple)) and len(rect) == 4:
            cache[key] = tuple(float(v) for v in rect)
            return cache[key]
        break
    cache[key] = (0.0, 0.0, 1.0, 1.0)
    return cache[key]


def _margins(layout: dict) -> tuple[float, float, float, float]:
    raw = layout.get("margin_mm", 12.0)
    if isinstance(raw, (int, float)):
        return float(raw), float(raw), float(raw), float(raw)
    if not isinstance(raw, dict):
        return 12.0, 12.0, 12.0, 12.0
    return (float(raw.get("left", 12.0)), float(raw.get("bottom", 12.0)),
            float(raw.get("right", 12.0)), float(raw.get("top", 12.0)))


def _grid_gap_y(panels: list[dict], gap: float, columns: int) -> float:
    """Reserve vertical room for rotated tick labels above a following row.

    A 60° label row can be 10–15 mm tall.  With the old single ``gap_mm`` it
    entered the panel below, which then painted its white background over the
    axis label.  Rows with a panel beneath them reserve that room; the last
    row instead reserves room for a D16 legend drawn above its own bars.
    """
    columns = max(1, int(columns))
    rows = (len(panels) + columns - 1) // columns
    extra = 0.0
    for index, panel in enumerate(panels):
        if not isinstance(panel, dict):
            continue
        if index // columns == rows - 1:
            # A bottom-row key is drawn above its own panel; it must live in
            # the row gap, not in a figure-wide strip.
            atlas = str(panel.get("atlas") or "")
            if atlas == "D16":
                extra = max(extra, 12.0)
            elif atlas in LEGEND_UP_ATLASES:
                extra = max(extra, 6.0)
            continue
        options = panel.get("options") or {}
        raw = options.get("rotate_labels")
        try:
            angle = float(raw)
        except (TypeError, ValueError):
            continue
        if angle >= 60:
            extra = max(extra, 10.0)
        elif angle >= 45:
            extra = max(extra, 7.0)
        elif angle >= 20:
            extra = max(extra, 4.0)
        elif angle >= 15:
            extra = max(extra, 2.0)
    return gap + extra


def _layout_rects(panels: list[dict], width: float, height: float,
                  layout: dict, medium: dict[str, str],
                  cache: dict[str, tuple[float, float, float, float]]
                  ) -> list[list[float]]:
    mode = str(layout.get("mode") or "")
    left, bottom, right, top = _margins(layout)
    gap = float(layout.get("gap_mm", 10.0))
    gap_y = float(layout.get("gap_y_mm", gap))
    if mode == "mosaic":
        slots = layout.get("slots") or []
        top_panels = [panel for panel, slot in zip(panels, slots)
                      if isinstance(slot, (list, tuple)) and int(slot[0]) == 0]
    elif mode == "stack":
        top_panels = panels[:1]
    elif mode == "side_by_side":
        top_panels = panels
    elif mode == "grid":
        top_panels = panels[:max(1, int(layout.get("columns") or 2))]
    else:
        top_panels = panels[:1]
    if any(isinstance(panel, dict)
           and str(panel.get("atlas") or "") in LEGEND_UP_ATLASES
           for panel in top_panels):
        # A top-row key sits above its own axes; give it two extra
        # millimetres of page margin instead of letting it fall outside
        # the canvas.  Mosaic slots can put a legend template on top even
        # when it is not the first panel.
        top += 2.0
    content_w = width - left - right
    content_h = height - top - bottom
    count = len(panels)
    if mode == "single" or count == 1:
        return [[left, bottom, content_w, content_h]]
    if mode == "side_by_side":
        col_w = (content_w - gap * (count - 1)) / count
        return [[left + i * (col_w + gap), bottom, col_w, content_h]
                for i in range(count)]
    if mode == "grid":
        columns = int(layout.get("columns") or 2)
        if columns < 1:
            raise ValueError("grid 布局的 columns 必须 >= 1")
        rows = (count + columns - 1) // columns
        row_h = (content_h - gap_y * (rows - 1)) / rows
        full_last = bool(layout.get("last_row_full", True))
        rects = []
        for index in range(count):
            row, col = divmod(index, columns)
            in_row = min(columns, count - row * columns)
            short_last = row == rows - 1 and in_row < columns
            if short_last and full_last:
                cell_w = (content_w - gap * (in_row - 1)) / in_row
                row_x = left
            else:
                cell_w = (content_w - gap * (columns - 1)) / columns
                # A grid with an incomplete last row would otherwise leave the
                # singleton on the left.  Centre that row as a block so a
                # 2+1 composition reads as 2 over a centred 1, not as a
                # left-aligned L.
                row_width = (in_row * cell_w + gap * (in_row - 1)
                             if short_last else content_w)
                row_x = left + (content_w - row_width) / 2.0 if short_last else left
            rects.append([row_x + col * (cell_w + gap),
                          height - top - row_h - row * (row_h + gap_y),
                          cell_w, row_h])
        return rects
    if mode == "mosaic":
        cols = int(layout.get("columns") or 2)
        rows = int(layout.get("rows") or 2)
        slots = layout.get("slots") or []
        if cols < 1 or rows < 1 or len(slots) != count:
            raise ValueError("mosaic 布局需要 rows/columns 与逐面板 slots")
        col_fracs = layout.get("column_widths") or [1.0 / cols] * cols
        row_fracs = layout.get("row_heights") or [1.0 / rows] * rows
        if len(col_fracs) != cols or len(row_fracs) != rows:
            raise ValueError("mosaic 的 column_widths/row_heights 长度不对")
        if abs(sum(float(v) for v in col_fracs) - 1.0) > 1e-6 \
                or abs(sum(float(v) for v in row_fracs) - 1.0) > 1e-6:
            raise ValueError("mosaic 的列宽/行高比例之和必须为 1")
        avail_w = content_w - gap * (cols - 1)
        avail_h = content_h - gap_y * (rows - 1)
        col_ws = [avail_w * float(v) for v in col_fracs]
        row_hs = [avail_h * float(v) for v in row_fracs]
        xs = [left + sum(col_ws[:c]) + c * gap for c in range(cols)]
        # y is the bottom edge of each row (rect coordinates are bottom-left).
        ys = [height - top - sum(row_hs[:r + 1]) - r * gap_y for r in range(rows)]
        rects = []
        occupied = set()
        for slot in slots:
            if not isinstance(slot, (list, tuple)) or len(slot) != 4:
                raise ValueError("mosaic 的 slot 必须是 [row, col, rowspan, colspan]")
            r, c, rs, cs = (int(v) for v in slot)
            if r < 0 or c < 0 or rs < 1 or cs < 1 \
                    or r + rs > rows or c + cs > cols:
                raise ValueError(f"mosaic slot 越界：{slot!r}")
            for rr in range(r, r + rs):
                for cc in range(c, c + cs):
                    if (rr, cc) in occupied:
                        raise ValueError(f"mosaic slot 重叠：{slot!r}")
                    occupied.add((rr, cc))
            rects.append([
                xs[c],
                ys[r + rs - 1],
                sum(col_ws[c:c + cs]) + gap * (cs - 1),
                sum(row_hs[r:r + rs]) + gap_y * (rs - 1),
            ])
        return rects
    if mode != "stack":
        raise ValueError(f"未知 layout.mode={mode!r}")
    row_h = (content_h - gap_y * (count - 1)) / count
    fractions = [_axes_fraction(ATLAS, str(p.get("atlas") or ""), medium, cache)
                 for p in panels]
    # Solve for a common axes box [L, R] such that every row's axes left and
    # right edges coincide; each template's own inset is compensated by its
    # rect width.  Shrink the box until every rect stays inside the content.
    L, R = left, width - right
    for _ in range(40):
        changed = False
        for l, _b, w, _h in fractions:
            rect_w = (R - L) / w
            x = L - l * rect_w
            rect_right = x + rect_w
            if x < -1e-6:
                L -= x
                changed = True
            if rect_right > width + 1e-6:
                R -= rect_right - width
                changed = True
        if not changed:
            break
    rects = []
    for i, (l, _b, w, _h) in enumerate(fractions):
        rect_w = (R - L) / w
        x = L - l * rect_w
        y = height - top - row_h - i * (row_h + gap_y)
        rects.append([x, y, rect_w, row_h])
    return rects


def _priority(panel: dict, index: int, meta: dict[str, dict]):
    """Lower sorts first; the first panel gets the largest layout slot."""
    explicit = panel.get("layout_priority")
    if explicit is not None:
        try:
            # Explicit priorities live in a separate tier so they override the
            # atlas weight_rank instead of being compared against it.
            return (-1, float(explicit), index)
        except (TypeError, ValueError):
            pass
    info = meta.get(str(panel.get("atlas") or "")) or {}
    family = str(info.get("family") or "")
    weight = str(info.get("weight") or "light")
    role = str(panel.get("role") or "")
    if role == "hero":
        tier = 0
    elif (family == "mechanism" and role in ("hero", "mechanism")
          and weight in ("medium", "heavy")):
        tier = 0
    elif role == "mechanism":
        tier = 1
    elif role in ("comparison", "distribution"):
        tier = 2
    elif role == "diagnostic":
        tier = 3
    else:
        tier = 4
    weight_rank = {"heavy": 0, "medium": 1, "light": 2}.get(weight, 3)
    return (tier, weight_rank, index)


def _signature(rects: list[list[float]]) -> str:
    ordered = sorted((tuple(float(v) for v in rect) for rect in rects))
    return "|".join(",".join(f"{v:.1f}" for v in rect) for rect in ordered)


def build(claims_doc: dict, map_doc: dict) -> dict:
    claims = {str(c.get("claim_id")): c for c in claims_doc.get("claims") or []
              if isinstance(c, dict) and c.get("claim_id")}
    figures = [f for f in map_doc.get("figures") or [] if isinstance(f, dict)]
    meta = _atlas_meta()
    out = []
    for fig_index, figure in enumerate(figures):
        fid = str(figure.get("figure_id") or "")
        if not fid:
            raise ValueError("figure_map: figure_id 不能为空")
        width = float(figure.get("width_mm") or 160.0)
        height = float(figure.get("height_mm") or 100.0)
        raw_panels = figure.get("panels") or []
        if not isinstance(raw_panels, list):
            raise ValueError(f"{fid}: panels 必须是数组")
        count = len(raw_panels)
        layout = figure.get("layout") if isinstance(figure.get("layout"), dict) else {}
        if layout.get("mode") in {"grid", "stack"} and "gap_y_mm" not in layout:
            layout = dict(layout)
            columns = (1 if layout.get("mode") == "stack"
                       else int(layout.get("columns") or 2))
            layout["gap_y_mm"] = _grid_gap_y(
                raw_panels, float(layout.get("gap_mm", 10.0)), columns)
        layout_rects = _layout_rects(
            raw_panels, width, height, layout, _medium_map(), {}
        ) if layout.get("mode") else None
        # The starter layout follows role/atlas weight: a hero or a medium/heavy
        # mechanism anchor gets the large slot.  Rectangles are deterministic;
        # identical compositions share a signature so the duplicate-layout
        # gate can fire, and ⑦ explains intentional repeats with layout_exception.
        margin = 7.0
        gutter = 28.0
        count = len(raw_panels)
        order = sorted(
            range(count),
            key=lambda i: _priority(
                raw_panels[i] if isinstance(raw_panels[i], dict) else {},
                i, meta),
        ) if 1 <= count <= 4 else []
        top_panel = (raw_panels[order[0]]
                     if order and isinstance(raw_panels[order[0]], dict) else {})
        top_meta = meta.get(str(top_panel.get("atlas") or "")) or {}
        top_family = str(top_meta.get("family") or "")
        top_weight = str(top_meta.get("weight") or "light")
        top_role = str(top_panel.get("role") or "")
        hero = False
        hero_fraction = 0.60
        anchor = None
        fraction = None
        if count == 2 and top_panel:
            hero = _priority(top_panel, order[0], meta)[0] <= 0
            hero_fraction = {"light": 0.55, "medium": 0.60,
                             "heavy": 0.65}.get(top_weight, 0.60)
        elif count == 3:
            fraction = {"light": 0.38, "medium": 0.42,
                        "heavy": 0.46}.get(top_weight, 0.42)
            anchor = ("right" if top_family in ("distribution", "category")
                      and top_role != "mechanism" else "left")
        elif count == 4:
            if (top_weight == "heavy"
                    or (top_family == "mechanism" and top_weight == "medium")):
                fraction = {"medium": 0.46, "heavy": 0.48}.get(top_weight, 0.46)
                anchor = ("left" if top_family in ("mechanism", "field3d", "matrix")
                          else "top")
            if anchor:
                content_h = height - 2 * margin
                if anchor == "left":
                    if (content_h - 2 * gutter) / 3 < 24:
                        anchor, fraction = None, None
                else:
                    top_h = fraction * (content_h - gutter)
                    if content_h - top_h - gutter < 24:
                        anchor, fraction = None, None
        rects = boxes(count, width_mm=width, height_mm=height,
                      margin=margin, gutter=gutter, hero=hero,
                      hero_fraction=hero_fraction, anchor=anchor,
                      fraction=fraction) if order else []
        if layout_rects is not None:
            order = list(range(count))
            rects = layout_rects
        seen_pids: set[str] = set()
        panels = []
        for index, panel in enumerate(raw_panels):
            if not isinstance(panel, dict):
                raise ValueError(f"{fid}: panels[{index}] 不是对象")
            pid = str(panel.get("panel_id") or "")
            cid = str(panel.get("claim_id") or "")
            if not pid or not cid:
                raise ValueError(f"{fid}: panel_id/claim_id 必填")
            if pid in seen_pids:
                raise ValueError(f"{fid}: panel_id {pid!r} 重复")
            seen_pids.add(pid)
            claim = claims.get(cid) or {}
            panels.append({
                "panel_id": pid,
                "role": panel.get("role"),
                "claim_id": cid,
                "atlas": panel.get("atlas"),
                "fields": list(panel.get("fields") or []),
                "encoding": f"atlas:{panel.get('atlas')}",
                "evidence_refs": list(claim.get("evidence_refs") or []),
                "annotations": [],
                "rect_mm": [],
                "why": panel.get("why") or "",
            })
        if rects:
            for position, panel_index in enumerate(order):
                panels[panel_index]["rect_mm"] = list(rects[position])
        out.append({
            "figure_id": fid,
            "figure_level": figure.get("figure_level", "main"),
            "width_mm": width,
            "height_mm": height,
            "layout_signature": _signature([p["rect_mm"] for p in panels
                                            if len(p["rect_mm"]) == 4]),
            "layout_exception": str(figure.get("layout_exception") or ""),
            "panels": panels,
        })
    return {"schema_version": 1, "figures": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--write-designs", action="store_true")
    args = ap.parse_args(argv)
    try:
        doc = build(_load(Path(args.claims)), _load(Path(args.map)))
    except (OSError, ValueError) as exc:
        print(f"panel_plan: {exc}")
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    if args.write_designs:
        try:
            from render_figure import write_figure_designs
        except ModuleNotFoundError:
            from director.render_figure import write_figure_designs
        resolved_out = out.resolve()
        root = (args.root.resolve() if args.root is not None
                else (resolved_out.parents[1] if resolved_out.parent.name == "reports" else Path.cwd()))
        write_figure_designs(root, map_path=Path(args.map), plan_path=out)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
