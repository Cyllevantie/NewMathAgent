# -*- coding: utf-8 -*-
"""相关矩阵 + 半边小提琴 (split-violin correlation matrix)."""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
from matplotlib.patches import Rectangle

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Global style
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

PALETTE = get_palette('auto')
INK = '#1F2937'


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def _kde_half(ax, values, x0, side, color, width=0.34):
    """Draw a half-violin (KDE) on one side of x0."""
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
        ax.fill_betweenx(grid, x0 - d, x0, color=color, alpha=0.35,
                         linewidth=0, zorder=1)
        ax.plot(x0 - d, grid, color=color, lw=0.9, zorder=2)
    else:
        ax.fill_betweenx(grid, x0, x0 + d, color=color, alpha=0.35,
                         linewidth=0, zorder=1)
        ax.plot(x0 + d, grid, color=color, lw=0.9, zorder=2)


def _draw_split_violin_corr(fig, features, groups, corr_matrix=None):
    """Lower-triangle correlation matrix with split violins on the diagonal."""
    names = list(groups)
    if len(names) < 2:
        raise ValueError('need at least two groups for split violins')
    mats = [np.asarray(groups[n], float) for n in names]
    k = len(features)
    if any(m.ndim != 2 or m.shape[1] != k for m in mats):
        raise ValueError('each group must be (n_group, n_features)')

    allv = np.vstack(mats)
    corr = (np.asarray(corr_matrix, float) if corr_matrix is not None
            else np.corrcoef(allv, rowvar=False))
    if corr.shape != (k, k):
        raise ValueError('corr_matrix must be (n_features, n_features)')

    cols = [PALETTE[i % len(PALETTE)] for i in range(len(names))]
    cmap = mpl.colormaps['RdBu_r']

    gs = fig.add_gridspec(k, k, hspace=0.06, wspace=0.06,
                          left=0.06, right=0.98, top=0.94, bottom=0.06)

    for i in range(k):
        for j in range(k):
            ax = fig.add_subplot(gs[i, j])
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(False)

            if i > j:
                # correlation cell
                val = corr[i, j]
                ax.add_patch(Rectangle((0, 0), 1, 1,
                                       color=cmap((val + 1) / 2), lw=0))
                ax.text(0.5, 0.5, f'{val:.2f}', ha='center', va='center',
                        fontsize=9.5,
                        color='white' if abs(val) > 0.6 else INK)
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)

            elif i == j:
                # split violin on diagonal
                vals1, vals2 = mats[0][:, i], mats[1][:, i]
                lo = float(np.nanmin(np.r_[vals1, vals2]))
                hi = float(np.nanmax(np.r_[vals1, vals2]))
                if hi <= lo:
                    hi = lo + 1e-9
                pad = 0.08 * (hi - lo)
                ax.set_xlim(0, 1)
                ax.set_ylim(lo - pad, hi + pad)

                _kde_half(ax, vals1, 0.5, 'left', cols[0], width=0.34)
                _kde_half(ax, vals2, 0.5, 'right', cols[1], width=0.34)

                for vals, side in ((vals1, -0.02), (vals2, 0.02)):
                    q = np.quantile(vals, [0.25, 0.5, 0.75])
                    ax.plot([0.5 + side, 0.5 + side], [q[0], q[2]],
                            color=INK, lw=1.0, zorder=3)
                    ax.plot([0.5 + side - 0.03, 0.5 + side + 0.03],
                            [q[1], q[1]], color=INK, lw=1.0, zorder=3)

                ax.text(0.5, 0.97, features[i], ha='center', va='top',
                        transform=ax.transAxes, fontsize=9.5,
                        fontweight='bold', color=INK)
            else:
                ax.axis('off')

    return gs, names, cols


# ----------------------------------------------------------------------------
# Demo data
# ----------------------------------------------------------------------------
def demo_data():
    rng = np.random.default_rng(42)
    feats = ['C', 'dC/dr', 'T', 'maxC', 'meanC']
    g1 = rng.normal(size=(60, len(feats)))
    g2 = g1 * 0.8 + rng.normal(0, 0.5, g1.shape)
    return {'features': feats, 'groups': {'前期': g1, '后期': g2}}


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    data = demo_data()
    fig = plt.figure(figsize=(7.2, 6.6), dpi=200)

    gs, names, cols = _draw_split_violin_corr(
        fig, data['features'], data['groups'])

    # Legend for the two groups (split-violin halves)
    handles = [Rectangle((0, 0), 1, 1, color=cols[i], alpha=0.55, lw=0)
               for i in range(len(names))]
    fig.legend(handles, names, loc='upper center', ncol=len(names),
               frameon=False, fontsize=10, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.2, columnspacing=1.6)

    # Colorbar for the correlation matrix
    cax = fig.add_axes([0.30, 0.015, 0.40, 0.018])
    sm = mpl.cm.ScalarMappable(cmap=mpl.colormaps['RdBu_r'],
                               norm=mpl.colors.Normalize(vmin=-1, vmax=1))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
    cb.set_ticks([-1, -0.5, 0, 0.5, 1])
    cb.ax.tick_params(labelsize=8.5, length=2.5, width=0.6)
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor('#334155')
    cb.set_label('Pearson 相关系数 $r$', fontsize=9.5, labelpad=4)

    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1
                    else 'split_violin_corr_matrix.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
