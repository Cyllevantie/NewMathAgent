# -*- coding: utf-8 -*-
"""极坐标图：30° 间隔的极角网格、1–3 三圈半径网格，绘制心脏线并标出关键点。"""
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

from styles.typography import TYPOGRAPHY

INDEX = "D92"
NAME = "极坐标图"
STYLE = {
    "figsize": (5.2, 5.2),
    "axes_rect": [0.13, 0.13, 0.74, 0.74],
    "paper": "#FFFFFF",
    "rmax": 3.4,
    "theta_step_deg": 30.0,
    "theta_labels": ["0", "π/6", "π/3", "π/2", "2π/3", "5π/6",
                     "π", "7π/6", "4π/3", "3π/2", "5π/3", "11π/6"],
    "r_ticks": [1.0, 2.0, 3.0],
    "r_labels": ["1", "2", "3"],
    "r_label_angle_deg": 105.0,
    "curve_color": "#2F8F8A",
    "curve_width": 1.8,
    "curve_samples": 721,
    "point_color": "#C0504D",
    "point_size": 5.2,
    "point_edge": "#FFFFFF",
    "point_edge_width": 0.8,
    "point_theta_deg": 60.0,
    "point_label": "P",
    "point_label_offset_pt": (7.0, 5.0),
    "point_label_pt": 8.5,
    "ink": "#1F2937",
    "grid_color": "#CBD5E1",
    "grid_width": 0.55,
    "spine_color": "#B9C6D4",
    "spine_width": 0.7,
    "theta_label_color": "#475569",
    "theta_label_pt": 8.0,
    "theta_label_pad": 3.0,
    "r_label_color": "#64748B",
    "r_label_pt": 7.5,
    "axis_color": "#1F2937",
    "axis_width": 0.8,
    "axis_arrow_scale": 7.5,
    "axis_label": "θ",
    "axis_label_r": 2.35,
    "axis_label_pt": 9.0,
    "axis_label_offset_pt": (0.0, 2.0),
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


def draw(ax, data):
    """在 polar 轴上绘制极坐标图。

    ``data`` 为 ``{"curve": "cardioid", "a": 1.0}``；``ax`` 由调用方用
    ``fig.add_subplot(111, projection="polar")`` 或 ``fig.add_axes(..., projection="polar")`` 创建。
    """
    if getattr(ax, "name", None) != "polar":
        raise ValueError("draw(ax, data) 需要 polar 投影轴")
    curve = str(data.get("curve", "cardioid")).lower()
    if curve != "cardioid":
        raise ValueError(f"不支持的极坐标曲线：{curve}")
    a = float(data.get("a", 1.0))
    if not np.isfinite(a) or a <= 0.0:
        raise ValueError("a 必须是有限正数")

    ax.set_facecolor(STYLE["paper"])
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)
    ax.set_rlim(0.0, STYLE["rmax"])
    angles = np.arange(0.0, 360.0, STYLE["theta_step_deg"])
    ax.set_thetagrids(angles, labels=STYLE["theta_labels"])
    ax.set_rgrids(STYLE["r_ticks"], labels=STYLE["r_labels"],
                  angle=STYLE["r_label_angle_deg"])
    ax.grid(color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)

    spine = ax.spines["polar"]
    spine.set_color(STYLE["spine_color"])
    spine.set_linewidth(STYLE["spine_width"])

    ax.tick_params(axis="x", length=0.0, pad=STYLE["theta_label_pad"],
                   colors=STYLE["theta_label_color"])
    ax.tick_params(axis="y", length=0.0, pad=1.0,
                   colors=STYLE["r_label_color"])
    for label in ax.get_xticklabels():
        label.set_fontsize(STYLE["theta_label_pt"])
        label.set_color(STYLE["theta_label_color"])
    for label in ax.get_yticklabels():
        label.set_fontsize(STYLE["r_label_pt"])
        label.set_color(STYLE["r_label_color"])

    theta = np.linspace(0.0, 2.0 * np.pi, int(STYLE["curve_samples"]))
    radius = a * (1.0 + np.cos(theta))
    ax.plot(theta, radius, color=STYLE["curve_color"],
            linewidth=STYLE["curve_width"], zorder=3, solid_capstyle="round")

    # 极轴是 θ=0 的射线：用墨色箭头标出，轴名放在中段上方，避开 0 刻度。
    ax.annotate("", xy=(0.0, STYLE["rmax"]), xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "-|>", "color": STYLE["axis_color"],
                            "linewidth": STYLE["axis_width"],
                            "mutation_scale": STYLE["axis_arrow_scale"],
                            "shrinkA": 0.0, "shrinkB": 0.0},
                zorder=2)
    ax.annotate(STYLE["axis_label"], xy=(0.0, STYLE["axis_label_r"]),
                xytext=STYLE["axis_label_offset_pt"],
                textcoords="offset points", ha="center", va="bottom",
                fontsize=STYLE["axis_label_pt"], color=STYLE["ink"], zorder=5)

    theta_p = np.deg2rad(STYLE["point_theta_deg"])
    radius_p = a * (1.0 + np.cos(theta_p))
    ax.plot([theta_p], [radius_p], linestyle="none", marker="o",
            markersize=STYLE["point_size"],
            markerfacecolor=STYLE["point_color"],
            markeredgecolor=STYLE["point_edge"],
            markeredgewidth=STYLE["point_edge_width"], zorder=4)
    ax.annotate(STYLE["point_label"], xy=(theta_p, radius_p),
                xytext=STYLE["point_label_offset_pt"],
                textcoords="offset points", ha="left", va="bottom",
                fontsize=STYLE["point_label_pt"], color=STYLE["ink"], zorder=5)
    return ax


PANEL = {"axes": "ax", "projection": "polar", "role": "comparison"}


def demo_data():
    return {"curve": "cardioid", "a": 1.0}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor=STYLE["paper"])
    ax = fig.add_axes(STYLE["axes_rect"], projection="polar")
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor=STYLE["paper"])
    plt.close(fig)


if __name__ == "__main__":
    main()
