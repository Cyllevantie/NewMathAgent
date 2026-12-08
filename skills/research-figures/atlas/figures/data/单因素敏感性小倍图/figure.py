# -*- coding: utf-8 -*-
"""单因素敏感性小倍图：1×N 个独立 x 的单因素曲线，带误差棒与零线。"""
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

INDEX = "D139"
NAME = "单因素敏感性小倍图"
STYLE = {"figsize": (7.4, 3.2), "left": 0.07, "right": 0.03,
         "bottom": 0.24, "top": 0.88, "gap": 0.10}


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
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("单因素敏感性小倍图需要 panels 列表")
    count = len(panels)
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap"] * (count - 1)) / count
    palette = studio._series(ctx)
    # One hue per factor is intentional, but keep it to blue/amber/slate.
    panel_colors = list(options.get("colors") or
                        [palette[0], palette[3], "#64748B"])
    color_map = dict(options.get("color_map") or {})
    axes = []
    for index, panel in enumerate(panels):
        ax = fig.add_axes([STYLE["left"] + index * (width + STYLE["gap"]),
                           STYLE["bottom"], width,
                           STYLE["top"] - STYLE["bottom"]])
        series_list = panel.get("series")
        if not series_list:
            series_list = [{
                "x": panel.get("x"), "y": panel.get("y"),
                "yerr": panel.get("yerr"),
                "color": panel.get("color"),
                "marker": panel.get("marker", "o"),
                "ms": panel.get("ms", 3.4),
                "highlight": True,
            }]
        accent = studio._geom_color(
            ctx, (panel.get("color")
                  or color_map.get(str(panel.get("title") or ""))
                  or (options.get("color") if index == 0 else None)),
            panel_colors[index % len(panel_colors)])
        for series in series_list:
            x = np.asarray(series.get("x", panel.get("x")), float)
            y = np.asarray(series["y"], float)
            if x.size != y.size:
                raise ValueError("series 的 x 与 y 必须等长")
            highlight = bool(series.get("highlight", len(series_list) == 1))
            if series.get("color") is not None:
                color = studio._geom_color(
                    ctx, series["color"], panel_colors[index % len(panel_colors)])
            elif highlight:
                color = accent
            else:
                color = studio._semantic(ctx, "muted")
            ms_value = series.get("ms")
            ax.plot(x, y, color=color,
                    lw=float(series.get("lw", 1.6 if highlight else 0.8)),
                    alpha=float(series.get("alpha", 1.0 if highlight else 0.35)),
                    marker=series.get("marker", "o" if highlight else None),
                    ms=float(3.4 if ms_value is None else ms_value),
                    label=series.get("label"),
                    zorder=float(series.get("zorder", 4 if highlight else 2)))
            yerr = series.get("yerr")
            if yerr is None and len(series_list) == 1:
                yerr = panel.get("yerr")
            if yerr is not None:
                ax.errorbar(x, y, yerr=np.asarray(yerr, float), fmt="none",
                            ecolor=color, elinewidth=0.7, capsize=2.2,
                            alpha=float(series.get("alpha", 1.0)), zorder=2)
        handles, labels = ax.get_legend_handles_labels()
        if handles and panel.get("legend", False):
            ax.legend(handles, labels,
                      loc=panel.get("legend_loc", "upper right"),
                      frameon=False, handlelength=1.2,
                      ncol=int(panel.get("legend_ncol", 1)))
        if panel.get("zero", True):
            ax.axhline(0.0, color=studio._semantic(ctx, "muted"),
                       lw=0.8, ls="--", zorder=1)
        for note in panel.get("annotations") or []:
            ax.annotate(str(note.get("text", "")),
                        xy=(float(note["x"]), float(note["y"])),
                        xytext=(0, float(note.get("dy", 7))),
                        textcoords="offset points", ha=note.get("ha", "center"),
                        va="bottom", fontsize=mpl.rcParams["font.size"] * 0.78,
                        color=accent)
        ax.set_xlabel(panel.get("xlabel") or "")
        if index == 0:
            ax.set_ylabel(panel.get("ylabel") or
                          ctx.L("relative_change", "相对变化 / %"))
        else:
            ax.tick_params(axis="y", labelleft=False)
        if panel.get("title"):
            ax.set_title(str(panel["title"]), loc="left", pad=3,
                         fontsize=float(studio._typo(ctx)["panel_title_pt"]) * 0.9)
        studio.clean(ax, grid="y")
        ax.margins(x=0.08)
        axes.append(ax)
    return axes


def demo_data():
    rng = np.random.default_rng(7)
    factors = [
        ("截面比例", [0.30, 0.35, 0.40], [0.0, 0.0, -0.5],
         "截面比例 f"),
        ("基线长度", [60, 80, 100], [0.0, 0.0, 0.2], "基线长度 / m"),
        ("共享阈值", [0.05, 0.10, 0.20], [0.0, 0.0, 0.1], "共享阈值"),
    ]
    panels = []
    for title, xs, means, xlabel in factors:
        series = []
        for _ in range(14):
            offset = rng.uniform(-2.0, 2.0)
            slope = rng.uniform(-0.8, 0.8)
            series.append({"y": [offset + slope * (value - xs[1])
                                 for value in xs]})
        series.append({"y": means, "highlight": True,
                       "label": "布局均值"})
        panels.append({"title": title, "x": xs, "series": series,
                       "xlabel": xlabel})
    return {"panels": panels}


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
