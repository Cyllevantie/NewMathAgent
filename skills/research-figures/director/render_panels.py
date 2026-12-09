# -*- coding: utf-8 -*-
"""Render a list of atlas panel specs into one figure.

Spec keys:
  index/folder: atlas template folder name or D index
  rect_mm: (x, y, w, h)
  data: dict for draw(ax|fig, data); the director builds it with
        ``bind_panel.bind_panel`` from the panel's ``field_map``.  A field_map
        key is the template's required field, so a missing mapping fails in
        the binder instead of silently defaulting here.
  kwargs: optional draw kwargs
"""
from __future__ import annotations

import importlib.util
import inspect
import json
import re
import sys
import warnings
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from atlas_runtime import panel_layout, panel_registry, studio
from atlas_runtime.panel_context import panel_style
from atlas_runtime.subfigure import render_subfigure
from director.axis import include_endpoint_ticks
from director import color, custom_panels, figure_encoding, panel_addons


def _atlas_root() -> Path:
    return Path(__file__).resolve().parents[1] / "atlas"


def _template_payload(module, data: Mapping, kwargs: Mapping) -> dict:
    """Bind a data dict to a positional template's keyword parameters.

    D98–D108 have signatures like ``draw(ax, R, L, angle, labels)``.  Their
    demos keep dimension labels as ``label_*`` keys; fold those into ``labels``
    so the same data dict works for every positional template.
    """
    payload = dict(data)
    params = list(inspect.signature(module.draw).parameters.values())
    accepted = {p.name for p in params
                if p.name not in {"ax", "fig"}
                and p.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD,
                               inspect.Parameter.KEYWORD_ONLY)}
    labels = {}
    for key in list(payload):
        name = str(key)
        if name.startswith("label_") and name not in accepted:
            labels[name[6:]] = payload.pop(key)
    if labels:
        merged = dict(payload.get("labels") or {})
        merged.update(labels)
        payload["labels"] = merged
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params):
        payload.update(kwargs)
        return payload
    payload = {k: v for k, v in payload.items() if k in accepted}
    payload.update({k: v for k, v in kwargs.items() if k in accepted})
    return payload


def _call_draw(module, target, data, kwargs=None):
    kwargs = dict(kwargs or {})
    params = list(inspect.signature(module.draw).parameters.values())
    second = params[1].name if len(params) > 1 else ""
    if isinstance(data, Mapping) and second not in {"data", "points", ""}:
        # A whole-dict template (D55's `features` mapping) has no key named
        # after its second parameter.  Split explicitly recognised option keys
        # out; everything else is the positional data mapping.
        if second in data:
            return module.draw(target, **_template_payload(module, data, kwargs))
        accepted = {p.name for p in params
                    if p.name not in {"ax", "fig"}
                    and p.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD,
                                   inspect.Parameter.KEYWORD_ONLY)}
        options = {k: v for k, v in data.items() if k in accepted}
        features = {k: v for k, v in data.items() if k not in accepted}
        if options:
            options.update(kwargs)
            return module.draw(target, features, **options)
    return module.draw(target, data, **kwargs)


def _check_heatmap_size(entry: dict, data) -> None:
    """A 2x2 grid is a table, not a heatmap; reject it before drawing."""
    if entry.get("index") != "D18" or not isinstance(data, Mapping):
        return
    if str(data.get("kind") or "") == "table":
        return
    rows = data.get("rows")
    cols = data.get("cols", data.get("columns"))
    if rows is None or cols is None:
        return
    try:
        n_rows, n_cols = len(rows), len(cols)
    except TypeError:
        return
    if n_rows < 2 or n_cols < 2 or n_rows * n_cols < 6:
        raise ValueError(
            f"D18 annotated heatmap 只有 {n_rows}×{n_cols} = {n_rows * n_cols} 格；"
            "少于 6 格或单维 <2，不适合画热力图。改用 grouped_bars"
            "（每个组合一根柱）或 kind=\"table\" 的表格。")


