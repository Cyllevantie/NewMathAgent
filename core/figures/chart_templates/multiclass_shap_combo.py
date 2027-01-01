# -*- coding: utf-8 -*-
"""多分类 SHAP 组合：左侧堆叠重要性条 + 右侧每类别 SHAP 蜂群面板。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from matplotlib.patches import Patch

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False

CMAP = get_colormap()
PALETTE = get_palette("auto")

FEATURES = [f"特征 {i}" for i in range(1, 13)]
CLASSES = [f"类别 {i}" for i in range(1, 6)]
CLASS_COLORS = ["#ee8f9b", "#f2b79e", "#efcf86", "#bfd0c8", "#baddea"]
CLASS_RANGES = [5.0, 2.0, 2.5, 2.5, 2.5]

LAYOUT = {"left": 0.075, "bottom": 0.165, "width": 0.820, "height": 0.735}
PANEL_GAP = 0.044

SPINE_COLOR = "#334155"


# ----------------------------------------------------------------------------
# 数据生成
# ----------------------------------------------------------------------------
def importance_table() -> np.ndarray:
    """各类别平均绝对 SHAP 重要性（特征 x 类别）。"""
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
    base = rng.normal(size=(n_samples, len(FEATURES)))
    trend = rng.normal(size=(n_samples, 1))
    values = 0.68 * base + 0.32 * trend
    ranks = np.argsort(np.argsort(values, axis=0), axis=0)
    return ranks / (n_samples - 1)


def simulate_shap_values(rng: np.random.Generator, feature_values: np.ndarray,
                         importances: np.ndarray) -> list[np.ndarray]:
    n_samples, n_features = feature_values.shape
    class_ranges = np.asarray(CLASS_RANGES, float)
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


# ----------------------------------------------------------------------------
# 绘图
# ----------------------------------------------------------------------------
def _draw_stacked_importance(ax, importances, features, classes, colors):
    """左侧：水平堆叠重要性条（特征自上而下）。"""
    n_features = len(features)
    y = np.arange(n_features)
    left = np.zeros(n_features)
    for class_idx, color in enumerate(colors):
        vals = importances[:, class_idx]
        ax.barh(y, vals, left=left, height=0.72, color=color,
                edgecolor="white", linewidth=0.6, alpha=0.48, zorder=2)
        left = left + vals

    ax.set_yticks(y)
    ax.set_yticklabels(features, fontsize=11)
    ax.invert_yaxis()
    ax.set_ylim(n_features - 0.5, -0.5)
    ax.set_xlim(0.0, float(importances.sum(axis=1).max()) * 1.05)

    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.tick_params(axis="x", bottom=False, labelbottom=False, labelsize=10, pad=2)
    ax.set_xlabel("平均绝对 SHAP 重要性", fontsize=13, labelpad=12)
    ax.tick_params(axis="y", length=0, pad=8)

    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["top"].set_visible(True)
    ax.spines["top"].set_color(SPINE_COLOR)
    ax.spines["top"].set_linewidth(0.9)
    ax.grid(axis="x", color="#222222", alpha=0.35, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def _draw_beeswarm(ax, features, shap_matrix, feature_values, half_range, seed):
    """右侧：单类别 SHAP 蜂群面板。"""
    rng = np.random.default_rng(seed)
    n_features = len(features)
    norm = Normalize(vmin=float(feature_values.min()),
                     vmax=float(feature_values.max()))

    for feature_idx in range(n_features):
        x = shap_matrix[:, feature_idx]
        # 蜂群纵向抖动：按 x 值分箱，箱内均匀铺开
        n_bins = 40
        edges = np.linspace(-half_range, half_range, n_bins + 1)
        bin_idx = np.clip(np.digitize(x, edges) - 1, 0, n_bins - 1)
        jitter = np.zeros_like(x)
        for b in range(n_bins):
            mask = bin_idx == b
            count = int(mask.sum())
            if count == 0:
                continue
            spread = min(0.34, 0.012 * count)
            offsets = np.linspace(-spread, spread, count)
            rng.shuffle(offsets)
            jitter[mask] = offsets
        y = feature_idx + jitter
        ax.scatter(x, y, c=feature_values[:, feature_idx], cmap=CMAP, norm=norm,
                   s=7, linewidths=0.0, alpha=0.85, zorder=3)

    ax.axvline(0.0, color="#94a3b8", linewidth=0.7, linestyle="--", zorder=1)
    ax.set_yticks(np.arange(n_features))
    ax.set_yticklabels([])
    ax.set_ylim(n_features - 0.5, -0.5)
    ax.set_xlim(-half_range, half_range)
    ax.set_xticks([-half_range, 0.0, half_range])
    ax.set_xticklabels([f"{-half_range:g}", "0", f"{half_range:g}"], fontsize=9)
    ax.tick_params(axis="x", length=4, pad=2)
    ax.tick_params(axis="y", left=False, labelleft=False)

    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["top"].set_visible(False)
    ax.spines["bottom"].set_color(SPINE_COLOR)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.grid(False)
    ax.set_xlabel("SHAP 值", fontsize=10.5, labelpad=2)


def draw(fig, importances, shap_by_class, feature_values, *,
         features=None, classes=None, colors=None, ranges=None):
    importances = np.asarray(importances, float)
    features = list(features or FEATURES)
    classes = list(classes or CLASSES)
    colors = list(colors or CLASS_COLORS)
    feature_values = np.asarray(feature_values, float)

    if ranges is None:
        if len(CLASS_RANGES) == len(classes):
            ranges = list(CLASS_RANGES)
        else:
            ranges = [_nice_limit(float(np.abs(np.asarray(s)).max()) * 1.05)
                      for s in shap_by_class]

    left = LAYOUT["left"]
    bottom = LAYOUT["bottom"]
    width = LAYOUT["width"]
    height = LAYOUT["height"]

    # 左侧堆叠重要性条
    ax_imp = fig.add_axes([left, bottom, width, height])
    ax_imp.set_zorder(1)
    ax_imp.patch.set_alpha(0.0)
    _draw_stacked_importance(ax_imp, importances, features, classes, colors)

    # 右侧每类别蜂群面板
    panel_width = (width - PANEL_GAP * (len(classes) - 1)) / len(classes)
    for class_idx, class_name in enumerate(classes):
        ax = fig.add_axes([left + class_idx * (panel_width + PANEL_GAP),
                           bottom, panel_width, height])
        ax.set_zorder(3)
        ax.patch.set_alpha(0.0)
        _draw_beeswarm(ax, features, np.asarray(shap_by_class[class_idx], float),
                       feature_values, float(ranges[class_idx]),
                       seed=100 + class_idx)

    # 颜色条
    norm = Normalize(vmin=float(feature_values.min()),
                     vmax=float(feature_values.max()))
    cax = fig.add_axes([0.925, bottom + 0.050, 0.012, height - 0.080])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_ticks([])
    cbar.outline.set_linewidth(0.8)
    cbar.outline.set_edgecolor(SPINE_COLOR)
    cbar.ax.text(2.2, 1.0, "高", transform=cbar.ax.transAxes,
                 ha="left", va="center", fontsize=10)
    cbar.ax.text(2.2, 0.0, "低", transform=cbar.ax.transAxes,
                 ha="left", va="center", fontsize=10)
    cbar.ax.set_ylabel("特征值", rotation=90, labelpad=26, fontsize=11)

    # 图例
    handles = [Patch(facecolor=color, edgecolor=color, alpha=0.48, label=name)
               for name, color in zip(classes, colors)]
    ax_imp.legend(handles=handles, loc="lower center",
                  bbox_to_anchor=(0.50, 1.16), ncol=len(classes),
                  handlelength=1.8, columnspacing=1.6, fontsize=11,
                  frameon=False)
    return ax_imp


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def main():
    rng = np.random.default_rng(42)
    importances = importance_table()
    feature_values = simulate_feature_values(rng, n_samples=260)
    shap_by_class = simulate_shap_values(rng, feature_values, importances)

    fig = plt.figure(figsize=(11.8, 7.2), facecolor="#FFFFFF")
    draw(fig, importances, shap_by_class, feature_values)

    cid = "multiclass_shap_combo"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
