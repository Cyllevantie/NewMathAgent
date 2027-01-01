# -*- coding: utf-8 -*-
"""Taylor 图：标准差半径 + 相关系数射线 + 以观测点为心的 RMS 等值线。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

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
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["legend.frameon"] = False

STYLE = {
    "figsize": (6.6, 6.2),
    "observed_color": "#000000",
    "grid_color": "#cfcfcf",
    "ray_color": "#dedede",
    "rms_color": "#bdbdbd",
    "ref_color": "#cc7c8f",
    "outer_color": "#999999",
    "spine_color": "#334155",
}


def _polar_to_xy(std, corr):
    corr_arr = np.asarray(corr, float)
    std_arr = np.asarray(std, float)
    theta = np.arccos(np.clip(corr_arr, 0.0, 1.0))
    return std_arr * np.cos(theta), std_arr * np.sin(theta)


def _draw_grid(ax, ref_std, rmax):
    theta = np.linspace(0, np.pi / 2, 300)
    for radius in np.arange(0.25, rmax + 0.001, 0.25):
        ax.plot(
            radius * np.cos(theta),
            radius * np.sin(theta),
            color=STYLE["grid_color"],
            lw=0.45,
            zorder=0,
        )

    corr_ticks = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]
    for corr in corr_ticks:
        x, y = _polar_to_xy(rmax, corr)
        ax.plot([0, x], [0, y], color=STYLE["ray_color"], lw=0.45, zorder=0)

    phi = np.linspace(0, np.pi, 400)
    for rms in [0.25, 0.50, 0.75, 1.00, 1.25]:
        x = ref_std + rms * np.cos(phi)
        y = rms * np.sin(phi)
        mask = (x >= 0) & (y >= 0) & (x**2 + y**2 <= rmax**2)
        ax.plot(
            x[mask],
            y[mask],
            ls="--",
            color=STYLE["rms_color"],
            lw=0.45,
            alpha=0.85,
            zorder=0,
        )

    ax.plot(
        ref_std * np.cos(theta),
        ref_std * np.sin(theta),
        ls="--",
        color=STYLE["ref_color"],
        lw=0.65,
        alpha=0.75,
        zorder=1,
    )
    ax.plot(
        rmax * np.cos(theta),
        rmax * np.sin(theta),
        color=STYLE["outer_color"],
        lw=0.75,
        zorder=1,
    )

    ax.set_xlim(0, rmax)
    ax.set_ylim(0, rmax)
    ax.set_aspect("equal", adjustable="box")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color(STYLE["spine_color"])
    ax.spines["left"].set_color(STYLE["spine_color"])
    ax.spines["bottom"].set_linewidth(0.8)
    ax.spines["left"].set_linewidth(0.8)

    ax.set_xlabel(r"标准差 $\sigma$", fontsize=10.5, labelpad=8)
    ax.set_ylabel(r"标准差 $\sigma$", fontsize=10.5, labelpad=2)

    ticks = np.arange(0.0, rmax + 0.001, 0.25)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels([f"{t:.2f}" if t else "0" for t in ticks], fontsize=9.0)
    ax.set_yticklabels([f"{t:.2f}" if t else "0" for t in ticks], fontsize=9.0)
    ax.tick_params(length=2.0, width=0.55, pad=1)

    for corr in corr_ticks:
        x, y = _polar_to_xy(rmax * 1.02, corr)
        angle = np.degrees(np.arccos(corr)) - 90
        label = f"{corr:.2f}" if corr >= 0.95 else f"{corr:.1f}"
        ax.text(
            x,
            y,
            label,
            fontsize=9.0,
            ha="center",
            va="center",
            rotation=angle,
            rotation_mode="anchor",
        )

    label_x, label_y = _polar_to_xy(rmax * 0.94, 0.68)
    ax.text(
        label_x,
        label_y,
        "相关系数",
        fontsize=9.5,
        rotation=-43,
        rotation_mode="anchor",
        ha="center",
        va="center",
    )
    ax.text(
        ref_std,
        -0.060,
        "观测",
        fontsize=9.0,
        ha="center",
        va="top",
    )


def draw(ax, points, *, observed_std=1.0, rmax=None, colors=None, legend=True):
    if isinstance(points, dict):
        items = [(name, *value) for name, value in points.items()]
    else:
        items = [tuple(point) for point in points]
    if not items:
        raise ValueError("points must contain at least one model")
    for point in items:
        if len(point) != 3:
            raise ValueError("each point must be (name, std, corr)")

    names = [str(point[0]) for point in items]
    stds = np.array([float(point[1]) for point in items])
    corrs = np.array([float(point[2]) for point in items])
    if np.any(stds <= 0):
        raise ValueError("standard deviations must be positive")
    if np.any((corrs < -1) | (corrs > 1)):
        raise ValueError("correlations must be in [-1, 1]")

    if rmax is None:
        rmax = max(1.75, float(np.ceil(stds.max() / 0.25) * 0.25))
    rmax = float(rmax)

    palette = list(colors or PALETTE)
    if isinstance(colors, dict):
        color_of = [
            colors.get(name, palette[i % len(palette)])
            for i, name in enumerate(names)
        ]
    else:
        color_of = [palette[i % len(palette)] for i in range(len(names))]

    _draw_grid(ax, observed_std, rmax)

    handles = []
    for name, std, corr, color in zip(names, stds, corrs, color_of):
        x, y = _polar_to_xy(std, corr)
        handle = ax.scatter(
            x,
            y,
            s=38,
            marker="o",
            facecolor=color,
            edgecolor="black",
            lw=0.45,
            zorder=5,
        )
        handles.append((handle, name))

    obs_x, obs_y = _polar_to_xy(observed_std, 1.0)
    obs_handle = ax.scatter(
        obs_x,
        obs_y,
        s=34,
        marker="o",
        facecolor=STYLE["observed_color"],
        edgecolor="black",
        lw=0.45,
        zorder=6,
    )
    handles.append((obs_handle, "观测"))

    if legend:
        ax.legend(
            [handle for handle, _ in handles],
            [label for _, label in handles],
            loc="upper right",
            bbox_to_anchor=(1.02, 1.10),
            fontsize=9.0,
            labelspacing=0.12,
            handlelength=0.9,
            handletextpad=0.25,
            borderpad=0.25,
            frameon=False,
        )
    return ax


def demo_data():
    rng = np.random.default_rng(42)
    base = [
        ("模型 A", 1.020, 0.985),
        ("模型 B", 0.930, 0.970),
        ("模型 C", 1.080, 0.955),
        ("模型 D", 0.980, 0.982),
        ("模型 E", 0.950, 0.974),
    ]
    jitter = rng.normal(0.0, 0.004, size=(len(base), 2))
    return [
        (name, float(std + jitter[i, 0]), float(np.clip(corr + jitter[i, 1], 0.0, 1.0)))
        for i, (name, std, corr) in enumerate(base)
    ]


def main():
    cid = "taylor_diagram"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig, ax = plt.subplots(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    draw(ax, demo_data())
    fig.subplots_adjust(left=0.13, bottom=0.13, right=0.97, top=0.97)
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
