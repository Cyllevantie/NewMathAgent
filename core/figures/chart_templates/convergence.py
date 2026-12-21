# -*- coding: utf-8 -*-
"""convergence — 网格/步长/迭代收敛曲线（是否进入平台）"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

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
plt.rcParams['xtick.labelsize'] = 9.5
plt.rcParams['ytick.labelsize'] = 9.5
plt.rcParams['axes.labelsize'] = 10.5
plt.rcParams['legend.fontsize'] = 9.5

PALETTE = get_palette('auto')

INK = '#1F2937'
LINE = '#475569'
GRID = '#E2E8F0'
WARN = '#EF4444'


def _clean_axes(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.tick_params(direction='out', length=3.2, width=0.8, colors=INK)
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)


def convergence_panel(ax, resolution, values, *, reference=None,
                      xlabel=None, ylabel=None,
                      logx=False, logy=False,
                      normalize=False, band_pct=None,
                      vline=None, value_labels=False,
                      value_fmt='{:+.3f}', title=None):
    """Convergence curve with optional reference / tolerance band / delivery grid."""
    x = np.asarray(resolution, float)
    y = np.asarray(values, float)

    if normalize:
        if reference is None:
            raise ValueError('convergence normalize needs a reference value')
        y = y / float(reference)

    ax.plot(x, y, color=PALETTE[0], marker='o', ms=4.5, lw=1.3,
            markerfacecolor=PALETTE[0], markeredgecolor='#FFFFFF',
            markeredgewidth=0.7, zorder=3, label='数值解')

    center = 1.0 if normalize else (float(reference) if reference is not None else 0.0)

    if band_pct:
        half = abs(float(band_pct)) / 100.0 * (abs(center) if center else 1.0)
        ax.axhspan(center - half, center + half, color=GRID, alpha=0.85, zorder=0)

    if normalize or reference is not None:
        ax.axhline(center, color=LINE, ls='--', lw=0.9, zorder=1,
                   label='参考值' if not normalize else '归一化基准')

    if value_labels:
        xmax = float(np.nanmax(x))
        for xv, yv in zip(x, y):
            right = float(xv) >= xmax
            ax.annotate(str(value_fmt).format(float(yv)),
                        xy=(float(xv), float(yv)),
                        xytext=(-5 if right else 5, 6),
                        textcoords='offset points',
                        ha='right' if right else 'left',
                        va='bottom',
                        fontsize=8.8, color=LINE, zorder=5)

    if logx:
        ax.set_xscale('log')
        ax.set_xticks(x)
        ax.set_xticklabels([f'{v:g}' for v in x])
        ax.xaxis.set_minor_locator(mticker.NullLocator())

    if logy:
        ax.set_yscale('log')

    if isinstance(vline, dict) and vline.get('x') is not None:
        xv = float(vline['x'])
        ax.axvline(xv, color=WARN, ls=':', lw=1.1, zorder=2)
        if vline.get('label'):
            ax.annotate(str(vline['label']), xy=(xv, 1.01),
                        xycoords=('data', 'axes fraction'),
                        xytext=(0, 0), textcoords='offset points',
                        ha='center', va='bottom',
                        fontsize=9.0, color=WARN)

    ax.set_xlabel(xlabel or '网格分辨率')
    ax.set_ylabel(ylabel or '干燥时间 / h')
    _clean_axes(ax)

    if title:
        ax.set_title(title, loc='left', fontweight='bold', pad=4)

    return ax


def demo_data():
    return {
        'resolution': [40, 80, 160, 320],
        'values': [57.66, 57.40, 57.29, 57.25],
        'reference': 57.40,
        'xlabel': '径向节点数 $N$',
        'ylabel': '干燥时间 / h',
        'band_pct': 0.5,
        'vline': {'x': 320, 'label': '交付网格 $N=320$'},
    }


def main():
    cid = 'convergence'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = demo_data()

    fig, ax = plt.subplots(figsize=(6.3, 4.0))
    convergence_panel(
        ax,
        data['resolution'],
        data['values'],
        reference=data['reference'],
        xlabel=data['xlabel'],
        ylabel=data['ylabel'],
        band_pct=data['band_pct'],
        vline=data['vline'],
        value_labels=True,
        value_fmt='{:.2f}',
        logx=True,
    )

    ax.legend(frameon=False, loc='upper right', handlelength=1.8,
              borderaxespad=0.4)

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
