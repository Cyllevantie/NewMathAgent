# -*- coding: utf-8 -*-
"""多面板时序总装图：2–3 个共享 x 的时序面板，每面板可含多条序列。"""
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

INDEX = "D134"
NAME = "多面板时序总装图"
STYLE = {"figsize": (7.2, 4.8), "left": 0.11, "right": 0.04,
         "bottom": 0.11, "top": 0.95, "gap": 0.06}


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


def _series_list(panel):
    if panel.get("series"):
        return list(panel["series"])
    if "y" in panel:
        return [{
            "y": panel["y"],
            "label": panel.get("label"),
            "color": panel.get("color"),
            "ls": panel.get("ls", "-"),
            "lw": panel.get("lw", 1.4),
            "marker": panel.get("marker"),
            "ms": panel.get("ms"),
            "step": panel.get("step", False),
            "fill": panel.get("fill", False),
            "fill_base": panel.get("fill_base", 0.0),
        }]
    raise ValueError("每个面板需要 series 列表或单条 y")


def _draw_series(ax, x, panel, series, index):
    palette = studio._series(ctx)
    color = studio._geom_color(
        ctx, series.get("color", panel.get("color")),
        palette[index % len(palette)])
    drawstyle = ("steps-post" if series.get("step")
                 else series.get("drawstyle", "default"))
    ms_value = series.get("ms")
    ax.plot(x, np.asarray(series["y"], float), color=color,
            lw=float(series.get("lw", panel.get("lw", 1.4))),
            ls=series.get("ls", "-"), marker=series.get("marker"),
            ms=float(3.5 if ms_value is None else ms_value),
            drawstyle=drawstyle, label=series.get("label"), zorder=3)
    if series.get("fill"):
        ax.fill_between(
            x, float(series.get("fill_base", 0.0)),
            np.asarray(series["y"], float), color=color,
            alpha=float(series.get("alpha", 0.16)), linewidth=0, zorder=2,
            step="post" if series.get("step") else None)


def _draw_spans(ax, panel):
    for span in panel.get("hspan") or []:
        ax.axhspan(float(span["y0"]), float(span["y1"]),
                   color=studio._geom_color(ctx, span.get("color"), "#DBEAFE"),
                   alpha=float(span.get("alpha", 0.20)), linewidth=0, zorder=1)
    for span in panel.get("vspan") or []:
        ax.axvspan(float(span["x0"]), float(span["x1"]),
                   color=studio._geom_color(ctx, span.get("color"), "#DBEAFE"),
                   alpha=float(span.get("alpha", 0.18)), linewidth=0, zorder=1)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("多面板时序总装图需要 panels 列表")
    date_axis = bool(options.get("date_axis", False))
    if date_axis:
        x = studio.date_numbers(options["x"], options.get("date_fmt"))
    else:
        x = np.asarray(options["x"], float)
    n = len(panels)
    height = (STYLE["top"] - STYLE["bottom"]
              - STYLE["gap"] * (n - 1)) / n
    axes = []
    for index, panel in enumerate(panels):
        y = STYLE["top"] - (index + 1) * height - index * STYLE["gap"]
        ax = fig.add_axes([STYLE["left"], y,
                           1 - STYLE["left"] - STYLE["right"], height])
        _draw_spans(ax, panel)
        for s_index, series in enumerate(_series_list(panel)):
            values = np.asarray(series["y"], float)
            if values.size != x.size:
                raise ValueError("每条序列的 y 必须与 x 等长")
            _draw_series(ax, x, panel, series, s_index)
        if panel.get("hline") is not None:
            ax.axhline(float(panel["hline"]),
                       color=studio._semantic(ctx, "muted"),
                       lw=0.8, ls="--", zorder=2)
        if panel.get("ylim") is not None:
            ax.set_ylim(*[float(v) for v in panel["ylim"]])
        if panel.get("ylabel"):
            ax.set_ylabel(str(panel["ylabel"]))
        if panel.get("tag"):
            ax.text(0.015, 0.97, str(panel["tag"]), transform=ax.transAxes,
                    ha="left", va="top",
                    fontsize=mpl.rcParams["font.size"] * 0.86)
        handles, labels = ax.get_legend_handles_labels()
        if handles and panel.get("legend", True):
            ax.legend(handles, labels,
                      loc=panel.get("legend_loc", "upper right"),
                      frameon=False, handlelength=1.2,
                      ncol=int(panel.get("legend_ncol", 1)))
        grid = panel.get("grid", "y")
        studio.clean(ax, grid=None if grid in (False, "none", "off") else grid)
        if index < n - 1:
            ax.tick_params(axis="x", labelbottom=False)
        else:
            ax.set_xlabel(options.get("xlabel") or ctx.L("time_h", "时间 / h"))
        axes.append(ax)
    if options.get("xlim") is not None:
        xlim = options["xlim"]
        if date_axis and any(isinstance(v, str) for v in xlim):
            xlim = studio.date_numbers(xlim, options.get("date_fmt"))
    else:
        xlim = [float(x.min()), float(x.max())]
    for ax in axes:
        ax.set_xlim(*[float(v) for v in xlim])
    if date_axis:
        studio.format_date_axis(
            axes[-1], fmt=str(options.get("date_format", "%m-%d")),
            rotation=float(options.get("date_rotate", 0.0)))
    return axes


def demo_data():
    t = np.linspace(0.0, 24.0, 241)
    price = np.full_like(t, 0.42)
    price[(t >= 7) & (t < 11)] = 0.92
    price[(t >= 11) & (t < 12)] = 0.48
    price[(t >= 17) & (t < 21)] = 1.05
    price[(t >= 21) & (t < 22)] = 0.52
    load = 3600 + 900 * np.sin((t - 6.0) / 24.0 * 2 * np.pi) ** 2
    pv = np.clip(5200 * np.sin((t - 6.0) / 12.0 * np.pi), 0.0, None)
    net = load - pv
    soc = 52 + 30 * np.sin((t - 3.0) / 24.0 * 2 * np.pi)
    return {
        "x": t.tolist(),
        "panels": [
            {"tag": "(a)", "y": price.tolist(), "label": ctx.L("price", "电价"),
             "ylabel": ctx.L("price_axis", "电价 / (元/kWh)"),
             "color": "blue", "step": True},
            {"tag": "(b)", "ylabel": ctx.L("power_axis", "功率 / kW"),
             "series": [
                 {"y": load.tolist(), "label": ctx.L("load", "负荷"),
                  "color": "blue", "ls": "-"},
                 {"y": pv.tolist(), "label": ctx.L("pv", "光伏"),
                  "color": "orange", "ls": "--"},
                 {"y": net.tolist(), "label": ctx.L("net_load", "净负荷"),
                  "color": "slate", "ls": ":"},
             ], "legend_ncol": 3, "legend_loc": "upper right",
             "ylim": [-1000.0, 6200.0]},
            {"tag": "(c)", "y": soc.tolist(), "label": ctx.L("storage", "储能"),
             "ylabel": ctx.L("soc_axis", "储能 / kWh"),
             "color": "teal", "hline": 50.0},
        ],
        "xlabel": ctx.L("time_h", "时刻 / h"),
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
