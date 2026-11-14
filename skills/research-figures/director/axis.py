# -*- coding: utf-8 -*-
"""Axis tick rules for director panels."""
from __future__ import annotations

import numpy as np


def include_endpoint_ticks(ax, axis: str = "y", *, max_ticks: int = 7, max_value: float | None = None) -> None:
    """Ensure the first/last data limits are labelled, when ticks are numeric."""
    view_lim = getattr(ax, f"get_{axis}lim")()
    data_lim = getattr(ax.dataLim, f"interval{axis}")
    ticks = list(getattr(ax, f"get_{axis}ticks")())
    labels = [t.get_text() for t in getattr(ax, f"get_{axis}ticklabels")()]
    if not ticks or any(lbl.strip() and not _numeric_label(lbl) for lbl in labels):
        return
    lo, hi = (float(data_lim[0]), float(data_lim[1]))
    if max_value is not None and np.isfinite(float(max_value)):
        hi = float(max_value)
    if not (np.isfinite(lo) and np.isfinite(hi)) or hi <= lo:
        lo, hi = float(view_lim[0]), float(view_lim[1])
    keep = [float(t) for t in ticks if lo - 1e-9 <= float(t) <= hi + 1e-9]
    # Add the data maximum; do not add a margin-inflated view limit.
    if not any(abs(float(t) - hi) <= 1e-9 for t in keep):
        keep.append(hi)
    if lo == 0.0 and not any(abs(float(t)) <= 1e-9 for t in keep):
        keep.append(0.0)
    keep = sorted(set(round(v, 10) for v in keep))
    if len(keep) > max_ticks:
        # keep endpoints and evenly thin the interior
        inner = keep[1:-1]
        step = max(1, int(np.ceil(len(inner) / max(1, max_ticks - 2))))
        keep = [keep[0]] + inner[::step] + [keep[-1]]
    getattr(ax, f"set_{axis}ticks")(keep)


def _numeric_label(text: str) -> bool:
    text = text.strip().replace("\u2212", "-").replace(",", "")
    if text in {"", "−"}:
        return True
    try:
        float(text)
        return True
    except ValueError:
        return False
