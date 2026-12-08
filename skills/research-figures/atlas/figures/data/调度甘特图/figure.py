# -*- coding: utf-8 -*-
"""调度甘特图：任务行 + 时间条 + 里程碑，按类别着色。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D127"
NAME = "调度甘特图"
STYLE = {"figsize": (7.2, 3.6), "axes_rect": [0.22, 0.16, 0.72, 0.76]}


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
    tasks = options.get("tasks") or []
    if not tasks:
        raise ValueError("调度甘特图需要 tasks 列表")
    groups = list(options.get("groups") or
                  dict.fromkeys(str(t.get("group", "")) for t in tasks))
    colors = studio._series(ctx)
    color_of = {name: colors[i % len(colors)]
                for i, name in enumerate(groups)}
    for row, task in enumerate(tasks):
        start = float(task["start"])
        end = float(task["end"])
        group = str(task.get("group", ""))
        color = color_of.get(group, colors[0])
        ax.barh(row, end - start, left=start, height=float(options.get("bar_height", 0.52)),
                color=color, edgecolor="white", linewidth=0.7,
                alpha=float(options.get("alpha", 0.90)), zorder=3)
        if task.get("text"):
            ax.text((start + end) / 2, row, str(task["text"]),
                    ha="center", va="center", color="white",
                    fontsize=mpl.rcParams["font.size"] * 0.82, zorder=4)
        if task.get("milestone") is not None:
            ax.scatter([float(task["milestone"])], [row], marker="D",
                       s=32, color=studio._semantic(ctx, "warn"),
                       edgecolor="white", linewidth=0.5, zorder=5)
    ax.set_yticks(range(len(tasks)), [str(t.get("label", "")) for t in tasks])
    ax.invert_yaxis()
    ax.set_xlabel(options.get("xlabel") or ctx.L("time_h", "时间 / h"))
    ax.set_ylabel(options.get("ylabel") or ctx.L("task", "任务"))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    handles = [mpl.patches.Patch(facecolor=color_of[name], edgecolor="none",
                                 label=name) for name in groups if name]
    if handles:
        ax.legend(handles=handles, loc=options.get("legend_loc", "upper right"),
                  ncol=int(options.get("legend_ncol", len(handles))),
                  frameon=False, handlelength=1.1)
    ax.margins(x=0.03)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    return {
        "tasks": [
            {"label": ctx.L("task_scan", "扫描"), "start": 0.0, "end": 3.2,
             "group": ctx.L("group_a", "A 类"), "text": "3.2"},
            {"label": ctx.L("task_move", "移动"), "start": 3.2, "end": 5.0,
             "group": ctx.L("group_b", "B 类")},
            {"label": ctx.L("task_detect", "检测"), "start": 5.0, "end": 9.5,
             "group": ctx.L("group_c", "C 类"), "text": "4.5"},
            {"label": ctx.L("task_patch", "回补"), "start": 9.5, "end": 11.0,
             "group": ctx.L("group_b", "B 类"),
             "milestone": 11.0},
            {"label": ctx.L("task_clear", "清除"), "start": 11.0, "end": 14.5,
             "group": ctx.L("group_a", "A 类"), "text": "3.5"},
            {"label": ctx.L("task_check", "检查"), "start": 14.5, "end": 16.0,
             "group": ctx.L("group_c", "C 类")},
        ],
        "xlabel": ctx.L("time_h", "时间 / h"),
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
