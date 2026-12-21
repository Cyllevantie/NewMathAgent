# -*- coding: utf-8 -*-
"""SHAP 组合图：特征重要性条形图 + 蜂群归因分布图。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'
plt.rcParams['axes.labelcolor'] = '#1F2937'
plt.rcParams['font.size'] = 9.5

CMAP = get_colormap()
PALETTE = get_palette('auto')

INK = '#1F2937'
LINE = '#475569'
GRID = '#E2E8F0'


def _clean_axes(ax, grid_axis='x'):
    """统一坐标轴外观：隐藏上/右脊，浅色网格。"""
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)
    ax.tick_params(axis='both', labelsize=9, length=3, width=0.8)


def _demo_data(seed=42):
    """合成 SHAP 演示数据：7 个特征、180 个样本。"""
    rng = np.random.default_rng(seed)
    n, k = 180, 7
    X = rng.normal(size=(n, k))
    # 让不同特征具有不同量级的贡献
    scale = np.array([1.15, 0.85, 0.62, 0.45, 0.30, 0.20, 0.12])
    contrib = X * scale + rng.normal(scale=0.05, size=(n, k))
    features = [f'特征 {i + 1}' for i in range(k)]
    return features, contrib, X


def shap_combo(fig, features, contributions, feature_values=None, top_n=6, seed=0):
    """双面板归因视图：平均 |贡献| 条形图 + 蜂群分布图。"""
    c = np.asarray(contributions, float)
    if c.ndim == 3:
        c = c[:, :, 0]
    fv = None if feature_values is None else np.asarray(feature_values, float)
    if fv is not None and fv.ndim == 3:
        fv = fv[:, :, 0]

    importance = np.mean(np.abs(c), axis=0)
    order = np.argsort(importance)[::-1][:max(1, int(top_n))]

    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.65], wspace=0.10)
    ax_bar = fig.add_subplot(gs[0, 0])
    ax_swarm = fig.add_subplot(gs[0, 1])

    # ---- 左：平均 |贡献| 条形图 ----
    y = np.arange(len(order))
    bar_color = PALETTE[0] if len(PALETTE) else '#1D4ED8'
    ax_bar.barh(y, importance[order], color=bar_color, edgecolor=INK,
                linewidth=0.5, height=0.62, zorder=3)
    ax_bar.set_yticks(y)
    ax_bar.set_yticklabels([features[i] for i in order], fontsize=9.5)
    ax_bar.invert_yaxis()
    ax_bar.set_xlabel('平均绝对贡献 |SHAP 值|', fontsize=9.5)
    _clean_axes(ax_bar, grid_axis='x')

    # ---- 右：蜂群分布图 ----
    rng = np.random.default_rng(seed)
    if fv is None:
        vmax = max(1e-12, float(np.nanmax(np.abs(c[:, order]))))
        norm = mpl.colors.Normalize(-vmax, vmax)
        color_label = '贡献值'
    else:
        norm = mpl.colors.Normalize(float(np.nanmin(fv[:, order])),
                                    float(np.nanmax(fv[:, order])))
        color_label = '特征取值'

    for rank, fi in enumerate(order):
        x = c[:, fi]
        jitter = rng.uniform(-0.28, 0.28, len(x))
        color = fv[:, fi] if fv is not None else x
        ax_swarm.scatter(x, np.full(len(x), rank) + jitter, c=color, cmap=CMAP,
                         norm=norm, s=8, alpha=0.68, linewidth=0, rasterized=True,
                         zorder=3)

    ax_swarm.axvline(0, color=LINE, lw=0.9, zorder=2)
    ax_swarm.set_yticks(y)
    ax_swarm.set_yticklabels([features[i] for i in order], fontsize=9.5)
    ax_swarm.invert_yaxis()
    ax_swarm.set_xlabel('SHAP 贡献值', fontsize=9.5)
    _clean_axes(ax_swarm, grid_axis='x')

    sm = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
    sm.set_array([])
    cb = fig.colorbar(sm, ax=ax_swarm, label=color_label, shrink=0.82, pad=0.02)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    cb.ax.tick_params(labelsize=8.5)
    cb.outline.set_edgecolor('#334155')
    cb.outline.set_linewidth(0.8)

    return ax_bar, ax_swarm


def main():
    cid = 'shap_combo'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    features, contrib, fv = _demo_data(seed=42)

    fig = plt.figure(figsize=(9.2, 4.6), dpi=200)
    shap_combo(fig, features, contrib, fv, top_n=6, seed=0)

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
