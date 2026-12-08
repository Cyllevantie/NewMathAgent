# -*- coding: utf-8 -*-
"""时间分解条形图：横向堆叠各阶段耗时，段内标数值、右端标总计。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D123"
NAME = "时间分解条形图"
STYLE = {"figsize": (7.2, 3.4), "axes_rect": [0.22, 0.20, 0.70, 0.70]}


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
    rows = options.get("rows") or []
    if not rows:
        raise ValueError("时间分解条形图需要 rows 列表")
    names = []
    for row in rows:
        for segment in row.get("segments") or []:
            name = str(segment.get("label", ""))
            if name not in names:
                names.append(name)
    colors = studio._series(ctx)
    color_of = {name: colors[i % len(colors)] for i, name in enumerate(names)}
    totals = [float(row.get("total") if row.get("total") is not None else
                    sum(float(seg.get("value", 0.0))
                        for seg in (row.get("segments") or [])))
              for row in rows]
    label_floor = float(options.get("min_label", 0.08)) * max(totals or [1.0])
    y = list(range(len(rows)))
    for yi, row in zip(y, rows):
        left = 0.0
        for segment in row.get("segments") or []:
            value = float(segment.get("value", 0.0))
            name = str(segment.get("label", ""))
            ax.barh(yi, value, left=left, height=float(options.get("bar_height", 0.56)),
                    color=color_of[name], edgecolor="white", linewidth=0.7,
                    zorder=3)
            if value >= label_floor:
                ax.text(left + value / 2, yi, f"{value:g}",
                        ha="center", va="center", color="white",
                        fontsize=mpl.rcParams["font.size"] * 0.85, zorder=4)
            left += value
        total = row.get("total")
        if total is None:
            total = left
        if row.get("show_total", True):
            ax.text(left + 0.01 * max(1.0, left), yi, f"{float(total):g}",
                    ha="left", va="center", color=studio._semantic(ctx, "ink"),
                    fontsize=mpl.rcParams["font.size"] * 0.9, zorder=4)
        if row.get("note"):
            ax.annotate(str(row["note"]), xy=(1.0, yi),
                        xycoords=("axes fraction", "data"), xytext=(6, 0),
                        textcoords="offset points", ha="left", va="center",
                        clip_on=False,
                        color=studio._geom_color(
                            ctx, options.get("note_color"),
                            studio._semantic(ctx, "ink")),
                        fontsize=float(options.get(
                            "note_size", mpl.rcParams["font.size"] * 0.9)),
                        zorder=4)
    ax.set_yticks(y, [str(row.get("label", "")) for row in rows])
    ax.invert_yaxis()
    ax.set_xlabel(options.get("xlabel") or ctx.L("time_s", "时间 / s"))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    handles = [Patch(facecolor=color_of[name], edgecolor="none", label=name)
               for name in names]
    ax.legend(handles=handles, loc=options.get("legend_loc", "upper center"),
              bbox_to_anchor=(0.5, 1.16), ncol=len(names), frameon=False,
              handlelength=1.1, columnspacing=1.4)
    ax.margins(x=0.08)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    return {
        "rows": [
            {"label": ctx.L("current_scheme", "当前方案"),
             "segments": [
                 {"label": ctx.L("move", "移动"), "value": 2247},
                 {"label": ctx.L("detect", "检测"), "value": 597},
                 {"label": ctx.L("switch", "换频"), "value": 98},
                 {"label": ctx.L("clear", "清除"), "value": 76},
             ]},
            {"label": ctx.L("shared_off", "关闭共享"),
             "segments": [
                 {"label": ctx.L("move", "移动"), "value": 2839},
                 {"label": ctx.L("detect", "检测"), "value": 562},
                 {"label": ctx.L("switch", "换频"), "value": 83},
                 {"label": ctx.L("clear", "清除"), "value": 73},
             ]},
            {"label": ctx.L("sequential", "顺序调度"),
             "segments": [
                 {"label": ctx.L("move", "移动"), "value": 2751},
                 {"label": ctx.L("detect", "检测"), "value": 580},
                 {"label": ctx.L("switch", "换频"), "value": 92},
                 {"label": ctx.L("clear", "清除"), "value": 75},
             ]},
        ],
        "xlabel": ctx.L("average_time_s", "平均总虚拟时间 / s"),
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
