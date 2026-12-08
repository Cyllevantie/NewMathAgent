# -*- coding: utf-8 -*-
"""多分类 SHAP 组合：D56 的堆叠重要性条 + D57 的蜂群面板拼成一张图。"""
from __future__ import annotations

import importlib.util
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
from matplotlib.patches import Patch

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D61"
NAME = "多分类 SHAP 组合"
STYLE = {
    "figsize": (11.8, 7.2),
    # 示例：Mn / Co / Ge / Fe / Cd / Sn / …；类别：MVT / SEDEX / VMS / epithermal / skarn
    "features": [f"特征 {i}" for i in range(1, 13)],
    "classes": [f"类别 {i}" for i in range(1, 6)],
    "colors": ["#ee8f9b", "#f2b79e", "#efcf86", "#bfd0c8", "#baddea"],
    "layout": {"left": 0.075, "bottom": 0.165, "width": 0.820, "height": 0.735},
    "panel_gap": 0.044,
    "class_ranges": [5.0, 2.0, 2.5, 2.5, 2.5],
}
for _pair in (("D56", "figures/data/多系列水平堆叠条形图/figure.py"),
              ("D57", "figures/data/SHAP 蜂群图/figure.py")):
    _spec = importlib.util.spec_from_file_location(_pair[0].lower(), SKILL / _pair[1])
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    globals()[_pair[0]] = _mod


def configure():
    D56.configure()


def importance_table() -> np.ndarray:
    """Approximate per-class mean absolute SHAP values for the demo layout."""
    return np.array(
        [
            [0.185, 0.070, 0.135, 0.035, 0.075],
            [0.050, 0.020, 0.105, 0.065, 0.210],
            [0.100, 0.035, 0.040, 0.035, 0.020],
            [0.085, 0.010, 0.045, 0.035, 0.015],
            [0.012, 0.065, 0.055, 0.035, 0.020],
            [0.010, 0.010, 0.048, 0.000, 0.083],
            [0.057, 0.035, 0.040, 0.020, 0.000],
            [0.012, 0.072, 0.010, 0.025, 0.010],
            [0.008, 0.050, 0.050, 0.043, 0.000],
            [0.006, 0.057, 0.008, 0.038, 0.010],
            [0.006, 0.013, 0.018, 0.015, 0.030],
            [0.015, 0.010, 0.020, 0.010, 0.018],
        ],
        dtype=float,
    )


def simulate_feature_values(rng: np.random.Generator, n_samples: int) -> np.ndarray:
    base = rng.normal(size=(n_samples, len(STYLE["features"])))
    trend = rng.normal(size=(n_samples, 1))
    values = 0.68 * base + 0.32 * trend
    ranks = np.argsort(np.argsort(values, axis=0), axis=0)
    return ranks / (n_samples - 1)


def simulate_shap_values(rng: np.random.Generator, feature_values: np.ndarray,
                         importances: np.ndarray) -> list[np.ndarray]:
    n_samples, n_features = feature_values.shape
    class_ranges = np.asarray(STYLE["class_ranges"], float)
    directions = np.array(
        [
            [-1, -1, 1, 1, 1], [1, 1, -1, -1, 1], [-1, -1, 1, 1, -1],
            [1, 1, 1, -1, 1], [1, -1, -1, 1, 1], [-1, 1, 1, -1, -1],
            [1, -1, 1, 1, -1], [-1, 1, -1, 1, 1], [1, 1, -1, -1, -1],
            [-1, 1, 1, -1, 1], [1, -1, -1, 1, -1], [-1, 1, -1, 1, 1],
        ],
        dtype=float,
    )
    column_max = np.maximum(importances.max(axis=0), 1e-6)
    shap_by_class: list[np.ndarray] = []
    for class_idx, shap_range in enumerate(class_ranges):
        shap = np.zeros((n_samples, n_features), dtype=float)
        for feature_idx in range(n_features):
            strength = importances[feature_idx, class_idx] / column_max[class_idx]
            strength = np.clip(strength, 0.05, 1.0)
            centered = (feature_values[:, feature_idx] - 0.5) * 2.0
            nonlinear = 0.65 * centered + 0.35 * np.tanh(2.2 * centered)
            mode = rng.choice([-1.0, 1.0], size=n_samples, p=[0.52, 0.48])
            mode_shift = mode * shap_range * 0.13 * strength
            noise = rng.normal(scale=shap_range * (0.040 + 0.035 * strength),
                               size=n_samples)
            weak_pull = rng.normal(scale=shap_range * 0.012, size=n_samples)
            shap[:, feature_idx] = (
                directions[feature_idx, class_idx] * nonlinear * shap_range * 0.52 * strength
                + mode_shift + noise + weak_pull
            )
        shap_by_class.append(shap)
    return shap_by_class


def _nice_limit(value: float) -> float:
    for limit in (1.0, 2.0, 2.5, 3.0, 4.0, 5.0):
        if value <= limit:
            return limit
    return float(np.ceil(value))


