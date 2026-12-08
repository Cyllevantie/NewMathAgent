# -*- coding: utf-8 -*-
"""3D 分组柱图：10 × 10 格点每格一根柱，柱高是数值，颜色按类别分组。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
the caller's two grid axes, one 2D value matrix and one 2D group matrix.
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
from matplotlib import colors as mcolors
from matplotlib.patches import Patch

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D75"
NAME = "3D 分组柱图"

# 本图全部样式常量；字体/字号共用 styles/typography.json 的 zh 档。
STYLE = {
    "figsize": (7.6, 6.2),
    "group_colors": ["#2C6E8F", "#35A6A0", "#A6D05F", "#F4F4F0", "#B05F9C"],
    "bar_dx": 0.34,
    "bar_dy": 0.34,
    "cell_offset": 0.5,
    "edge_color": "#263238",
    "edge_width": 0.32,
    "shade": True,
    "pane_color": (1.0, 1.0, 1.0, 1.0),
    "pane_edge": "#B8C2CC",
    "grid_color": "#DCE2E8",
    "grid_width": 0.65,
    "axis_line_color": "#334155",
    "ink": "#111827",
    "view": {"elev": 24, "azim": -125},
    "box_aspect": (1.0, 1.0, 0.82),
    "zoom": 1.02,
    "xlabel": "变量 1",
    "ylabel": "变量 2",
    "zlabel": "变量 3",
    "z_tick_step": 5.0,
}


def configure() -> None:
    typo = studio._typo(ctx)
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


def _light_axes(ax) -> None:
    """白墙 + 浅灰网格：柱体靠黑色描边立住，墙面只提供空间感。"""
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(STYLE["pane_color"])
        axis.pane.set_edgecolor(STYLE["pane_edge"])
        axis.pane.set_linewidth(0.7)
        axis._axinfo["grid"].update({
            "color": mcolors.to_rgba(STYLE["grid_color"]),
            "linewidth": STYLE["grid_width"],
            "linestyle": "-",
        })
        axis.line.set_color(STYLE["axis_line_color"])
        axis.line.set_linewidth(0.8)
    ax.tick_params(axis="both", colors=STYLE["ink"], width=0.7, pad=1.0)
    ax.zaxis.set_rotate_label(False)


def draw(fig, data, *, xlabel=None, ylabel=None, zlabel=None, legend=True,
         group_colors=None, color_map=None):
    var1 = [str(v) for v in data["variable1"]]
    var2 = [str(v) for v in data["variable2"]]
    n1, n2 = len(var1), len(var2)
    values = np.asarray(data["values"], float)
    groups = np.asarray(data["groups"])
    if values.shape != (n2, n1):
        raise ValueError("values 的形状必须是 (变量 2 数, 变量 1 数)")
    if groups.shape != values.shape:
        raise ValueError("groups 必须与 values 同形状")
    if np.any(np.isinf(values)):
        raise ValueError("values 不能含 inf")
    if not np.any(np.isfinite(values) & (values > 0)):
        raise ValueError("values 至少需要一个正值")

    group_ids = sorted({int(g) for g in groups[np.isfinite(values)].ravel()})
    if not group_ids:
        raise ValueError("groups 至少需要一个类别")
    palette = list(group_colors or STYLE["group_colors"])
    cmap = dict(color_map or {})
    names = data.get("group_names") or []
    if group_ids[0] < 0 or group_ids[-1] >= len(palette):
        raise ValueError("groups 必须是有效类别")

    ax = fig.add_subplot(111, projection="3d")
    ax.view_init(**STYLE["view"])
    ax.set_box_aspect(STYLE["box_aspect"], zoom=STYLE["zoom"])

    xs, ys, zs, colors = [], [], [], []
    off = STYLE["cell_offset"]
    for i in range(n2):
        for j in range(n1):
            value = values[i, j]
            if not np.isfinite(value) or value <= 0:
                continue
            xs.append(j + off)
            ys.append(i + off)
            zs.append(value)
            group_id = int(groups[i, j])
            picked = (cmap.get(str(names[group_id])) if group_id < len(names) else None)
            colors.append(mcolors.to_rgba(
                picked or palette[group_id % len(palette)]))

    ax.bar3d(
        np.asarray(xs), np.asarray(ys), np.zeros(len(xs)),
        STYLE["bar_dx"], STYLE["bar_dy"], np.asarray(zs),
        color=np.asarray(colors), edgecolor=STYLE["edge_color"],
        linewidth=STYLE["edge_width"], shade=STYLE["shade"],
        zsort="average",
    )

    ax.set_xlim(0, n1)
    ax.set_ylim(0, n2)
    zmax = float(np.nanmax(values))
    step = STYLE["z_tick_step"]
    ztop = max(step, np.ceil(zmax / step) * step)
    ax.set_zlim(0, ztop)
    ax.set_xticks(np.arange(n1) + off, var1)
    ax.set_yticks(np.arange(n2) + off, var2)
    ax.set_zticks(np.arange(0.0, ztop + 0.1 * step, step))
    for tick in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
        tick.set_rotation(0)
    xlabel = xlabel if xlabel is not None else data.get("xlabel")
    ylabel = ylabel if ylabel is not None else data.get("ylabel")
    zlabel = zlabel if zlabel is not None else data.get("zlabel")
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("variable_1"),
                  labelpad=9)
    ax.set_ylabel(ylabel if ylabel is not None else ctx.L("variable_2"),
                  labelpad=9)
    ax.set_zlabel(zlabel if zlabel is not None else ctx.L("variable_3"),
                  rotation=90, labelpad=8)
    _light_axes(ax)

    if legend:
        handles = [Patch(facecolor=(cmap.get(str(names[g])) if g < len(names) else None)
                                  or palette[g % len(palette)],
                         edgecolor=STYLE["edge_color"], linewidth=0.6,
                         label=names[g] if g < len(names) else f"{ctx.L('category')} {g + 1}")
                   for g in group_ids]
        leg = ax.legend(handles=handles, loc="upper right",
                        bbox_to_anchor=(0.98, 0.98), frameon=True,
                        facecolor="white", edgecolor="#334155",
                        framealpha=1.0, fancybox=False,
                        handlelength=1.5, handleheight=1.0,
                        borderpad=0.40, labelspacing=0.30,
                        borderaxespad=0.0)
        leg.get_frame().set_linewidth(0.6)
    return ax


def demo_data():
    var1 = [str(i) for i in range(1, 11)]
    var2 = [str(i) for i in range(1, 11)]
    grid = np.arange(1, 11, dtype=float)
    xx, yy = np.meshgrid(grid, grid)
    # 低矮的确定性底噪铺满底面，格点上的单根柱像一片彩砖。
    z = 0.20 + 0.28 * (0.5 + 0.5 * np.sin(0.85 * xx + 0.55 * yy))
    z += 0.16 * (0.5 + 0.5 * np.cos(0.40 * xx - 0.75 * yy))
    centers = [(2.3, 2.9), (5.7, 4.2), (3.3, 6.7), (7.5, 2.5), (6.1, 7.4)]
    amplitudes = [18.0, 15.0, 13.0, 10.0, 14.0]
    for (cx, cy), amp in zip(centers, amplitudes):
        z += amp * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * 0.95 ** 2))
    # 固定种子的类别分配：颜色像原图那样散布，但每次重跑完全一致。
    rng = np.random.default_rng(17)
    groups = rng.integers(0, 5, size=(10, 10))
    return {
        "variable1": var1,
        "variable2": var2,
        "values": np.round(z, 1),
        "groups": groups,
        # 示例：钢材 / 铝材 / 铜材 / 陶瓷 / 聚合物；轴：温度水平 / 压力水平 / 响应值
        "group_names": ["类别 1", "类别 2", "类别 3", "类别 4", "类别 5"],
        "xlabel": "变量 1",
        "ylabel": "变量 2",
        "zlabel": "变量 3",
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
