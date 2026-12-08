# -*- coding: utf-8 -*-
"""圆锥曲线：椭圆、抛物线、双曲线三格并置，标出焦点、准线与渐近线。"""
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
from matplotlib import font_manager

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D90"
NAME = "圆锥曲线"
STYLE = {
    "figsize": (6.6, 2.7),
    "facecolor": "#FFFFFF",
    "ink": "#1F2937",
    "curve_color": "#2F5F8F",
    "focus_color": "#C0504D",
    "aux_color": "#94A3B8",
    "axis_color": "#CBD5E1",
    "curve_width": 1.5,
    "aux_width": 0.9,
    "aux_dashes": (4.0, 2.2),
    "axis_width": 0.7,
    "focus_size": 24,
    "focus_edge_width": 0.5,
    "panel_title_pt": 8.5,
    "title_pad": 4.0,
    "point_label_pt": 8.0,
    "note_label_pt": 7.5,
    "label_dy": -0.20,
    "focus_label_dx": 0.15,
    "directrix_label_gap": 0.14,
    "layout": {
        "left": 0.032,
        "right": 0.032,
        "gap": 0.040,
        "bottom": 0.095,
        "height": 0.800,
    },
    "xlim": (-2.45, 2.45),
    "ylim": (-2.05, 2.05),
    "ellipse": {"a": 2.0, "b": 1.30, "axis_extent_x": 1.03, "axis_extent_y": 1.12},
    "parabola": {"p": 1.0, "half_width": 2.05},
    "hyperbola": {"a": 1.0, "b": 1.0, "t_max": 1.22, "asym_extent": 1.95},
    "panel_titles": {
        "ellipse": "椭圆",
        "parabola": "抛物线",
        "hyperbola": "双曲线",
    },
}


def _font_family():
    # 只保留本机实际存在的字体，避免逐字回退时对缺失字体反复告警。
    typo = studio._typo(ctx)
    names = [typo["font"]] + list(typo.get("fallback") or [])
    available = {font.name for font in font_manager.fontManager.ttflist}
    return [name for name in names if name in available] or ["DejaVu Sans"]


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": _font_family(),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": STYLE["axis_width"],
        "axes.unicode_minus": False,
        "legend.frameon": False,
    })


def _panel_rects(count: int):
    lay = STYLE["layout"]
    span = 1.0 - lay["left"] - lay["right"] - lay["gap"] * (count - 1)
    width = span / count
    return [[lay["left"] + i * (width + lay["gap"]),
             lay["bottom"], width, lay["height"]] for i in range(count)]


def _style_axis(ax) -> None:
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.tick_params(length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        spine = ax.spines[side]
        spine.set_position(("data", 0.0))
        spine.set_color(STYLE["axis_color"])
        spine.set_linewidth(STYLE["axis_width"])
        spine.set_zorder(1)


def _aux_line(ax, x, y) -> None:
    ax.plot(x, y, color=STYLE["aux_color"], linewidth=STYLE["aux_width"],
            dashes=STYLE["aux_dashes"], zorder=2)


def _focus(ax, x, y) -> None:
    ax.scatter([x], [y], s=STYLE["focus_size"], color=STYLE["focus_color"],
               edgecolor="white", linewidth=STYLE["focus_edge_width"], zorder=4)


def _label(ax, x, y, text, *, ha, va, size_key="point_label_pt") -> None:
    # 显式给出字体列表才能让下标₁₂ 落到备用字体，rcParams 的列表不会逐字回退。
    ax.text(x, y, text, ha=ha, va=va, fontsize=STYLE[size_key],
            fontfamily=_font_family(), color=STYLE["ink"], zorder=5)


def _draw_ellipse(ax) -> None:
    a = STYLE["ellipse"]["a"]
    b = STYLE["ellipse"]["b"]
    t = np.linspace(0.0, 2.0 * np.pi, 361)
    ax.plot(a * np.cos(t), b * np.sin(t), color=STYLE["curve_color"],
            linewidth=STYLE["curve_width"], zorder=3)
    ext_x = STYLE["ellipse"]["axis_extent_x"]
    ext_y = STYLE["ellipse"]["axis_extent_y"]
    _aux_line(ax, [-a * ext_x, a * ext_x], [0.0, 0.0])
    _aux_line(ax, [0.0, 0.0], [-b * ext_y, b * ext_y])
    c = float(np.sqrt(a * a - b * b))
    _focus(ax, -c, 0.0)
    _focus(ax, c, 0.0)
    _label(ax, -c, STYLE["label_dy"], "F₁", ha="center", va="top")
    _label(ax, c, STYLE["label_dy"], "F₂", ha="center", va="top")


def _draw_parabola(ax) -> None:
    p = STYLE["parabola"]["p"]
    half = STYLE["parabola"]["half_width"]
    x = np.linspace(-half, half, 361)
    ax.plot(x, x * x / (4.0 * p), color=STYLE["curve_color"],
            linewidth=STYLE["curve_width"], zorder=3)
    _aux_line(ax, [-half, half], [-p, -p])
    _focus(ax, 0.0, p)
    _label(ax, STYLE["focus_label_dx"], p, "F", ha="left", va="center")
    _label(ax, half, -p + STYLE["directrix_label_gap"], ctx.L("directrix"),
           ha="right", va="bottom", size_key="note_label_pt")


def _draw_hyperbola(ax) -> None:
    a = STYLE["hyperbola"]["a"]
    b = STYLE["hyperbola"]["b"]
    t = np.linspace(-STYLE["hyperbola"]["t_max"], STYLE["hyperbola"]["t_max"], 301)
    x = a * np.cosh(t)
    y = b * np.sinh(t)
    ax.plot(x, y, color=STYLE["curve_color"], linewidth=STYLE["curve_width"],
            zorder=3)
    ax.plot(-x, y, color=STYLE["curve_color"], linewidth=STYLE["curve_width"],
            zorder=3)
    extent = STYLE["hyperbola"]["asym_extent"]
    _aux_line(ax, [-extent, extent], [-extent, extent])
    _aux_line(ax, [-extent, extent], [extent, -extent])
    c = float(np.sqrt(a * a + b * b))
    _focus(ax, -c, 0.0)
    _focus(ax, c, 0.0)
    _label(ax, -c - STYLE["focus_label_dx"], STYLE["label_dy"], "F₁",
           ha="right", va="top")
    _label(ax, c + STYLE["focus_label_dx"], STYLE["label_dy"], "F₂",
           ha="left", va="top")


_PANEL_DRAW = {
    "ellipse": _draw_ellipse,
    "parabola": _draw_parabola,
    "hyperbola": _draw_hyperbola,
}


def draw(fig, data):
    panels = data.get("panels") if isinstance(data, dict) else None
    if not panels:
        raise ValueError("data['panels'] 必须是非空列表")
    if len(panels) > 3:
        raise ValueError("panels 最多 3 个面板")
    unknown = [name for name in panels if name not in _PANEL_DRAW]
    if unknown:
        raise ValueError(f"未知面板：{unknown}")

    axes = []
    for rect, name in zip(_panel_rects(len(panels)), panels):
        ax = fig.add_axes(rect)
        _style_axis(ax)
        _PANEL_DRAW[name](ax)
        ax.set_title(ctx.L(name),
                     fontsize=STYLE["panel_title_pt"], color=STYLE["ink"],
                     pad=STYLE["title_pad"])
        axes.append(ax)
    return axes


def demo_data():
    return {"panels": ["ellipse", "parabola", "hyperbola"]}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor=STYLE["facecolor"])
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor=STYLE["facecolor"])
    plt.close(fig)


if __name__ == "__main__":
    main()
