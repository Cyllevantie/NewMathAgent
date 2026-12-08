# -*- coding: utf-8 -*-
"""预测-观测边缘图：空心散点 + 顶部/右侧 Hist+KDE 边缘分布 + 指标框。"""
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
from matplotlib.gridspec import GridSpec

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D21"
NAME = "预测-观测边缘图"
STYLE = {
    "figsize": (5.8, 4.9),
    "colors": ["#1D4ED8", "#B45309"],
    "order": ["Test", "Train"],
    "bins": 20,
    "point_size": 23,
    "frame_color": "#C9D0D6",
    "frame_width": 0.6,
}


def configure():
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
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": STYLE["frame_width"],
        "xtick.major.width": 0.9,
        "ytick.major.width": 0.9,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "legend.frameon": False,
    })


def _kde_1d(values, grid, bandwidth=None):
    values = np.asarray(values, float)
    std = max(float(np.std(values, ddof=1)), 1e-3)
    if bandwidth is None:
        bandwidth = max(1.06 * std * values.size ** (-1 / 5), 1e-3)
    z = (grid[:, None] - values[None, :]) / bandwidth
    return np.exp(-0.5 * z**2).mean(axis=1) / (bandwidth * np.sqrt(2 * np.pi))


def _metrics(actual, predicted):
    actual = np.asarray(actual, float)
    predicted = np.asarray(predicted, float)
    rmse = float(np.sqrt(np.mean((predicted - actual) ** 2)))
    ss = float(np.sum((actual - actual.mean()) ** 2))
    r2 = 1.0 - float(np.sum((predicted - actual) ** 2)) / ss if ss > 0 else float("nan")
    return r2, rmse


def _draw_top(ax, values_by_group, order, colors, lo, hi, bins):
    edges = np.linspace(lo, hi, bins)
    grid = np.linspace(lo, hi, 240)
    for label in order:
        values = values_by_group[label]
        color = colors[label]
        ax.hist(values, bins=edges, density=True,
                facecolor=mpl.colors.to_rgba(color, 0.12),
                edgecolor=mpl.colors.to_rgba(color, 0.58), linewidth=1.05)
        ax.plot(grid, _kde_1d(values, grid), color=color, lw=1.45, alpha=0.88)
    ax.set_xlim(lo, hi)
    ax.set_ylim(bottom=0)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(length=0)


def _draw_right(ax, values_by_group, order, colors, lo, hi, bins):
    edges = np.linspace(lo, hi, bins)
    centers = (edges[:-1] + edges[1:]) / 2
    heights = np.diff(edges)
    grid = np.linspace(lo, hi, 240)
    max_density = 0.0
    for label in order:
        values = values_by_group[label]
        color = colors[label]
        counts, _ = np.histogram(values, bins=edges, density=True)
        ax.barh(centers, counts, height=heights,
                facecolor=mpl.colors.to_rgba(color, 0.12),
                edgecolor=mpl.colors.to_rgba(color, 0.58), linewidth=1.05)
        density = _kde_1d(values, grid)
        max_density = max(max_density, float(density.max()))
        ax.plot(density, grid, color=color, lw=1.45, alpha=0.88)
    ax.set_ylim(lo, hi)
    ax.set_xlim(0, max_density * 1.15)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(length=0)


def _resolve_palette(palette=None):
    """Return an order-label -> colour mapping.

    `palette` may be a dict or a two-colour sequence; the default comes from
    STYLE["colors"].  The five colour families are materialized into
    STYLE["colors"] at generation time, so this figure has no special selector.
    """
    order = list(STYLE["order"])
    if isinstance(palette, dict):
        return dict(palette)
    if isinstance(palette, (list, tuple)):
        colors = list(palette)
    else:
        colors = list(STYLE["colors"])
    return {label: colors[i % len(colors)] for i, label in enumerate(order)}


