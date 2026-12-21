# -*- coding: utf-8 -*-
"""滑轮组：天花板下一定一动两个滑轮，绳绕两轮后由自由端向下施力。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

INK = '#1F2937'
COOL_FILL = '#E8EEF7'
WARM_FILL = '#F3EFE6'
HATCH = '#B6C2CF'
ROPE = PALETTE[0]
FORCE = PALETTE[1]

OUTLINE_W = 1.4
HATCH_W = 0.8
ROPE_W = 1.6
ARROW_W = 1.4
ARROW_SCALE = 12
LABEL_PT = 9.5

LAYOUT = {
    "ceiling_y": 3.85,
    "ceiling_x": (1.20, 5.00),
    "hatch_step": 0.24,
    "hatch_dx": 0.17,
    "hatch_dy": 0.18,
    "pulley_r": 0.42,
    "rope_r": 0.45,
    "fixed_center": (3.65, 3.10),
    "movable_center": (2.75, 1.75),
    "weight_center": (2.75, 0.78),
    "weight_size": (1.10, 0.64),
    "free_end_y": 1.32,
    "arrow_tip_y": 0.92,
    "anchor_plate": (0.13, 0.09),
}


def draw(ax, data):
    mass_label = str(data.get("mass_label", "m"))
    fixed_label = str(data.get("fixed_label", "定滑轮"))
    movable_label = str(data.get("movable_label", "动滑轮"))

    lay = LAYOUT
    ceiling_y = float(lay["ceiling_y"])
    x0, x1 = (float(v) for v in lay["ceiling_x"])
    r = float(lay["pulley_r"])
    rr = float(lay["rope_r"])
    fx, fy = (float(v) for v in lay["fixed_center"])
    mx, my = (float(v) for v in lay["movable_center"])
    wx, wy = (float(v) for v in lay["weight_center"])
    ww, wh = (float(v) for v in lay["weight_size"])

    # 天花板：水平梁加下侧斜剖面线
    ax.plot([x0, x1], [ceiling_y, ceiling_y], color=INK,
            lw=OUTLINE_W, solid_capstyle="butt", zorder=3)
    hatch_x = np.arange(x0 + 0.12, x1 - 0.10, float(lay["hatch_step"]))
    for hx in hatch_x:
        ax.plot([hx, hx - lay["hatch_dx"]],
                [ceiling_y, ceiling_y - lay["hatch_dy"]],
                color=HATCH, lw=HATCH_W,
                solid_capstyle="butt", zorder=1)

    # 支架：定滑轮吊在梁下，动滑轮吊住重物
    ax.plot([fx, fx], [ceiling_y, fy], color=INK,
            lw=OUTLINE_W, solid_capstyle="butt", zorder=1)
    ax.plot([mx, mx], [my, wy + wh / 2.0], color=INK,
            lw=OUTLINE_W, solid_capstyle="butt", zorder=1)

    # 绳：梁上固定点下垂 -> 绕过动滑轮底 -> 绕过定滑轮顶 -> 自由端下垂
    down = np.linspace(np.pi, 2.0 * np.pi, 60)
    up = np.linspace(np.pi, 0.0, 60)
    path = [(mx - rr, ceiling_y), (mx - rr, my)]
    path += [(mx + rr * np.cos(a), my + rr * np.sin(a)) for a in down]
    path.append((fx - rr, fy))
    path += [(fx + rr * np.cos(a), fy + rr * np.sin(a)) for a in up]
    path.append((fx + rr, float(lay["free_end_y"])))
    path = np.asarray(path, float)
    ax.plot(path[:, 0], path[:, 1], color=ROPE,
            lw=ROPE_W, solid_capstyle="round",
            solid_joinstyle="round", zorder=2)

    # 自由端的向下拉力箭头
    ax.annotate("", xy=(fx + rr, float(lay["arrow_tip_y"])),
                xytext=(fx + rr, float(lay["free_end_y"])),
                arrowprops={"arrowstyle": "-|>", "color": FORCE,
                            "lw": ARROW_W,
                            "mutation_scale": ARROW_SCALE,
                            "shrinkA": 0.0, "shrinkB": 0.0},
                zorder=4)

    # 两个滑轮：圆盘加中心点
    for cx, cy in ((fx, fy), (mx, my)):
        ax.add_patch(Circle((cx, cy), r, facecolor=COOL_FILL,
                            edgecolor=INK, lw=OUTLINE_W, zorder=3))
        ax.add_patch(Circle((cx, cy), 0.045, facecolor=INK,
                            edgecolor="none", zorder=5))

    # 绳在梁上的固定件
    plate_w, plate_h = (float(v) for v in lay["anchor_plate"])
    ax.add_patch(Rectangle((mx - rr - plate_w / 2.0, ceiling_y - plate_h),
                           plate_w, plate_h, facecolor=INK,
                           edgecolor="none", zorder=4))

    # 动滑轮下的重物
    ax.add_patch(Rectangle((wx - ww / 2.0, wy - wh / 2.0), ww, wh,
                           facecolor=WARM_FILL, edgecolor=INK,
                           lw=OUTLINE_W, zorder=4))
    ax.text(wx, wy, mass_label, ha="center", va="center", color=INK,
            fontsize=LABEL_PT, zorder=6)

    # 部件标注
    ax.text(fx + rr + 0.15, fy + 0.28, fixed_label, ha="left", va="center",
            color=INK, fontsize=LABEL_PT, zorder=6)
    ax.text(mx - rr - 0.18, my, movable_label, ha="right", va="center",
            color=INK, fontsize=LABEL_PT, zorder=6)

    ax.set_xlim(0.0, 6.0)
    ax.set_ylim(0.0, 4.4)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return ax


def demo_data():
    return {
        "mass_label": "m",
        "fixed_label": "定滑轮",
        "movable_label": "动滑轮",
    }


def main():
    cid = "pulley_system"
    out_path = os.environ.get('NMA_FIG_OUT_PNG') or os.environ.get('NMA_FIG_OUT_PDF') \
        or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png')

    fig = plt.figure(figsize=(6.0, 4.4), facecolor='#FFFFFF')
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor('#FFFFFF')
    draw(ax, demo_data())

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
