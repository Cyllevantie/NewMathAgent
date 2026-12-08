# -*- coding: utf-8 -*-
"""D109 圆柱体径向场剖切：纵剖圆柱 + 镜像径向场 + 边界/尺寸标注。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.colors import PowerNorm
from matplotlib.patches import FancyArrowPatch, Rectangle

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D109"
NAME = "圆柱体径向场剖切"

STYLE = {
    "figsize": (7.2, 4.2),
    "axes_rect": [0.04, 0.04, 0.92, 0.92],
    "cmap": "Blues",
    "gamma": 0.6,
    "ink": "#1F3A5F",
    "line": "#3D5F82",
    "boundary": "#B45F06",
    "muted": "#8AA0B5",
    "edge_width": 1.0,
    "arrow_width": 0.9,
    "note_pt": 8.6,
    "demo": {
        "radius_cm": 1.2,
        "length_cm": 6.0,
        "profile": [0.20, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98],
        "labels": {
            "boundary": "蒸发边界",
            "length": "长度",
            "radius": "半径",
            "field": "含水率",
        },
    },
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.unicode_minus": False,
    })


def draw(ax, data, **kwargs):
    """Draw a longitudinal cylinder cutaway with a mirrored radial field.

    ``data`` keys: ``radius_cm``, ``profile`` (1-D radial values from centre to
    wall), ``length_cm``, ``labels`` (boundary/length/radius/field), optional
    ``cmap``, ``annotate`` and ``colorbar``.  ``kwargs`` may override labels.
    """
    data = dict(data or {})
    radius = float(data.get("radius_cm") or 0.5)
    length = float(data.get("length_cm") or 8.0)
    profile = np.asarray(data.get("profile"), float)
    if radius <= 0 or length <= 0:
        raise ValueError("radius_cm / length_cm 必须为正数")
    if profile.ndim != 1 or profile.size < 2:
        raise ValueError("profile 必须是一维径向序列，至少两个点")

    labels = dict(STYLE["demo"]["labels"])
    labels.update(data.get("labels") or {})
    labels.update(kwargs.get("labels") or {})
    annotate = bool(data.get("annotate", True))
    colorbar = bool(data.get("colorbar", False))
    cmap = studio.field_cmap(
        ctx, data.get("quantity", "value"), unit=data.get("unit", ""),
        colorbar_label=labels.get("field"),
        cmap=kwargs.get("cmap") or data.get("cmap"))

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
        aspect="auto", cmap=cmap, norm=PowerNorm(STYLE["gamma"], vmin=vmin,
                                                 vmax=vmax),
        interpolation="bilinear", zorder=1)
    ax.add_patch(Rectangle((0.0, -radius), length, 2.0 * radius, fill=False,
                           ec=STYLE["line"], lw=STYLE["edge_width"], zorder=3))
    ax.add_patch(patches.Ellipse((length, 0.0), 0.44, 2.0 * radius, fill=False,
                                 ec=STYLE["line"], lw=STYLE["edge_width"],
                                 zorder=3))

    if annotate:
        for x in np.linspace(0.8, length - 0.8, 5):
            ax.add_patch(FancyArrowPatch(
                (x, radius), (x, radius * 1.22), arrowstyle="-|>",
                mutation_scale=7, color=STYLE["boundary"],
                lw=STYLE["arrow_width"], zorder=5, clip_on=False))
        ax.text(length / 2.0, radius * 1.30, labels["boundary"],
                ha="center", va="bottom", fontsize=STYLE["note_pt"],
                color=STYLE["boundary"], zorder=6)
        ax.annotate(
            "", xy=(length * 0.12, -radius * 1.18),
            xytext=(length * 0.88, -radius * 1.18),
            arrowprops=dict(arrowstyle="<->", color=STYLE["line"], lw=0.8))
        ax.text(length / 2.0, -radius * 1.30,
                f"{labels['length']} {length:g} cm", ha="center", va="top",
                fontsize=STYLE["note_pt"], color=STYLE["ink"])
        ax.annotate(
            "", xy=(length * 0.04, -radius * 0.55),
            xytext=(length * 0.04, radius * 0.55),
            arrowprops=dict(arrowstyle="<->", color=STYLE["line"], lw=0.8))
        ax.text(-0.32, 0.0, f"{labels['radius']} {radius:g} cm",
                rotation=90, va="center", ha="center",
                fontsize=STYLE["note_pt"], color=STYLE["ink"])

    ax.set_xlim(-0.55, length + 0.95)
    ax.set_ylim(-radius * 1.55, radius * 1.55)
    ax.set_aspect("equal")
    ax.apply_aspect()
    ax.axis("off")
    title = data.get("title") or kwargs.get("title")
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=4)
    if colorbar:
        fig = ax.figure
        pos = ax.get_position()
        # A panel flush with the right edge has no outside margin: reserve
        # 8% of the figure width for the bar and its label instead of
        # drawing them off-canvas.
        if pos.x1 + 0.08 > 1.0:
            ax.set_position([pos.x0, pos.y0,
                             max(0.05, pos.width - 0.08), pos.height])
            ax.apply_aspect()
            pos = ax.get_position()
        cax = fig.add_axes([pos.x1 + 0.012, pos.y0, 0.010, pos.height])
        fig.colorbar(image, cax=cax, label=labels.get("field") or "")
    return ax


def demo_data():
    return {
        "radius_cm": STYLE["demo"]["radius_cm"],
        "length_cm": STYLE["demo"]["length_cm"],
        "profile": list(STYLE["demo"]["profile"]),
        "labels": dict(STYLE["demo"]["labels"]),
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
