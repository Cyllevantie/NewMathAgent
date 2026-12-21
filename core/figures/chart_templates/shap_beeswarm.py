# -*- coding: utf-8 -*-
"""SHAP 蜂群图：每个特征一行，SHAP 值散点按密度抖动，颜色表示特征值。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# Global style
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["legend.frameon"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

CMAP = get_colormap()
PALETTE = get_palette("auto")

STYLE = {
    "figsize": (7.2, 5.0),
    "point_size": 10.0,
    "alpha": 0.76,
    "jitter": 0.13,
    "grid": "#efefef",
    "spine": "#334155",
}


def density_point_size(count: int, base: float, floor: float = 2.5) -> float:
    """Marker area that shrinks as the point cloud grows."""
    return max(float(floor), min(float(base), 900.0 / max(int(count), 1)))


def draw(ax, features, shap_values, feature_values, *, xlabel=None,
         colorbar_label=None, seed=7, colorbar=True, invert_y=True):
    if xlabel is None:
        xlabel = "SHAP 值（对模型输出的影响）"
    if colorbar_label is None:
        colorbar_label = "特征值（低 → 高）"

    shap_values = np.asarray(shap_values, float)
    feature_values = np.asarray(feature_values, float)
    if shap_values.shape != feature_values.shape or shap_values.shape[1] != len(features):
        raise ValueError("shap_values and feature_values must be (samples, features)")

    norm = Normalize(vmin=float(np.nanmin(feature_values)),
                     vmax=float(np.nanmax(feature_values)))
    rng = np.random.default_rng(seed)
    n = len(features)

    for row, name in enumerate(features):
        y = (n - 1 - row) if invert_y else row
        values = shap_values[:, row]
        fvals = feature_values[:, row]
        scale = max(float(np.nanstd(values)), 1e-9)
        density = np.exp(-0.5 * (values / (scale * 2.2)) ** 2)
        jitter = rng.normal(scale=STYLE["jitter"] * (0.35 + density), size=values.size)
        order = rng.permutation(values.size)
        point_size = density_point_size(values.size, STYLE["point_size"], floor=2.5)
        ax.scatter(values[order], y + jitter[order], c=fvals[order], cmap=CMAP, norm=norm,
                   s=point_size, alpha=STYLE["alpha"], linewidths=0,
                   rasterized=True, zorder=2)

    ax.axvline(0, color="#222222", lw=0.8, alpha=0.55, zorder=1)

    if invert_y:
        ax.set_yticks(range(n), list(reversed(list(features))))
    else:
        ax.set_yticks(range(n), list(features))
        ax.invert_yaxis()

    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=STYLE["grid"], lw=0.45)
    ax.set_axisbelow(True)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["spine"])
        ax.spines[side].set_linewidth(0.8)

    if colorbar:
        sm = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
        sm.set_array([])
        cb = ax.figure.colorbar(sm, ax=ax, pad=0.02, fraction=0.035)
        cb.set_label(colorbar_label, fontsize=9.5)
        cb.ax.tick_params(labelsize=8.5, length=2)
        cb.outline.set_edgecolor(STYLE["spine"])
        cb.outline.set_linewidth(0.6)


def demo_data():
    rng = np.random.default_rng(42)
    n_samples, n_features = 160, 8
    feature_values = rng.uniform(-1, 1, size=(n_samples, n_features))
    weights = np.linspace(1.4, 0.3, n_features)
    shap_values = feature_values * weights + rng.normal(0, 0.35, size=feature_values.shape)
    features = [f"特征 {i}" for i in range(1, n_features + 1)]
    return features, shap_values, feature_values


def main():
    cid = "shap_beeswarm"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    features, shap_values, feature_values = demo_data()

    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    ax = fig.add_axes([0.16, 0.13, 0.76, 0.80])
    ax.set_facecolor("#FFFFFF")

    draw(ax, features, shap_values, feature_values)

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
