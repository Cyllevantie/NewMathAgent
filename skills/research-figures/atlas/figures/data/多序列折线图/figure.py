# -*- coding: utf-8 -*-
"""多序列折线图：多条命名序列随有序名次变化，用颜色、标记和线型区分。"""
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
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D69"
NAME = "多序列折线图"
STYLE = {
    "figsize": (7.2, 4.4),
    "series_colors": ["#2456C4", "#1F7A63", "#6B3FA0",
                      "#C25E1E", "#4F7A28", "#4A4A50"],
    "markers": ["o", "s", "^", "D", "P", "X"],
    "linestyles": ["-", "--", ":", "-", "-.", "--"],
    "line_width": 1.7,
    "marker_size": 5.9,
    "grid_color": "#ECECEC",
    "spine_color": "#333333",
    "spine_width": 0.8,
    "reference_color": "#B91C1C",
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
        "axes.linewidth": STYLE["spine_width"],
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _series_style(index, palette=None):
    colors = list(palette or STYLE["series_colors"])
    return {
        "color": colors[index % len(colors)],
        "marker": STYLE["markers"][index % len(STYLE["markers"])],
        "linestyle": STYLE["linestyles"][index % len(STYLE["linestyles"])],
    }


def draw(ax, series, *, xlabel=None, ylabel=None, legend=True, legend_loc=None,
         reference=None, reference_label=None, markers=True, markevery=None,
         colors=None, color_map=None):
    if not series:
        raise ValueError("series must contain at least one named series")
    if xlabel is None:
        xlabel = ctx.L("rank")
    if ylabel is None:
        ylabel = ctx.L("value")
    handles = []
    all_x = []
    ctx_obj = globals().get("ctx")
    palette = list(((ctx_obj.tokens.get("palette") or {}).get("series")
                    if ctx_obj is not None else None) or STYLE["series_colors"])
    if colors:
        palette = list(colors)
    mapped = dict(color_map or {})
    for idx, (label, spec) in enumerate(series.items()):
        x = np.asarray(spec["x"], float).ravel()
        y = np.asarray(spec["y"], float).ravel()
        if x.size != y.size or x.size < 2:
            raise ValueError(f"series {label!r} needs matching x/y with >=2 points")
        style = _series_style(idx, palette)
        if mapped.get(str(label)):
            style["color"] = studio._geom_color(ctx, mapped[str(label)], style["color"])
        style.update({key: spec[key] for key in ("color", "marker", "linestyle")
                      if spec.get(key)})
        # A marker every point turns a 40+ point curve into beads; keep colour/
        # linestyle separation and auto-thin markers unless markevery is explicit.
        marker = style["marker"] if markers and x.size <= 200 else None
        effective_markevery = (
            markevery if markevery is not None
            else (max(1, int(x.size // 8)) if marker is not None and x.size > 18 else None)
        )
        line, = ax.plot(x, y, color=style["color"], marker=marker,
                        markevery=effective_markevery,
                        linestyle=style["linestyle"],
                        linewidth=min(float(STYLE["line_width"]), 1.45),
                        markersize=min(float(STYLE["marker_size"]), 4.4),
                        label=label,
                        markerfacecolor=style["color"],
                        markeredgecolor="white", markeredgewidth=0.45,
                        zorder=3 + 0.1 * idx)
        handles.append(line)
        all_x.append(x)

    all_x = np.unique(np.concatenate(all_x))
    # Keep endpoint markers inside the frame; a fixed 0.15 is invisible on a
    # mesh axis whose span is hundreds of nodes.
    pad = 0.03 * (float(all_x.max()) - float(all_x.min()) or 1.0)
    ax.set_xlim(float(all_x.min()) - pad, float(all_x.max()) + pad)
    if all_x.size <= 8 and np.allclose(all_x, np.round(all_x)):
        ax.set_xticks(all_x, [f"{v:g}" for v in all_x])
    ax.set_xlabel(xlabel, labelpad=7)
    ax.set_ylabel(ylabel, labelpad=6)
    if reference is not None:
        ax.axhline(float(reference), color=STYLE["reference_color"],
                   linestyle=(0, (4.5, 2.5)), linewidth=1.0, zorder=2)
        if reference_label:
            ax.text(0.995, float(reference), str(reference_label),
                    transform=ax.get_yaxis_transform(), ha="right", va="bottom",
                    fontsize=7, color=STYLE["reference_color"], zorder=2)
    if legend:
        loc = legend_loc or "lower left"
        if "upper" in loc:
            anchor = (0.995, 0.985)
        elif "center" in loc:
            anchor = (0.995, 0.5)
        else:
            anchor = (0.005, 0.01)
        ax.legend(handles=handles, loc=loc,
                  bbox_to_anchor=anchor, ncol=2,
                  handlelength=2.1, handletextpad=0.6,
                  columnspacing=1.6, labelspacing=0.45,
                  borderaxespad=0.2)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine_color"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])
    ax.tick_params(direction="out", length=3.0, width=0.8,
                   colors=STYLE["spine_color"], pad=3)
    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=0.6)
    ax.set_axisbelow(True)
    return ax


def demo_data():
    # 示例：线性核 / 径向核 / 多项式核 / 随机森林 / 决策树 / 梯度提升
    return {
        "模型 1": {"x": [1, 2, 3], "y": [1.00, 1.00, 0.50]},
        "模型 2": {"x": [1, 2, 3], "y": [0.88, 0.88, 0.76]},
        "模型 3": {"x": [1, 2, 3], "y": [1.00, 0.93, 0.55]},
        "模型 4": {"x": [1, 2, 3], "y": [1.00, 0.69, 0.65]},
        "模型 5": {"x": [1, 2, 3], "y": [0.99, 0.78, 0.52]},
        "模型 6": {"x": [1, 2, 3], "y": [0.99, 0.80, 0.33]},
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.105, 0.155, 0.87, 0.80])
    draw(ax, demo_data(), xlabel="名次（1 为最优）", ylabel="入选频率 π")
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
