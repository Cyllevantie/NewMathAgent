# -*- coding: utf-8 -*-
"""上下限轨迹图：一条轨迹 + 上下两条限值线/带。"""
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

INDEX = "D132"
NAME = "上下限轨迹图"
STYLE = {"figsize": (6.2, 3.4), "axes_rect": [0.11, 0.18, 0.82, 0.72]}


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


def _bound(value, x):
    if value is None:
        return None
    arr = np.asarray(value, float)
    if arr.ndim == 0:
        return np.full_like(np.asarray(x, float), float(arr))
    if arr.size != len(x):
        raise ValueError("upper/lower 必须是标量或与 x 等长")
    return arr


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    x = np.asarray(options["x"], float)
    y = np.asarray(options["y"], float)
    if x.size != y.size or x.size < 2:
        raise ValueError("x 与 y 必须等长且至少两个点")
    color = studio._geom_color(ctx, options.get("color"), studio._series(ctx)[0])
    upper = _bound(options.get("upper"), x)
    lower = _bound(options.get("lower"), x)
    if upper is not None and lower is not None and options.get("band", True):
        ax.fill_between(x, lower, upper, color=studio._semantic(ctx, "warn"),
                        alpha=float(options.get("band_alpha", 0.06)),
                        linewidth=0, zorder=1)
    for bound, label, dash in ((upper, options.get("upper_label", "上限"), "--"),
                               (lower, options.get("lower_label", "下限"), "--")):
        if bound is None:
            continue
        ax.plot(x, bound, color=studio._semantic(ctx, "warn"), lw=0.9,
                ls=dash, zorder=2, label=str(label))
    ax.plot(x, y, color=color, lw=float(options.get("lw", 1.5)),
            label=options.get("label"), zorder=3)
    if options.get("markers", True):
        ax.scatter([x[0], x[-1]], [y[0], y[-1]], s=26, color=color,
                   edgecolor="white", linewidth=0.6, zorder=4)
    ax.set_xlim(float(x.min()), float(x.max()))
    ax.set_xlabel(options.get("xlabel") or ctx.L("time_h", "时间 / h"))
    ax.set_ylabel(options.get("ylabel") or ctx.L("state_of_charge", "状态量"))
    studio.clean(ax, grid="y")
    if options.get("legend", True):
        ax.legend(loc=options.get("legend_loc", "upper center"),
                  bbox_to_anchor=options.get("legend_anchor", (0.5, 1.14)),
                  frameon=False, ncol=int(options.get("legend_ncol", 3)),
                  handlelength=1.2, columnspacing=1.2)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    t = np.linspace(0.0, 24.0, 241)
    soc = 52 + 32 * np.sin((t - 3.0) / 24.0 * 2 * np.pi) \
        - 6 * np.sin((t - 3.0) / 24.0 * 4 * np.pi)
    return {
        "x": t.tolist(), "y": soc.tolist(),
        "upper": 90.0, "lower": 10.0,
        "upper_label": ctx.L("upper_limit", "上限"),
        "lower_label": ctx.L("lower_limit", "下限"),
        "label": ctx.L("state_of_charge", "储能状态"),
        "xlabel": ctx.L("time_h", "时间 / h"),
        "ylabel": ctx.L("state_of_charge", "储能状态 / kWh"),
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
