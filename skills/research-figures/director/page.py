# -*- coding: utf-8 -*-
"""A4 page-fit rules for director figures.

The paper's measured text frame is 163.2 x 259.3 mm (left/right margins
25.0/21.8 mm; top/footer 24.2/13.5 mm, see ``paper/_base/preamble.tex``).
Abstract-page exceptions are handled by the paper layout, not by a figure:
every generated figure must fit the body.
"""
from __future__ import annotations

A4_MM = (210.0, 297.0)
BODY_MM = (163.2, 259.3)
CONTENT_MM = BODY_MM


def assert_fit(width_mm: float, height_mm: float) -> None:
    max_w, max_h = CONTENT_MM
    if width_mm > max_w + 1e-6:
        raise ValueError(
            f"figure width {width_mm:.1f} mm exceeds paper body width {max_w:.1f} mm; "
            f"split or re-compose")
    if height_mm > max_h + 1e-6:
        raise ValueError(
            f"figure height {height_mm:.1f} mm exceeds paper body height {max_h:.1f} mm; "
            f"split or re-compose")
