# -*- coding: utf-8 -*-
"""斜面受力图：直角三角形楔块上放一个与斜面平行的物块，画出重力、支持力、
摩擦力和可选的推力。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with the
caller's angle and force-selection flags.
"""
from __future__ import annotations

import sys
from math import cos, radians, sin, tan
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Polygon

from styles.typography import TYPOGRAPHY

INDEX = "D82"
NAME = "斜面受力图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.0, 4.4),
    "axes_rect": [0.02, 0.02, 0.96, 0.96],
    "ink": "#1F2937",
    "wedge_fill": "#F3EFE6",
    "block_fill": "#E8EEF7",
    "hatch_color": "#B6C2CF",
    "force_color": "#C0504D",
    "angle_color": "#64748B",
    "edge_width": 1.4,
    "ground_width": 1.2,
    "hatch_width": 0.8,
    "hatch_step": 0.22,
    "hatch_len": 0.15,
    "arrow_width": 1.3,
    "arrow_head": 11.0,
    "arc_width": 1.0,
    "label_pt": 9.0,
    "angle_pt": 8.5,
    "mass_pt": 9.0,
    "geo": {
        "base": 4.2,
        "height_max": 3.05,
        "block_width": 0.90,
        "block_height": 0.66,
        "block_pos": 0.60,
        "arc_radius": 1.05,
        "angle_text_radius": 1.34,
        "gravity_len": 1.45,
        "normal_len": 1.15,
        "friction_len": 1.05,
        "applied_len": 1.35,
        "ground_overhang": 0.45,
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


def _fit_limits(ax, xmin, xmax, ymin, ymax) -> None:
    """按 8% 留白设坐标范围，再等比补齐到画布比例，保证所有元素不出界。"""
    pad_x = 0.08 * (xmax - xmin)
    pad_y = 0.08 * (ymax - ymin)
    x0, x1 = xmin - pad_x, xmax + pad_x
    y0, y1 = ymin - pad_y, ymax + pad_y
    width, height = STYLE["figsize"]
    target = width / height
    ratio = (x1 - x0) / (y1 - y0)
    if ratio < target:
        grow = 0.5 * ((y1 - y0) * target - (x1 - x0))
        x0, x1 = x0 - grow, x1 + grow
    elif ratio > target:
        grow = 0.5 * ((x1 - x0) / target - (y1 - y0))
        y0, y1 = y0 - grow, y1 + grow
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)


def _ground(ax, x0, x1, y=0.0) -> None:
    ax.plot([x0, x1], [y, y], color=STYLE["ink"],
            linewidth=STYLE["ground_width"], solid_capstyle="butt", zorder=2)
    step = STYLE["hatch_step"]
    length = STYLE["hatch_len"]
    xs = np.arange(x0 + step, x1 + 1e-9, step)
    for x in xs:
        ax.plot([x, x - length], [y, y - length],
                color=STYLE["hatch_color"], linewidth=STYLE["hatch_width"],
                solid_capstyle="butt", zorder=3)


def _arrow(ax, start, end) -> None:
    ax.annotate("", xy=end, xytext=start,
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": STYLE["force_color"],
                    "linewidth": STYLE["arrow_width"],
                    "mutation_scale": STYLE["arrow_head"],
                    "shrinkA": 0.0,
                    "shrinkB": 0.0,
                },
                zorder=6)