def _load_module(folder: str):
    path = _atlas_root() / "figures" / "data" / folder / "figure.py"
    spec = importlib.util.spec_from_file_location(f"atlas_panel_{abs(hash(folder))}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _panel_axes(artist):
    """Yield the axes inside a panel or subfigure."""
    if hasattr(artist, "get_legend"):
        yield artist
        return
    get_axes = getattr(artist, "get_axes", None)
    if get_axes is None:
        return
    for child in get_axes():
        yield from _panel_axes(child)


def _registry_entry(registry, item):
    key = item.get("folder") or item.get("index") or item.get("atlas")
    entry = registry.get(key)
    if entry is None:
        entry = next((value for value in registry.values()
                      if value["index"] == key), None)
    return entry


def _uses_axes_cell(item, registry) -> bool:
    """True for panels/custom scenes, which draw into the plan's axes rect."""
    atlas = str(item.get("atlas") or item.get("index") or "")
    if custom_panels.is_custom(atlas):
        return True
    entry = _registry_entry(registry, item)
    return bool(entry and entry["medium"] == "panel")


def _template_axes_rect(module):
    """Read a subfigure template's internal axes rect, if it declares one."""
    style = getattr(module, "STYLE", None)
    rect = style.get("axes_rect") if isinstance(style, dict) else None
    if not (isinstance(rect, (list, tuple)) and len(rect) == 4):
        return None
    try:
        left, bottom, width, height = (float(value) for value in rect)
    except (TypeError, ValueError):
        return None
    if not (0 <= left <= 1 and 0 <= bottom <= 1
            and 0 < width <= 1 and 0 < height <= 1
            and left + width <= 1.01 and bottom + height <= 1.01):
        return None
    return left, bottom, width, height


def _align_subfigure_rect(rect, axes_rect):
    """Expand a subfigure so its inner axes match the panel's axes rect.

    Subfigure templates carry their own label margins (``axes_rect``).  When
    one sits beside a panel template, those margins would shift its y-axis
    relative to the panel's; expanding the subfigure by the same margin keeps
    both axes on the plan's rect.
    """
    x, y, w, h = (float(value) for value in rect)
    left, bottom, sub_w, sub_h = axes_rect
    width = w / sub_w
    height = h / sub_h
    return [x - left * width, y - bottom * height, width, height]


def _check_outside_overlaps(fig, specs, made, width_mm, height_mm,
                            *, strict_outside: bool = False,
                            outside_warnings: list | None = None):
    """Block outside legends/notes that leave the canvas or enter a neighbour.

    A later axes paints its white background over earlier overhang, so this
    cannot be left to the export-time text check.  Scene panels expose their
    full outside footprint through ``_fma_outside``; atlas legends are found
    by comparing each legend bbox with its axes.  Subfigures are walked so
    their inner axes are covered too.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px_per_mm_x = float(fig.bbox.width) / float(width_mm)
    px_per_mm_y = float(fig.bbox.height) / float(height_mm)
    checks = []
    for item, panel in zip(specs, made):
        for ax in _panel_axes(panel):
            heading = getattr(ax, "_fma_panel_heading", None)
            if heading is not None:
                checks.append((item, heading.get_window_extent(renderer), "面板标题"))
            if getattr(ax, "_fma_outside", False):
                bbox = ax.get_tightbbox(renderer)
                if bbox is not None:
                    checks.append((item, bbox, "框外图例/注记"))
                continue
            legend = ax.get_legend()
            if legend is not None:
                lbox = legend.get_window_extent(renderer)
                abox = ax.get_window_extent(renderer)
                tol_x = 0.5 * px_per_mm_x
                tol_y = 0.5 * px_per_mm_y
                if (lbox.x0 < abox.x0 - tol_x or lbox.x1 > abox.x1 + tol_x
                        or lbox.y0 < abox.y0 - tol_y
                        or lbox.y1 > abox.y1 + tol_y):
                    checks.append((item, lbox, "图例"))
            # Axis labels and tick labels are the other outside text that can
            # be painted over by the next panel's white background.  The
            # legend check alone missed a 60° tick-label row running into the
            # panel below.
            texts = (list(ax.get_xticklabels()) + list(ax.get_yticklabels())
                     + [ax.xaxis.label, ax.yaxis.label])
            for text in texts:
                if not text.get_visible() or not str(text.get_text()).strip():
                    continue
                try:
                    tbox = text.get_window_extent(renderer)
                except Exception:       # noqa: BLE001 - extent can fail on odd fonts
                    continue
                if tbox.width > 0 and tbox.height > 0:
                    checks.append((item, tbox, "轴标签/刻度"))
            for text in ax.texts:
                if not text.get_visible() or not str(text.get_text()).strip():
                    continue
                try:
                    tbox = text.get_window_extent(renderer)
                except Exception:       # noqa: BLE001
                    continue
                if tbox.width > 0 and tbox.height > 0:
                    checks.append((item, tbox, "注记"))
    if not checks:
        return
    rects = []
    for item, ax in zip(specs, made):
        rect = item.get("rect_mm")
        if not rect:
            continue
        x, y, w, h = [float(value) for value in rect]
        rects.append((item, (x * px_per_mm_x, y * px_per_mm_y,
                             (x + w) * px_per_mm_x, (y + h) * px_per_mm_y)))
    pad_x = 0.5 * px_per_mm_x
    pad_y = 0.5 * px_per_mm_y
    canvas = fig.bbox
    for item, bbox, label in checks:
        panel = item.get("panel_id") or item.get("atlas")
        if label in {"框外图例/注记", "面板标题"} or len(specs) > 1 or strict_outside:
            # Scene panels own a canvas contract.  Atlas legends may sit in
            # the page margin on a standalone canvas, so their canvas check
            # only applies once the panel shares a figure with neighbours.
            overflow = max(-bbox.x0, -bbox.y0, bbox.x1 - canvas.width,
                           bbox.y1 - canvas.height)
            # Axis text often sits a fraction of a millimetre into the page
            # margin; only gross clipping should block a render.  The export
            # text check still reports ordinary overflow.
            # A 1.6 mm legend overhang on the 140 mm support canvas is accepted
            # by the author; keep the ordinary 1 mm limit for other outside text.
            tolerance = (5.0 * max(px_per_mm_x, px_per_mm_y)
                         if label in {"轴标签/刻度", "图例", "框外图例/注记"}
                         else 1.0 * max(px_per_mm_x, px_per_mm_y))
            if overflow > tolerance:
                raise ValueError(
                    f"面板 {panel} 的{label}超出画布 "
                    f"{overflow / max(px_per_mm_x, px_per_mm_y):.1f} mm；"
                    "请缩小图例/注记或改用更大的 support 画布")
        elif label == "图例":
            overflow = max(-bbox.x0, -bbox.y0, bbox.x1 - canvas.width,
                           bbox.y1 - canvas.height)
            if overflow > 1.0:
                overflow_mm = overflow / max(px_per_mm_x, px_per_mm_y)
                warnings.warn(
                    f"面板 {panel} 的图例超出画布 "
                    f"{overflow_mm:.1f} mm"
                    "（单面板不阻断，导出时会被裁切）",
                    RuntimeWarning, stacklevel=2)
                if outside_warnings is not None:
                    outside_warnings.append({
                        "figure_id": str(item.get("figure_id") or ""),
                        "panel_id": str(item.get("panel_id") or ""),
                        "atlas": str(item.get("atlas") or item.get("index") or ""),
                        "kind": "legend_canvas",
                        "overflow_mm": round(overflow_mm, 2),
                    })
        for other, (x0, y0, x1, y1) in rects:
            if other is item:
                continue
            overlap_x = min(bbox.x1, x1 - pad_x) - max(bbox.x0, x0 + pad_x)
            overlap_y = min(bbox.y1, y1 - pad_y) - max(bbox.y0, y0 + pad_y)
            if overlap_x > 1.0 and overlap_y > 1.0:
                raise ValueError(
                    f"面板 {panel} 的{label}进入面板 "
                    f"{other.get('panel_id') or other.get('atlas')} 的矩形"
                    f"（{overlap_x / px_per_mm_x:.1f} × "
                    f"{overlap_y / px_per_mm_y:.1f} mm）；调整 panel_plan 或改用"
                    "独立 support 面板")


_LEADING_PANEL_LABEL = re.compile(
    r"^\s*(?:[（(]\s*([A-Z])\s*[)）]|([A-Z])\s*[.)）.．、:：]\s*)")


def _needs_panel_letters(specs) -> bool:
    """A/B/C… only for 3+ heterogeneous panels.

    Two-panel side-by-side comparisons and homogeneous panels (same claim and
    same fields) are identified by their short titles; adding letters there is
    noise.  Three or more panels with different claims/fields need the letter
    to map the body text to the panel.
    """
    if len(specs) < 3:
        return False
    claims = {str(item.get("claim_id") or "").strip() for item in specs}
    fields = {tuple(sorted(str(field) for field in (item.get("fields") or [])))
              for item in specs}
    return not (len(claims) == 1 and len(fields) == 1)


def _place_panel_heading(ax, text, rect, width_mm, height_mm, ctx, letter=""):
    """Anchor an explicit heading above the planned rectangle in figure coordinates."""
    if text is None:
        return
    if not isinstance(text, str) or not text.strip() or len(text.strip().splitlines()) != 1:
        raise ValueError("options.panel_title 必须是非空的单行标题")
    title = text.strip()
    if letter:
        leading = _LEADING_PANEL_LABEL.match(title)
        if leading:
            found = (leading.group(1) or leading.group(2) or "").upper()
            if found != letter.upper():
                raise ValueError(
                    f"options.panel_title 的面板字母 {found} 与顺序 {letter.upper()} 不一致")
        else:
            title = f"{letter}. {title}"
    x, y, w, h = map(float, rect)
    with panel_style(ctx, width_mm=w):
        heading = ax.set_title(title, loc="left", y=0, pad=0,
                               fontweight="bold", va="baseline")
    heading.set_transform(ax.figure.transFigure)
    heading.set_position((x / width_mm, (y + h + 1.25) / height_mm))
    ax._fma_panel_heading = heading


def _figure_level_legends(node) -> list:
    """Legends attached to a Figure or any nested SubFigure."""
    found = list(getattr(node, "legends", None) or [])
    for sub in getattr(node, "subfigs", None) or []:
        found.extend(_figure_level_legends(sub))
    return found


def _lift_legends(fig, panels) -> None:
    """Move a legend that sits inside its Axes into the panel's top margin.

    The key belongs to the panel it explains.  Templates that still place a
    fixed ``upper right``/``upper left`` legend can cover points, lines or
    bars; lift it above before the outside-overlap check measures the final
    layout.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for panel in panels:
        for ax in _panel_axes(panel):
            if getattr(ax, "_fma_zoom_inset", False) or getattr(ax, "_fma_secondary_axis", False):
                continue
            legend = ax.get_legend()
            if legend is None or not legend.get_visible():
                continue
            lbox = legend.get_window_extent(renderer)
            abox = ax.get_window_extent(renderer)
            cx = (lbox.x0 + lbox.x1) / 2.0
            cy = (lbox.y0 + lbox.y1) / 2.0
            # Use the existing legend's own handles: a dual-axis legend (e.g.
            # D111) is not recoverable from ax.get_legend_handles_labels(),
            # which only sees the primary Axes.
            handles = list(getattr(legend, "legend_handles", None)
                           or getattr(legend, "legendHandles", None) or [])
            labels = [str(text.get_text()) for text in legend.get_texts()]
            pairs = [(handle, label) for handle, label in zip(handles, labels)
                     if label and not label.startswith("_")]
            if not pairs:
                continue
            inside = (abox.x0 <= cx <= abox.x1 and abox.y0 <= cy <= abox.y1)
            if not inside and len(pairs) < 8:
                continue
            title = legend.get_title().get_text()
            ncol = getattr(legend, "_ncols", None) or min(len(pairs), 4)
            if len(pairs) >= 8:
                # Three columns make four rows and clip the first row at the
                # figure top; four columns keep three full rows on canvas.
                ncol = 4
            font = (legend.get_texts()[0].get_fontsize()
                    if legend.get_texts() else 7.0)
            legend.remove()
            ax.legend([handle for handle, _ in pairs],
                      [label for _, label in pairs],
                      loc="lower center", bbox_to_anchor=(0.5, 1.0),
                      ncol=min(int(ncol), 5), title=title or None,
                      frameon=False, fontsize=font,
                      handlelength=1.2, columnspacing=0.8, borderaxespad=0.2)


def _ensure_legend(ax) -> None:
    """Never leave a multi-series encoding without its key.

    Templates that draw their own legend already have one; templates that only
    label their artists would otherwise leave the reader to guess which colour
    is which.  A panel may choose placement, but the key is part of the
    encoding, not decoration.
    """
    if getattr(ax, "_fma_zoom_inset", False) or getattr(ax, "_fma_secondary_axis", False):
        return
    if ax.get_legend() is not None:
        return
    handles, labels = ax.get_legend_handles_labels()
    keep = [(handle, str(label)) for handle, label in zip(handles, labels)
            if label and not str(label).startswith("_")]
    unique = []
    seen = set()
    for handle, label in keep:
        if label in seen:
            continue
        seen.add(label)
        unique.append((handle, label))
    if len(unique) < 2:
        return
    direct = {str(text.get_text()).strip() for text in ax.texts
              if text.get_visible() and str(text.get_text()).strip()}
    if {label for _, label in unique} <= direct:
        return
    # The legend belongs to this Axes, not to the whole figure.  It sits in
    # the panel's own top margin/gap, so a reader never has to map a global
    # key back to one subplot.
    compact = len(unique) > 4
    # Ten series in three columns become four rows and their first row is
    # clipped by the figure top; four columns keep three full rows inside the
    # canvas.
    ncol = 4 if len(unique) >= 8 else min(len(unique), 3)
    ax.legend(handles=[handle for handle, _ in unique],
              labels=[label for _, label in unique],
              loc="lower center", bbox_to_anchor=(0.5, 1.0),
              ncol=ncol, frameon=False,
              fontsize=6.0 if compact else 7.0,
              handlelength=1.0 if compact else 1.2,
              columnspacing=0.6 if compact else 0.9, borderaxespad=0.2)


def render(fig, specs, *, width_mm: float = 160.0, height_mm: float = 100.0,
           ctx=None, strict_outside: bool = False,
           outside_warnings: list | None = None,
           panel_letters: bool | None = None):
    """Render panel specs; returns the created axes/subfigures.

    ``panel_letters=None`` keeps the automatic rule; ``False`` suppresses the
    A/B/C/D labels for a figure that is identified by its panel titles instead.
    """
    registry = panel_registry.build(_atlas_root())
    # A subfigure template's own axes_rect includes label margins.  When it
    # shares a figure with panel templates, align its inner axes to the plan
    # rect; otherwise its y-axis shifts right by those margins.
    mixed_axes = any(_uses_axes_cell(item, registry) for item in specs)
    label_panels = (_needs_panel_letters(specs) if panel_letters is None
                    else bool(panel_letters))
    made = []
    for panel_index, item in enumerate(specs):
        letter = (studio.panel_letter(item.get("panel_id"), panel_index)
                  if label_panels else "")
        atlas = str(item.get("atlas") or item.get("index") or "")
        call_kwargs = panel_addons.strip_addon_kwargs(dict(item.get("kwargs") or {}))
        options = item.get("options") or {}
        bundle_data = item.get("_bundle_data")
        heading = options.get("panel_title")
        color_family = (call_kwargs.pop("color_family", None)
                        or item.get("color_family") or options.get("color_family"))
        color_scope = (call_kwargs.pop("color_scope", None)
                       or item.get("color_scope") or options.get("color_scope", "category"))
        named_colors = call_kwargs.pop("series_colors", None) or options.get("series_colors")
        field_identity = (call_kwargs.pop("_field_color_identity", None)
                          or options.get("_field_color_identity"))
        data = item.get("data")
        if isinstance(data, Mapping):
            # Display options that carry row-aligned semantics must reach the
            # template even when the panel data was built by a display-slice
            # override.  Otherwise ``color_by``/``colors`` are silently lost
            # and the bars fall back to one colour.
            merged = None
            for key in ("color_by", "colors", "color_map", "legend"):
                if key in options and key not in data:
                    if merged is None:
                        merged = dict(data)
                    merged[key] = options[key]
            if merged is not None:
                data = merged
            # Add-on options are applied after the template.  Do not forward
            # them through a `**kwargs` draw: D16 would pass `stat_note` to
            # grouped_bars(), which rejects it.
            data = panel_addons.strip_addon_kwargs(data)
            item = dict(item)
            item["data"] = data

        def apply_colors(panel_ctx):
            if field_identity:
                tokens = {**panel_ctx.tokens, "_field_color_identity": field_identity}
                panel_ctx = replace(panel_ctx, tokens=tokens)
            panel_ctx = color.apply(panel_ctx, color_family, color_scope)
            if not color_family and not {"colors", "color", "bar_colors", "palette"}.intersection(call_kwargs):
                panel_ctx = color.apply_named(panel_ctx, color.bound_series_names(data), named_colors)
            return panel_ctx

        if custom_panels.is_custom(atlas):
            rect = [float(value) for value in item["rect_mm"]]
            reserve = custom_panels.scene_reserve(
                custom_panels.scene_document(item))
            if any(reserve.values()):
                x, y, w, h = rect
                left, right = reserve["left"], reserve["right"]
                bottom, top = reserve["bottom"], reserve["top"]
                if (w - left - right < custom_panels.MIN_AXES_MM
                        or h - bottom - top < custom_panels.MIN_AXES_MM):
                    raise ValueError(
                        f"面板 {item.get('panel_id') or atlas} 的 rect "
                        f"{w:g}×{h:g} mm 不足以留出框外空间：需要 left/right "
                        f"{left:g}/{right:g} mm、bottom/top {bottom:g}/{top:g} mm，"
                        "请改 panel_plan 或改用独立 support 面板")
                rect = [x + left, y + bottom,
                        w - left - right, h - bottom - top]
            ax = studio.axes_mm(fig, *rect, width_mm=width_mm,
                                height_mm=height_mm)
            ax._fma_panel_id = str(item.get("panel_id") or "")
            panel_ctx = ctx or studio.context(_atlas_root())
            # Scenes compile their labels from the panel width; the figure
            # context still says 160 mm, so bind the panel width explicitly.
            panel_ctx = replace(panel_ctx, width_mm=float(rect[2]))
            panel_ctx = apply_colors(panel_ctx)
            synth = item.get("synth") or {}
            if isinstance(synth, dict) and synth.get("ir"):
                from director import render_synth
                with panel_style(panel_ctx, width_mm=rect[2]):
                    render_synth.draw_ir(fig, ax, synth["ir"], panel_ctx.root,
                                         ctx=panel_ctx, cache={})
                    panel_addons.apply(ax, options, ctx=panel_ctx, bundle=bundle_data)
                if synth["ir"].get("design_ok") is False:
                    codes = [str(issue.get("code")) for issue in
                             synth["ir"].get("design_issues") or []]
                    raise ValueError(
                        f"面板 {item.get('panel_id')}: 合成图设计检查未通过: "
                        + "; ".join(codes))
            else:
                with panel_style(panel_ctx, width_mm=rect[2]):
                    custom_panels.draw_custom(ax, atlas, item.get("data") or {},
                                              panel_ctx, **call_kwargs)
                    panel_addons.apply(ax, options, ctx=panel_ctx, bundle=bundle_data)
            if heading is not None:
                _place_panel_heading(ax, heading, item["rect_mm"], width_mm,
                                     height_mm, panel_ctx, letter=letter)
            elif letter:
                _place_panel_heading(ax, f"{letter}.", item["rect_mm"],
                                     width_mm, height_mm, panel_ctx)
            made.append(ax)
            continue
        entry = _registry_entry(registry, item)
        if entry is None:
            raise KeyError(
                f"unknown atlas panel {item.get('folder') or item.get('index') or atlas!r}")
        folder = next(k for k, v in registry.items() if v is entry)
        module = _load_module(folder)
        panel_ctx = ctx or getattr(module, "ctx", studio.context(_atlas_root()))

        def draw_with_ctx(target, data, **kw):
            old = getattr(module, "ctx", None)
            module.ctx = panel_ctx
            try:
                return _call_draw(module, target, data, kw)
            finally:
                if old is None:
                    delattr(module, "ctx")
                else:
                    module.ctx = old

        rect = item["rect_mm"]
        kwargs = call_kwargs
        panel_ctx = apply_colors(panel_ctx)
        endpoint_raw = kwargs.pop("endpoint_ticks", item.get("endpoint_ticks"))
        endpoint_ticks = bool(endpoint_raw)
        endpoint_max = (float(endpoint_raw)
                        if isinstance(endpoint_raw, (int, float)) and not isinstance(endpoint_raw, bool)
                        else None)
        if entry["medium"] == "panel":
            proj = "3d" if entry.get("projection") == "3d" else (
                "polar" if entry.get("projection") == "polar" else None)
            ax = studio.axes_mm(fig, *rect, width_mm=width_mm,
                                height_mm=height_mm,
                                **({"projection": proj} if proj else {}))
            ax._fma_panel_id = str(item.get("panel_id") or "")
            _check_heatmap_size(entry, data)
            with panel_style(panel_ctx, width_mm=rect[2]):
                draw_with_ctx(ax, data, **kwargs)
                panel_addons.apply(ax, options, ctx=panel_ctx, bundle=bundle_data)
            if endpoint_ticks:
                include_endpoint_ticks(ax, "y", max_value=endpoint_max)
            if heading is not None:
                _place_panel_heading(ax, heading, rect, width_mm, height_mm,
                                     panel_ctx, letter=letter)
            elif letter:
                _place_panel_heading(ax, f"{letter}.", rect, width_mm,
                                     height_mm, panel_ctx)
            made.append(ax)
        elif entry["medium"] == "subfigure":
            if heading is not None:
                raise ValueError("options.panel_title 适用于单轴面板；子图模板使用原有标题")
            sub_rect = rect
            if mixed_axes:
                axes_rect = _template_axes_rect(module)
                if axes_rect:
                    sub_rect = _align_subfigure_rect(rect, axes_rect)
                    x, y, w, h = sub_rect
                    if (x < -0.5 or y < -0.5
                            or x + w > width_mm + 0.5
                            or y + h > height_mm + 0.5):
                        raise ValueError(
                            f"面板 {item.get('panel_id') or item.get('atlas')} "
                            f"的子图模板 {folder} 按 axes_rect 对齐后超出画布："
                            f"{sub_rect}；请调整 panel_plan 的 rect")
            sub = render_subfigure(fig, sub_rect, panel_ctx, draw_with_ctx, data,
                                   width_mm=width_mm, height_mm=height_mm,
                                   **kwargs)
            if any(k in options for k in panel_addons.ADDON_KEYS):
                sub_axes = [ax for ax in _panel_axes(sub)
                            if getattr(ax, "name", "rectilinear") == "rectilinear"]
                if sub_axes:
                    with panel_style(panel_ctx, width_mm=sub_rect[2]):
                        panel_addons.apply(sub_axes[0], options, ctx=panel_ctx, bundle=bundle_data)
            made.append(sub)
            if letter:
                studio.add_panel_letter(fig, letter, item["rect_mm"],
                                        width_mm=width_mm, height_mm=height_mm,
                                        ctx=panel_ctx)
        else:
            raise ValueError(f"{folder} is figure-only; render it standalone")
    if _figure_level_legends(fig):
        raise ValueError(
            "出现了整图级 fig.legend；图例必须放在对应面板上方，"
            "改用该面板自己的 Axes 图例")
    _lift_legends(fig, made)
    for panel in made:
        for ax in _panel_axes(panel):
            _ensure_legend(ax)
    _check_outside_overlaps(fig, specs, made, width_mm, height_mm,
                            strict_outside=strict_outside,
                            outside_warnings=outside_warnings)
    # 只提示：自定义面板的轴编码问题不在 atlas applicability 的覆盖范围内。
    # 检查失败也不能挡住出图。
    try:
        for message in figure_encoding.issues(fig):
            print(f"轴编码提醒：{message}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"轴编码检查异常（已跳过，不阻断出图）：{exc}", file=sys.stderr, flush=True)
    return made


def render_bound(fig, specs, *, root, project_root=None,
                 width_mm: float = 160.0, height_mm: float = 100.0, ctx=None,
                 strict_outside: bool = False,
                 outside_warnings: list | None = None):
    """Render figure_map specs that carry ``bundle`` + ``field_map``.

    ``make_figures.py`` gets specs from ``build_specs``; this helper loads the
    named bundle once and lets ``bind_panel`` construct each template's data.
    """
    from director.bind_panel import bind_bundle_panel, load_bundle

    root = Path(root)
    templates = Path(project_root or root)
    panel_ctx = ctx or studio.context(templates)
    bundles = {}
    bound = []
    for item in specs:
        bundle_data = None
        if "data" not in item:
            name = str(item.get("bundle") or "")
            if not name:
                raise ValueError(f"面板 {item.get('panel_id')}: 缺 bundle")
            if name not in bundles:
                bundles[name] = load_bundle(root, name)
            bundle = studio._translate_bundle(bundles[name], panel_ctx)
            bundle_data = bundle
            try:
                item = bind_bundle_panel(item, bundle, root=root, project_root=templates)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"面板 {item.get('panel_id')}（{item.get('atlas')} / {name}）：{exc}") from exc
        item_copy = dict(item)
        if bundle_data is not None:
            item_copy["_bundle_data"] = bundle_data
        bound.append(item_copy)
    return render(fig, bound, width_mm=width_mm, height_mm=height_mm,
                  ctx=panel_ctx, strict_outside=strict_outside,
                  outside_warnings=outside_warnings)


def boxes(n: int, **kwargs):
    return panel_layout.boxes(n, **kwargs)
