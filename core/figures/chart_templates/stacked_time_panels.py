# -*- coding: utf-8 -*-
"""多面板时序总装图：2–3 个共享 x 的时序面板，每面板可含多条序列。"""
from __future__ import annotations

import datetime as dt
import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 9.5
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["legend.fontsize"] = 8.5
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["svg.fonttype"] = "none"

STYLE = {
    "figsize": (7.2, 4.8),
    "left": 0.11,
    "right": 0.04,
    "bottom": 0.11,
    "top": 0.95,
    "gap": 0.06,
}

SPINE_COLOR = "#334155"


def date_numbers(values, fmt: str | None = None):
    """Convert date strings/dates/ordinals to matplotlib date numbers."""
    out = []
    for value in values:
        if isinstance(value, dt.datetime):
            parsed = value
        elif isinstance(value, dt.date):
            parsed = dt.datetime.combine(value, dt.time())
        elif isinstance(value, str):
            text = value.strip()
            parsed = (dt.datetime.strptime(text, fmt) if fmt
                      else dt.datetime.fromisoformat(text))
        else:
            parsed = dt.datetime.fromtimestamp(float(value))
        out.append(mdates.date2num(parsed))
    return np.asarray(out, float)


def format_date_axis(ax, *, fmt: str = "%m-%d", rotation: float = 0.0):
    """Use date ticks on an axis whose x values are date numbers."""
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
    if rotation:
        for label in ax.get_xticklabels():
            label.set_rotation(rotation)
            label.set_ha("right")
    return ax


def clean_axes(ax, grid: str | None = "y") -> None:
    """Apply publication styling to a 2D axis."""
    ax.set_facecolor("#FFFFFF")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE_COLOR, width=0.8, length=3.0)
    if grid in (None, False, "none", "off"):
        ax.grid(False)
    else:
        axis = "both" if grid == "both" else grid
        ax.grid(True, axis=axis, color="#CBD5E1", linewidth=0.6,
                linestyle="-", alpha=0.7, zorder=0)
        ax.set_axisbelow(True)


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


def _resolve_color(spec, index):
    if isinstance(spec, str) and spec.startswith("#"):
        return spec
    return PALETTE[index % len(PALETTE)]


def _draw_series(ax, x, panel, series, index):
    color = _resolve_color(series.get("color", panel.get("color")), index)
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
                   color=_resolve_color(span.get("color"), 0),
                   alpha=float(span.get("alpha", 0.20)), linewidth=0, zorder=1)
    for span in panel.get("vspan") or []:
        ax.axvspan(float(span["x0"]), float(span["x1"]),
                   color=_resolve_color(span.get("color"), 0),
                   alpha=float(span.get("alpha", 0.18)), linewidth=0, zorder=1)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("多面板时序总装图需要 panels 列表")
    date_axis = bool(options.get("date_axis", False))
    if date_axis:
        x = date_numbers(options["x"], options.get("date_fmt"))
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
                       color="#94A3B8", lw=0.8, ls="--", zorder=2)
        if panel.get("ylim") is not None:
            ax.set_ylim(*[float(v) for v in panel["ylim"]])
        if panel.get("ylabel"):
            ax.set_ylabel(str(panel["ylabel"]))
        if panel.get("tag"):
            ax.text(0.015, 0.97, str(panel["tag"]), transform=ax.transAxes,
                    ha="left", va="top",
                    fontsize=mpl.rcParams["font.size"] * 0.86,
                    fontweight="bold", color="#1E293B")
        handles, labels = ax.get_legend_handles_labels()
        if handles and panel.get("legend", True):
            ax.legend(handles, labels,
                      loc=panel.get("legend_loc", "upper right"),
                      frameon=False, handlelength=1.2,
                      ncol=int(panel.get("legend_ncol", 1)))
        grid = panel.get("grid", "y")
        clean_axes(ax, grid=None if grid in (False, "none", "off") else grid)
        if index < n - 1:
            ax.tick_params(axis="x", labelbottom=False)
        else:
            ax.set_xlabel(options.get("xlabel") or "时刻 / h")
        axes.append(ax)
    if options.get("xlim") is not None:
        xlim = options["xlim"]
        if date_axis and any(isinstance(v, str) for v in xlim):
            xlim = date_numbers(xlim, options.get("date_fmt"))
    else:
        xlim = [float(x.min()), float(x.max())]
    for ax in axes:
        ax.set_xlim(*[float(v) for v in xlim])
    if date_axis:
        format_date_axis(
            axes[-1], fmt=str(options.get("date_format", "%m-%d")),
            rotation=float(options.get("date_rotate", 0.0)))
    return axes


def demo_data():
    rng = np.random.default_rng(42)
    t = np.linspace(0.0, 24.0, 241)
    price = np.full_like(t, 0.42)
    price[(t >= 7) & (t < 11)] = 0.92
    price[(t >= 11) & (t < 12)] = 0.48
    price[(t >= 17) & (t < 21)] = 1.05
    price[(t >= 21) & (t < 22)] = 0.52
    load = 3600 + 900 * np.sin((t - 6.0) / 24.0 * 2 * np.pi) ** 2
    load = load + rng.normal(0.0, 25.0, size=t.size)
    pv = np.clip(5200 * np.sin((t - 6.0) / 12.0 * np.pi), 0.0, None)
    net = load - pv
    soc = 52 + 30 * np.sin((t - 3.0) / 24.0 * 2 * np.pi)
    return {
        "x": t.tolist(),
        "panels": [
            {"tag": "(a)", "y": price.tolist(), "label": "电价",
             "ylabel": "电价 / (元/kWh)",
             "color": PALETTE[0], "step": True},
            {"tag": "(b)", "ylabel": "功率 / kW",
             "series": [
                 {"y": load.tolist(), "label": "负荷",
                  "color": PALETTE[0], "ls": "-"},
                 {"y": pv.tolist(), "label": "光伏",
                  "color": PALETTE[1], "ls": "--"},
                 {"y": net.tolist(), "label": "净负荷",
                  "color": PALETTE[2], "ls": ":"},
             ], "legend_ncol": 3, "legend_loc": "upper right",
             "ylim": [-1000.0, 6200.0]},
            {"tag": "(c)", "y": soc.tolist(), "label": "储能",
             "ylabel": "储能 / kWh",
             "color": PALETTE[3], "hline": 50.0},
        ],
        "xlabel": "时刻 / h",
    }


def main() -> None:
    cid = "stacked_time_panels"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
