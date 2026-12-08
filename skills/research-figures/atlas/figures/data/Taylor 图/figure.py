# -*- coding: utf-8 -*-
"""Taylor 图：标准差半径 + 相关系数射线 + 以观测点为心的 RMS 等值线。"""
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
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D23"
NAME = "Taylor 图"
STYLE = {
    "figsize": (6.6, 6.2),
    "colors": ["#f2a51a", "#d7191c", "#2222a0", "#36a852", "#0b6b20"],
    "observed_color": "#000000",
    "grid_color": "#cfcfcf",
    "ray_color": "#dedede",
    "rms_color": "#bdbdbd",
    "ref_color": "#cc7c8f",
    "outer_color": "#999999",
}


def configure():
    typo = TYPOGRAPHY["serif"]
    mpl.rcParams.update({
        "font.family": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": 0.7,
        "legend.frameon": True,
    })


def _polar_to_xy(std, corr):
    corr_arr = np.asarray(corr, float)
    std_arr = np.asarray(std, float)
    theta = np.arccos(np.clip(corr_arr, 0.0, 1.0))
    return std_arr * np.cos(theta), std_arr * np.sin(theta)


def _draw_grid(ax, ref_std, rmax):
    theta = np.linspace(0, np.pi / 2, 300)
    for radius in np.arange(0.25, rmax + 0.001, 0.25):
        ax.plot(radius * np.cos(theta), radius * np.sin(theta),
                color=STYLE["grid_color"], lw=0.45, zorder=0)

    corr_ticks = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]
    for corr in corr_ticks:
        x, y = _polar_to_xy(rmax, corr)
        ax.plot([0, x], [0, y], color=STYLE["ray_color"], lw=0.45, zorder=0)

    phi = np.linspace(0, np.pi, 400)
    for rms in [0.25, 0.50, 0.75, 1.00, 1.25]:
        x = ref_std + rms * np.cos(phi)
        y = rms * np.sin(phi)
        mask = (x >= 0) & (y >= 0) & (x**2 + y**2 <= rmax**2)
        ax.plot(x[mask], y[mask], ls="--", color=STYLE["rms_color"],
                lw=0.45, alpha=0.85, zorder=0)

    ax.plot(ref_std * np.cos(theta), ref_std * np.sin(theta), ls="--",
            color=STYLE["ref_color"], lw=0.65, alpha=0.75, zorder=1)
    ax.plot(rmax * np.cos(theta), rmax * np.sin(theta),
            color=STYLE["outer_color"], lw=0.75, zorder=1)

    ax.set_xlim(0, rmax)
    ax.set_ylim(0, rmax)
    ax.set_aspect("equal", adjustable="box")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#777777")
    ax.spines["left"].set_color("#777777")
    typo = TYPOGRAPHY["serif"]
    ax.set_xlabel(ctx.L("standard_deviation"), fontsize=typo["axis_pt"], labelpad=8)
    ax.set_ylabel(ctx.L("standard_deviation"), fontsize=typo["axis_pt"], labelpad=2)
    ticks = np.arange(0.0, rmax + 0.001, 0.25)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels([f"{t:.2f}" if t else "0" for t in ticks],
                       fontsize=typo["tick_pt"])
    ax.set_yticklabels([f"{t:.2f}" if t else "0" for t in ticks],
                       fontsize=typo["tick_pt"])
    ax.tick_params(length=2.0, width=0.55, pad=1)

    for corr in corr_ticks:
        x, y = _polar_to_xy(rmax * 1.02, corr)
        angle = np.degrees(np.arccos(corr)) - 90
        label = f"{corr:.2f}" if corr >= 0.95 else f"{corr:.1f}"
        ax.text(x, y, label, fontsize=typo["tick_pt"], ha="center", va="center",
                rotation=angle, rotation_mode="anchor")

    label_x, label_y = _polar_to_xy(rmax * 0.94, 0.68)
    ax.text(label_x, label_y, ctx.L("correlation"), fontsize=typo["legend_pt"],
            rotation=-43, rotation_mode="anchor", ha="center", va="center")
    ax.text(ref_std, -0.060, ctx.L("observed"), fontsize=typo["tick_pt"],
            ha="center", va="top")


def draw(ax, points, *, observed_std=1.0, rmax=None, colors=None,
         legend=True, title=None):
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
    palette = list(colors or STYLE["colors"])
    if isinstance(colors, dict):
        color_of = [colors.get(name, palette[i % len(palette)])
                    for i, name in enumerate(names)]
    else:
        color_of = [palette[i % len(palette)] for i in range(len(names))]

    _draw_grid(ax, observed_std, rmax)

    handles = []
    for name, std, corr, color in zip(names, stds, corrs, color_of):
        x, y = _polar_to_xy(std, corr)
        handle = ax.scatter(x, y, s=34, marker="o", facecolor=color,
                            edgecolor="black", lw=0.45, zorder=5)
        handles.append((handle, name))
    obs_x, obs_y = _polar_to_xy(observed_std, 1.0)
    obs_handle = ax.scatter(obs_x, obs_y, s=30, marker="o",
                            facecolor=STYLE["observed_color"],
                            edgecolor="black", lw=0.45, zorder=6)
    handles.append((obs_handle, ctx.L("observed")))

    if legend:
        ax.legend([handle for handle, _ in handles],
                  [label for _, label in handles],
                  loc="upper right", bbox_to_anchor=(1.02, 1.10),
                  fontsize=TYPOGRAPHY["serif"]["legend_pt"],
                  labelspacing=0.12, handlelength=0.9,
                  handletextpad=0.25, borderpad=0.25, framealpha=0.86,
                  edgecolor="#999999", facecolor="white", fancybox=False)
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=6)
    return ax


def demo_data():
    return [
        ("模型 A", 1.020, 0.985),
        ("模型 B", 0.930, 0.970),
        ("模型 C", 1.080, 0.955),
        ("模型 D", 0.980, 0.982),
        ("模型 E", 0.950, 0.974),
    ]


def main():
    configure()
    fig, ax = plt.subplots(figsize=STYLE["figsize"], facecolor="white")
    draw(ax, demo_data())
    fig.subplots_adjust(left=0.13, bottom=0.13, right=0.97, top=0.97)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
