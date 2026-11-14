# -*- coding: utf-8 -*-
"""Legend placement rules for small director panels."""
from __future__ import annotations


def above(ax, *, ncol: int = 2, fontsize: float = 7.5, pad: float = 0.02):
    """Place a horizontal legend above the Axes, outside the data area."""
    handles, labels = ax.get_legend_handles_labels()
    old = ax.get_legend()
    if old is not None:
        old.remove()
    if not handles:
        return None
    return ax.legend(
        handles, labels, loc="lower left", bbox_to_anchor=(0.0, 1.0 + pad, 1.0, 0.2),
        mode="expand", ncol=ncol, fontsize=fontsize, frameon=False,
        handlelength=1.3, handletextpad=0.4, columnspacing=0.9,
        borderaxespad=0.0,
    )
