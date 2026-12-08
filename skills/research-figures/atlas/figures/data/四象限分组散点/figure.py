# -*- coding: utf-8 -*-
"""四象限分组散点：阈值线把平面分成四块，组中心与象限名同屏。"""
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

INDEX = "D122"
NAME = "四象限分组散点"
STYLE = {"figsize": (5.8, 4.8), "axes_rect": [0.12, 0.14, 0.82, 0.78]}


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
    x = np.asarray(options["x"], float)
    y = np.asarray(options["y"], float)
    groups = [str(v) for v in options.get("groups") or
              [options.get("group", "")] * x.size]
    if x.size != y.size or len(groups) != x.size:
        raise ValueError("x、y、groups 必须等长")
    point_size = options.get("size")
    if point_size is None:
        # Hundreds of points at the small-sample default merge into a solid
        # cloud; keep the 18 pt² area only for sparse panels.
        point_size = max(3.0, min(18.0, 900.0 / max(int(x.size), 1)))
    point_size = float(point_size)
    names = list(dict.fromkeys(groups))
    colors = studio._series(ctx)
    color_of = {name: colors[i % len(colors)] for i, name in enumerate(names)}
    label_of = options.get("group_labels") or {}
    if options.get("logx"):
        ax.set_xscale("log")
    if options.get("logy"):
        ax.set_yscale("log")
    marker_option = options.get("markers")
    if isinstance(marker_option, dict):
        marker_of = {name: marker_option.get(name, "o") for name in names}
    elif isinstance(marker_option, (list, tuple)):
        marker_of = {name: marker_option[i % len(marker_option)]
                     for i, name in enumerate(names)}
    else:
        marker_of = {name: "o" for name in names}
    for name in names:
        keep = np.array([g == name for g in groups])
        ax.scatter(x[keep], y[keep], s=point_size,
                   marker=marker_of[name],
                   color=color_of[name], alpha=float(options.get("alpha", 0.72)),
                   edgecolor="white", linewidth=0.35,
                   label=str(label_of.get(name, name)), zorder=3)
    x_thr = options.get("x_threshold")
    y_thr = options.get("y_threshold")
    line_kw = {"color": studio._semantic(ctx, "muted"), "lw": 0.9,
               "ls": (0, (4, 3)), "zorder": 2}
    if x_thr is not None:
        ax.axvline(float(x_thr), **line_kw)
    if y_thr is not None:
        ax.axhline(float(y_thr), **line_kw)
    if options.get("identity", False):
        lo = float(min(x.min(), y.min()))
        hi = float(max(x.max(), y.max()))
        ax.plot([lo, hi], [lo, hi],
                color=studio._geom_color(ctx, options.get("identity_color"),
                                         studio._semantic(ctx, "muted")),
                lw=0.9, ls=(0, (4, 3)), zorder=2)
    if options.get("centroids", True):
        for name in names:
            keep = [g == name for g in groups]
            cx = float(np.mean(x[keep]))
            cy = float(np.mean(y[keep]))
            ax.scatter([cx], [cy], s=float(options.get("centroid_size", 80)),
                       marker="X", color=color_of[name], edgecolor="white",
                       linewidth=0.7, zorder=5)
    labels = options.get("quadrant_labels") or {}
    if labels and x_thr is not None and y_thr is not None:
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        px = 0.05 * (x1 - x0)
        py = 0.05 * (y1 - y0)
        spots = {
            "tl": (x0 + px, y1 - py), "tr": (x1 - px, y1 - py),
            "bl": (x0 + px, y0 + py), "br": (x1 - px, y0 + py),
        }
        aligns = {
            "tl": ("left", "top"), "tr": ("right", "top"),
            "bl": ("left", "bottom"), "br": ("right", "bottom"),
        }
        for key, text in labels.items():
            if key not in spots:
                continue
            ha, va = aligns[key]
            ax.text(*spots[key], str(text), ha=ha, va=va,
                    fontsize=mpl.rcParams["font.size"] * 0.85,
                    color=studio._semantic(ctx, "muted"), zorder=4)
    ax.set_xlabel(options.get("xlabel") or "x")
    ax.set_ylabel(options.get("ylabel") or "y")
    studio.clean(ax, grid="both")
    ax.legend(loc=options.get("legend_loc", "upper center"),
              bbox_to_anchor=options.get("legend_anchor", (0.5, 1.12)),
              frameon=False, ncol=int(options.get("legend_ncol", 4)),
              handlelength=1.0, columnspacing=1.2)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    rng = np.random.default_rng(7)
    groups = []
    x = []
    y = []
    for name, mx, my, n in (("cost_low", 0.25, 0.35, 60),
                            ("cost_mid", 0.45, 0.55, 60),
                            ("cost_high", 0.72, 0.78, 45),
                            ("cost_top", 0.88, 0.92, 30)):
        groups.extend([name] * n)
        x.extend(np.clip(rng.normal(mx, 0.10, n), 0.02, 0.98).tolist())
        y.extend(np.clip(rng.normal(my, 0.12, n), 0.02, 0.98).tolist())
    return {
        "x": x, "y": y, "groups": groups,
        "group_labels": {
            "cost_low": ctx.L("low_cost", "低成本"),
            "cost_mid": ctx.L("mid_cost", "中成本"),
            "cost_high": ctx.L("high_cost", "高成本"),
            "cost_top": ctx.L("top_cost", "高成本高效益"),
        },
        "x_threshold": 0.5, "y_threshold": 0.5,
        "xlabel": ctx.L("cost_axis", "成本"),
        "ylabel": ctx.L("benefit_axis", "效益"),
        "quadrant_labels": {
            "tl": ctx.L("quadrant_tl", "低投入高产出"),
            "tr": ctx.L("quadrant_tr", "双高"),
            "bl": ctx.L("quadrant_bl", "双低"),
            "br": ctx.L("quadrant_br", "高投入低产出"),
        },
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
