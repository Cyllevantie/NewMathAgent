# -*- coding: utf-8 -*-
"""注释折线图：两条趋势折线同屏对比，用参考虚线、区间色带和转折点标注关键信息。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 10.0
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["legend.frameon"] = False

STYLE = {
    "figsize": (6.6, 4.3),
    "axes_rect": [0.115, 0.160, 0.805, 0.765],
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
            raise ValueError(
                f"序列 {spec.get('label', '')!r} 的 x/y 必须等长且不少于 2 个点"
            )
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


def draw(ax, data, *, xlabel=None, ylabel=None, legend=True):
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
        ax.yaxis.set_major_formatter(FormatStrFormatter("%.7f"))

    # 区间色带
    for band in data.get("bands") or []:
        x0, x1 = sorted((float(band["x0"]), float(band["x1"])))
        ax.axvspan(
            x0,
            x1,
            facecolor=band.get("color") or STYLE["accent"],
            edgecolor="none",
            alpha=STYLE["band_alpha"],
            zorder=1,
        )
        if band.get("label"):
            ax.text(
                0.5 * (x0 + x1),
                0.985,
                str(band["label"]),
                transform=ax.get_xaxis_transform(),
                ha="center",
                va="top",
                fontsize=8.5,
                color=STYLE["band_label_color"],
                zorder=5,
            )

    ax.grid(axis="y", color=STYLE["grid_color"], linewidth=STYLE["grid_width"])
    ax.set_axisbelow(True)

    # 参考水平线
    if reference is not None:
        y_ref = float(reference["y"])
        ax.axhline(
            y_ref,
            color=reference.get("color", STYLE["reference_color"]),
            linewidth=STYLE["reference_width"],
            dashes=STYLE["reference_dashes"],
            zorder=2,
        )
        if reference.get("label"):
            ax.annotate(
                str(reference["label"]),
                xy=(1.0, y_ref),
                xycoords=("axes fraction", "data"),
                xytext=(-2.0, 3.0),
                textcoords="offset points",
                ha="right",
                va="bottom",
                fontsize=8.5,
                color=STYLE["muted_text"],
                zorder=4,
            )

    # 折线序列
    handles = []
    for idx, spec in enumerate(series):
        x = np.asarray(spec["x"], float).ravel()
        y = np.asarray(spec["y"], float).ravel()
        order = np.argsort(x, kind="stable")
        x, y = x[order], y[order]
        color = spec.get("color") or PALETTE[idx % len(PALETTE)]
        (line,) = ax.plot(
            x,
            y,
            color=color,
            linewidth=STYLE["line_width"],
            solid_capstyle="round",
            label=str(spec.get("label", "")),
            zorder=3 + 0.1 * idx,
        )
        handles.append(line)

    # 转折点标记
    y_bottom = ax.get_ylim()[0]
    for marker in data.get("markers") or []:
        mx = float(marker["x"])
        my = float(marker["y"])
        ax.plot(
            [mx, mx],
            [y_bottom, my],
            color=STYLE["accent"],
            linewidth=STYLE["marker_line_width"],
            dashes=STYLE["marker_dashes"],
            zorder=4,
        )
        ax.plot(
            [mx],
            [my],
            marker="o",
            linestyle="none",
            markersize=STYLE["marker_size"],
            markerfacecolor="white",
            markeredgecolor=STYLE["accent"],
            markeredgewidth=STYLE["marker_edge_width"],
            zorder=6,
        )
        if marker.get("label"):
            ax.annotate(
                str(marker["label"]),
                xy=(mx, my),
                xytext=(0.0, 11.0),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=STYLE["marker_label_pt"],
                color=STYLE["ink"],
                fontweight="bold",
                zorder=7,
            )

    # 注释框
    for note in data.get("annotations") or []:
        ax.text(
            float(note["x"]),
            float(note["y"]),
            str(note["text"]),
            ha="center",
            va="center",
            fontsize=STYLE["annotation_pt"],
            color=STYLE["ink"],
            linespacing=1.35,
            zorder=7,
            bbox={
                "boxstyle": f"round,pad={STYLE['note_pad']}",
                "facecolor": "white",
                "edgecolor": STYLE["note_edge"],
                "linewidth": 0.6,
                "alpha": 0.95,
            },
        )

    ax.set_xlabel(xlabel or data.get("xlabel", "序号"), labelpad=7)
    ax.set_ylabel(ylabel or data.get("ylabel", "得分"), labelpad=7)

    categories = data.get("categories")
    if categories:
        positions = data.get("category_positions")
        if positions is None:
            positions = sorted({float(v) for spec in series for v in spec["x"]})
        if len(positions) != len(categories):
            raise ValueError("categories 与 x 位置数量不一致")
        rotate = float(data.get("rotate", 0))
        ax.set_xticks(
            [float(v) for v in positions],
            [str(v) for v in categories],
            rotation=rotate,
            ha="right" if rotate else "center",
        )
    else:
        ax.xaxis.set_major_locator(MaxNLocator(nbins=7, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))

    ax.tick_params(
        axis="both", direction="out", length=3.2, width=0.8, colors=STYLE["ink"], pad=3
    )
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#334155")
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    if legend and handles:
        loc = str(data.get("legend_loc") or "lower right")
        anchor = (0.995, 0.985) if "upper" in loc else (0.995, 0.015)
        ax.legend(
            handles=handles,
            loc=loc,
            bbox_to_anchor=anchor,
            frameon=False,
            fontsize=9.0,
            handlelength=2.0,
            handletextpad=0.55,
            labelspacing=0.35,
            borderaxespad=0.0,
        )
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    n = 30
    x = np.arange(1, n + 1, dtype=float)

    # 序列 1：前期快速增长，随后趋于饱和
    y1 = np.empty(n)
    y1[0] = 3.0
    for i in range(1, n):
        if i < 12:
            y1[i] = y1[i - 1] + 4.0 + rng.normal(0.0, 0.35)
        else:
            y1[i] = y1[i - 1] + 1.0 + rng.normal(0.0, 0.30)
    y1 = np.maximum.accumulate(y1)

    # 序列 2：稳定线性增长
    y2 = 2.0 + 2.5 * (x - 1) + rng.normal(0.0, 0.45, size=n)
    y2 = np.maximum.accumulate(y2)

    return {
        "series": [
            {"label": "序列 1", "x": x.tolist(), "y": np.round(y1, 2).tolist()},
            {"label": "序列 2", "x": x.tolist(), "y": np.round(y2, 2).tolist()},
        ],
        "reference": {"y": 40.0, "label": "参考值"},
        "bands": [{"x0": 5.0, "x1": 9.0}],
        "markers": [{"x": 12.0, "y": float(np.round(y1[11], 2)), "label": "转折点"}],
        "annotations": [{"x": 7.0, "y": 64.0, "text": "关键区间\n快速增长"}],
        "xlabel": "序号",
        "ylabel": "得分",
    }


def main():
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_facecolor("#FFFFFF")
    draw(ax, demo_data())

    cid = "annotated_line"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