def draw(ax, data):
    theta = float(data.get("angle", 30.0))
    if not 5.0 <= theta <= 85.0:
        raise ValueError("angle 必须落在 5° 到 85° 之间")
    labels = {"gravity": "mg", "normal": "N",
              "friction": "f", "applied": "F"}
    labels.update(data.get("force_labels") or {})
    mass_label = str(data.get("mass_label") or "m")
    show_gravity = bool(data.get("show_gravity", True))
    show_normal = bool(data.get("show_normal", True))
    show_friction = bool(data.get("show_friction", True))
    show_applied = bool(data.get("show_applied", False))

    geo = STYLE["geo"]
    th = radians(theta)
    base = geo["base"]
    if base * tan(th) > geo["height_max"]:
        base = geo["height_max"] / tan(th)
    height = base * tan(th)
    u = np.array([cos(th), sin(th)])
    n = np.array([-sin(th), cos(th)])

    ax.set_facecolor("white")
    ax.set_aspect("equal")
    ax.set_axis_off()

    # 楔块与地面
    ax.add_patch(Polygon([[0.0, 0.0], [base, 0.0], [base, height]],
                         closed=True, facecolor=STYLE["wedge_fill"],
                         edgecolor=STYLE["ink"],
                         linewidth=STYLE["edge_width"],
                         joinstyle="miter", zorder=2))
    over = geo["ground_overhang"]
    _ground(ax, -over, base + over)

    # 物块：底面严格贴合斜面
    foot = geo["block_pos"] * np.array([base, height])
    half_w = 0.5 * geo["block_width"]
    bw, bh = geo["block_width"], geo["block_height"]
    corners = np.array([
        foot - u * half_w,
        foot + u * half_w,
        foot + u * half_w + n * bh,
        foot - u * half_w + n * bh,
    ])
    ax.add_patch(Polygon(corners, closed=True, facecolor=STYLE["block_fill"],
                         edgecolor=STYLE["ink"],
                         linewidth=STYLE["edge_width"],
                         joinstyle="miter", zorder=4))
    center = foot + n * (0.5 * bh)

    mass_at = center + n * 0.15 - u * 0.12
    ax.text(mass_at[0], mass_at[1], mass_label, ha="center", va="center",
            fontsize=STYLE["mass_pt"], color=STYLE["ink"], zorder=7)

    # 角度弧与角度标注
    radius = geo["arc_radius"]
    ax.add_patch(Arc((0.0, 0.0), 2 * radius, 2 * radius,
                     theta1=0.0, theta2=theta,
                     color=STYLE["angle_color"],
                     linewidth=STYLE["arc_width"], zorder=5))
    r_text = geo["angle_text_radius"]
    mid = 0.5 * th
    ax.text(r_text * cos(mid), r_text * sin(mid),
            f"θ = {theta:g}°", ha="left", va="bottom",
            fontsize=STYLE["angle_pt"], color=STYLE["angle_color"], zorder=7)

    xmin, xmax = -over, base + over
    ymin = -STYLE["hatch_len"] - 0.06
    ymax = height * 0.55

    # 重力：竖直向下
    if show_gravity:
        tip = center + np.array([0.0, -geo["gravity_len"]])
        _arrow(ax, center, tip)
        ax.text(tip[0] + 0.13, tip[1] + 0.02, labels["gravity"],
                ha="left", va="center", fontsize=STYLE["label_pt"],
                color=STYLE["ink"], zorder=7)
        ymin = min(ymin, tip[1] - 0.04)
        xmax = max(xmax, tip[0] + 0.55)

    # 支持力：垂直斜面向外
    if show_normal:
        tip = center + n * geo["normal_len"]
        _arrow(ax, center, tip)
        anchor = tip + n * 0.09
        ax.text(anchor[0], anchor[1], labels["normal"],
                ha="center", va="bottom", fontsize=STYLE["label_pt"],
                color=STYLE["ink"], zorder=7)
        ymax = max(ymax, anchor[1] + 0.28)
        xmin = min(xmin, anchor[0] - 0.25)

    # 摩擦力：沿斜面向上（与下滑趋势相反）
    if show_friction:
        tip = center + u * geo["friction_len"]
        _arrow(ax, center, tip)
        anchor = tip + u * 0.06 + n * 0.07
        ax.text(anchor[0], anchor[1], labels["friction"],
                ha="left", va="bottom", fontsize=STYLE["label_pt"],
                color=STYLE["ink"], zorder=7)
        xmax = max(xmax, anchor[0] + 0.22)
        ymax = max(ymax, anchor[1] + 0.10)

    # 推力：沿斜面向上，从受推面出发，避免与摩擦力共线重叠
    if show_applied:
        start = center + u * (0.5 * bw) + n * 0.0
        tip = start + u * geo["applied_len"]
        _arrow(ax, start, tip)
        anchor = tip + u * 0.06 + n * 0.07
        ax.text(anchor[0], anchor[1], labels["applied"],
                ha="left", va="bottom", fontsize=STYLE["label_pt"],
                color=STYLE["ink"], zorder=7)
        xmax = max(xmax, anchor[0] + 0.25)
        ymax = max(ymax, anchor[1] + 0.12)

    _fit_limits(ax, xmin, xmax, ymin, ymax)
    return ax


def demo_data():
    return {
        "angle": 30.0,
        "mass_label": "m",
        "show_gravity": True,
        "show_normal": True,
        "show_friction": True,
        "show_applied": False,
        "force_labels": {
            "gravity": "mg",
            "normal": "N",
            "friction": "f",
            "applied": "F",
        },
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