def draw(fig, importances, shap_by_class, feature_values, *, features=None,
         classes=None, colors=None, ranges=None):
    importances = np.asarray(importances, float)
    features = list(features or STYLE["features"])
    classes = list(classes or STYLE["classes"])
    colors = list(colors or STYLE["colors"])
    if importances.shape != (len(features), len(classes)):
        raise ValueError("importances must be (n_features, n_classes)")
    if len(shap_by_class) != len(classes):
        raise ValueError("shap_by_class must have one matrix per class")
    feature_values = np.asarray(feature_values, float)
    if feature_values.ndim != 2 or feature_values.shape[1] != len(features):
        raise ValueError("feature_values must be (n_samples, n_features)")
    for shap in shap_by_class:
        shap = np.asarray(shap, float)
        if shap.shape != (feature_values.shape[0], len(features)):
            raise ValueError("each SHAP matrix must be (n_samples, n_features)")
    if ranges is None:
        if len(STYLE["class_ranges"]) == len(classes):
            ranges = list(STYLE["class_ranges"])
        else:
            ranges = [_nice_limit(float(np.abs(np.asarray(s)).max()) * 1.05)
                      for s in shap_by_class]

    layout = STYLE["layout"]
    left, bottom, width, height = (layout["left"], layout["bottom"],
                                   layout["width"], layout["height"])
    ax_imp = fig.add_axes([left, bottom, width, height])
    ax_imp.set_zorder(1)
    ax_imp.patch.set_alpha(0.0)
    components = {name: importances[:, idx] for idx, name in enumerate(classes)}
    D56.draw(ax_imp, features, components, xlabel=ctx.L("importance"),
             colors=colors, legend=False)
    for patch in ax_imp.patches:
        patch.set_alpha(0.48)
    ax_imp.set_xlim(0.0, float(importances.sum(axis=1).max()) * 1.05)
    ax_imp.xaxis.tick_top()
    ax_imp.xaxis.set_label_position("top")
    ax_imp.tick_params(axis="x", bottom=False, labelbottom=False, labelsize=12, pad=2)
    ax_imp.set_xlabel(ctx.L("importance"), fontsize=16, labelpad=14)
    ax_imp.tick_params(axis="y", labelsize=12, pad=8, length=0)
    ax_imp.spines["left"].set_visible(False)
    ax_imp.spines["right"].set_visible(False)
    ax_imp.spines["bottom"].set_visible(False)
    ax_imp.spines["top"].set_visible(True)
    ax_imp.spines["top"].set_linewidth(1.0)
    ax_imp.grid(axis="x", color="#222222", alpha=0.45, linewidth=0.75)

    panel_gap = STYLE["panel_gap"]
    panel_width = (width - panel_gap * (len(classes) - 1)) / len(classes)
    for class_idx, class_name in enumerate(classes):
        ax = fig.add_axes([left + class_idx * (panel_width + panel_gap),
                           bottom, panel_width, height])
        ax.set_zorder(3)
        ax.patch.set_alpha(0.0)
        D57.draw(ax, features, shap_by_class[class_idx], feature_values,
                 xlabel=ctx.L("shap_value"), colorbar=False, invert_y=False,
                 seed=100 + class_idx)
        half = float(ranges[class_idx])
        ax.set_xlim(-half, half)
        ax.set_ylim(ax_imp.get_ylim())
        ax.set_xticks([-half, 0.0, half])
        ax.set_xticklabels([f"{-half:g}", "0", f"{half:g}"], fontsize=9)
        ax.tick_params(axis="x", length=4, pad=2)
        ax.tick_params(axis="y", left=False, labelleft=False)
        ax.spines["left"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["top"].set_visible(False)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.grid(False)
        ax.set_xlabel(ctx.L("shap_value"), fontsize=11, labelpad=2)

    cmap = LinearSegmentedColormap.from_list("feature_value", D57.STYLE["cmap"])
    norm = Normalize(vmin=float(feature_values.min()), vmax=float(feature_values.max()))
    cax = fig.add_axes([0.925, bottom + 0.050, 0.012, height - 0.080])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_ticks([])
    cbar.outline.set_linewidth(0.8)
    cbar.ax.text(2.2, 1.0, ctx.L("high"), transform=cbar.ax.transAxes,
                 ha="left", va="center", fontsize=10)
    cbar.ax.text(2.2, 0.0, ctx.L("low"), transform=cbar.ax.transAxes,
                 ha="left", va="center", fontsize=10)
    cbar.ax.set_ylabel(ctx.L("value"), rotation=90, labelpad=28, fontsize=11)

    handles = [Patch(facecolor=color, edgecolor=color, alpha=0.48, label=name)
               for name, color in zip(classes, colors)]
    ax_imp.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.50, 1.16),
                  ncol=len(classes), handlelength=1.8, columnspacing=1.6, fontsize=12)
    return ax_imp


def demo_data():
    rng = np.random.default_rng(42)
    importances = importance_table()
    feature_values = simulate_feature_values(rng, n_samples=260)
    shap_by_class = simulate_shap_values(rng, feature_values, importances)
    return importances, shap_by_class, feature_values


def main():
    configure()
    importances, shap_by_class, feature_values = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, importances, shap_by_class, feature_values)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
