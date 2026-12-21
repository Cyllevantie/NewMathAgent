# -*- coding: utf-8 -*-
"""场分窗半小提琴 — 每个时间窗内中心区与表面区的分布差（半小提琴 + 雨云图）"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

INK = '#1F2937'
SPINE = '#334155'
GRID = '#E2E8F0'


def _kde_curve(vals, grid, bw_scale=1.0):
    """Return a smooth density estimate on `grid` (robust to tiny samples)."""
    vals = np.asarray(vals, float)
    vals = vals[np.isfinite(vals)]
    if vals.size < 3 or np.ptp(vals) <= 0:
        return np.zeros_like(grid)
    try:
        kde = gaussian_kde(vals, bw_method=0.35 * bw_scale)
        d = kde(grid)
    except Exception:
        d = np.zeros_like(grid)
    return d


def split_raincloud(ax, groups, labels, xlabel=None, logx=False, xlim=None):
    """Draw a split half-violin (raincloud) chart.

    groups: dict {category_name: (left_values, right_values)}
    labels: [left_band_label, right_band_label]
    """
    cats = list(groups.keys())
    n = len(cats)
    all_vals = np.concatenate([np.concatenate([np.asarray(v, float).ravel()
                                               for v in groups[c]]) for c in cats])
    all_vals = all_vals[np.isfinite(all_vals)]
    if xlim is not None:
        lo, hi = float(xlim[0]), float(xlim[1])
    else:
        lo, hi = float(all_vals.min()), float(all_vals.max())
        pad = 0.06 * (hi - lo if hi > lo else 1.0)
        lo, hi = lo - pad, hi + pad

    if logx:
        grid = np.geomspace(max(lo, 1e-9), hi, 220)
    else:
        grid = np.linspace(lo, hi, 220)

    # global density scale so all violins share the same width reference
    dens_max = 0.0
    dens_cache = {}
    for c in cats:
        left, right = groups[c]
        dl = _kde_curve(left, grid)
        dr = _kde_curve(right, grid)
        dens_cache[c] = (dl, dr)
        dens_max = max(dens_max, dl.max(), dr.max())
    dens_max = dens_max if dens_max > 0 else 1.0

    half_w = 0.36
    rng = np.random.default_rng(42)

    for i, c in enumerate(cats):
        left, right = groups[c]
        dl, dr = dens_cache[c]
        y = i

        # ---- left half-violin (band 0) ----
        wl = half_w * (dl / dens_max)
        ax.fill_betweenx(grid, y - wl, y, color=PALETTE[0], alpha=0.55,
                         linewidth=0.0, zorder=2)
        ax.plot(y - wl, grid, color=PALETTE[0], linewidth=0.9, zorder=3)

        # ---- right half-violin (band 1) ----
        wr = half_w * (dr / dens_max)
        ax.fill_betweenx(grid, y, y + wr, color=PALETTE[1], alpha=0.55,
                         linewidth=0.0, zorder=2)
        ax.plot(y + wr, grid, color=PALETTE[1], linewidth=0.9, zorder=3)

        # ---- rain (jittered points) ----
        for vals, side, col in ((left, -1, PALETTE[0]), (right, 1, PALETTE[1])):
            v = np.asarray(vals, float)
            v = v[np.isfinite(v)]
            if v.size == 0:
                continue
            if v.size > 400:
                v = rng.choice(v, 400, replace=False)
            jit = rng.uniform(0.02, 0.16, size=v.size) * side
            ax.scatter(y + jit, v, s=6, color=col, alpha=0.35,
                       linewidths=0.0, zorder=4)

        # ---- median markers ----
        for vals, side, col in ((left, -1, PALETTE[0]), (right, 1, PALETTE[1])):
            v = np.asarray(vals, float)
            v = v[np.isfinite(v)]
            if v.size:
                med = float(np.median(v))
                ax.plot([y + side * 0.02, y + side * 0.20], [med, med],
                        color=col, linewidth=1.6, zorder=5)

    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(cats, fontsize=9.5, color=INK)
    ax.set_ylim(-0.6, n - 0.4)
    if logx:
        ax.set_xscale('log')
    ax.set_xlim(lo, hi)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10.5, color=INK)

    ax.grid(axis='x', color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color(SPINE)
        ax.spines[s].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9)

    # legend for the two spatial bands
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=PALETTE[0], alpha=0.55, edgecolor=PALETTE[0],
                     label=labels[0]),
               Patch(facecolor=PALETTE[1], alpha=0.55, edgecolor=PALETTE[1],
                     label=labels[1])]
    ax.legend(handles=handles, loc='lower right', frameon=False, fontsize=9.5)


def field_split_raincloud(ax, x, y, z, *, windows=None, bands=None,
                          n_windows=4, band_labels=None, time_unit='',
                          xlabel=None, logx=False, xlim=None, anomaly=False):
    """Split half-violins from a space-time field."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"z must be (len(y), len(x)); got {z.shape}")
    if anomaly:
        z = z - z.mean(axis=1, keepdims=True)

    if windows:
        pairs = [(float(a), float(b)) for a, b in windows]
    else:
        edges = np.linspace(float(y.min()), float(y.max()), max(2, n_windows + 1))
        pairs = [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]

    if bands is None:
        span = float(x.max()) - float(x.min())
        bands = [[float(x.min()), float(x.min()) + span / 3.0],
                 [float(x.max()) - span / 3.0, float(x.max())]]

    labels = list(band_labels or ['中心区', '表面区'])
    groups = {}
    for k, (t0, t1) in enumerate(pairs):
        upper = (y <= t1) if k == len(pairs) - 1 else (y < t1)
        rows = np.where((y >= t0) & upper)[0]
        tiled = []
        for a, b in bands:
            cols = np.where((x >= a) & (x <= b))[0]
            if len(rows) and len(cols):
                tiled.append(z[np.ix_(rows, cols)].ravel())
            else:
                tiled.append(np.array([], dtype=float))
        suffix = f' {time_unit}' if str(time_unit or '').strip() else ''
        groups[f'{t0:g}–{t1:g}{suffix}'] = (tiled[0], tiled[1])

    split_raincloud(ax, groups, labels=labels, xlabel=xlabel,
                    logx=logx, xlim=xlim)


def demo_data():
    rng = np.random.default_rng(42)
    nx, ny = 60, 120
    x = np.linspace(0.0, 1.0, nx)          # 归一化径向位置
    t = np.linspace(0.0, 48.0, ny)         # 时间 / h

    # 合成含水率场：中心区滞后、表面区先失水
    base = 0.42 * np.exp(-t[:, None] / 26.0)
    radial = 0.10 * (x[None, :] - 0.5) ** 2
    lag = 0.06 * np.exp(-t[:, None] / 18.0) * (1.0 - x[None, :])
    C = base + radial + lag + rng.normal(0.0, 0.012, size=(ny, nx))
    C = np.clip(C, 0.02, None)
    return {'x': x, 't': t, 'C': C, 'n_windows': 4,
            'xlabel': r'含水率 / (kg/kg)'}


def main():
    cid = 'field_split_raincloud'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = demo_data()
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')

    field_split_raincloud(
        ax, data['x'], data['t'], data['C'],
        n_windows=data['n_windows'],
        band_labels=['中心区', '表面区'],
        time_unit='h',
        xlabel=data['xlabel'],
        anomaly=False,
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
