# -*- coding: utf-8 -*-
"""小车轨道：水平桌面上的一辆小车，带小旗、速度箭头与虚线位移标记。"""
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
from matplotlib.patches import Circle, Polygon, Rectangle

from styles.typography import TYPOGRAPHY

INDEX = "D87"
NAME = "小车轨道"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.0, 4.4),
    "ink": "#1F2937",
    "fill_cold": "#E8EEF7",
    "fill_warm": "#F3EFE6",
    "fill_plain": "#FFFFFF",
    "ground_color": "#B6C2CF",
    "velocity_color": "#2F5F8F",
    "aux_color": "#64748B",
    "edge_width": 1.4,
    "ground_width": 0.8,
    "arrow_width": 1.5,
    "arrow_head": 11.0,
    "dash_width": 0.9,
    "dash_pattern": (4.0, 2.6),
    "layout": {
        "xlim": (0.0, 6.0),
        "ylim": (0.0, 4.4),
        "track_y": 1.72,
        "track_x": (0.72, 5.30),
        "hatch_step": 0.20,
        "hatch_dx": 0.12,
        "hatch_dy": 0.18,
        "cart_x": (1.80, 3.98),
        "cart_h": 0.94,
        "cart_overlap": 0.05,
        "wheel_r": 0.17,
        "wheel_inset": 0.56,
        "flag_x": 2.88,
        "flag_h": 0.72,
        "flag_w": 0.34,
        "flag_drop": 0.24,
        "arrow_y": 2.52,
        "arrow_tip": 5.12,
        "label_gap": 0.08,
        "mark_y": 1.12,
        "mark_span": (1.50, 4.55),
        "mark_tick": 0.18,
        "mark_label_gap": 0.10,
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


def _draw_ground(ax, lay) -> None:
    """桌面线用墨色实线，下面排一排浅灰斜剖面线，充当细刻度。"""
    x0, x1 = lay["track_x"]
    y = lay["track_y"]
    ax.plot([x0, x1], [y, y], color=STYLE["ink"],
            linewidth=STYLE["edge_width"], solid_capstyle="butt", zorder=2)
    left = x0 + 0.08
    for x in np.arange(left, x1 + 1e-9, lay["hatch_step"]):
        ax.plot([x, x - lay["hatch_dx"]],
                [y - 0.012, y - 0.012 - lay["hatch_dy"]],
                color=STYLE["ground_color"], linewidth=STYLE["ground_width"],
                solid_capstyle="butt", zorder=1)


def _draw_cart(ax, lay):
    """车身盖住轮顶一小截，轮子只露出下半圆，和轨道相切。"""
    x0, x1 = lay["cart_x"]
    r = lay["wheel_r"]
    y_track = lay["track_y"]
    bottom = y_track + 2.0 * r - lay["cart_overlap"]
    top = bottom + lay["cart_h"]

    for cx in (x0 + lay["wheel_inset"], x1 - lay["wheel_inset"]):
        ax.add_patch(Circle(
            (cx, y_track + r), r,
            facecolor=STYLE["fill_plain"], edgecolor=STYLE["ink"],
            linewidth=STYLE["edge_width"], zorder=3))
    ax.add_patch(Rectangle(
        (x0, bottom), x1 - x0, lay["cart_h"],
        facecolor=STYLE["fill_cold"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], joinstyle="miter", zorder=4))
    return top


def _draw_flag(ax, lay, roof_y) -> None:
    """三角小旗立在车顶，旗杆顶端为旗面起点。"""
    x = lay["flag_x"]
    y_top = roof_y + lay["flag_h"]
    ax.plot([x, x], [roof_y, y_top], color=STYLE["ink"],
            linewidth=STYLE["edge_width"], solid_capstyle="butt", zorder=5)
    pts = np.array([
        [x, y_top],
        [x + lay["flag_w"], y_top - lay["flag_drop"] / 2.0],
        [x, y_top - lay["flag_drop"]],
    ])
    ax.add_patch(Polygon(
        pts, closed=True, facecolor=STYLE["fill_warm"],
        edgecolor=STYLE["ink"], linewidth=STYLE["edge_width"],
        joinstyle="miter", zorder=5))


def _draw_velocity(ax, lay, label: str) -> None:
    y = lay["arrow_y"]
    ax.annotate(
        "", xy=(lay["arrow_tip"], y), xytext=(lay["cart_x"][1], y),
        arrowprops=dict(arrowstyle="-|>", color=STYLE["velocity_color"],
                        linewidth=STYLE["arrow_width"],
                        mutation_scale=STYLE["arrow_head"],
                        shrinkA=0.0, shrinkB=0.0),
        zorder=6)
    ax.text(lay["arrow_tip"] + lay["label_gap"], y, label,
            ha="left", va="center", color=STYLE["ink"],
            fontsize=mpl.rcParams["font.size"], zorder=7)


def _draw_marks(ax, lay) -> None:
    """位移标记：虚线横段加两端短竖线，标签写在横段下方。"""
    y = lay["mark_y"]
    xa, xb = lay["mark_span"]
    half = lay["mark_tick"] / 2.0
    ax.plot([xa, xb], [y, y], color=STYLE["aux_color"],
            linewidth=STYLE["dash_width"], dashes=STYLE["dash_pattern"],
            solid_capstyle="butt", zorder=4)
    for x in (xa, xb):
        ax.plot([x, x], [y - half, y + half], color=STYLE["aux_color"],
                linewidth=STYLE["dash_width"], solid_capstyle="butt", zorder=4)
    ax.text((xa + xb) / 2.0, y - lay["mark_label_gap"], "s",
            ha="center", va="top", color=STYLE["ink"],
            fontsize=mpl.rcParams["font.size"], zorder=5)


def draw(ax, data):
    velocity_label = str(data["velocity_label"])
    show_flag = bool(data["show_flag"])
    track_marks = bool(data["track_marks"])

    lay = STYLE["layout"]
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*lay["xlim"])
    ax.set_ylim(*lay["ylim"])

    _draw_ground(ax, lay)
    if track_marks:
        _draw_marks(ax, lay)
    roof_y = _draw_cart(ax, lay)
    if show_flag:
        _draw_flag(ax, lay, roof_y)
    _draw_velocity(ax, lay, velocity_label)
    return ax


def demo_data():
    return {
        "velocity_label": "v",
        "show_flag": True,
        "track_marks": True,
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
