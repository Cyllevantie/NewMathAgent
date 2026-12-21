# -*- coding: utf-8 -*-
"""圆柱体径向场剖切：纵剖圆柱 + 镜像径向场 + 边界/尺寸标注。"""
from __future__ import annotations

import os
import sys

import numpy as np

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from matplotlib.patches import FancyArrowPatch, Rectangle

from core.figures.plot_utils import get_palette, get_colormap

PALETTE = get_palette("auto")

INK = "#1F3A5F"
LINE = "#3D5F82"
BOUNDARY = "#B45F06"
MUTED = "#8AA0B5"
EDGE_WIDTH = 1.0
ARROW_WIDTH = 0.9
NOTE_PT = 8.6
GAMMA = 0.6

DEMO = {
    "radius_cm": 1.2,
    "length_cm": 6.0,
    "profile": [0.20, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98],
    "labels": {
        "boundary": "蒸发边界",
        "length": "长度",
        "radius": "半径",
        "field": "含水率",
    },
}


def configure() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                            "PingFang SC", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": 9.5,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
    })


def _field_cmap(quantity: str = "moisture"):
    """Resolve a sequential colormap for the physical quantity."""
    base = get_colormap("Blues")
    if isinstance(base, str):
        base = mpl.colormaps[base]
    # Trim the near-white low end so the field stays readable on white.
    return LinearSegmentedColormap.from_list(
        "field_blues", base(np.linspace(0.28, 1.0, 256)))


def draw(ax, data, **kwargs):
    """Draw a longitudinal cylinder cutaway with a mirrored radial field."""
    data = dict(data or {})
    radius = float(data.get("radius_cm") or 0.5)
    length = float(data.get("length_cm") or 8.0)
    profile = np.asarray(data.get("profile"), float)
    if radius <= 0 or length <= 0:
        raise ValueError("radius_cm / length_cm 必须为正数")
    if profile.ndim != 1 or profile.size < 2:
        raise ValueError("profile 必须是一维径向序列，至少两个点")

    labels = dict(DEMO["labels"])
    labels.update(data.get("labels") or {})
    labels.update(kwargs.get("labels") or {})
    annotate = bool(data.get("annotate", True))
    colorbar = bool(data.get("colorbar", False))
    cmap = kwargs.get("cmap") or data.get("cmap") or _field_cmap(
        data.get("quantity", "moisture"))

    nx, ny = 700, 260
    yy = np.linspace(-radius, radius, ny)
    rr = np.abs(yy)[:, None] / radius * np.ones((1, nx))
    field = np.interp(rr.ravel(), np.linspace(0.0, 1.0, profile.size),
                      profile).reshape(ny, nx)
    vmin, vmax = float(np.nanmin(field)), float(np.nanmax(field))
    if not np.isfinite(vmin) or not np.isfinite(vmax):
        raise ValueError("profile 含非有限值")
    if vmax <= vmin:
        vmax = vmin + 1e-9

    image = ax.imshow(
        field, extent=[0.0, length, -radius, radius], origin="lower",
        aspect="auto", cmap=cmap,
        norm=PowerNorm(GAMMA, vmin=vmin, vmax=vmax),
        interpolation="bilinear", zorder=1)

    ax.add_patch(Rectangle((0.0, -radius), length, 2.0 * radius, fill=False,
                           ec=LINE, lw=EDGE_WIDTH, zorder=3))
    ax.add_patch(patches.Ellipse((length, 0.0), 0.44, 2.0 * radius, fill=False,
                                 ec=LINE, lw=EDGE_WIDTH, zorder=3))

    if annotate:
        for x in np.linspace(0.8, length - 0.8, 5):
            ax.add_patch(FancyArrowPatch(
                (x, radius), (x, radius * 1.22), arrowstyle="-|>",
                mutation_scale=7, color=BOUNDARY,
                lw=ARROW_WIDTH, zorder=5, clip_on=False))
        ax.text(length / 2.0, radius * 1.30, labels["boundary"],
                ha="center", va="bottom", fontsize=NOTE_PT,
                color=BOUNDARY, zorder=6)
        ax.annotate(
            "", xy=(length * 0.12, -radius * 1.18),
            xytext=(length * 0.88, -radius * 1.18),
            arrowprops=dict(arrowstyle="<->", color=LINE, lw=0.8))
        ax.text(length / 2.0, -radius * 1.30,
                f"{labels['length']} {length:g} cm", ha="center", va="top",
                fontsize=NOTE_PT, color=INK)
        ax.annotate(
            "", xy=(length * 0.04, -radius * 0.55),
            xytext=(length * 0.04, radius * 0.55),
            arrowprops=dict(arrowstyle="<->", color=LINE, lw=0.8))
        ax.text(-0.32, 0.0, f"{labels['radius']} {radius:g} cm",
                rotation=90, va="center", ha="center",
                fontsize=NOTE_PT, color=INK)

    ax.set_xlim(-0.55, length + 0.95)
    ax.set_ylim(-radius * 1.55, radius * 1.55)
    ax.set_aspect("equal")
    ax.apply_aspect()
    ax.axis("off")

    if colorbar:
        fig = ax.figure
        pos = ax.get_position()
        if pos.x1 + 0.08 > 1.0:
            ax.set_position([pos.x0, pos.y0,
                             max(0.05, pos.width - 0.08), pos.height])
            ax.apply_aspect()
            pos = ax.get_position()
        cax = fig.add_axes([pos.x1 + 0.012, pos.y0, 0.010, pos.height])
        cb = fig.colorbar(image, cax=cax)
        cb.set_label(labels.get("field") or "", fontsize=NOTE_PT, color=INK)
        cb.outline.set_edgecolor("#334155")
        cb.outline.set_linewidth(0.8)
        cb.ax.tick_params(labelsize=8.5, colors=INK)
    return ax


def demo_data():
    return {
        "radius_cm": DEMO["radius_cm"],
        "length_cm": DEMO["length_cm"],
        "profile": list(DEMO["profile"]),
        "labels": dict(DEMO["labels"]),
        "colorbar": True,
    }


def main():
    configure()
    fig = plt.figure(figsize=(7.2, 4.2), facecolor="#FFFFFF")
    ax = fig.add_axes([0.04, 0.04, 0.92, 0.92])
    draw(ax, demo_data())
    for spine in ax.spines.values():
        spine.set_visible(False)

    cid = "cylinder_field_cutaway"
    out_path = (os.environ.get("NMA_FIG_OUT_PNG")
                or os.environ.get("NMA_FIG_OUT_PDF")
                or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png"))
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
