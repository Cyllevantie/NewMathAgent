# -*- coding: utf-8 -*-
"""场图 + 前沿曲线：填色等值场 + 掩膜区 + 阈值前沿 + 核心/前沿标注。"""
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
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

from atlas_runtime import studio
ctx = studio.context(SKILL)

from styles.typography import TYPOGRAPHY

INDEX = "D66"
NAME = "场图 + 前沿曲线"
STYLE = {
    "figsize": (5.8, 5.55),
    "cmap": "Blues",
    "cmap_range": (0.10, 0.84),
    "cbar_range": (0.0, 0.84),
    "levels": [0.0, 0.15, 0.35, 0.55, 0.90, 1.40, 1.95, 2.60],
    "cbar_ticks": [0.15, 0.60, 1.25, 2.55],
    "cbar_ticklabels": ["0.15", "0.6", "1.25", "2.55"],
    "cbar_rect": [0.598, 0.937, 0.305, 0.026],
    "cbar_label": "c (mol/L)",
    "mask_fill": "#E9E9E9",
    "front_color": "#B03A2E",
    "front_width": 1.9,
    "contour_line_color": "white",
    "contour_line_width": 0.55,
    "ink": "#2B2B2B",
    "spine": "#333333",
    "spine_width": 0.9,
    "tick_width": 0.8,
    "tick_length": 3.5,
    "xlabel": "处理时间 / min",
    "ylabel": "归一化深度",
    "xticks": [0, 15, 30, 45, 60],
    "yticks": [0, 0.5, 1.0],
}


def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _smooth(values, window=9):
    """三点以上的折线先粗插值再滑动平均，避免前沿出现折角。"""
    window = max(3, int(window) | 1)
    pad = window // 2
    padded = np.pad(np.asarray(values, float), pad, mode="edge")
    return np.convolve(padded, np.ones(window) / window, mode="valid")


def _as_curve(spec, name):
    if isinstance(spec, dict):
        xs = np.asarray(spec["x"], float)
        ys = np.asarray(spec["y"], float)
    else:
        xs = np.asarray(spec[0], float)
        ys = np.asarray(spec[1], float)
    if xs.size != ys.size or xs.size < 2:
        raise ValueError(f"{name} must be two equal-length curves")
    order = np.argsort(xs)
    return xs[order], ys[order]


