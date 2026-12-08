# -*- coding: utf-8 -*-
"""3D 柱状矩阵：月份 × 年份的逐格数值，每格一根 3D 柱，柱色随数值变化。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with
the caller's months, years and value matrix.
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

from atlas_runtime import studio
ctx = studio.context(SKILL)
from matplotlib.ticker import MaxNLocator

from styles.typography import TYPOGRAPHY

INDEX = "D73"
NAME = "3D 柱状矩阵"

# 本图全部样式常量；字体/字号共用 styles/typography.json 的 zh 档。
STYLE = {
    "figsize": (6.8, 4.7),
    "cmap": "coolwarm",
    "cmap_range": (0.08, 0.92),
    "bar_dx": 0.76,
    "bar_dy": 0.68,
    "bar_x_offset": 0.09,
    "bar_y_offset": 0.14,
    "edge_color": "#475569",
    "edge_width": 0.28,
    "shade": True,
    "pane_color": (0.975, 0.980, 0.988, 0.94),
    "pane_edge": "#E2E8F0",
    "grid_color": "#DDE3EA",
    "grid_width": 0.6,
    "axis_line_color": "#94A3B8",
    "ink": "#1F2937",
    "view": {"elev": 30, "azim": -105},
    "box_aspect": (1.62, 0.78, 1.0),
    "zoom": 1.12,
    "xlabel": "月份",
    "ylabel": "年份",
    "zlabel": "温度 / ℃",
    "z_tick_count": 5,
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


def _truncate(cmap_name, lo, hi):
    cmap = mpl.colormaps[cmap_name]
    return mcolors.LinearSegmentedColormap.from_list(
        f"{cmap_name}_{lo}_{hi}", cmap(np.linspace(lo, hi, 256)))


def _light_axes(ax) -> None:
    """浅色三面墙 + 细网格，让柱体本身成为视觉主体。"""
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(STYLE["pane_color"])
        axis.pane.set_edgecolor(STYLE["pane_edge"])
        axis.pane.set_linewidth(0.6)
        axis._axinfo["grid"].update({
            "color": mcolors.to_rgba(STYLE["grid_color"]),
            "linewidth": STYLE["grid_width"],
            "linestyle": "-",
        })
        axis.line.set_color(STYLE["axis_line_color"])
        axis.line.set_linewidth(0.6)
    ax.tick_params(axis="both", colors=STYLE["ink"], width=0.6, pad=0.5)
    ax.zaxis.set_rotate_label(False)


def draw(fig, data, *, xlabel=None, ylabel=None, zlabel=None):
    months = [str(v) for v in data["months"]]
    years = [str(v) for v in data["years"]]
    values = np.asarray(data["values"], float)
    if values.shape != (len(years), len(months)):
        raise ValueError("values 形状必须是 (年份数, 月份数)")
    if not np.all(np.isfinite(values)):
        raise ValueError("values 必须全部是有限数值")

    n_month, n_year = len(months), len(years)
    ax = fig.add_subplot(111, projection="3d")
    ax.view_init(**STYLE["view"])
    ax.set_box_aspect(STYLE["box_aspect"], zoom=STYLE["zoom"])

    xpos, ypos = np.meshgrid(
        np.arange(n_month) + STYLE["bar_x_offset"],
        np.arange(n_year) + STYLE["bar_y_offset"])
    xpos = xpos.ravel()
    ypos = ypos.ravel()

    norm = mcolors.Normalize(vmin=float(values.min()), vmax=float(values.max()))
    cmap = _truncate(STYLE["cmap"], *STYLE["cmap_range"])
    face = cmap(norm(values.ravel()))

    ax.bar3d(
        xpos, ypos, np.zeros_like(xpos),
        STYLE["bar_dx"], STYLE["bar_dy"], values.ravel(),
        color=face, edgecolor=STYLE["edge_color"],
        linewidth=STYLE["edge_width"], shade=STYLE["shade"],
        zsort="average",
    )

    ax.set_xlim(0, n_month)
    ax.set_ylim(0, n_year)
    zmax = float(values.max())
    ax.set_zlim(0, zmax * 1.04)
    ax.set_xticks(np.arange(n_month) + 0.5, months)
    ax.set_yticks(np.arange(n_year) + 0.5, years)
    ax.zaxis.set_major_locator(MaxNLocator(nbins=STYLE["z_tick_count"],
                                           steps=[1, 2, 2.5, 5, 10]))
    for tick in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
        tick.set_rotation(0)
    xlabel = xlabel if xlabel is not None else data.get("xlabel")
    ylabel = ylabel if ylabel is not None else data.get("ylabel")
    zlabel = zlabel if zlabel is not None else data.get("zlabel")
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("month"),
                  labelpad=7)
    ax.set_ylabel(ylabel if ylabel is not None else ctx.L("year"),
                  labelpad=7)
    ax.set_zlabel(zlabel if zlabel is not None else ctx.L("temperature"),
                  rotation=90, labelpad=7)
    _light_axes(ax)
    return ax


def demo_data():
    months = [f"{m}月" for m in range(1, 13)]
    years = ["2019", "2020", "2021", "2022", "2023"]
    month = np.arange(1, 13, dtype=float)
    seasonal = 14.0 + 10.5 * np.sin(2.0 * np.pi * (month - 4.0) / 12.0)
    year_shift = np.array([-1.1, -0.5, 0.0, 0.6, 1.2])
    wobble = 0.55 * np.sin(
        2.0 * np.pi * (month[:, None] + 1.7 * np.arange(5)[None, :]) / 6.0)
    values = seasonal[:, None] + year_shift[None, :] + wobble
    return {
        "months": months,
        "years": years,
        "values": np.round(values.T, 1),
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
