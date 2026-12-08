# -*- coding: utf-8 -*-
"""注释折线图：两条趋势折线同屏对比，用参考虚线、区间色带和转折点标注关键信息。"""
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
from matplotlib.ticker import MaxNLocator

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D95"
NAME = "注释折线图"
STYLE = {
    "figsize": (6.6, 4.3),
    "axes_rect": [0.115, 0.160, 0.805, 0.765],
    "series_colors": ["#2F5F8F", "#2F8F8A"],
    "accent": "#C0504D",
    "reference_color": "#94A3B8",
    "grid_color": "#E2E8F0",
    "ink": "#1F2937",
    "muted_text": "#64748B",
    "line_width": 1.8,
    "reference_width": 1.0,
    "reference_dashes": (4.2, 2.8),
    "band_alpha": 0.11,
    "band_label_color": "#7A3B38",
    "grid_width": 0.55,
    "spine_width": 0.8,
    "marker_size": 8.4,
    "marker_edge_width": 1.4,
    "marker_line_width": 0.9,
    "marker_dashes": (3.2, 2.6),
    "marker_label_pt": 8.5,
    "annotation_pt": 8.2,
    "note_edge": "#94A3B8",
    "note_pad": 0.34,
}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "legend.frameon": False,
    })


def _limits(data):
    """收集所有元素的范围，供 8% 留白使用。"""
    xs, ys = [], []
    series = data.get("series") or []
    if not series:
        raise ValueError("series 至少要有 1 条")
    for spec in series:
        x = np.asarray(spec["x"], float).ravel()
        y = np.asarray(spec["y"], float).ravel()
        if x.size != y.size or x.size < 2:
            raise ValueError(f"序列 {spec.get('label', '')!r} 的 x/y 必须等长且不少于 2 个点")
        if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
            raise ValueError(f"序列 {spec.get('label', '')!r} 含非有限数值")
        xs.append(x)
        ys.append(y)
    reference = data.get("reference")
    if reference is not None and reference.get("y") is not None:
        ys.append(np.asarray([float(reference["y"])]))
    for band in data.get("bands") or []:
        xs.append(np.asarray([float(band["x0"]), float(band["x1"])]))
    for marker in data.get("markers") or []:
        xs.append(np.asarray([float(marker["x"])]))
        ys.append(np.asarray([float(marker["y"])]))
    for note in data.get("annotations") or []:
        xs.append(np.asarray([float(note["x"])]))
        ys.append(np.asarray([float(note["y"])]))
    x_lo = float(np.min(np.concatenate(xs)))
    x_hi = float(np.max(np.concatenate(xs)))
    y_lo = float(np.min(np.concatenate(ys)))
    y_hi = float(np.max(np.concatenate(ys)))
    return x_lo, x_hi, y_lo, y_hi


