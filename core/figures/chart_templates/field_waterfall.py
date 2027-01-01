# -*- coding: utf-8 -*-
"""field_waterfall — 场随时间的演化用一组剖面表达；不需要逐格热力图"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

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
plt.rcParams['axes.labelcolor'] = '#1F2937'

MARKERS = ['o', 's', '^', 'D', 'v', 'P', 'X', '*']
LINESTYLES = ['-', '--', ':', '-.', (0, (3, 1, 1, 1, 1, 1)), (0, (6, 1, 1, 1))]


def build_demo_data():
    """Synthetic drying-front field: moisture C(r, t) on a radial grid."""
    rng = np.random.default_rng(42)
    r = np.linspace(0.0, 6.0, 121)          # 到中心的距离 / cm
    t = np.linspace(0.0, 48.0, 97)          # 时间 / h

    C0 = 0.42                                # 初始含水率
    C_eq = 0.06                              # 平衡含水率
    D = 0.055                                # 有效扩散系数 (cm^2/h)

    R, T = np.meshgrid(r, t)
    # 一维径向扩散的近似解析解：中心保持湿润，外缘先干
    front = np.exp(-D * T / (1.0 + 0.35 * R ** 2))
    C = C_eq + (C0 - C_eq) * front
    # 叠加轻微的空间不均匀与测量噪声
    C += 0.012 * np.sin(1.7 * R) * np.exp(-T / 60.0)
    C += rng.normal(0.0, 0.0025, size=C.shape)
    C = np.clip(C, 0.02, 0.50)
    return r, t, C


def field_waterfall_panel(ax, x, y, z, *, times=None, n_profiles=5,
                          xlabel=None, ylabel=None, logy=False,
                          time_unit='h', legend=True, legend_loc='best',
                          legend_ncol=1, legend_bbox=None, ylim=None,
                          hline=None, hline_label=None):
    """A space-time field drawn as a family of line profiles (no heatmap)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f'field waterfall z must be (len(y), len(x)); got {z.shape}')

    if times:
        idx = sorted({int(np.argmin(np.abs(y - float(t)))) for t in times})
    else:
        idx = np.unique(np.linspace(0, len(y) - 1,
                                    max(2, int(n_profiles))).round().astype(int))

    for k, j in enumerate(idx):
        color = PALETTE[k % len(PALETTE)]
        ax.plot(x, z[j], color=color,
                linestyle=LINESTYLES[k % len(LINESTYLES)],
                linewidth=1.4,
                marker=MARKERS[k % len(MARKERS)],
                markersize=4.2,
                markevery=max(1, len(x) // 14),
                markerfacecolor='#FFFFFF',
                markeredgewidth=0.9,
                label=f't = {y[j]:g} {time_unit}',
                zorder=3 + k)

    if hline is not None:
        ax.axhline(hline, color='#EF4444', linewidth=1.0,
                   linestyle=(0, (5, 2)), zorder=2)
        if hline_label:
            ax.annotate(hline_label, xy=(x[-1], hline),
                        xytext=(-4, 5), textcoords='offset points',
                        ha='right', va='bottom', fontsize=9,
                        color='#EF4444')

    if logy:
        ax.set_yscale('log')

    if ylim is not None:
        ax.set_ylim(*ylim)

    ax.set_xlabel(xlabel or 'x', fontsize=10.5)
    ax.set_ylabel(ylabel or 'z', fontsize=10.5)
    ax.tick_params(labelsize=9.5, width=0.8, length=3.5)
    ax.grid(True, color='#E2E8F0', linewidth=0.6, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')

    if legend:
        ax.legend(loc=legend_loc, ncol=legend_ncol, frameon=False,
                  fontsize=9.5, bbox_to_anchor=legend_bbox,
                  handlelength=2.4, labelspacing=0.45)
    return ax


def main():
    cid = 'field_waterfall'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    r, t, C = build_demo_data()

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    field_waterfall_panel(
        ax, r, t, C,
        times=[0, 12, 24, 36, 48],
        xlabel='到中心的距离 / cm',
        ylabel=r'含水率 $C\ (\mathrm{kg/kg})$',
        time_unit='h',
        legend=True,
        legend_loc='upper right',
        hline=0.10,
        hline_label='临界含水率',
        ylim=(0.0, 0.50),
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
