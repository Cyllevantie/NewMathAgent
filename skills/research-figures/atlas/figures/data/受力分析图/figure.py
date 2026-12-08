# -*- coding: utf-8 -*-
"""受力分析图：单个物体的受力示意，力箭头从物体中心按角度与长度向外画出。"""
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
from matplotlib.patches import Arc, Circle, FancyArrowPatch

from styles.typography import TYPOGRAPHY

INDEX = "D88"
NAME = "受力分析图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.0, 4.4),
    "axes_rect": [0.02, 0.02, 0.96, 0.96],
    "xlim": (-2.66, 2.66),
    "ylim": (-1.95, 1.95),
    "body_radius": 0.28,
    "body_fill": "#E8EEF7",
    "ink": "#1F2937",
    "body_edge_width": 1.4,
    "force_color": "#C0504D",
    "force_width": 1.25,
    "force_head_scale": 11.0,
    "axis_color": "#64748B",
    "axis_width": 0.7,
    "axis_dashes": (5.0, 4.0),
    "axis_margin": 0.08,
    "angle_color": "#64748B",
    "angle_width": 0.8,
    "angle_radius": 0.92,
    "angle_radius_max_frac": 0.58,
    "angle_radius_min": 0.45,
    "angle_label_gap": 0.18,
    "angle_min_deg": 5.0,
    "label_pad": 0.13,
    "label_side": 0.10,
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


def _unit(angle_deg: float) -> np.ndarray:
    theta = np.deg2rad(angle_deg)
    return np.array([np.cos(theta), np.sin(theta)], float)


def _angle_arc(angle_deg: float):
    """返回力与最近水平方向之间的弧：(起始角, 终止角, 夹角)；竖直/水平力不画。"""
    nearest = 180.0 * float(np.round(angle_deg / 180.0))
    delta = abs(angle_deg - nearest)
    if delta < STYLE["angle_min_deg"] or delta > 90.0 - STYLE["angle_min_deg"]:
        return None
    return min(angle_deg, nearest), max(angle_deg, nearest), delta


def _label_anchor(head: np.ndarray, unit: np.ndarray):
    """把力标签放在箭头尖外侧；竖直力偏到一侧，避免压住过中心的虚线轴。"""
    dx, dy = float(unit[0]), float(unit[1])
    if abs(dx) < 0.24:
        side = STYLE["label_side"]
        return (head[0] + side, head[1]), "left", "center"
    if abs(dy) < 0.24:
        return (head[0], head[1] + STYLE["label_side"]), "center", "bottom"
    pad = STYLE["label_pad"]
    return (
        (head[0] + pad * dx, head[1] + pad * dy),
        "left" if dx > 0 else "right",
        "bottom" if dy > 0 else "top",
    )


def draw(ax, data):
    body_label = str(data.get("body_label", "m"))
    forces = data.get("forces") or []
    if not forces:
        raise ValueError("forces 至少需要一个力")
    radius = float(STYLE["body_radius"])

    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])
    ax.set_aspect("equal")
    ax.set_axis_off()

    x_lo, x_hi = STYLE["xlim"]
    y_lo, y_hi = STYLE["ylim"]
    mx = (x_hi - x_lo) * STYLE["axis_margin"]
    my = (y_hi - y_lo) * STYLE["axis_margin"]
    ax.plot([x_lo + mx, x_hi - mx], [0.0, 0.0],
            color=STYLE["axis_color"], linewidth=STYLE["axis_width"],
            dashes=STYLE["axis_dashes"], zorder=1)
    ax.plot([0.0, 0.0], [y_lo + my, y_hi - my],
            color=STYLE["axis_color"], linewidth=STYLE["axis_width"],
            dashes=STYLE["axis_dashes"], zorder=1)

    parsed = []
    for force in forces:
        label = str(force.get("label", "")).strip()
        if not label:
            raise ValueError("每个力都需要 label")
        angle = float(force["angle"])
        length = float(force["length"])
        if not np.isfinite(angle) or not np.isfinite(length):
            raise ValueError(f"力 {label!r} 的 angle/length 必须是有限数")
        if length <= radius:
            raise ValueError(f"力 {label!r} 的 length 必须大于球半径")
        parsed.append((label, angle, length, _unit(angle)))

    seen_arcs = set()
    for _, angle, length, _ in parsed:
        arc = _angle_arc(angle)
        if arc is None:
            continue
        theta1, theta2, delta = arc
        key = (round(theta1, 3), round(theta2, 3))
        if key in seen_arcs:
            continue
        seen_arcs.add(key)
        r_arc = min(STYLE["angle_radius"],
                    max(STYLE["angle_radius_min"],
                        STYLE["angle_radius_max_frac"] * length))
        ax.add_patch(Arc((0.0, 0.0), 2.0 * r_arc, 2.0 * r_arc,
                         theta1=theta1, theta2=theta2,
                         color=STYLE["angle_color"],
                         linewidth=STYLE["angle_width"], zorder=1.5))
        mid = np.deg2rad(0.5 * (theta1 + theta2))
        r_lab = r_arc + STYLE["angle_label_gap"]
        ax.text(r_lab * np.cos(mid), r_lab * np.sin(mid), f"{delta:.0f}°",
                ha="center", va="center", color=STYLE["angle_color"],
                fontsize=mpl.rcParams["xtick.labelsize"], zorder=4)

    for label, angle, length, unit in parsed:
        head = length * unit
        tail = radius * unit
        ax.add_patch(FancyArrowPatch(
            tail, head, arrowstyle="-|>",
            mutation_scale=STYLE["force_head_scale"],
            linewidth=STYLE["force_width"], color=STYLE["force_color"],
            shrinkA=0.0, shrinkB=0.0, capstyle="butt", joinstyle="miter",
            zorder=2))
        anchor, ha, va = _label_anchor(head, unit)
        ax.text(anchor[0], anchor[1], label, ha=ha, va=va,
                color=STYLE["ink"], fontsize=mpl.rcParams["font.size"],
                zorder=5)

    ax.add_patch(Circle((0.0, 0.0), radius, facecolor=STYLE["body_fill"],
                        edgecolor=STYLE["ink"],
                        linewidth=STYLE["body_edge_width"], zorder=3))
    ax.text(0.0, 0.0, body_label, ha="center", va="center",
            color=STYLE["ink"], fontsize=mpl.rcParams["font.size"], zorder=5)
    return ax


def demo_data():
    return {
        "body_label": "m",
        "forces": [
            {"label": "N", "angle": 90.0, "length": 1.45},
            {"label": "mg", "angle": 270.0, "length": 1.55},
            {"label": "F", "angle": 35.0, "length": 1.85},
            {"label": "f", "angle": 200.0, "length": 1.75},
        ],
    }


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
