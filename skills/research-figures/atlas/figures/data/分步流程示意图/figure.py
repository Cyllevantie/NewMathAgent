# -*- coding: utf-8 -*-
"""分步流程示意图：2×3 个几何小步，按阅读顺序讲完一个策略。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

from atlas_runtime import studio

DIRECTOR = SKILL.parent / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))
from geom_design import step_style  # noqa: E402

ctx = studio.context(SKILL)

INDEX = "D125"
NAME = "分步流程示意图"
STYLE = {"figsize": (7.4, 4.8), "left": 0.03, "right": 0.03,
         "bottom": 0.04, "top": 0.94, "gap_x": 0.02, "gap_y": 0.04}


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


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    steps = options.get("steps") or []
    if not steps:
        raise ValueError("分步流程示意图需要 steps 列表")
    cols = int(options.get("cols", 3))
    rows = (len(steps) + cols - 1) // cols
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap_x"] * (cols - 1)) / cols
    height = (STYLE["top"] - STYLE["bottom"]
              - STYLE["gap_y"] * (rows - 1)) / rows
    axes = []
    rects = []
    for index, step in enumerate(steps):
        row, col = divmod(index, cols)
        rect = [STYLE["left"] + col * (width + STYLE["gap_x"]),
                STYLE["top"] - (row + 1) * height - row * STYLE["gap_y"],
                width, height]
        rects.append(rect)
        ax = fig.add_axes(rect)
        spec = dict(step.get("spec") or {})
        spec.setdefault("axis", False)
        spec.setdefault("ticks", False)
        spec.setdefault("equal", True)
        spec.setdefault("legend", False)
        studio.geom_panel(ax, step_style(spec), ctx)
        label = step.get("label")
        if label:
            ax.text(0.02, 0.98, str(label), transform=ax.transAxes,
                    ha="left", va="top",
                    fontsize=mpl.rcParams["font.size"] * 0.9,
                    color=studio._semantic(ctx, "ink"), zorder=9)
        axes.append(ax)
    for index in range(len(rects) - 1):
        left, right = rects[index], rects[index + 1]
        if index % cols == cols - 1:
            # Row wrap: route through the gutter between rows, not through
            # the cells' tick/label bands.
            if cols == 1:
                x = left[0] + left[2] * 0.5
                start = (x, left[1] - STYLE["gap_y"] * 0.18)
                end = (x, right[1] + right[3] + STYLE["gap_y"] * 0.18)
            else:
                y = left[1] - STYLE["gap_y"] * 0.5
                start = (left[0] + left[2] - STYLE["gap_y"] * 0.18, y)
                end = (right[0] + STYLE["gap_y"] * 0.18, y)
            fig.add_artist(FancyArrowPatch(
                start, end, transform=fig.transFigure,
                arrowstyle="-|>", mutation_scale=7,
                color="#94A3B8", lw=0.8, shrinkA=0, shrinkB=0))
            continue
        x0 = left[0] + left[2] + STYLE["gap_x"] * 0.18
        x1 = right[0] - STYLE["gap_x"] * 0.18
        y = left[1] + left[3] * 0.5
        fig.add_artist(FancyArrowPatch(
            (x0, y), (x1, y), transform=fig.transFigure,
            arrowstyle="-|>", mutation_scale=7,
            color="#94A3B8", lw=0.8))
    return axes


def _point_spec(extra):
    spec = {"xlim": [-1.0, 1.0], "ylim": [-1.0, 1.0],
            "regions": [], "points": [], "lines": []}
    spec.update(extra)
    return spec


def demo_data():
    return {
        "steps": [
            {"label": ctx.L("step_build", "1 构造候选集"),
             "spec": _point_spec({
                 "regions": [{"kind": "circle", "center": [0.0, 0.0],
                              "r": 0.55, "face": "blue", "alpha": 0.16,
                              "label": None}],
                 "points": [{"x": 0.0, "y": 0.0, "marker": "*",
                             "color": "red", "size": 90}],
             })},
            {"label": ctx.L("step_select", "2 联合选择"),
             "spec": _point_spec({
                 "regions": [{"kind": "polygon", "xy": [[-0.1, -0.45],
                                                        [0.55, -0.1],
                                                        [0.2, 0.45]],
                              "face": "teal", "alpha": 0.24,
                              "label": None}],
                 "points": [{"x": -0.7, "y": -0.6, "marker": "o",
                             "color": "red", "text": "S",
                             "dx": -0.18, "dy": -0.18, "ha": "right"},
                            {"x": 0.8, "y": 0.6, "marker": "o",
                             "color": "ink", "text": "P",
                             "dx": 0.12, "dy": 0.12}],
                 "lines": [{"x": [-0.7, 0.8], "y": [-0.6, 0.6],
                            "color": "slate", "ls": "--"}],
             })},
            {"label": ctx.L("step_patch", "3 回补圆"),
             "spec": _point_spec({
                 "regions": [{"kind": "circle", "center": [0.0, 0.0],
                              "r": 0.42, "face": "orange", "alpha": 0.30,
                              "label": None},
                             {"kind": "annulus", "center": [0.0, 0.0],
                              "r_inner": 0.42, "r_outer": 0.58,
                              "theta1": -30, "theta2": 30,
                              "face": "teal", "alpha": 0.22}],
                 "points": [{"x": 0.0, "y": 0.0, "marker": "o",
                             "color": "red"}],
             })},
            {"label": ctx.L("step_route", "4 优化路径"),
             "spec": _point_spec({
                 "points": [{"x": -0.8, "y": -0.6, "marker": "*",
                             "color": "blue", "text": "S",
                             "dx": -0.18, "dy": -0.18, "ha": "right"},
                            {"x": 0.6, "y": 0.5, "marker": "D",
                             "color": "ink", "text": "P",
                             "dx": 0.12, "dy": 0.12}],
                 "lines": [{"x": [-0.8, -0.2, 0.3, 0.6],
                            "y": [-0.6, 0.4, 0.1, 0.5],
                            "color": "blue", "lw": 1.5, "marker": "o",
                            "arrow": True}],
             })},
            {"label": ctx.L("step_update", "5 执行并更新"),
             "spec": _point_spec({
                 "regions": [{"kind": "circle", "center": [0.0, 0.0],
                              "r": 0.65, "face": "blue", "alpha": 0.10},
                             {"kind": "circle", "center": [0.2, 0.0],
                              "r": 0.42, "face": "teal", "alpha": 0.18,
                              "label": None}],
                 "points": [{"x": 0.2, "y": 0.0, "marker": "o",
                             "color": "red"}],
             })},
            {"label": ctx.L("step_check", "6 检查结束条件"),
             "spec": _point_spec({
                 "regions": [{"kind": "polygon",
                              "xy": [[0.0, 0.55], [0.75, 0.0],
                                     [0.0, -0.55], [-0.75, 0.0]],
                              "face": "orange", "alpha": 0.16,
                              "edge": "orange", "ls": "-"}],
                 "texts": [{"x": 0.0, "y": 0.0,
                            "text": ctx.L("decision_note", "N 或任务空？"),
                            "ha": "center", "va": "center"}],
             })},
        ],
        "cols": 3,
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
