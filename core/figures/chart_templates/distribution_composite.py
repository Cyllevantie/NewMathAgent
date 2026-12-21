# -*- coding: utf-8 -*-
"""分布总装图 — 堆叠构成 + 雨云图 + 箱线图 三联复合面板。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

INK = '#1F2937'
SPINE = '#334155'
GRID = '#E2E8F0'


def _clean(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color(SPINE)
        ax.spines[s].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9, width=0.8)
    ax.grid(axis='y', color=GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)


def _kde_half(ax, values, x0, side, color, width=0.32):
    vals = np.asarray(values, float)
    vals = vals[np.isfinite(vals)]
    if len(vals) < 5 or np.std(vals) <= 0:
        return
    try:
        from scipy.stats import gaussian_kde
        kde = gaussian_kde(vals)
        grid = np.linspace(vals.min(), vals.max(), 220)
        d = np.asarray(kde(grid), float)
        d = d / max(d.max(), 1e-12) * width
    except Exception:
        hist, edges = np.histogram(vals, bins=24, density=True)
        grid = 0.5 * (edges[:-1] + edges[1:])
        d = hist / max(hist.max(), 1e-12) * width
    if side == 'left':
        ax.fill_betweenx(grid, x0 - d, x0, color=color, alpha=0.30, linewidth=0, zorder=1)
    else:
        ax.fill_betweenx(grid, x0, x0 + d, color=color, alpha=0.30, linewidth=0, zorder=1)


def _stacked_composition(ax, cats, components, normalize=False):
    names = list(components.keys())
    mat = np.array([np.asarray(components[k], float) for k in names])
    if normalize:
        tot = mat.sum(axis=0)
        tot[tot == 0] = 1.0
        mat = mat / tot
    x = np.arange(len(cats))
    bottom = np.zeros(len(cats))
    for i, name in enumerate(names):
        c = PALETTE[i % len(PALETTE)]
        ax.bar(x, mat[i], bottom=bottom, width=0.62, color=c, alpha=0.88,
               edgecolor='#FFFFFF', linewidth=0.7, label=name, zorder=2)
        bottom = bottom + mat[i]
    ax.set_xticks(x, cats)
    ax.set_ylabel('组分占比' if normalize else '组分含量')
    ax.set_ylim(0, bottom.max() * 1.18 if bottom.max() > 0 else 1)
    ax.legend(frameon=False, fontsize=8.5, loc='upper right', ncol=1,
              handlelength=1.2, labelspacing=0.35)
    _clean(ax)


def _raincloud(ax, obs):
    cols = [PALETTE[i % len(PALETTE)] for i in range(len(obs))]
    for i, (name, vals) in enumerate(obs.items()):
        vals = np.asarray(vals, float)
        _kde_half(ax, vals, float(i), 'right', cols[i], width=0.32)
        rng = np.random.default_rng(i + 42)
        ax.scatter(np.full(len(vals), i) + rng.uniform(-0.06, 0.06, len(vals)), vals,
                   s=7, color=cols[i], alpha=0.5, linewidth=0, zorder=3)
        q = np.quantile(vals, [0.25, 0.5, 0.75])
        ax.plot([i - 0.05, i + 0.05], [q[1], q[1]], color=INK, lw=1.3, zorder=4)
        ax.plot([i, i], [q[0], q[2]], color=INK, lw=0.9, zorder=4)
    ax.set_xticks(range(len(obs)), list(obs))
    ax.set_ylabel('观测值')
    _clean(ax)


def _boxplot(ax, obs):
    arrays = [np.asarray(v, float) for v in obs.values()]
    bp = ax.boxplot(arrays, tick_labels=list(obs), widths=0.45, showfliers=False,
                    patch_artist=True, medianprops=dict(color=INK, linewidth=1.3),
                    whiskerprops=dict(color=SPINE, linewidth=0.9),
                    capprops=dict(color=SPINE, linewidth=0.9),
                    boxprops=dict(linewidth=0.9, edgecolor=SPINE))
    for i, patch in enumerate(bp['boxes']):
        patch.set_facecolor(PALETTE[i % len(PALETTE)])
        patch.set_alpha(0.55)
    ax.set_ylabel('观测值')
    ax.tick_params(axis='x', labelrotation=30)
    _clean(ax)


def main():
    cid = 'distribution_composite'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    rng = np.random.default_rng(42)
    categories = [f'阶段 {i + 1}' for i in range(4)]
    components = {
        '组分 A': rng.uniform(1, 3, 4),
        '组分 B': rng.uniform(1, 3, 4),
        '组分 C': rng.uniform(1, 3, 4),
    }
    observations = {f'组 {i + 1}': rng.normal(i * 0.3, 1, 80) for i in range(4)}

    fig = plt.figure(figsize=(10.6, 4.2), facecolor='#FFFFFF')
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.25, 0.9], wspace=0.35)

    ax1 = fig.add_subplot(gs[0, 0])
    _stacked_composition(ax1, categories, components, normalize=False)
    ax1.set_title('(a) 组分构成', loc='left', fontweight='bold', fontsize=10.5, pad=6)

    ax2 = fig.add_subplot(gs[0, 1])
    _raincloud(ax2, observations)
    ax2.set_title('(b) 分布雨云图', loc='left', fontweight='bold', fontsize=10.5, pad=6)

    ax3 = fig.add_subplot(gs[0, 2])
    _boxplot(ax3, observations)
    ax3.set_title('(c) 组间比较', loc='left', fontweight='bold', fontsize=10.5, pad=6)

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
