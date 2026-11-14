# -*- coding: utf-8 -*-
"""Standalone binding/rendering for the 8 figure-only atlas templates.

Figure-only templates are whole-page compositions with bespoke ``draw(fig, ...)``
signatures (D30/D32/D33/D50/D61/D79/D80/D81).  They cannot be embedded as a
panel; the director renders them on a full canvas instead.
"""
from __future__ import annotations

from pathlib import Path

from atlas_runtime import studio

from director.bind_panel import atlas_entry, bind_panel
from director.render_panels import _atlas_root, _call_draw, _load_module


def bind_figure(root: str | Path, atlas: str, field_map: dict,
                bundle: dict, *, options: dict | None = None) -> dict:
    """Build the data mapping for a figure-only template."""
    return bind_panel(root, atlas, field_map, bundle, options=options)


def render_figure(root: str | Path, atlas: str, field_map: dict, bundle: dict,
                  *, width_mm: float = 160.0, height_mm: float = 100.0,
                  options: dict | None = None):
    """Draw a figure-only template on a full canvas and return the figure."""
    row = atlas_entry(root, atlas)
    folder = str(row.get("folder") or "")
    module = _load_module(folder)
    ctx = studio.context(root)
    fig = studio.canvas(ctx, width_mm=width_mm, height_mm=height_mm, constrained=False)
    data = bind_figure(root, atlas, field_map, studio._translate_bundle(bundle, ctx),
                       options=options)
    old = getattr(module, "ctx", None)
    module.ctx = ctx
    try:
        _call_draw(module, fig, data)
    finally:
        if old is None:
            delattr(module, "ctx")
        else:
            module.ctx = old
    return fig
