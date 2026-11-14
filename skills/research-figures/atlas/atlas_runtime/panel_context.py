# -*- coding: utf-8 -*-
"""Per-panel style context.

Importing atlas templates sets matplotlib/charts globals; composing several
templates in one figure must set each panel's STYLE, render, then restore the
previous globals.  This module is the single place that does that.
"""
from __future__ import annotations

from contextlib import contextmanager

from atlas_lib.visualization import charts
from atlas_runtime import studio


@contextmanager
def panel_style(ctx, *, width_mm: float | None = None):
    """Apply one template's STYLE for the duration of one panel."""
    previous = getattr(charts, "_DEFAULT_SETTINGS", None)
    charts.set_default_settings(ctx.tokens)
    try:
        with studio.style(ctx, width_mm=width_mm):
            yield
    finally:
        charts._DEFAULT_SETTINGS = previous
