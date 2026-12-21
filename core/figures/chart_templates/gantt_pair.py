# -*- coding: utf-8 -*-
"""双甘特对比：两幅调度甘特并排，共享任务行口径或各自量程。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.5
plt.rcParams['axes.labelsize'] = 9.5
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0
plt.rcParams['legend.fontsize'] = 9.0
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'

SPINE_COLOR = '#334155'
WARN_COLOR = '#D97706'


def _clean_axes(ax, grid_axis='x'):
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(SPINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE_COLOR, width=0.8)
    if grid_axis:
        ax.grid(axis=grid_axis, color='#CBD5E1', linewidth=0.6,
                linestyle='--', alpha=0.7, zorder=0)
        ax.set_axisbelow(True)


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
                    fontsize=8.5, zorder=4)
        if task.get("milestone") is not None:
            ax.scatter([float(task["milestone"])], [row], marker="D",
                       s=28, color=WARN_COLOR,
                       edgecolor="white", linewidth=0.4, zorder=5)
    ax.set_yticks(range(len(tasks)), [str(t.get("label", "")) for t in tasks])
    ax.invert_yaxis()
    ax.set_xlabel(panel.get("xlabel") or "时间 / h")
    if panel.get("ylabel"):
        ax.set_ylabel(str(panel["ylabel"]))
    _clean_axes(ax, grid_axis='x')
    ax.tick_params(axis="y", length=0)
    if panel.get("title"):
        ax.set_title(str(panel["title"]), loc="left", pad=4,
                     fontsize=10.0, fontweight='bold', color='#1E293B')
    handles = [Patch(facecolor=color_of[name], edgecolor="none",
                     label=str(label_of.get(name, name))) for name in groups]
    if handles:
        ax.legend(handles=handles, loc="upper right", frameon=False,
                  ncol=int(panel.get("legend_ncol", len(handles))),
                  handlelength=1.1)
    ax.margins(x=0.03)


def demo_data():
    tasks_a = [
        {"label": "扫描", "start": 0, "end": 3.2, "group": "A", "text": "3.2"},
        {"label": "移动", "start": 3.2, "end": 5.0, "group": "B"},
        {"label": "检测", "start": 5.0, "end": 9.5, "group": "C", "text": "4.5"},
        {"label": "清除", "start": 9.5, "end": 13.0, "group": "A", "text": "3.5"},
    ]
    tasks_b = [
        {"label": "扫描", "start": 0, "end": 2.4, "group": "A", "text": "2.4"},
        {"label": "检测", "start": 2.4, "end": 7.8, "group": "C", "text": "5.4"},
        {"label": "回补", "start": 7.8, "end": 9.2, "group": "B", "milestone": 9.2},
        {"label": "清除", "start": 9.2, "end": 12.6, "group": "A", "text": "3.4"},
    ]
    return {
        "panels": [
            {"title": "全局调度", "tasks": tasks_a, "ylabel": "任务",
             "xlabel": "时间 / h"},
            {"title": "局部调度", "tasks": tasks_b, "xlabel": "时间 / h"},
        ],
        "group_labels": {"A": "A 类", "B": "B 类", "C": "C 类"},
    }


def main():
    data = demo_data()
    panels = data["panels"]
    label_of = data.get("group_labels") or {}

    fig = plt.figure(figsize=(8.4, 3.4), facecolor='#FFFFFF')
    left, right, bottom, top, gap = 0.13, 0.03, 0.18, 0.82, 0.10
    width = (1 - left - right - gap * (len(panels) - 1)) / len(panels)

    for index, panel in enumerate(panels):
        ax = fig.add_axes([left + index * (width + gap), bottom,
                           width, top - bottom])
        ax.set_facecolor('#FFFFFF')
        _gantt(ax, panel, PALETTE, label_of)

    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else 'gantt_pair.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