def draw(fig, data, *, title=None, annotations=None, cmap=None, levels=None,
         show_colorbar=True, cbar_label=None, cbar_ticks=None):
    """绘制场图 + 前沿曲线。

    data 必需键：x, y, z（z 形如 len(y) × len(x)），mask_boundary、front
    （各为 {"x":..., "y":...} 的曲线）。掩膜边界以上填灰，前沿画红实线。
    annotations 可选，键为 core / front / point，各含 x、y、text。
    """
    # Callers that bind a field_map put presentation options in the data dict
    # (panel templates read it that way); subfigure templates receive explicit
    # keywords, so accept both forms.
    options = dict(data)
    if levels is None:
        levels = options.get("levels")
    if cbar_label is None:
        cbar_label = options.get("cbar_label")
    if cbar_ticks is None:
        cbar_ticks = options.get("cbar_ticks")
    if title is None:
        title = options.get("title")
    if annotations is None:
        annotations = options.get("annotations")
    show_mask = bool(options.get("show_mask", True))
    x = np.asarray(data["x"], float)
    y = np.asarray(data["y"], float)
    z = np.asarray(data["z"], float)
    if z.shape != (y.size, x.size):
        raise ValueError("z must have shape (len(y), len(x))")
    if x.size < 2 or y.size < 2:
        raise ValueError("x and y need at least two samples")

    bx, by = _as_curve(data["mask_boundary"], "mask_boundary")
    fx, fy = _as_curve(data["front"], "front")

    levels = np.asarray(levels if levels is not None else STYLE["levels"], float)
    cmap = studio.field_cmap(
        ctx, options.get("quantity", "value"), unit=options.get("unit", ""),
        colorbar_label=cbar_label, cmap=cmap or options.get("cmap"))
    cmap = plt.get_cmap(cmap) if isinstance(cmap, str) else cmap
    bar_cmap = cmap
    norm = Normalize(vmin=float(levels[1]), vmax=float(levels[-1]))
    # 低于最低色阶（阈值以下）仍用最浅一档填色，否则场区会露白。
    band_colors = cmap(np.linspace(0.0, 1.0, levels.size - 1))

    ax = fig.add_subplot(111)
    ax.set_facecolor("white")

    # 掩膜边界以上的灰色区域先铺底，再让等值场按同一曲线挖空。
    # 数据完整时（前沿在域内而不是数据边界）由调用方关掉掩膜，否则灰区会
    # 盖住大部分场值。
    if show_mask:
        boundary = np.interp(x, bx, by, left=1.0, right=by[-1])
        ax.fill_between(x, boundary, float(y.max()), color=STYLE["mask_fill"],
                        linewidth=0, zorder=0)
        yy = y[:, None]
        z_masked = np.ma.masked_where(yy > boundary[None, :], z)
    else:
        z_masked = z
    ax.contourf(x, y, z_masked, levels=levels, colors=band_colors,
                antialiased=True, zorder=1)
    ax.contour(x, y, z_masked, levels=levels[1:], colors=STYLE["contour_line_color"],
               linewidths=STYLE["contour_line_width"], alpha=0.9, zorder=2)
    ax.plot(fx, fy, color=STYLE["front_color"], lw=STYLE["front_width"],
            solid_capstyle="round", solid_joinstyle="round", zorder=4)

    typo = studio._typo(ctx)
    if annotations is None:
        annotations = data.get("annotations") or {}
    marks = annotations
    core = marks.get("core")
    if core:
        ax.text(core["x"], core["y"], core["text"], ha="left", va="center",
                fontsize=typo["small_pt"], color="white", zorder=6)
    front = marks.get("front")
    if front:
        ax.text(front["x"], front["y"], front["text"], ha="left", va="center",
                fontsize=typo["body_pt"], color=STYLE["front_color"], zorder=6,
                bbox=dict(boxstyle="square,pad=0.18", facecolor="white",
                          edgecolor="none", alpha=0.85))

    ax.set_xlim(float(x.min()), float(x.max()))
    ax.set_ylim(float(y.min()), float(y.max()))
    # The demo's fixed ticks (0..60 min, 0..1 depth) do not fit a data range
    # in cm/h.  Keep the demo ladder only when it spans most of the view;
    # otherwise generate a ladder over the actual data.
    def _fit_ticks(candidates, lo, hi):
        values = [float(t) for t in candidates if lo <= float(t) <= hi]
        if len(values) >= 2 and (max(values) - min(values)) >= 0.5 * (hi - lo):
            return values
        return list(np.linspace(lo, hi, 5))

    ax.set_xticks(_fit_ticks(options.get("xticks") or STYLE["xticks"],
                             float(x.min()), float(x.max())))
    ax.set_yticks(_fit_ticks(options.get("yticks") or STYLE["yticks"],
                             float(y.min()), float(y.max())))
    ax.set_xlabel(data.get("xlabel", ctx.L("processing_time_min")),
                  color=STYLE["ink"])
    ax.set_ylabel(data.get("ylabel", ctx.L("normalized_depth")),
                  color=STYLE["ink"])
    ax.tick_params(axis="both", direction="out", length=STYLE["tick_length"],
                   width=STYLE["tick_width"], colors=STYLE["spine"],
                   labelcolor=STYLE["ink"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    if show_colorbar:
        cax = ax.inset_axes(STYLE["cbar_rect"], zorder=10)
        cax.set_facecolor("none")
        cb = fig.colorbar(ScalarMappable(norm=norm, cmap=bar_cmap), cax=cax,
                          orientation="horizontal")
        if cbar_ticks is not None:
            ticks = [float(t) for t in cbar_ticks]
            labels = [f"{t:g}" for t in ticks]
        else:
            pairs = [(t, lab) for t, lab in zip(STYLE["cbar_ticks"],
                                               STYLE["cbar_ticklabels"])
                     if norm.vmin <= t <= norm.vmax]
            ticks = [t for t, _ in pairs]
            labels = [lab for _, lab in pairs]
        if len(ticks) >= 2:
            cb.set_ticks(ticks)
            cb.set_ticklabels(labels)
        cb.ax.tick_params(labelsize=typo["small_pt"], length=2.8, width=0.7,
                          pad=1.8, direction="out", colors=STYLE["spine"],
                          labelcolor=STYLE["ink"])
        cb.outline.set_linewidth(0.8)
        cb.outline.set_edgecolor(STYLE["spine"])
        cax.text(0.0, 1.55, cbar_label or STYLE["cbar_label"], transform=cax.transAxes,
                 ha="left", va="bottom", fontsize=typo["small_pt"], color="#3A3A3A")

    if title:
        ax.set_title(title, color=STYLE["ink"], pad=6)
    return ax


def demo_data():
    """合成的二维浓度场：左侧高值核心，随时间向右衰减。"""
    x = np.linspace(0.0, 60.0, 361)
    y = np.linspace(0.0, 1.0, 241)
    xx, yy = np.meshgrid(x, y)
    # 越靠底部衰减越慢、曲线越陡，等值线因此在两端呈扇形。
    length = 3.0 + 6.6 * (1.0 - yy)
    power = 0.69 + 1.10 * (1.0 - yy)
    wobble = (0.36 * np.sin(2 * np.pi * (0.9 * yy + 0.14))
              + 0.17 * np.sin(2 * np.pi * (1.8 * yy + 0.37)))
    z = 2.6 * np.exp(-(np.clip(xx + wobble, 0.0, None) / length) ** power)

    knots_x = np.array([14.5, 16, 18, 21, 24, 27, 30, 33, 36, 39, 42,
                        45, 48, 51, 53.5, 55.5, 57, 58.5, 60])
    knots_y = np.array([1.015, 1.0, 0.99, 0.975, 0.955, 0.925, 0.885, 0.845,
                        0.805, 0.765, 0.71, 0.655, 0.585, 0.505, 0.43, 0.35,
                        0.26, 0.12, 0.0])
    front_x = np.linspace(knots_x[0], knots_x[-1], 400)
    front_y = _smooth(np.interp(front_x, knots_x, knots_y), 11)

    # 掩膜边界贴在前沿上方一条细缝处：灰区就是前沿以外的无数据区。
    t = (front_x - front_x[0]) / (front_x[-1] - front_x[0])
    gap = 0.006 + 0.010 * np.sin(np.pi * t) ** 0.7
    mask_y = np.clip(front_y + gap, None, 1.0)

    return {
        "x": x,
        "y": y,
        "z": z,
        "mask_boundary": {"x": front_x, "y": mask_y},
        "front": {"x": front_x, "y": front_y},
        "annotations": {
            "core": {"x": 3.0, "y": 0.085, "text": "富集核"},
            "front": {"x": 29.5, "y": 0.845, "text": "反应前沿\nc = 0.15"},
        },
    }


def main():
    configure()
    data = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
