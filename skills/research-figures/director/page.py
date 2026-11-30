# -*- coding: utf-8 -*-
"""Page-fit rules for director figures.

The default body is the measured CUMCM frame (163.2 x 259.3 mm).  A template
may declare ``figure_width_mm`` in ``paper/structure.json``; APMCM is about
146.4 mm and MCM about 158.8 mm on A4.  Abstract-page exceptions are handled
by the paper layout, not by a figure: every generated figure must fit the body.
"""
from __future__ import annotations

from pathlib import Path

A4_MM = (210.0, 297.0)
BODY_MM = (163.2, 259.3)
CONTENT_MM = BODY_MM


def body_mm(root=None) -> tuple[float, float]:
    """Return the active paper's body box.

    Templates may declare ``figure_width_mm`` in ``structure.default.json``;
    APMCM's 31.8 mm side margins leave only ~146.4 mm, and MCM's 1 in margins
    leave ~158.8 mm on A4.  Legacy CUMCM keeps its measured 163.2 mm.
    """
    if root is None:
        return CONTENT_MM
    try:
        import sys
        project = Path(__file__).resolve().parents[3]
        if str(project) not in sys.path:
            sys.path.insert(0, str(project))
        from lib.paper_profile import active_profile
        data = active_profile(root)
    except Exception:
        data = {}
    width = data.get("figure_width_mm") if isinstance(data, dict) else None
    if isinstance(width, (int, float)) and width > 0:
        return (float(width), CONTENT_MM[1])
    return CONTENT_MM


def assert_fit(width_mm: float, height_mm: float, root=None) -> None:
    max_w, max_h = body_mm(root)
    if width_mm > max_w + 1e-6:
        raise ValueError(
            f"figure width {width_mm:.1f} mm exceeds paper body width {max_w:.1f} mm; "
            f"split or re-compose")
    if height_mm > max_h + 1e-6:
        raise ValueError(
            f"figure height {height_mm:.1f} mm exceeds paper body height {max_h:.1f} mm; "
            f"split or re-compose")
