# -*- coding: utf-8 -*-
"""分类分组散点图：同一类别下多组观测用不同 marker 并列，不连线。"""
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

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D138"
NAME = "分类分组散点图"
STYLE = {"figsize": (6.2, 3.4), "axes_rect": [0.12, 0.24, 0.80, 0.66]}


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
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    labels = [str(v) for v in options.get("categories") or []]
    series = options.get("series") or []
    if not labels or not series:
        raise ValueError("分类分组散点图需要 categories 和 series")
    count = len(series)
    width = float(options.get("group_width", 0.52))
    step = width / max(count, 1)
    colors = studio._series(ctx)
    for index, item in enumerate(series):
        values = np.asarray(item.get("values", []), float)
        if values.size != len(labels):
            raise ValueError("每条 series 的 values 必须与 categories 等长")
        color = studio._geom_color(ctx, item.get("color"),
                                   colors[index % len(colors)])
        offsets = np.arange(len(labels)) - width / 2 + step * (index + 0.5)
        size = item.get("size")
        if size is None:
            size = studio.density_point_size(len(labels), 26.0, floor=4.0)
        style = {
            "s": float(size),
            "marker": item.get("marker", "o" if index == 0 else "s"),
            "alpha": float(options.get("alpha", 0.9)),
            "linewidth": 0.9 if not options.get("filled", False) else 0.45,
            "zorder": 3,
            "label": str(item.get("label", "")),
        }
        if options.get("filled", False):
            style.update(color=color, edgecolor="white")
        else:
            style.update(facecolor="none", edgecolor=color)
        ax.scatter(offsets, values, **style)
    ax.set_xticks(np.arange(len(labels)), labels,
                  rotation=float(options.get("rotate", 30)))
    ax.set_xlabel(options.get("xlabel") or "")
    ax.set_ylabel(options.get("ylabel") or ctx.L("metric_value", "指标"))
    studio.clean(ax, grid="y")
    ax.margins(x=0.03)
    if options.get("legend", True):
        ax.legend(loc=options.get("legend_loc", "upper right"),
                  frameon=False, ncol=int(options.get("legend_ncol", count)),
                  handletextpad=0.4, columnspacing=1.0)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    categories = [ctx.L("edge_region", "周边区域"),
                  ctx.L("outside_invisible", "外侧不可见"),
                  ctx.L("dense_cluster", "密集聚簇"),
                  ctx.L("near_line", "近共线"),
                  ctx.L("far_sparse", "远处分散"),
                  ctx.L("mixed_radius", "混合半径")]
    return {
        "categories": categories,
        "series": [
            {"label": "10 源（三误差）",
             "values": [3980, 2520, 2080, 2860, 4060, 2860],
             "marker": "o", "color": "blue"},
            {"label": "16 源（三误差）",
             "values": [4940, 2130, 2010, 2390, 4410, 3170],
             "marker": "s", "color": "orange"},
        ],
        "ylabel": ctx.L("total_time_s", "总虚拟时间 / s"),
        "rotate": 30,
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
