# -*- coding: utf-8 -*-
"""Simple millimetre layout planner for 1-4 panel figures."""
from __future__ import annotations

from atlas_runtime import studio


def boxes(n: int, width_mm: float = 160.0, height_mm: float = 100.0,
          *, margin: float = 7.0, gutter: float = 28.0, hero: bool = False,
          hero_fraction: float = 0.60, anchor: str | None = None,
          fraction: float | None = None):
    """Return bottom-left-origin (x, y, w, h) boxes in millimetres.

    The first box is the large slot.  ``anchor`` selects the 3-panel side
    (``left``/``right``) and the 4-panel 1+3 direction (``left``/``top``);
    ``fraction`` is the large dimension's share.  Layouts are deterministic:
    the same roles/weights produce the same signature.
    """
    if n < 1 or n > 4:
        raise ValueError("panel layout supports 1-4 panels")
    w = width_mm - 2 * margin
    h = height_mm - 2 * margin
    if w <= 0 or h <= 0:
        raise ValueError("canvas too small for the requested margins")
    if n >= 2 and w <= gutter:
        raise ValueError("gutter leaves no panel width")
    if n >= 3 and h <= gutter:
        raise ValueError("gutter leaves no panel height")
    if n == 4 and anchor == "left" and h <= 2 * gutter:
        raise ValueError("gutter leaves no stacked panel height")
    if n == 4 and anchor == "top" and w <= 2 * gutter:
        raise ValueError("gutter leaves no bottom panel width")
    if n == 1:
        return [(margin, margin, w, h)]
    if n == 2:
        if not 0 < hero_fraction < 1:
            raise ValueError("hero_fraction must be between 0 and 1")
        lw = (hero_fraction * (w - gutter)) if hero else (w - gutter) / 2
        return [(margin, margin, lw, h),
                (margin + lw + gutter, margin, w - lw - gutter, h)]
    if n == 3:
        share = 0.42 if fraction is None else fraction
        if not 0 < share < 1:
            raise ValueError("fraction must be between 0 and 1")
        rh = (h - gutter) / 2
        if anchor == "right":
            rw = share * (w - gutter)
            lw = w - rw - gutter
            return [(margin + lw + gutter, margin, rw, h),
                    (margin, margin + rh + gutter, lw, rh),
                    (margin, margin, lw, rh)]
        lw = share * (w - gutter)
        rw = w - lw - gutter
        return [(margin, margin, lw, h),
                (margin + lw + gutter, margin + rh + gutter, rw, rh),
                (margin + lw + gutter, margin, rw, rh)]
    # 2 x 2 or a 1+3 with the large slot first.
    if anchor == "left":
        share = 0.46 if fraction is None else fraction
        if not 0 < share < 1:
            raise ValueError("fraction must be between 0 and 1")
        lw = share * (w - gutter)
        rw = w - lw - gutter
        rh = (h - 2 * gutter) / 3
        return [(margin, margin, lw, h),
                (margin + lw + gutter, margin + 2 * (rh + gutter), rw, rh),
                (margin + lw + gutter, margin + rh + gutter, rw, rh),
                (margin + lw + gutter, margin, rw, rh)]
    if anchor == "top":
        share = 0.46 if fraction is None else fraction
        if not 0 < share < 1:
            raise ValueError("fraction must be between 0 and 1")
        th = share * (h - gutter)
        bh = h - th - gutter
        cw = (w - 2 * gutter) / 3
        return [(margin, margin + bh + gutter, w, th),
                (margin, margin, cw, bh),
                (margin + cw + gutter, margin, cw, bh),
                (margin + 2 * (cw + gutter), margin, cw, bh)]
    cw = (w - gutter) / 2
    ch = (h - gutter) / 2
    return [(margin, margin + ch + gutter, cw, ch),
            (margin + cw + gutter, margin + ch + gutter, cw, ch),
            (margin, margin, cw, ch),
            (margin + cw + gutter, margin, cw, ch)]


def apply(fig, boxes_mm, *, width_mm: float = 160.0, height_mm: float = 100.0,
          projection=None):
    """Create axes for each box; ``projection`` may be a string or a list."""
    out = []
    for i, (x, y, w, h) in enumerate(boxes_mm):
        proj = projection[i] if isinstance(projection, (list, tuple)) else projection
        kw = {"projection": proj} if proj else {}
        out.append(studio.axes_mm(fig, x, y, w, h, width_mm=width_mm,
                                  height_mm=height_mm, **kw))
    return out


def stack(n: int, width_mm: float = 160.0, height_mm: float = 100.0,
          *, margin: float = 7.0, gutter: float = 5.0):
    """Return n bottom-to-top boxes stacked vertically."""
    if n < 1 or n > 4:
        raise ValueError("stack layout supports 1-4 panels")
    w = width_mm - 2 * margin
    h = height_mm - 2 * margin
    each = (h - gutter * (n - 1)) / n
    return [(margin, margin + i * (each + gutter), w, each) for i in range(n)]
