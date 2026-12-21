# -*- coding: utf-8 -*-
"""paired_raincloud — 配对云雨图：同一对象前后测，同时展示原始点、分布与配对效应。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')

INK = '#1F2937'
MUTED = '#94A3B8'
SPINE = '#334155'


# ----------------------------------------------------------------------------
# 绘图辅助
# ----------------------------------------------------------------------------
def _kde_half(ax, values, x0, side, color, width=0.28):
    """在 x0 处绘制半侧核密度（云）。"""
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
        ax.fill_betweenx(grid, x0 - d, x0, color=color, alpha=0.30,
                         linewidth=0, zorder=1)
    else:
        ax.fill_betweenx(grid, x0, x0 + d, color=color, alpha=0.30,
                         linewidth=0, zorder=1)


def _clean_axes(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9.5, width=0.8, length=3.5)


def paired_raincloud(ax, before, after, *, labels=None, xlabel=None, ylabel=None,
                     seed=0, max_lines=24, point_size=None,
                     median_lw=1.2, pair_lw=0.45):
    """配对云雨图：半小提琴 + 原始点 + 箱线 + 配对连线。"""
    before = np.asarray(before, float)
    after = np.asarray(after, float)
    if before.shape != after.shape:
        raise ValueError('before/after must have the same paired length')

    labels = tuple(labels or ('处理前', '处理后'))
    cols = [PALETTE[0], PALETTE[1]]
    rng = np.random.default_rng(seed)
    xs = [0.0, 1.0]

    if point_size is None:
        point_size = max(4.0, min(7.0, 70.0 / max(int(before.size), 1)))
    point_size = float(point_size)

    for j, (vals, x0, side) in enumerate(((before, xs[0], 'left'),
                                          (after, xs[1], 'right'))):
        _kde_half(ax, vals, x0, side, cols[j])
        jitter = rng.uniform(-0.045, 0.045, len(vals))
        ax.scatter(np.full(len(vals), x0) + jitter, vals, s=point_size,
                   color=cols[j], alpha=0.55, linewidth=0, zorder=3)
        q = np.quantile(vals, [0.25, 0.5, 0.75])
        ax.plot([x0 - 0.055, x0 + 0.055], [q[1], q[1]], color=INK,
                lw=float(median_lw), zorder=4)
        ax.plot([x0, x0], [q[0], q[2]], color=INK, lw=1.0, zorder=4)
        ax.scatter([x0], [q[1]], s=14, facecolor='white', edgecolor=INK, zorder=5)

    pairs = list(zip(before, after))
    if max_lines is not None and len(pairs) > int(max_lines) > 0:
        picks = np.linspace(0, len(pairs) - 1, int(max_lines)).round().astype(int)
        pairs = [pairs[i] for i in sorted(set(picks.tolist()))]
    for b, a in pairs:
        ax.plot(xs, [b, a], color=MUTED, alpha=0.18, lw=float(pair_lw), zorder=0)

    ax.set_xticks(xs, list(labels))
    ax.set_xlim(-0.65, 1.65)
    ax.set_xlabel(xlabel or '', fontsize=10.5)
    ax.set_ylabel(ylabel or '测量值', fontsize=10.5)
    _clean_axes(ax)
    return ax


# ----------------------------------------------------------------------------
# 数据与主流程
# ----------------------------------------------------------------------------
def demo_data():
    rng = np.random.default_rng(42)
    before = rng.normal(1.9, 0.18, 60)
    after = before - rng.normal(0.7, 0.12, 60)
    return {
        'before': before,
        'after': after,
        'labels': ['处理前', '处理后'],
        'ylabel': r'含水率 $w\ (\%)$',
    }


def main():
    data = demo_data()

    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    paired_raincloud(ax, data['before'], data['after'],
                     labels=data['labels'], ylabel=data['ylabel'],
                     seed=42, max_lines=24)

    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else 'paired_raincloud.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
