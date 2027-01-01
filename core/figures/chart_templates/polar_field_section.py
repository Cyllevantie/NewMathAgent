# -*- coding: utf-8 -*-
"""截面场云图：由一条径向剖面生成圆截面的填色等值线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

from core.figures.plot_utils import get_palette, get_colormap

CMAP = get_colormap()
PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"


def polar_field_section(ax, r, values, *, quantity="value", unit="",
                        levels=12, contours=True, cmap=None):
    """Circular cross-section filled contour from one radial profile."""
    r = np.asarray(r, float)
    values = np.asarray(values, float)
    if r.ndim != 1 or values.ndim != 1 or r.size != values.size:
        raise ValueError("r/values 必须是一维且等长")
    if r.size < 3:
        raise ValueError("径向剖面至少需要三个点")
    order = np.argsort(r)
    r, values = r[order], values[order]
    if float(r[0]) < 0.0:
        raise ValueError("半径不能为负")

    theta = np.linspace(0.0, 2.0 * np.pi, 181)
    radius, angle = np.meshgrid(r, theta)
    x = radius * np.cos(angle)
    y = radius * np.sin(angle)
    z = np.broadcast_to(values, radius.shape)

    cmap = cmap if cmap is not None else CMAP
    filled = ax.contourf(x, y, z, levels=int(levels), cmap=cmap)

    if contours:
        lines = ax.contour(x, y, z, levels=min(int(levels), 6),
                           colors="white", linewidths=0.45, alpha=0.75)
        ax.clabel(lines, inline=True, fontsize=8.0, fmt="%.3g",
                  colors="#1F2937")

    ax.add_patch(patches.Circle((0.0, 0.0), float(r[-1]), fill=False,
                                ec="#334155", lw=0.9))
    ax.set_aspect("equal")
    ax.axis("off")

    label = f"{quantity} / {unit}" if unit else str(quantity)
    cb = ax.figure.colorbar(filled, ax=ax, label=label, shrink=0.82)
    cb.ax.tick_params(labelsize=8.5)
    cb.outline.set_edgecolor("#334155")
    cb.outline.set_linewidth(0.8)
    return ax


def demo_data():
    r = np.linspace(0.0, 2.0, 81)
    values = 36.8 - 3.2 * (r / 2.0) ** 2
    return {
        "r": r,
        "values": values,
        "quantity": "温度",
        "unit": r"$^\circ$C",
    }


def main():
    cid = "polar_field_section"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    data = demo_data()

    fig = plt.figure(figsize=(5.4, 4.6), facecolor="#FFFFFF")
    ax = fig.add_axes([0.04, 0.06, 0.78, 0.84])

    polar_field_section(
        ax,
        data["r"],
        data["values"],
        quantity=data["quantity"],
        unit=data["unit"],
        levels=12,
        contours=True,
        cmap=CMAP,
    )

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
