# -*- coding: utf-8 -*-
"""双甘特对比：两幅调度甘特并排，共享任务行口径或各自量程。"""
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

INDEX = "D136"
NAME = "双甘特对比"
STYLE = {"figsize": (8.4, 3.4), "left": 0.13, "right": 0.03,
         "bottom": 0.18, "top": 0.82, "gap": 0.10}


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


def _gantt(ax, panel, colors, label_of):
    tasks = panel.get("tasks") or []
    groups = list(panel.get("groups") or
                  dict.fromkeys(str(t.get("group", "")) for t in tasks))
    color_of = {name: colors[i % len(colors)]
                for i, name in enumerate(groups)}
    for row, task in enumerate(tasks):
        start = float(task["start"])
        end = float(task["end"])
        group = str(task.get("group", ""))
        ax.barh(row, end - start, left=start, height=0.52,
                color=color_of.get(group, colors[0]),
                edgecolor="white", linewidth=0.7, zorder=3)
        if task.get("text"):
            ax.text((start + end) / 2, row, str(task["text"]),
                    ha="center", va="center", color="white",
                    fontsize=mpl.rcParams["font.size"] * 0.78, zorder=4)
        if task.get("milestone") is not None:
            ax.scatter([float(task["milestone"])], [row], marker="D",
                       s=28, color=studio._semantic(ctx, "warn"),
                       edgecolor="white", linewidth=0.4, zorder=5)
    ax.set_yticks(range(len(tasks)), [str(t.get("label", "")) for t in tasks])
    ax.invert_yaxis()
    ax.set_xlabel(panel.get("xlabel") or ctx.L("time_h", "时间 / h"))
    if panel.get("ylabel"):
        ax.set_ylabel(str(panel["ylabel"]))
    studio.clean(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    if panel.get("title"):
        ax.set_title(str(panel["title"]), loc="left", pad=3,
                     fontsize=float(studio._typo(ctx)["panel_title_pt"]) * 0.9)
    handles = [Patch(facecolor=color_of[name], edgecolor="none",
                     label=str(label_of.get(name, name))) for name in groups]
    if handles:
        ax.legend(handles=handles, loc="upper right", frameon=False,
                  ncol=int(panel.get("legend_ncol", len(handles))),
                  handlelength=1.1)
    ax.margins(x=0.03)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("双甘特对比需要 panels 列表")
    colors = studio._series(ctx)
    label_of = options.get("group_labels") or {}
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap"] * (len(panels) - 1)) / len(panels)
    axes = []
    for index, panel in enumerate(panels):
        ax = fig.add_axes([STYLE["left"] + index * (width + STYLE["gap"]),
                           STYLE["bottom"], width,
                           STYLE["top"] - STYLE["bottom"]])
        _gantt(ax, panel, colors, label_of)
        axes.append(ax)
    return axes


def demo_data():
    tasks_a = [
        {"label": ctx.L("task_scan", "扫描"), "start": 0, "end": 3.2,
         "group": "A", "text": "3.2"},
        {"label": ctx.L("task_move", "移动"), "start": 3.2, "end": 5.0,
         "group": "B"},
        {"label": ctx.L("task_detect", "检测"), "start": 5.0, "end": 9.5,
         "group": "C", "text": "4.5"},
        {"label": ctx.L("task_clear", "清除"), "start": 9.5, "end": 13.0,
         "group": "A", "text": "3.5"},
    ]
    tasks_b = [
        {"label": ctx.L("task_scan", "扫描"), "start": 0, "end": 2.4,
         "group": "A", "text": "2.4"},
        {"label": ctx.L("task_detect", "检测"), "start": 2.4, "end": 7.8,
         "group": "C", "text": "5.4"},
        {"label": ctx.L("task_patch", "回补"), "start": 7.8, "end": 9.2,
         "group": "B", "milestone": 9.2},
        {"label": ctx.L("task_clear", "清除"), "start": 9.2, "end": 12.6,
         "group": "A", "text": "3.4"},
    ]
    return {
        "panels": [
            {"title": ctx.L("global_schedule", "全局调度"),
             "tasks": tasks_a, "ylabel": ctx.L("task", "任务"),
             "xlabel": ctx.L("time_h", "时间 / h")},
            {"title": ctx.L("local_schedule", "局部调度"),
             "tasks": tasks_b, "xlabel": ctx.L("time_h", "时间 / h")},
        ],
        "group_labels": {
            "A": ctx.L("group_a", "A 类"),
            "B": ctx.L("group_b", "B 类"),
            "C": ctx.L("group_c", "C 类"),
        },
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
