# -*- coding: utf-8 -*-
"""悬挂平衡：两根绳从天花板 A、B 两点汇于 C，C 下用竖直绳挂重物。"""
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
from matplotlib.collections import LineCollection
from matplotlib.patches import Arc, Circle, Rectangle

from styles.typography import TYPOGRAPHY

INDEX = "D89"
NAME = "悬挂平衡"
STYLE = {
    "figsize": (6.0, 4.4),
    "axes_rect": [0.0, 0.0, 1.0, 1.0],
    "xlim": (0.0, 6.0),
    "ylim": (0.0, 4.4),
    "ink": "#1F2937",
    "rope_color": "#2F8F8A",
    "block_fill": "#F3EFE6",
    "hatch_color": "#B6C2CF",
    "angle_color": "#64748B",
    "edge_width": 1.4,
    "rope_width": 1.4,
    "hatch_width": 0.8,
    "arc_width": 0.9,
    "ring_width": 1.0,
    "hatch_step": 0.17,
    "hatch_length": 0.13,
    "ceiling_y": 3.88,
    "ceiling_half": 2.40,
    "center_x": 3.0,
    "v_drop": 2.11,
    "max_anchor_half": 1.85,
    "anchor_radius": 0.048,
    "knot_radius": 0.036,
    "arc_radius": 0.55,
    "arc_drop_frac": 0.42,
    "angle_label_gap": 0.20,
    "label_pad": 0.26,
    "label_drop": 0.24,
    "c_label_offset": (0.13, -0.17),
    "box_size": 0.58,
    "box_center_y": 0.80,
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": 0.8,
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _draw_ceiling(ax) -> None:
    """天花板：墨色横线，上方画向左上的短剖面线。"""
    y = STYLE["ceiling_y"]
    half = STYLE["ceiling_half"]
    x0 = STYLE["center_x"] - half
    x1 = STYLE["center_x"] + half
    ax.plot([x0, x1], [y, y], color=STYLE["ink"],
            linewidth=STYLE["edge_width"], solid_capstyle="butt", zorder=3)
    xs = np.arange(x0 + STYLE["hatch_step"], x1, STYLE["hatch_step"])
    length = STYLE["hatch_length"]
    ax.add_collection(LineCollection(
        [((x, y), (x - length, y + length)) for x in xs],
        colors=STYLE["hatch_color"], linewidths=STYLE["hatch_width"], zorder=2))


def draw(ax, data):
    """在 ax 上画悬挂平衡示意；data 见 demo_data()。"""
    angle = float(data["angle"])
    mass_label = str(data["mass_label"])
    anchors = [str(v) for v in data["anchor_labels"]]
    if len(anchors) != 2:
        raise ValueError("anchor_labels 必须恰好两个：左、右固定点")
    if not 0.0 < angle < 180.0:
        raise ValueError("angle 必须在 0° 与 180° 之间")
    font_pt = mpl.rcParams["font.size"]

    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])

    _draw_ceiling(ax)

    cx = STYLE["center_x"]
    anchor_y = STYLE["ceiling_y"] - STYLE["anchor_radius"]

    # 绳长按夹角张开；超过画布宽度时整体缩小，夹角保持不变。
    drop = STYLE["v_drop"]
    half_w = drop * np.tan(np.deg2rad(angle) / 2.0)
    shrink = min(1.0, STYLE["max_anchor_half"] / half_w)
    half_w *= shrink
    drop *= shrink

    point_a = (cx - half_w, anchor_y)
    point_b = (cx + half_w, anchor_y)
    point_c = (cx, anchor_y - drop)

    # 两根斜绳与 C 点下方的竖直绳
    for point in (point_a, point_b):
        ax.plot([point[0], point_c[0]], [point[1], point_c[1]],
                color=STYLE["rope_color"], linewidth=STYLE["rope_width"],
                solid_capstyle="round", zorder=4)
    box_top = STYLE["box_center_y"] + STYLE["box_size"] / 2.0
    ax.plot([cx, cx], [point_c[1], box_top], color=STYLE["rope_color"],
            linewidth=STYLE["rope_width"], solid_capstyle="round", zorder=4)

    # 重物
    half_box = STYLE["box_size"] / 2.0
    ax.add_patch(Rectangle(
        (cx - half_box, STYLE["box_center_y"] - half_box),
        STYLE["box_size"], STYLE["box_size"],
        facecolor=STYLE["block_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], joinstyle="miter", zorder=5))
    ax.text(cx, STYLE["box_center_y"], mass_label,
            ha="center", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)

    # 固定点小圆环贴在横线下方；C 点画成绳结
    for point in (point_a, point_b):
        ax.add_patch(Circle(
            point, STYLE["anchor_radius"], facecolor="white",
            edgecolor=STYLE["ink"], linewidth=STYLE["ring_width"], zorder=6))
    ax.add_patch(Circle(
        point_c, STYLE["knot_radius"], facecolor=STYLE["ink"],
        edgecolor="none", zorder=6))

    # C 点两绳夹角弧与度数
    half_angle = angle / 2.0
    radius = min(STYLE["arc_radius"], STYLE["arc_drop_frac"] * drop)
    ax.add_patch(Arc(
        point_c, 2.0 * radius, 2.0 * radius,
        theta1=90.0 - half_angle, theta2=90.0 + half_angle,
        color=STYLE["angle_color"], linewidth=STYLE["arc_width"], zorder=5))
    ax.text(cx, point_c[1] + radius + STYLE["angle_label_gap"],
            f"{angle:g}°", ha="center", va="bottom",
            fontsize=mpl.rcParams["xtick.labelsize"],
            color=STYLE["angle_color"], zorder=7)

    # A、B、C 标签
    label_y = STYLE["ceiling_y"] - STYLE["label_drop"]
    ax.text(point_a[0] - STYLE["label_pad"], label_y, anchors[0],
            ha="center", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)
    ax.text(point_b[0] + STYLE["label_pad"], label_y, anchors[1],
            ha="center", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)
    dx, dy = STYLE["c_label_offset"]
    ax.text(point_c[0] + dx, point_c[1] + dy, "C",
            ha="left", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)
    return ax


def demo_data():
    return {
        "angle": 60.0,
        "mass_label": "m",
        "anchor_labels": ["A", "B"],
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
