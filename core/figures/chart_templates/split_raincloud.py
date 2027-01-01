# -*- coding: utf-8 -*-
"""背靠背半小提琴：每个类别下对比两组分布（如中心区 vs 表面区）。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'
plt.rcParams['font.size'] = 9.5

INK = '#1F2937'
GRID = '#E2E8F0'


def _kde_half_h(ax, values, y0, side, color, width=0.34):
    """Horizontal half violin: density on y, value on x."""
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


def split_raincloud(ax, groups, labels=None, xlabel=None, colors=None,
                    legend=True, logx=False, xlim=None):
    """Back-to-back half violins per category."""
    names = list(groups)
    cols = list(colors) if colors else [PALETTE[0], PALETTE[1]]
    if len(cols) < 2:
        cols = cols + [PALETTE[1]]
    if labels is None:
        labels = ('A', 'B')

    for i, name in enumerate(names):
        left, right = groups[name]
        lv = np.asarray(left, float)
        rv = np.asarray(right, float)
        lv = lv[np.isfinite(lv)]
        rv = rv[np.isfinite(rv)]

        _kde_half_h(ax, lv, i, 'up', cols[0])
        _kde_half_h(ax, rv, i, 'down', cols[1])

        for vals in (lv, rv):
            if not len(vals):
                continue
            q1, med, q3 = np.quantile(vals, [0.25, 0.5, 0.75])
            ax.plot([med, med], [i - 0.30, i + 0.30], color=INK, lw=1.0, zorder=4)
            for q in (q1, q3):
                ax.plot([q, q], [i - 0.18, i + 0.18], color=INK, lw=0.55,
                        ls=(0, (3, 2)), zorder=3)

    if xlim is not None:
        ax.set_xlim(float(xlim[0]), float(xlim[1]))
    if logx:
        ax.set_xscale('log')

    ax.set_yticks(np.arange(len(names)))
    ax.set_yticklabels(names)
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xlabel(xlabel if xlabel is not None else '数值')

    ax.grid(axis='x', color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    if legend:
        handles = [Line2D([], [], color=cols[0], lw=2.0),
                   Line2D([], [], color=cols[1], lw=2.0)]
        ax.legend(handles, list(labels), loc='lower center',
                  bbox_to_anchor=(0.5, -0.28), ncol=2, frameon=False,
                  handlelength=1.8, columnspacing=1.2, fontsize=9.5)


def demo_data():
    rng = np.random.default_rng(42)
    groups = {}
    for i in range(3):
        groups[f'时段 {i + 1}'] = (
            rng.normal(1.8 - 0.2 * i, 0.2, 80),
            rng.normal(1.2 - 0.2 * i, 0.2, 80),
        )
    return {
        'groups': groups,
        'labels': ['中心区', '表面区'],
        'xlabel': '含水率 / (kg/kg)',
    }


def main():
    cid = 'split_raincloud'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = demo_data()

    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    split_raincloud(ax, data['groups'], labels=data['labels'],
                    xlabel=data['xlabel'],
                    colors=[PALETTE[0], PALETTE[1]])

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
