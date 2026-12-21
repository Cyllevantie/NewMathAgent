# -*- coding: utf-8 -*-
"""水平受力图：水平地面上的方块受 N、mg、f 与斜向上拉力 F，并标出 θ 角。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with the
caller's angle, mass labels and force toggles.
"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, FancyArrowPatch, Rectangle

from styles.typography import TYPOGRAPHY

INDEX = "D83"
NAME = "水平受力图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.0, 4.4),
    "axes_rect": [0.08, 0.08, 0.84, 0.84],
    "xlim": (-2.42, 2.42),
    "ylim": (-1.12, 2.26),
    "ink": "#1F2937",
    "block_fill": "#E8EEF7",
    "top_block_fill": "#F3EFE6",
    "hatch": "#B6C2CF",
    "force": "#C0504D",
    "guide": "#64748B",
    "object_lw": 1.4,
    "hatch_lw": 0.8,
    "hatch_step": 0.22,
    "hatch_dx": 0.16,
    "hatch_dy": 0.21,
    "force_lw": 1.3,
    "force_head": 13.0,
    "guide_lw": 0.8,
    "guide_dashes": (3.6, 2.4),
    "label_pt": 9.0,
    "ground_span": (-2.20, 2.20),
    "block_x": -0.60,
    "block_w": 1.20,
    "block_h": 0.78,
    "top_block_w": 0.72,
    "top_block_h": 0.40,
    "arrow_len": {"normal": 1.59, "gravity": 1.31,
                  "friction": 1.45, "applied": 1.75},
    "arc_radius": 0.72,
    "angle_label_radius": 0.86,
    "arrow_label_gap": 0.11,
    "dash_len": 1.45,
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.frameon": False,
    })


def _deg_text(value: float) -> str:
    return f"{value:g}"


def _arrow(ax, tail, tip) -> None:
    ax.add_patch(FancyArrowPatch(
        tail, tip, arrowstyle="-|>", mutation_scale=STYLE["force_head"],
        linewidth=STYLE["force_lw"], color=STYLE["force"],
        shrinkA=0.0, shrinkB=0.0, capstyle="butt", joinstyle="miter",
        zorder=5))


def _label(ax, x, y, text, ha, va) -> None:
    ax.text(x, y, text, ha=ha, va=va, fontsize=STYLE["label_pt"],
            color=STYLE["ink"], zorder=6)


def _ground(ax) -> None:
    x0, x1 = STYLE["ground_span"]
    step = STYLE["hatch_step"]
    for x in np.arange(x0 + 0.5 * step + 0.06, x1, step):
        ax.plot([x, x - STYLE["hatch_dx"]], [0.0, -STYLE["hatch_dy"]],
                color=STYLE["hatch"], linewidth=STYLE["hatch_lw"],
                solid_capstyle="butt", zorder=1)
    ax.plot([x0, x1], [0.0, 0.0], color=STYLE["ink"],
            linewidth=STYLE["object_lw"], solid_capstyle="butt", zorder=2)


def _block(ax, x, y, w, h, fill) -> None:
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill,
                           edgecolor=STYLE["ink"],
                           linewidth=STYLE["object_lw"],
                           joinstyle="miter", zorder=3))


def draw(ax, data):
    angle = float(data.get("angle", 37.0))
    if not 0.0 < angle < 90.0:
        raise ValueError("angle 必须在 0° 与 90° 之间")
    mass_label = str(data.get("mass_label", "M"))
    stacked = bool(data.get("stacked", False))
    top_label = str(data.get("top_label", "m"))
    show = {
        "normal": bool(data.get("show_normal", True)),
        "gravity": bool(data.get("show_gravity", True)),
        "friction": bool(data.get("show_friction", True)),
        "applied": bool(data.get("show_applied", True)),
    }
    labels = {"normal": "N", "gravity": "mg", "friction": "f", "applied": "F"}
    overrides = data.get("force_labels") or {}
    labels.update({k: str(v) for k, v in overrides.items() if k in labels})

    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])

    bx = STYLE["block_x"]
    bw, bh = STYLE["block_w"], STYLE["block_h"]
    cx, cy = bx + 0.5 * bw, 0.5 * bh

    _ground(ax)
    _block(ax, bx, 0.0, bw, bh, STYLE["block_fill"])
    if stacked:
        tw, th = STYLE["top_block_w"], STYLE["top_block_h"]
        _block(ax, cx - 0.5 * tw, bh, tw, th, STYLE["top_block_fill"])
        _label(ax, cx - 0.20, bh + 0.5 * th, top_label, "center", "center")
    _label(ax, bx + bw - 0.27, 0.20, mass_label, "center", "center")

    rad = np.deg2rad(angle)
    ux, uy = np.cos(rad), np.sin(rad)
    len_a = STYLE["arrow_len"]["applied"]
    tip_a = (cx + len_a * ux, cy + len_a * uy)

    if show["applied"]:
        dash_len = max(STYLE["dash_len"], len_a * ux + 0.06)
        ax.plot([cx, cx + dash_len], [cy, cy], color=STYLE["guide"],
                linewidth=STYLE["guide_lw"], dashes=STYLE["guide_dashes"],
                solid_capstyle="butt", zorder=4)
        radius = STYLE["arc_radius"]
        ax.add_patch(Arc((cx, cy), 2.0 * radius, 2.0 * radius,
                         theta1=0.0, theta2=angle, color=STYLE["guide"],
                         linewidth=STYLE["guide_lw"], zorder=4))
        mid = np.deg2rad(0.5 * angle)
        r_lab = STYLE["angle_label_radius"]
        _label(ax, cx + r_lab * np.cos(mid), cy + r_lab * np.sin(mid),
               f"{_deg_text(angle)}°", "left", "center")

    gap = STYLE["arrow_label_gap"]

    if show["normal"]:
        tip = (cx, cy + STYLE["arrow_len"]["normal"])
        _arrow(ax, (cx, cy), tip)
        _label(ax, cx - gap, tip[1] + 0.03, labels["normal"], "right", "center")

    if show["gravity"]:
        tip = (cx, cy - STYLE["arrow_len"]["gravity"])
        _arrow(ax, (cx, cy), tip)
        _label(ax, cx + gap, tip[1] + 0.03, labels["gravity"], "left", "center")

    if show["friction"]:
        tip = (cx - STYLE["arrow_len"]["friction"], cy)
        _arrow(ax, (cx, cy), tip)
        _label(ax, tip[0], cy + gap, labels["friction"], "center", "bottom")

    if show["applied"]:
        _arrow(ax, (cx, cy), tip_a)
        _label(ax, tip_a[0] + 0.14 * ux, tip_a[1] + 0.14 * uy,
               labels["applied"], "left", "bottom")

    return ax


def demo_data():
    return {
        "angle": 37.0,
        "mass_label": "M",
        "stacked": False,
        "top_label": "m",
        "show_normal": True,
        "show_gravity": True,
        "show_friction": True,
        "show_applied": True,
        "force_labels": {"normal": "N", "gravity": "mg",
                         "friction": "f", "applied": "F"},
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
