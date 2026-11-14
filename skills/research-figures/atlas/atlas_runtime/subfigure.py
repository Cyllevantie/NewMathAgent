# -*- coding: utf-8 -*-
"""Embed a draw(fig, data) template as a subfigure of a parent figure."""
from __future__ import annotations

from matplotlib.transforms import Bbox

from atlas_runtime.panel_context import panel_style


def add_subfigure(fig, rect_mm, *, width_mm: float = 160.0, height_mm: float = 100.0):
    x, y, w, h = rect_mm
    left, right = x / width_mm, (x + w) / width_mm
    bottom, top = y / height_mm, (y + h) / height_mm
    gs = fig.add_gridspec(1, 1)
    sub = fig.add_subfigure(gs[0, 0])
    # Matplotlib 3.11 ignores explicit bounds on a 1x1 GridSpec in
    # add_subfigure; re-anchor or every embedded subfigure spans the figure.
    sub._redo_transform_rel_fig(
        Bbox.from_bounds(left, bottom, right - left, top - bottom)
    )
    return sub


def render_subfigure(fig, rect_mm, ctx, draw, data, *, width_mm: float = 160.0,
                     height_mm: float = 100.0, **kwargs):
    sub = add_subfigure(fig, rect_mm, width_mm=width_mm, height_mm=height_mm)
    with panel_style(ctx, width_mm=rect_mm[2]):
        draw(sub, data, **kwargs)
    return sub
