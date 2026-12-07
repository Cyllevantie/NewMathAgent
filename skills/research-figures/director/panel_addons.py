# -*- coding: utf-8 -*-
"""Declarative panel enrichment add-ons applied after template drawing.

Keeps atlas templates unchanged while enabling ``deepseek-flash`` and director
specs to attach ``zoom_inset``, ``threshold_band``, ``stat_note``, ``callouts``,
and ``color_mode: "sequential"`` / ``highlight_items`` purely via ``options``.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from atlas_runtime import studio

ADDON_KEYS = frozenset({
    "zoom_inset",
    "threshold_band",
    "threshold_bands",
    "stat_note",
    "callouts",
    "color_mode",
    "sequential_ramp",
    "highlight_items",
    "bar_edge",
    "ci_band",
    "ci_bands",
    "secondary_overlay",
})


def _resolve_array(val, bundle: Mapping | None):
    if isinstance(val, str) and isinstance(bundle, Mapping) and val in bundle:
        return bundle[val]
    return val


def strip_addon_kwargs(kwargs: Mapping | None) -> dict:
    """Return a copy of ``kwargs`` without addon-only keys."""
    if not kwargs:
        return {}
    return {k: v for k, v in kwargs.items() if k not in ADDON_KEYS}


def apply(ax, options: Mapping | None, *, ctx=None, bundle: Mapping | None = None) -> dict:
    """Apply declarative add-on options onto ``ax`` in safe visual order."""
    if not isinstance(options, Mapping) or getattr(ax, "name", "rectilinear") != "rectilinear":
        return {}
    applied: dict[str, object] = {}

    if any(k in options for k in ("color_mode", "sequential_ramp", "highlight_items", "bar_edge")):
        studio.apply_bar_polish(
            ax,
            color_mode=options.get("color_mode"),
            sequential_ramp=str(options.get("sequential_ramp") or "ocean"),
            highlight_items=options.get("highlight_items"),
            bar_edge=str(options.get("bar_edge") or "white"),
            ctx=ctx,
        )
        applied["bar_polish"] = True

    ci_list: list[Mapping] = []
    cb = options.get("ci_band")
    if isinstance(cb, Mapping):
        ci_list.append(cb)
    elif isinstance(cb, Sequence) and not isinstance(cb, (str, bytes)):
        ci_list.extend(item for item in cb if isinstance(item, Mapping))
    cbs = options.get("ci_bands")
    if isinstance(cbs, Sequence) and not isinstance(cbs, (str, bytes)):
        ci_list.extend(item for item in cbs if isinstance(item, Mapping))
    if ci_list:
        drawn_ci = 0
        for item in ci_list:
            kw = dict(item)
            if "x" in kw and "low" in kw and "high" in kw:
                x_v = _resolve_array(kw.pop("x"), bundle)
                lo_v = _resolve_array(kw.pop("low"), bundle)
                hi_v = _resolve_array(kw.pop("high"), bundle)
                if studio.add_ci_band(ax, x_v, lo_v, hi_v, ctx=ctx, **kw) is not None:
                    drawn_ci += 1
        if drawn_ci:
            applied["ci_bands"] = drawn_ci

    bands: list[Mapping] = []
    tb = options.get("threshold_band")
    if isinstance(tb, Mapping):
        bands.append(tb)
    elif isinstance(tb, Sequence) and not isinstance(tb, (str, bytes)):
        bands.extend(item for item in tb if isinstance(item, Mapping))
    tbs = options.get("threshold_bands")
    if isinstance(tbs, Sequence) and not isinstance(tbs, (str, bytes)):
        bands.extend(item for item in tbs if isinstance(item, Mapping))
    if bands:
        for band in bands:
            studio.add_threshold_band(ax, ctx=ctx, **dict(band))
        applied["threshold_bands"] = len(bands)

    sec = options.get("secondary_overlay")
    if isinstance(sec, Mapping) and "x" in sec and "y" in sec:
        kw = dict(sec)
        x_v = _resolve_array(kw.pop("x"), bundle)
        y_v = _resolve_array(kw.pop("y"), bundle)
        ax2 = studio.add_secondary_overlay(ax, x_v, y_v, ctx=ctx, **kw)
        applied["secondary_overlay"] = ax2 is not None

    callouts = options.get("callouts")
    if isinstance(callouts, Sequence) and not isinstance(callouts, (str, bytes)):
        drawn = studio.add_callouts(ax, callouts, ctx=ctx)
        applied["callouts"] = len(drawn)

    stat_note = options.get("stat_note")
    if stat_note:
        if isinstance(stat_note, Mapping):
            studio.add_stat_note(ax, ctx=ctx, **dict(stat_note))
        else:
            studio.add_stat_note(ax, stat_note, ctx=ctx)
        applied["stat_note"] = True

    zoom = options.get("zoom_inset")
    if isinstance(zoom, Mapping) and zoom.get("xlim") is not None:
        axins = studio.add_zoom_inset(ax, ctx=ctx, **dict(zoom))
        applied["zoom_inset"] = axins is not None

    return applied