def draw(fig, data, *, title=None, colors=None, palette=None, order=None,
         bins=None, box_order=None):
    if not data:
        raise ValueError("data must map a group label to (actual, predicted)")
    pairs = {}
    for label, value in data.items():
        actual, predicted = np.asarray(value[0], float), np.asarray(value[1], float)
        if actual.shape != predicted.shape or actual.ndim != 1:
            raise ValueError(f"{label!r} must be paired 1D arrays")
        pairs[label] = (actual, predicted)
    order = list(order or STYLE["order"])
    order = [label for label in order if label in pairs] + [label for label in pairs if label not in order]
    color_map = _resolve_palette(palette)
    color_map.update(colors or {})
    for label in order:
        color_map.setdefault(label, "#6fb8d7")
    bins = int(bins or STYLE["bins"])

    all_values = np.r_[np.concatenate([pairs[label][0] for label in order]),
                       np.concatenate([pairs[label][1] for label in order])]
    lo, hi = float(all_values.min()), float(all_values.max())
    pad = 0.04 * (hi - lo or 1.0)
    lo, hi = lo - pad, hi + pad

    gs = GridSpec(2, 2, figure=fig, height_ratios=[0.30, 1.0],
                  width_ratios=[1.0, 0.34], hspace=0.06, wspace=0.06,
                  left=0.10, right=0.97, bottom=0.10, top=0.93)
    ax_top = fig.add_subplot(gs[0, 0])
    ax_main = fig.add_subplot(gs[1, 0])
    ax_right = fig.add_subplot(gs[1, 1], sharey=ax_main)
    ax_blank = fig.add_subplot(gs[0, 1])
    ax_blank.axis("off")

    _draw_top(ax_top, {label: pairs[label][0] for label in order},
              order, color_map, lo, hi, bins)
    _draw_right(ax_right, {label: pairs[label][1] for label in order},
                order, color_map, lo, hi, bins)

    ax_main.plot([lo, hi], [lo, hi], color="#a5a5a5", lw=1.25, zorder=0)
    handles = []
    for label in order:
        actual, predicted = pairs[label]
        size = studio.density_point_size(np.asarray(actual).size,
                                         STYLE["point_size"], floor=3.0)
        handle = ax_main.scatter(actual, predicted, s=size,
                                 facecolors="none",
                                 edgecolors=mpl.colors.to_rgba(color_map[label], 0.76),
                                 linewidths=1.2,
                                 label={"Test": ctx.L("test_set"),
                                        "Train": ctx.L("train_set")}.get(label, label),
                                 zorder=2)
        handles.append(handle)
    ax_main.set_xlim(lo, hi)
    ax_main.set_ylim(lo, hi)
    typo = studio._typo(ctx)
    ax_main.set_xlabel(ctx.L("actual"), fontsize=typo["axis_pt"], labelpad=2)
    ax_main.set_ylabel(ctx.L("predicted"), fontsize=typo["axis_pt"], labelpad=2)
    ax_main.tick_params(labelsize=typo["tick_pt"])
    ax_main.legend(loc="upper left", fontsize=typo["legend_pt"],
                   handletextpad=0.5, borderaxespad=0.45)

    box_order = list(box_order or list(reversed(order)))
    lines = []
    for label in box_order:
        if label not in pairs:
            continue
        r2, rmse = _metrics(*pairs[label])
        set_name = ctx.L("test_set") if label == "Test" else ctx.L("train_set")
        lines.append(f"{set_name} R$^2$={r2:.3f}  RMSE={rmse:.3f}")
    if lines:
        ax_main.text(0.28, 0.035, "\n".join(lines), transform=ax_main.transAxes,
                     fontsize=mpl.rcParams["xtick.labelsize"] * 0.9, ha="left",
                     va="bottom",
                     bbox=dict(boxstyle="square,pad=0.22", facecolor="white",
                               edgecolor="#777777", alpha=0.92))

    for ax in (ax_top, ax_main, ax_right):
        for spine in ax.spines.values():
            spine.set_color(STYLE["frame_color"])
            spine.set_linewidth(STYLE["frame_width"])

    if title:
        ax_top.set_title(title, fontsize=mpl.rcParams["axes.titlesize"], pad=5)
    return ax_main


def demo_data():
    rng = np.random.default_rng(20260505)

    def actual_values(n):
        low = rng.gamma(shape=2.1, scale=13.0, size=n)
        mid = rng.normal(loc=52.0, scale=14.0, size=n)
        high = rng.normal(loc=82.0, scale=11.0, size=n)
        selector = rng.choice([0, 1, 2], size=n, p=[0.46, 0.34, 0.20])
        values = np.where(selector == 0, low, np.where(selector == 1, mid, high))
        return np.clip(values, 0.0, 108.0)

    def predictions(actual, noise, bias, shrink):
        hetero = rng.normal(0.0, noise * (0.72 + 0.008 * actual), size=actual.size)
        return np.clip(actual + bias + shrink * (actual - 55.0) + hetero, -6.0, 112.0)

    train_actual = actual_values(230)
    test_actual = actual_values(92)
    train_pred = predictions(train_actual, 3.0, 0.3, -0.018)
    test_pred = predictions(test_actual, 6.2, 1.4, -0.055)
    return {"Test": (test_actual, test_pred), "Train": (train_actual, train_pred)}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
