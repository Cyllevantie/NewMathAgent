# -*- coding: utf-8 -*-
"""SHAP 蜂群图：每个特征一行，SHAP 值散点按密度抖动，颜色表示特征值。"""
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
from matplotlib.colors import LinearSegmentedColormap, Normalize

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D57"
NAME = "SHAP 蜂群图"
STYLE = {
    "figsize": (7.2, 5.0),
    "cmap": ["#2166ac", "#1fa8c9", "#77d7c8", "#fff3a5", "#fdae61", "#d73027"],
    "point_size": 10,
    "alpha": 0.76,
    "jitter": 0.13,
    "grid": "#efefef",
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
        "axes.linewidth": 0.75,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(ax, features, shap_values, feature_values, *, xlabel=None,
         colorbar_label=None, seed=7, colorbar=True, invert_y=True):
    if xlabel is None:
        xlabel = ctx.L("shap_value")
    if colorbar_label is None:
        colorbar_label = ctx.L("value")
    shap_values = np.asarray(shap_values, float)
    feature_values = np.asarray(feature_values, float)
    if shap_values.shape != feature_values.shape or shap_values.shape[1] != len(features):
        raise ValueError("shap_values and feature_values must be (samples, features)")
    cmap = LinearSegmentedColormap.from_list("feature_value", STYLE["cmap"])
    norm = Normalize(vmin=float(np.nanmin(feature_values)), vmax=float(np.nanmax(feature_values)))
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
        point_size = studio.density_point_size(values.size,
                                               STYLE["point_size"], floor=2.5)
        ax.scatter(values[order], y + jitter[order], c=fvals[order], cmap=cmap, norm=norm,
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
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if colorbar:
        sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
        cb = ax.figure.colorbar(sm, ax=ax, pad=0.02, fraction=0.035)
        cb.set_label(colorbar_label)
        cb.ax.tick_params(labelsize=6, length=2)


def demo_data():
    rng = np.random.default_rng(43)
    n_samples, n_features = 160, 8
    feature_values = rng.uniform(-1, 1, size=(n_samples, n_features))
    weights = np.linspace(1.4, 0.3, n_features)
    shap_values = feature_values * weights + rng.normal(0, 0.35, size=feature_values.shape)
    features = [f"特征 {i}" for i in range(1, n_features + 1)]
    return features, shap_values, feature_values


def main():
    configure()
    features, shap_values, feature_values = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.16, 0.13, 0.76, 0.80])
    draw(ax, features, shap_values, feature_values)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
