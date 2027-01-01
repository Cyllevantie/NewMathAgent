# -*- coding: utf-8 -*-
"""半径展开有限体积图：径向网格展开成条带，标节点、界面与环境边界。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0
plt.rcParams['axes.labelsize'] = 9.5
plt.rcParams['xtick.labelsize'] = 8.5
plt.rcParams['ytick.labelsize'] = 8.5
plt.rcParams['legend.fontsize'] = 8.5
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'


def radial_fv_strip(ax, *, radius: float = 2.0, n_cells: int = 20,
                    labels: dict | None = None, show_env: bool = True):
    """Unwrap the radial grid into a 1-D finite-volume strip."""
    labels = dict(labels or {})
    radius = float(radius)
    if radius <= 0:
        raise ValueError("radius 必须为正数")
    n = max(6, int(n_cells))
    dr = radius / n

    ink = '#1F2937'
    line = '#475569'
    grid = '#CBD5E1'
    c_hi = PALETTE[0]
    c_center = PALETTE[1]
    c_surf = PALETTE[2]
    c_env = PALETTE[3]

    y0, height = 0.0, 0.42
    j = n // 2

    for index in range(n):
        x = index * dr
        face = '#F1F5F9' if index % 2 == 0 else '#FFFFFF'
        if index == j:
            face = '#CCFBF1'
        ax.add_patch(Rectangle((x, y0), dr, height, facecolor=face,
                               edgecolor=grid, lw=0.5, zorder=1))

    ax.add_patch(Rectangle((0.0, y0), radius, height, fill=False,
                           ec=ink, lw=1.0, zorder=3))

    for index in range(n + 1):
        x = index * dr
        ax.plot([x, x], [y0, y0 + height], color=grid, lw=0.5, zorder=2)

    centers = [(index + 0.5) * dr for index in range(n)]
    ax.scatter(centers, np.full(n, y0 + height / 2.0), s=7.0, color=ink,
               edgecolor='white', linewidth=0.3, zorder=4)

    # highlighted cell faces and centre
    xl, xr = j * dr, (j + 1) * dr
    ax.plot([xl, xl], [y0 - 0.04, y0 + height + 0.04], color=c_hi,
            lw=1.0, zorder=5)
    ax.plot([xr, xr], [y0 - 0.04, y0 + height + 0.04], color=c_hi,
            lw=1.0, zorder=5)
    ax.scatter([(xl + xr) / 2.0], [y0 + height / 2.0], s=22.0,
               color=c_hi, edgecolor='white', linewidth=0.5, zorder=6)

    for x, text, dx, dy, ha in (
            (xl, labels.get('left_face', r'$r_{j-1/2}$'), -0.01, 0.14, 'right'),
            ((xl + xr) / 2.0, labels.get('center', r'$r_j$'), 0.0, 0.30, 'center'),
            (xr, labels.get('right_face', r'$r_{j+1/2}$'), 0.01, 0.14, 'left')):
        ax.annotate(str(text), xy=(x, y0 + height + 0.02),
                    xytext=(x + dx, y0 + height + dy), ha=ha,
                    fontsize=8.5, color=c_hi,
                    arrowprops={'arrowstyle': '-', 'color': c_hi, 'lw': 0.55})

    # centre boundary
    ax.add_patch(Rectangle((0.0, y0 - 0.05), dr * 0.12, height + 0.10,
                           facecolor=c_center, edgecolor='none', zorder=5))
    ax.annotate(labels.get('center_bc', r'$T_r,\ C_r:\ 0$'),
                xy=(0.0, y0 + height + 0.02),
                xytext=(0.0, y0 + height + 0.30), ha='left',
                fontsize=8.5, color=c_center,
                arrowprops={'arrowstyle': '-', 'color': c_center, 'lw': 0.55})

    # surface boundary and environment
    ax.add_patch(Rectangle((radius - dr * 0.12, y0 - 0.05), dr * 0.12,
                           height + 0.10, facecolor=c_surf,
                           edgecolor='none', zorder=5))
    ax.text(radius, y0 + height + 0.30, labels.get('surface_bc', r'$r:\ R$'),
            ha='right', fontsize=8.5, color=c_surf)

    if show_env:
        ax.annotate('', xy=(radius + 0.22, y0 + height / 2.0),
                    xytext=(radius + 0.02, y0 + height / 2.0),
                    arrowprops={'arrowstyle': '-|>', 'color': c_env,
                                'lw': 1.0}, zorder=5)
        ax.text(radius + 0.24, y0 + height / 2.0,
                labels.get('env', '环境介质'), va='center', fontsize=8.5,
                color=c_env)

    # node-number axis
    ynum = -0.22
    ax.plot([0.0, radius], [ynum, ynum], color=line, lw=0.7)
    ticks = sorted({0, j, n})
    for index in ticks:
        x = index * dr
        ax.plot([x, x], [ynum - 0.02, ynum + 0.02], color=line, lw=0.7)
        ax.text(x, ynum - 0.06, str(index), ha='center', va='top',
                fontsize=8.5, color=ink)
    ax.text(radius / 2.0, ynum - 0.19,
            labels.get('node_note', '节点编号 $i$'),
            ha='center', va='top', fontsize=8.5, color=line)

    # radius axis
    yrad = -0.52
    ax.annotate('', xy=(radius, yrad), xytext=(0.0, yrad),
                arrowprops={'arrowstyle': '->', 'color': ink, 'lw': 0.7})
    for frac in (0.0, 0.5, 1.0):
        x = radius * frac
        ax.plot([x, x], [yrad - 0.02, yrad + 0.02], color=ink, lw=0.7)
        ax.text(x, yrad - 0.06, f'{radius * frac:g}', ha='center',
                va='top', fontsize=8.5, color=ink)
    ax.text(radius / 2.0, yrad - 0.19,
            labels.get('radius_axis', r'半径 $r$'),
            ha='center', va='top', fontsize=8.5, color=ink)

    ax.set_xlim(-0.12, radius + 0.40)
    ax.set_ylim(-0.80, 0.82)
    ax.set_aspect('equal')
    ax.axis('off')


def main() -> None:
    cid = 'radial_fv_strip'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig = plt.figure(figsize=(6.4, 3.2), facecolor='#FFFFFF')
    ax = fig.add_axes([0.04, 0.08, 0.92, 0.82])
    ax.set_facecolor('#FFFFFF')

    radial_fv_strip(ax, radius=2.0, n_cells=20, labels={}, show_env=True)

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
