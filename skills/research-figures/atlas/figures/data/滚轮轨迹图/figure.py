# -*- coding: utf-8 -*-
"""滚轮轨迹图：圆沿水平地面滚动时，圆周上一点的轨迹（摆线）。"""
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
from matplotlib.patches import Arc, Circle

from styles.typography import TYPOGRAPHY

INDEX = "D93"
NAME = "滚轮轨迹图"
# 摆线用青绿，滚动圆与地面用墨色，关键点与角标用砖红；浅灰虚线圆标出起始位置。
STYLE = {
    "figsize": (6.6, 2.8),
    "axes_rect": [0.012, 0.06, 0.976, 0.88],
    "curve_color": "#2F8F8A",
    "curve_width": 1.8,
    "ink": "#1F2937",
    "ground_width": 1.2,
    "circle_width": 1.15,
    "start_circle_color": "#CBD5E1",
    "start_circle_width": 0.9,
    "start_circle_dashes": (3.0, 2.6),
    "aux_color": "#94A3B8",
    "aux_width": 0.9,
    "aux_dashes": (3.2, 2.6),
    "key_color": "#C0504D",
    "key_dot_size": 18,
    "radius_width": 1.0,
    "theta_radius": 0.42,
    "theta_width": 0.9,
    "margin_frac": 0.08,
    "label_pt": 9.0,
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
        "axes.linewidth": 0.8,
        "legend.frameon": False,
    })


def _cycloid(r: float, t):
    """摆线参数方程：圆心横坐标为 r·t，滚动角从最低点起算。"""
    return r * (t - np.sin(t)), r * (1.0 - np.cos(t))


def _pad_limits(ax, x0, x1, y0, y1):
    """按内容框四周各留 margin_frac 的比例设置等比例坐标范围。"""
    frac = STYLE["margin_frac"]
    mx = (x1 - x0) * frac / (1.0 - 2.0 * frac)
    my = (y1 - y0) * frac / (1.0 - 2.0 * frac)
    ax.set_xlim(x0 - mx, x1 + mx)
    ax.set_ylim(y0 - my, y1 + my)


def draw(ax, data):
    r = float(data["r"])
    periods = float(data["periods"])
    if r <= 0:
        raise ValueError("r 必须大于 0")
    if periods < 0.5:
        raise ValueError("periods 至少为 0.5，才能在 t=π 处画出滚动圆")

    ink = STYLE["ink"]
    t_end = 2.0 * np.pi * periods
    t = np.linspace(0.0, t_end, 900)
    xs, ys = _cycloid(r, t)

    # 地面线贯穿整段轨迹，并在两端各留一小段余量。
    ax.plot([-1.15 * r, t_end * r + 0.55 * r], [0.0, 0.0],
            color=ink, linewidth=STYLE["ground_width"],
            solid_capstyle="butt", zorder=1)

    # 起始位置的滚动圆只留虚线轮廓，说明 P 的起点在最低处。
    ax.add_patch(Circle(
        (0.0, r), r, fill=False,
        edgecolor=STYLE["start_circle_color"],
        linewidth=STYLE["start_circle_width"],
        linestyle=(0, STYLE["start_circle_dashes"]), zorder=1.5))

    # 摆线本体。
    ax.plot(xs, ys, color=STYLE["curve_color"],
            linewidth=STYLE["curve_width"], solid_capstyle="round", zorder=2.5)

    # t=π 时圆心在 (πr, r)，P 在圆顶 (πr, 2r)。
    cx, cy = np.pi * r, r
    px, py = cx, 2.0 * r

    # P 到地面的竖直辅助虚线，用来读出此时的高度 2r。
    ax.plot([px, px], [0.0, py], color=STYLE["aux_color"],
            linewidth=STYLE["aux_width"], dashes=STYLE["aux_dashes"],
            zorder=2.0)

    ax.add_patch(Circle(
        (cx, cy), r, fill=False, edgecolor=ink,
        linewidth=STYLE["circle_width"], zorder=3.0))

    # 半径 OP 压在竖直虚线上：上半段实线表示半径，下半段仍是虚线投影。
    ax.plot([cx, px], [cy, py], color=ink,
            linewidth=STYLE["radius_width"], zorder=3.2)

    # 圆心角 θ：从向下的半径转到向上的 OP，t=π 时恰为半圈。
    ax.add_patch(Arc(
        (cx, cy), 2.0 * STYLE["theta_radius"] * r,
        2.0 * STYLE["theta_radius"] * r,
        theta1=90.0, theta2=270.0,
        color=STYLE["key_color"], linewidth=STYLE["theta_width"],
        zorder=3.1))

    ax.scatter([px, cx], [py, cy], s=STYLE["key_dot_size"],
               color=STYLE["key_color"], edgecolors="white",
               linewidths=0.6, zorder=4.0)

    pt = STYLE["label_pt"]
    ax.text(px + 0.13 * r, py + 0.08 * r, "P", ha="left", va="bottom",
            fontsize=pt, color=ink, zorder=4.1)
    ax.text(cx + 0.15 * r, cy - 0.16 * r, "O", ha="left", va="center",
            fontsize=pt, color=ink, zorder=4.1)
    ax.text(cx + 0.12 * r, cy + 0.52 * r, "r", ha="left", va="center",
            fontsize=pt, color=ink, zorder=4.1)
    ax.text(cx - (STYLE["theta_radius"] + 0.10) * r, cy, "θ",
            ha="right", va="center", fontsize=pt, color=ink, zorder=4.1)

    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()
    _pad_limits(ax,
                x0=-1.15 * r, x1=t_end * r + 0.55 * r,
                y0=-0.06 * r, y1=py + 0.30 * r)
    return ax


def demo_data():
    return {"r": 1.0, "periods": 1.0}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