def draw(ax, data, *, xlabel=None, ylabel=None, legend=True,
         colors=None, color_map=None):
    series = data.get("series") or []
    legend = bool(data.get("legend", legend))
    reference = data.get("reference")
    x_lo, x_hi, y_lo, y_hi = _limits(data)
    pad_x = 0.08 * ((x_hi - x_lo) or 1.0)
    pad_y = 0.08 * ((y_hi - y_lo) or 1.0)
    ax.set_xlim(x_lo - pad_x, x_hi + pad_x)
    ax.set_ylim(y_lo - pad_y, y_hi + pad_y)
    if data.get("xlim") is not None:
        ax.set_xlim(*[float(v) for v in data["xlim"]])
    if data.get("ylim") is not None:
        ax.set_ylim(*[float(v) for v in data["ylim"]])
        # A tight window around 0.15 would otherwise print "1e-6+1.5e-1".
        ax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%.7f"))

    for band in data.get("bands") or []:
        x0, x1 = sorted((float(band["x0"]), float(band["x1"])))
        ax.axvspan(x0, x1, facecolor=band.get("color") or STYLE["accent"],
                   edgecolor="none", alpha=STYLE["band_alpha"], zorder=1)
        if band.get("label"):
            ax.text(0.5 * (x0 + x1), 0.985, str(band["label"]),
                    transform=ax.get_xaxis_transform(), ha="center", va="top",
                    fontsize=8, color=STYLE["band_label_color"], zorder=5)

    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)

    if reference is not None:
        y_ref = float(reference["y"])
        ax.axhline(y_ref, color=reference.get("color", STYLE["reference_color"]),
                   linewidth=STYLE["reference_width"],
                   dashes=STYLE["reference_dashes"], zorder=2)
        if reference.get("label"):
            ax.annotate(str(reference["label"]), xy=(1.0, y_ref),
                        xycoords=("axes fraction", "data"),
                        xytext=(-2.0, 3.0), textcoords="offset points",
                        ha="right", va="bottom", fontsize=8,
                        color=STYLE["muted_text"], zorder=4)

    handles = []
    for idx, spec in enumerate(series):
        x = np.asarray(spec["x"], float).ravel()
        y = np.asarray(spec["y"], float).ravel()
        order = np.argsort(x, kind="stable")
        x, y = x[order], y[order]
        color = (spec.get("color")
                 or (color_map or {}).get(str(spec.get("label")))
                 or ((colors or STYLE["series_colors"])[
                     idx % len(colors or STYLE["series_colors"])]))
        color = studio._geom_color(ctx, color, STYLE["series_colors"][
            idx % len(STYLE["series_colors"])])
        line, = ax.plot(x, y, color=color, linewidth=STYLE["line_width"],
                        solid_capstyle="round", label=str(spec.get("label", "")),
                        zorder=3 + 0.1 * idx)
        handles.append(line)

    y_bottom = ax.get_ylim()[0]
    for marker in data.get("markers") or []:
        mx = float(marker["x"])
        my = float(marker["y"])
        ax.plot([mx, mx], [y_bottom, my], color=STYLE["accent"],
                linewidth=STYLE["marker_line_width"],
                dashes=STYLE["marker_dashes"], zorder=4)
        ax.plot([mx], [my], marker="o", linestyle="none",
                markersize=STYLE["marker_size"], markerfacecolor="white",
                markeredgecolor=STYLE["accent"],
                markeredgewidth=STYLE["marker_edge_width"], zorder=6)
        if marker.get("label"):
            ax.annotate(str(marker["label"]), xy=(mx, my),
                        xytext=(0.0, 11.0), textcoords="offset points",
                        ha="center", va="bottom",
                        fontsize=STYLE["marker_label_pt"], color=STYLE["ink"],
                        fontweight="bold", zorder=7)

    for note in data.get("annotations") or []:
        ax.text(float(note["x"]), float(note["y"]), str(note["text"]),
                ha="center", va="center", fontsize=STYLE["annotation_pt"],
                color=STYLE["ink"], linespacing=1.35, zorder=7,
                bbox={"boxstyle": f"round,pad={STYLE['note_pad']}",
                      "facecolor": "white", "edgecolor": STYLE["note_edge"],
                      "linewidth": 0.6, "alpha": 0.95})

    ax.set_xlabel(xlabel or data.get("xlabel", ctx.L("index")), labelpad=7)
    ax.set_ylabel(ylabel or data.get("ylabel", ctx.L("score")), labelpad=7)
    categories = data.get("categories")
    if categories:
        positions = data.get("category_positions")
        if positions is None:
            positions = sorted({float(v) for spec in series
                                for v in spec["x"]})
        if len(positions) != len(categories):
            raise ValueError("categories 与 x 位置数量不一致")
        rotate = float(data.get("rotate", 0))
        ax.set_xticks([float(v) for v in positions],
                      [str(v) for v in categories], rotation=rotate,
                      ha="right" if rotate else "center")
    else:
        ax.xaxis.set_major_locator(
            MaxNLocator(nbins=7, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.tick_params(axis="both", direction="out", length=3.2, width=0.8,
                   colors=STYLE["ink"], pad=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    if legend and handles:
        loc = str(data.get("legend_loc") or "lower right")
        anchor = (0.995, 0.985) if "upper" in loc else (0.995, 0.015)
        ax.legend(handles=handles, loc=loc, bbox_to_anchor=anchor, frameon=False,
                  fontsize=8, handlelength=2.0, handletextpad=0.55,
                  labelspacing=0.35, borderaxespad=0.0)
    return ax


def demo_data():
    return {
        # 示例：选手 1 / 选手 2（两条累计线）
        "series": [
            {"label": "序列 1",
             "x": list(range(1, 31)),
             "y": [3.0, 7.0, 11.0, 15.0, 19.0, 23.0, 27.0, 31.0, 35.0,
                   38.0, 41.0, 43.5, 45.5, 47.0, 48.0, 49.0, 50.0, 51.0,
                   52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0,
                   61.0, 62.0, 63.0]},
            {"label": "序列 2",
             "x": list(range(1, 31)),
             "y": [2.0, 4.0, 6.5, 9.0, 11.5, 14.0, 16.5, 19.0, 21.5,
                   24.0, 26.5, 29.0, 31.5, 34.0, 36.5, 39.0, 41.5, 44.0,
                   46.5, 49.0, 51.5, 54.0, 56.5, 59.0, 61.5, 64.0, 66.5,
                   69.0, 71.5, 74.0]},
        ],
        "reference": {"y": 40.0, "label": "参考值"},
        "bands": [
            # 示例：关键区间可换成发力期 / 高负荷时段
            {"x0": 5.0, "x1": 9.0},
        ],
        # 示例：转折点可换成换人时刻 / 策略切换点
        "markers": [{"x": 12.0, "y": 43.5, "label": "转折点"}],
        # 示例：注释框可写阶段结论或事件说明
        "annotations": [{"x": 7.0, "y": 64.0, "text": "关键区间\n快速增长"}],
        # 示例：时刻 / 局数 / 回合
        "xlabel": "序号",
        # 示例：累计得分 / 累计里程
        "ylabel": "得分",
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
