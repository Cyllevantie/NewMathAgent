# -*- coding: utf-8 -*-
"""分组云雨图：半小提琴密度 + 箱线 + 抖动散点。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'
plt.rcParams['legend.fontsize'] = 9.0
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0

PALETTE = get_palette('auto')
INK = '#1F2937'
WARN = '#EF4444'
GRID = '#E2E8F0'


def _kde_half(ax, values, y0, side, color, width=0.34):
    """水平雨云图的半小提琴：x 为数值，y 为密度。"""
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
    if side == 'up':
        ax.fill_between(grid, y0, y0 + d, color=color, alpha=0.30,
                        linewidth=0, zorder=1)
    else:
        ax.fill_between(grid, y0 - d, y0, color=color, alpha=0.30,
                        linewidth=0, zorder=1)


def raincloud_groups(ax, groups, *, xlabel=None, ylabel=None, sort=False,
                     reference=None, reference_label=None, logx=False,
                     seed=0, value_labels=False, value_fmt='{:.2f}'):
    """分组云雨图：半小提琴 + 箱线 + 抖动散点。"""
    names = list(groups)
    vals = [np.asarray(groups[n], float).ravel() for n in names]
    vals = [v[np.isfinite(v)] for v in vals]
    if sort:
        order = np.argsort([float(np.median(v)) if len(v) else np.inf
                            for v in vals])
        names = [names[i] for i in order]
        vals = [vals[i] for i in order]

    rng = np.random.default_rng(seed)
    n = len(names)
    for i, v in enumerate(vals):
        color = PALETTE[i % len(PALETTE)]
        if logx:
            v = v[v > 0]
        if len(v):
            _kde_half(ax, v, i, 'up', color)
            ax.scatter(v, i - 0.24 + rng.uniform(-0.055, 0.055, len(v)),
                       s=6.5, color=color, alpha=0.55, linewidth=0, zorder=3)
            q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75])
            ax.plot([q1, q3], [i, i], color=INK, lw=2.0,
                    solid_capstyle='butt', zorder=4)
            ax.plot([med, med], [i - 0.055, i + 0.055], color=INK, lw=1.1,
                    zorder=5)
            if value_labels:
                ax.annotate(value_fmt.format(med), xy=(q3, i),
                            xytext=(4, 0), textcoords='offset points',
                            va='center', ha='left', fontsize=8.5,
                            color=color, zorder=6)

    if reference is not None:
        ax.axvline(float(reference), color=WARN, lw=0.9, ls='--', zorder=0)
        if reference_label:
            ax.annotate(str(reference_label),
                        xy=(float(reference), n - 0.5), xytext=(3, -2),
                        textcoords='offset points', ha='left', va='top',
                        fontsize=9.0, color=WARN,
                        bbox={'facecolor': 'white', 'edgecolor': 'none',
                              'alpha': 0.9, 'pad': 0.4}, zorder=6)

    if logx:
        ax.set_xscale('log')
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(names)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_xlabel(xlabel or '数值')
    if ylabel:
        ax.set_ylabel(ylabel)

    ax.grid(axis='x', color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)


def demo_data():
    rng = np.random.default_rng(42)
    groups = {}
    for tt in (0, 12, 24, 36, 48):
        groups[f'时刻 {tt:g} h'] = rng.normal(2.2 - 0.035 * tt,
                                             0.18 + 0.002 * tt, 80)
    return {'groups': groups, 'reference': 0.15, 'reference_label': '判据 0.15'}


def main():
    cid = 'raincloud'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = demo_data()
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    raincloud_groups(ax, data['groups'],
                     xlabel=r'含水率 $w\ (\mathrm{kg/kg})$',
                     ylabel='干燥时刻',
                     reference=data['reference'],
                     reference_label=data['reference_label'],
                     value_labels=True, seed=42)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
