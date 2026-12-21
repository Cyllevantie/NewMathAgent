# -*- coding: utf-8 -*-
"""连接体：桌面物块 A 经桌边定滑轮用绳连接悬挂物块 B，标注 a 与 f 的方向。"""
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
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

from styles.typography import TYPOGRAPHY

INDEX = "D85"
NAME = "连接体"
STYLE = {
    "figsize": (6.0, 4.4),
    "xlim": (0.0, 10.0),
    "ylim": (0.0, 22.0 / 3.0),
    "axes_rect": [0.0, 0.0, 1.0, 1.0],
    "ink": "#1F2937",
    "cold_fill": "#E8EEF7",
    "warm_fill": "#F3EFE6",
    "hatch_color": "#B6C2CF",
    "force_color": "#C0504D",
    "motion_color": "#2F5F8F",
    "rope_color": "#2F8F8A",
    "edge_width": 1.4,
    "ground_width": 1.2,
    "hatch_width": 0.8,
    "hatch_step": 0.16,
    "hatch_run": 0.18,
    "hatch_drop": 0.22,
    "rope_width": 1.3,
    "arrow_width": 1.4,
    "arrow_head": 11.0,
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "legend.frameon": False,
    })


def _ground(ax, x0, x1, y):
    """地面线加斜剖面线。"""
    ax.plot([x0, x1], [y, y], color=STYLE["ink"],
            linewidth=STYLE["ground_width"], solid_capstyle="butt", zorder=2)
    for x in np.arange(x0 + 0.20, x1, STYLE["hatch_step"]):
        ax.plot([x, x - STYLE["hatch_run"]], [y, y - STYLE["hatch_drop"]],
                color=STYLE["hatch_color"], linewidth=STYLE["hatch_width"],
                solid_capstyle="butt", zorder=1)


def _arrow(ax, start, end, color):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=STYLE["arrow_head"],
        linewidth=STYLE["arrow_width"], color=color,
        shrinkA=0.0, shrinkB=0.0, joinstyle="miter", capstyle="round",
        zorder=6))


def draw(ax, data):
    """在 ax 上画连接体示意图；data 见 demo_data()。"""
    labels = [str(v) for v in data["mass_labels"]]
    if len(labels) != 2:
        raise ValueError("mass_labels 必须恰好两个：桌面物块与悬挂物块")
    show_friction = bool(data.get("show_friction", True))
    show_acceleration = bool(data.get("show_acceleration", True))
    font_pt = mpl.rcParams["font.size"]

    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])

    # 桌面与地面
    table_top = 4.30
    board_h = 0.30
    board_x0, board_x1 = 1.20, 8.17
    leg_w, leg_xs = 0.30, (1.70, 7.35)
    ground_y = 0.95
    _ground(ax, 0.90, 9.10, ground_y)
    for lx in leg_xs:
        ax.add_patch(Rectangle(
            (lx, ground_y), leg_w, table_top - board_h - ground_y,
            facecolor=STYLE["warm_fill"], edgecolor=STYLE["ink"],
            linewidth=STYLE["edge_width"], joinstyle="miter", zorder=2))
    ax.add_patch(Rectangle(
        (board_x0, table_top - board_h), board_x1 - board_x0, board_h,
        facecolor=STYLE["warm_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], joinstyle="miter", zorder=3))

    # 定滑轮：轮缘压在桌板右端
    px, py, pr = 8.17, 4.63, 0.32
    ax.add_patch(Circle(
        (px, py), pr, facecolor=STYLE["cold_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], zorder=4))
    ax.add_patch(Circle(
        (px, py), 0.045, facecolor=STYLE["ink"], edgecolor="none", zorder=5))

    # 物块
    a_x0, a_x1, a_bottom, a_top = 2.40, 4.00, table_top, 5.60
    b_x0, b_x1, b_bottom, b_top = 7.89, 9.09, 2.15, 3.30
    ax.add_patch(Rectangle(
        (a_x0, a_bottom), a_x1 - a_x0, a_top - a_bottom,
        facecolor=STYLE["cold_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], joinstyle="miter", zorder=4))
    ax.add_patch(Rectangle(
        (b_x0, b_bottom), b_x1 - b_x0, b_top - b_bottom,
        facecolor=STYLE["cold_fill"], edgecolor=STYLE["ink"],
        linewidth=STYLE["edge_width"], joinstyle="miter", zorder=4))

    # 绳索：A 右侧水平到滑轮顶，绕四分之一圈后竖直向下挂 B
    rope_y = py + pr
    hang_x = px + pr
    ax.plot([a_x1, px], [rope_y, rope_y], color=STYLE["rope_color"],
            linewidth=STYLE["rope_width"], solid_capstyle="round", zorder=5)
    theta = np.linspace(0.0, 0.5 * np.pi, 40)
    ax.plot(px + pr * np.cos(theta), py + pr * np.sin(theta),
            color=STYLE["rope_color"], linewidth=STYLE["rope_width"],
            solid_capstyle="round", zorder=5)
    ax.plot([hang_x, hang_x], [py, b_top], color=STYLE["rope_color"],
            linewidth=STYLE["rope_width"], solid_capstyle="round", zorder=5)

    # 物块标签
    ax.text(0.5 * (a_x0 + a_x1), 0.5 * (a_bottom + a_top), labels[0],
            ha="center", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)
    ax.text(0.5 * (b_x0 + b_x1), 0.5 * (b_bottom + b_top), labels[1],
            ha="center", va="center", fontsize=font_pt,
            color=STYLE["ink"], zorder=7)

    # A 所受摩擦力 f：沿桌面向左
    if show_friction:
        fy = a_bottom + 0.10
        _arrow(ax, (a_x0, fy), (a_x0 - 1.02, fy), STYLE["force_color"])
        ax.text(a_x0 - 0.80, fy + 0.14, "f", ha="center", va="bottom",
                fontsize=font_pt, color=STYLE["force_color"], zorder=7)

    # 加速度 a：A 向右，B 向下
    if show_acceleration:
        ay = a_top + 0.35
        _arrow(ax, (a_x0 + 0.10, ay), (a_x1 + 0.35, ay), STYLE["motion_color"])
        ax.text(0.5 * (a_x0 + a_x1 + 0.45), ay + 0.10, "a",
                ha="center", va="bottom", fontsize=font_pt,
                color=STYLE["motion_color"], zorder=7)

        by0 = b_bottom - 0.05
        by1 = by0 - 0.68
        _arrow(ax, (hang_x, by0), (hang_x, by1), STYLE["motion_color"])
        ax.text(hang_x - 0.18, 0.5 * (by0 + by1), "a",
                ha="right", va="center", fontsize=font_pt,
                color=STYLE["motion_color"], zorder=7)

    return ax


def demo_data():
    return {
        "mass_labels": ["A", "B"],
        "show_friction": True,
        "show_acceleration": True,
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
