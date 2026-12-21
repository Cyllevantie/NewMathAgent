# -*- coding: utf-8 -*-
"""多时刻剖面族 — 沿一个空间/时间切片比较多个时刻或位置"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Global style
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC', 'PingFang SC', 'DejaVu Sans'
]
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
plt.rcParams['legend.fontsize'] = 9.0
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0

PALETTE = get_palette('auto')

INK = '#1F2937'
LINE = '#475569'
GRID = '#E2E8F0'
WARN = '#EF4444'

LINESTYLES = ['-', '--', ':', '-.', (0, (3, 1, 1, 1, 1, 1)), (0, (6, 1, 1, 1))]
MARKERS = ['o', 's', '^', 'D', 'v', 'P', 'X', '*']


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def demo_data():
    """Synthetic radial moisture profiles at several drying times."""
    rng = np.random.default_rng(42)
    r = np.linspace(0.0, 5.0, 121)
    times = (0, 12, 24, 36, 48, 60)
    series = {}
    for tt in times:
        base = 0.05 + 2.5 * np.exp(-((r - 2.0) ** 2) / 0.55) * np.exp(-tt / 32.0)
        noise = rng.normal(0.0, 0.012, size=r.shape) * np.exp(-tt / 60.0)
        series[f'{tt:g} h'] = np.clip(base + noise, 0.02, None)
    return {'r': r, 'series': series}


# ----------------------------------------------------------------------------
# Panel renderer
# ----------------------------------------------------------------------------
def profile_panel(ax, x, series, *, xlabel=None, ylabel=None,
                  logy=False, logx=False, direct=True, markers=True,
                  markevery=8, legend=False, colors=None,
                  legend_loc='best', legend_ncol=1,
                  divide_by_value=None, normalize=None,
                  ylim=None, hline=None, hline_label=None,
                  annotations=None, stat_note=None, callouts=None):
    """Render several radial/time profiles with direct end labels."""
    x = np.asarray(x, float)
    if np.any(np.diff(x) <= 0):
        raise ValueError('profile x must be strictly increasing')

    cols = list(colors) if colors else [PALETTE[i % len(PALETTE)]
                                        for i in range(len(series))]

    for i, (label, ys) in enumerate(series.items()):
        ys = np.asarray(ys, float)
        if divide_by_value not in (None, 0):
            ys = ys / float(divide_by_value)
        if str(normalize or '').lower() == 'max':
            peak = float(np.nanmax(np.abs(ys)))
            if peak:
                ys = ys / peak

        color = cols[i % len(cols)]
        ax.plot(
            x, ys,
            color=color,
            linestyle=LINESTYLES[i % len(LINESTYLES)],
            marker=MARKERS[i % len(MARKERS)] if markers else None,
            markersize=4.2,
            markevery=markevery,
            linewidth=1.4,
            label=str(label),
            zorder=3,
        )
        if direct and np.isfinite(ys[-1]):
            ax.annotate(
                str(label), xy=(x[-1], ys[-1]), xytext=(5, 0),
                textcoords='offset points', va='center', ha='left',
                fontsize=9.0, color=color, clip_on=False,
            )

    if logy:
        ax.set_yscale('log')
    if logx:
        ax.set_xscale('log')
    if ylim is not None:
        ax.set_ylim(float(ylim[0]), float(ylim[1]))
    if direct:
        ax.set_xlim(float(x[0]), float(x[-1]) * 1.14)

    if hline is not None:
        ax.axhline(float(hline), color=LINE, lw=0.8, ls='--', zorder=1)
        if hline_label:
            ax.annotate(
                str(hline_label), xy=(x[-1], float(hline)), xytext=(-2, 3),
                textcoords='offset points', ha='right', va='bottom',
                fontsize=8.5, color=LINE,
            )

    ax.set_xlabel(xlabel or r'距中心距离 $r\ (\mathrm{cm})$')
    ax.set_ylabel(ylabel or r'含水率 $w\ (\mathrm{kg/kg})$')

    if legend and not direct:
        ax.legend(loc=legend_loc, ncol=legend_ncol, frameon=False)

    for item in annotations or []:
        try:
            px, py = float(item['x']), float(item['y'])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(item.get('color') or WARN)
        if item.get('marker'):
            ax.scatter([px], [py], s=float(item.get('size') or 22),
                       color=color, edgecolor='white', linewidth=0.4, zorder=5)
        if item.get('text'):
            ax.annotate(
                str(item['text']), xy=(px, py),
                xytext=(float(item.get('dx', 4)), float(item.get('dy', 4))),
                textcoords='offset points',
                ha=str(item.get('ha', 'left')), va=str(item.get('va', 'center')),
                fontsize=8.5, color=color, zorder=6,
                bbox={'facecolor': 'white', 'edgecolor': 'none',
                      'alpha': 0.95, 'pad': 0.6},
            )

    for item in callouts or []:
        try:
            px, py = float(item['x']), float(item['y'])
        except (KeyError, TypeError, ValueError):
            continue
        col = str(item.get('color') or INK)
        if item.get('marker', True):
            ax.scatter([px], [py],
                       marker=str(item.get('marker_shape') or 'o'),
                       s=float(item.get('size') or 26),
                       color=str(item.get('marker_color') or col),
                       edgecolor='white', linewidth=0.55, zorder=6)
        label = str(item.get('text') or '').strip()
        if label:
            dx = float(item.get('dx', 8))
            dy = float(item.get('dy', 8))
            rad = float(item.get('rad', 0.12))
            ax.annotate(
                label, xy=(px, py), xytext=(dx, dy),
                textcoords='offset points',
                ha=str(item.get('ha', 'left' if dx >= 0 else 'right')),
                va=str(item.get('va', 'bottom' if dy >= 0 else 'top')),
                fontsize=8.5, color=col, zorder=7,
                arrowprops={'arrowstyle': '-|>', 'lw': 0.65, 'color': LINE,
                            'connectionstyle': f'arc3,rad={rad}',
                            'shrinkA': 2, 'shrinkB': 3},
                bbox={'facecolor': 'white', 'edgecolor': 'none',
                      'alpha': 0.85, 'pad': 0.5},
            )

    if stat_note:
        text = stat_note.strip() if isinstance(stat_note, str) else \
            '\n'.join(str(s).strip() for s in stat_note if str(s).strip())
        if text:
            ax.text(0.03, 0.96, text, transform=ax.transAxes,
                    ha='left', va='top', fontsize=9.0, color=INK,
                    bbox={'facecolor': 'white', 'edgecolor': 'none',
                          'alpha': 0.82, 'pad': 1.0},
                    zorder=7)

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)
    return ax


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    cid = 'profiles'
    out_path = (
        os.environ.get('NMA_FIG_OUT_PNG')
        or os.environ.get('NMA_FIG_OUT_PDF')
        or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png')
    )

    data = demo_data()

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    fig.subplots_adjust(left=0.11, right=0.86, top=0.94, bottom=0.14)

    profile_panel(
        ax,
        data['r'],
        data['series'],
        xlabel=r'距中心距离 $r\ (\mathrm{cm})$',
        ylabel=r'含水率 $w\ (\mathrm{kg/kg})$',
        direct=True,
        markers=True,
        markevery=10,
        legend=False,
        hline=0.05,
        hline_label=r'平衡含水率 $w_{\mathrm{eq}}$',
        callouts=[
            {
                'x': 2.0, 'y': 2.55, 'text': r'初始峰值 $t=0\ \mathrm{h}$',
                'dx': 14, 'dy': 16, 'color': PALETTE[0], 'rad': -0.18,
            },
            {
                'x': 2.0, 'y': 0.62, 'text': r'$t=60\ \mathrm{h}$ 剖面趋平',
                'dx': 18, 'dy': -18, 'color': PALETTE[5 % len(PALETTE)],
                'rad': 0.18,
            },
        ],
        stat_note=[
            r'$r \in [0,\ 5]\ \mathrm{cm}$',
            r'$t = 0,\ 12,\ 24,\ 36,\ 48,\ 60\ \mathrm{h}$',
        ],
    )

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
