# -*- coding: utf-8 -*-
"""多面板点区间图：2–3 个面板共用一列类别，逐面板画点估计与区间。

Generic chart type; the demo data are synthetic.  Replace ``demo_data`` with a
list of panel dictionaries to draw your own data.
"""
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

from styles.typography import TYPOGRAPHY

INDEX = "D63"
NAME = "多面板点区间图"

STYLE = {
    "figsize": (7.03, 4.61),
    "colors": {
        "ink": "#1F2937",
        "axis": "#475569",
        "grid": "#E2E8F0",
        "estimate": "#1D4ED8",
        "single": "#B45309",
        "reference": "#EF4444",
        "paper": "#FFFFFF",
    },
    "layout": {
        "left": 0.205,
        "width": 0.679,
        "top": 0.835,
        "bottom": 0.149,
        "panel_height": 0.168,
        "panel_gap": 0.091,
    },
    "spine_width": 0.8,
    "tick_width": 0.8,
    "tick_length": 3.6,
    "error_line_width": 0.9,
    "cap_size": 3.0,
    "cap_thickness": 0.9,
    "marker_size": 4.6,
    "single_marker_size": 4.8,
    "single_edge_width": 1.0,
    "reference_width": 1.1,
    "reference_linestyle": (0, (5, 3)),
    "grid_width": 0.55,
    "xlabel_pad": 4.0,
    "note_lift": 0.0165,
    "note_lift_top": 0.025,
    "note_glyph_span": (0.014, 0.045),
    "note_text_x": 0.057,
    "note_marker_size": 3.6,
    "note_cap_size": 4.3,
    "single_note_x": 0.975,
    "y_limits": (-0.7, 3.95),
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["body_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": STYLE["tick_width"],
        "ytick.major.width": STYLE["tick_width"],
        "xtick.major.size": STYLE["tick_length"],
        "ytick.major.size": STYLE["tick_length"],
        "axes.unicode_minus": False,
        "legend.frameon": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _panel_slots(count: int, layout: dict) -> list[float]:
    """从上到下排槽位；槽高固定，整摞在上下边距之间居中。"""
    height = layout["panel_height"]
    gap = layout["panel_gap"]
    stack = count * height + (count - 1) * gap
    top = layout["bottom"] + (layout["top"] - layout["bottom"] + stack) / 2.0
    return [top - height - index * (height + gap) for index in range(count)]


def _read_panel(panel: dict, index: int) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
    try:
        labels = [str(item) for item in panel["labels"]]
        values = np.asarray(panel["values"], float)
        low = np.asarray(panel["low"], float)
        high = np.asarray(panel["high"], float)
    except KeyError as exc:
        raise ValueError(f"panel {index} is missing {exc.args[0]!r}") from None
    size = len(labels)
    if values.shape != (size,) or low.shape != (size,) or high.shape != (size,):
        raise ValueError(f"panel {index}: labels/values/low/high must share one length")
    if not (np.all(np.isfinite(values)) and np.all(np.isfinite(low)) and np.all(np.isfinite(high))):
        raise ValueError(f"panel {index}: values/low/high must be finite")
    if np.any(low > values) or np.any(values > high):
        raise ValueError(f"panel {index}: require low <= values <= high")
    return labels, values, low, high


def _draw_note(ax, text: str, palette: dict, lift: float) -> None:
    """在面板上边框外画一枚「点 + 须」小图例，再写注记文字。"""
    axes_height = ax.get_position().height
    y = 1.0 + lift / axes_height
    x0, x1 = STYLE["note_glyph_span"]
    ax.plot([x0, x1], [y, y], transform=ax.transAxes, color=palette["axis"],
            lw=STYLE["error_line_width"], clip_on=False, zorder=5)
    for x in (x0, x1):
        ax.plot([x], [y], transform=ax.transAxes, marker="|",
                ms=STYLE["note_cap_size"], color=palette["axis"], linestyle="none",
                clip_on=False, zorder=5)
    ax.plot([(x0 + x1) / 2.0], [y], transform=ax.transAxes, marker="o",
            ms=STYLE["note_marker_size"], color=palette["ink"], linestyle="none",
            clip_on=False, zorder=6)
    ax.text(STYLE["note_text_x"], y, text, transform=ax.transAxes,
            ha="left", va="center", color=palette["ink"],
            fontsize=mpl.rcParams["font.size"], clip_on=False)


def draw(fig, panels, *, colors=None):
    """panels: 2–3 个面板字典，自上而下；返回生成的 Axes 列表。"""
    panels = list(panels)
    if not 2 <= len(panels) <= 3:
        raise ValueError("need two or three panels")
    layout = STYLE["layout"]
    palette = dict(STYLE["colors"])
    if colors:
        palette.update(colors)

    axes = []
    for index, (panel, bottom) in enumerate(zip(panels, _panel_slots(len(panels), layout))):
        labels, values, low, high = _read_panel(panel, index)
        ax = fig.add_axes([layout["left"], bottom, layout["width"], layout["panel_height"]])
        axes.append(ax)
        rows = np.arange(len(labels) - 1, -1, -1, dtype=float)

        # 网格只留竖线，读数落在分类行的空隙里，不压数据。
        ax.grid(axis="x", color=palette["grid"], lw=STYLE["grid_width"], zorder=0)
        ax.set_axisbelow(True)

        reference = panel.get("reference")
        if reference is not None:
            ax.axvline(float(reference), color=palette["reference"],
                       lw=STYLE["reference_width"],
                       linestyle=STYLE["reference_linestyle"], zorder=1)

        ax.errorbar(values, rows,
                    xerr=np.vstack([values - low, high - values]),
                    fmt="o", ms=STYLE["marker_size"],
                    mfc=palette["estimate"], mec=palette["estimate"], mew=0.0,
                    ecolor=palette["axis"], elinewidth=STYLE["error_line_width"],
                    capsize=STYLE["cap_size"], capthick=STYLE["cap_thickness"],
                    zorder=3)

        singles = panel.get("singles")
        if singles:
            single_values = np.asarray(singles.get("values"), float)
            if single_values.shape != (len(labels),):
                raise ValueError(f"panel {index}: singles['values'] must match labels")
            valid = np.isfinite(single_values)
            ax.plot(single_values[valid], rows[valid], linestyle="none",
                    marker=singles.get("marker", "s"),
                    ms=STYLE["single_marker_size"], mfc="white",
                    mec=palette["single"], mew=STYLE["single_edge_width"], zorder=4)
            if singles.get("note"):
                ax.text(STYLE["single_note_x"], 0.0, singles["note"],
                        transform=ax.get_yaxis_transform(), ha="right", va="center",
                        color=palette["single"],
                        fontsize=mpl.rcParams["font.size"], zorder=5)

        ax.set_ylim(*STYLE["y_limits"])
        ax.set_yticks(rows)
        ax.set_yticklabels(labels)
        highlighted = set(panel.get("highlight") or ())
        for tick_label, text in zip(ax.get_yticklabels(), labels):
            tick_label.set_color(palette["ink"])
            if text in highlighted:
                tick_label.set_fontweight("bold")

        limits = panel.get("xlim")
        if limits is None:
            edges = [float(np.min(low)), float(np.max(high))]
            if reference is not None:
                edges.append(float(reference))
            padding = 0.06 * (edges[1] - edges[0] or 1.0)
            limits = (edges[0] - padding, edges[1] + padding)
        ax.set_xlim(*limits)
        if panel.get("xticks") is not None:
            ax.set_xticks(panel["xticks"])

        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(palette["axis"])
            ax.spines[side].set_linewidth(STYLE["spine_width"])
        ax.tick_params(axis="both", direction="out", color=palette["axis"],
                       labelcolor=palette["ink"], width=STYLE["tick_width"],
                       length=STYLE["tick_length"])
        ax.tick_params(axis="x", pad=4)
        ax.tick_params(axis="y", pad=5)

        if panel.get("xlabel"):
            ax.set_xlabel(panel["xlabel"], color=palette["ink"],
                          labelpad=STYLE["xlabel_pad"])
        if panel.get("note"):
            lift = STYLE["note_lift_top"] if index == 0 else STYLE["note_lift"]
            _draw_note(ax, panel["note"], palette, lift)
    return axes


def demo_data():
    rng = np.random.default_rng(77)
    base = np.array([0.455, 0.610, 0.675, 0.825])
    half = rng.uniform(0.012, 0.018, base.size)
    labels = ["配方 1", "配方 2", "配方 3", "对照"]

    values = np.array([8.90, 7.35, 7.15, 6.50])
    low = np.array([5.20, 5.05, 5.15, 5.90])
    high = np.array([12.40, 10.10, 9.60, 7.40])

    paired = np.array([1.06, 0.12, 0.83, 1.35])
    paired_low = np.array([0.66, -0.28, 0.54, 0.92])
    paired_high = np.array([1.55, 0.41, 1.18, 1.82])

    return [
        {
            "labels": labels,
            "values": base,
            "low": base - half,
            "high": base + half,
            "xlabel": "感官评分",
            "note": "点：单次评分，须线：±1 标准误",
            "highlight": ["配方 2"],
            "xlim": (0.37, 0.88),
            "xticks": [0.4, 0.5, 0.6, 0.7, 0.8],
        },
        {
            "labels": labels,
            "values": values,
            "low": low,
            "high": high,
            "xlabel": "批次间距离（12 批合并，每批 30 份）",
            "note": "点：批均值，须线：±1 标准差",
            "singles": {
                "values": [6.05, 11.85, 10.30, np.nan],
                "marker": "s",
                "note": "空心方块：单批抽检",
            },
            "highlight": ["配方 2"],
            "xlim": (5.35, 13.15),
            "xticks": list(range(5, 14)),
        },
        {
            "labels": ["配方 1 - 配方 2", "配方 3 - 配方 2",
                       "配方 2 - 对照", "配方 1 - 配方 3"],
            "values": paired,
            "low": paired_low,
            "high": paired_high,
            "singles": {
                "values": [2.05, 0.38, 0.55, 1.78],
                "marker": "o",
            },
            "reference": 0.0,
            "xlabel": "配对差（12 批合并，95% 置信区间）；空心点：单批 30 份",
            "xlim": (-1.30, 2.60),
            "xticks": [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5],
        },
    ]


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png", dpi=300,
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
