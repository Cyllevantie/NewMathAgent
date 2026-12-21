# -*- coding: utf-8 -*-
"""径向离散双联图：圆截面控制体 + 半径展开有限体积网格。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Wedge, Rectangle, FancyArrowPatch

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 10.0
plt.rcParams['svg.fonttype'] = 'none'
plt.rcParams['pdf.fonttype'] = 42


# ---------------------------------------------------------------------------
# Left panel: circular cross-section with radial control volumes
# ---------------------------------------------------------------------------
def radial_control_volumes(ax, radius=2.0, n_rings=10, labels=None,
                           show_flux=True):
    labels = labels or {}
    ax.set_aspect('equal')
    ax.axis('off')

    R = float(radius)
    dr = R / n_rings
    ax.set_xlim(-1.28 * R, 1.28 * R)
    ax.set_ylim(-1.28 * R, 1.28 * R)

    # alternating ring shading
    for k in range(n_rings):
        r_in = k * dr
        r_out = (k + 1) * dr
        color = PALETTE[k % len(PALETTE)]
        ring = Wedge((0, 0), r_out, 0, 360, width=dr,
                     facecolor=color, edgecolor='#334155',
                     linewidth=0.6, alpha=0.28)
        ax.add_patch(ring)

    # outer boundary
    ax.add_patch(Circle((0, 0), R, fill=False, edgecolor='#334155',
                        linewidth=1.4))

    # radial grid lines (n_cells spokes)
    n_cells = 20
    for j in range(n_cells):
        theta = 2 * np.pi * j / n_cells
        ax.plot([0, R * np.cos(theta)], [0, R * np.sin(theta)],
                color='#334155', linewidth=0.35, alpha=0.55)

    # center point
    ax.plot(0, 0, marker='o', markersize=3.5, color='#334155')

    # radius arrow
    ang = np.deg2rad(35)
    ax.annotate('', xy=(R * np.cos(ang), R * np.sin(ang)),
                xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color=PALETTE[0],
                                lw=1.3))
    ax.text(0.55 * R * np.cos(ang), 0.55 * R * np.sin(ang) + 0.10 * R,
            r'$R$', color=PALETTE[0], fontsize=11, fontweight='bold',
            ha='center', va='bottom')

    # ring index annotation
    k_ann = max(1, n_rings // 2)
    r_mid = (k_ann + 0.5) * dr
    ang2 = np.deg2rad(200)
    ax.annotate(r'$r_{%d}$' % k_ann,
                xy=(r_mid * np.cos(ang2), r_mid * np.sin(ang2)),
                xytext=(1.12 * R * np.cos(ang2), 1.12 * R * np.sin(ang2)),
                fontsize=9.5, color='#1e293b',
                arrowprops=dict(arrowstyle='-', color='#64748b', lw=0.7))

    # flux arrows on outer boundary
    if show_flux:
        for ang_deg in (0, 90, 180, 270):
            a = np.deg2rad(ang_deg)
            x0, y0 = R * np.cos(a), R * np.sin(a)
            x1, y1 = 1.16 * R * np.cos(a), 1.16 * R * np.sin(a)
            ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1),
                                         arrowstyle='-|>', mutation_scale=10,
                                         color=PALETTE[1], lw=1.2))
        ax.text(1.20 * R, 0.0, r'$q_w$', color=PALETTE[1], fontsize=10,
                ha='left', va='center')

    # labels
    ax.text(0.0, -1.24 * R, labels.get('left', '圆截面控制体'),
            ha='center', va='top', fontsize=10.5, fontweight='bold',
            color='#0f172a')


# ---------------------------------------------------------------------------
# Right panel: unwrapped finite-volume strip along radius
# ---------------------------------------------------------------------------
def radial_fv_strip(ax, radius=2.0, n_cells=20, labels=None):
    labels = labels or {}
    ax.set_aspect('auto')
    ax.axis('off')

    R = float(radius)
    ax.set_xlim(-0.06 * R, 1.10 * R)
    ax.set_ylim(-0.55, 1.55)

    # strip geometry
    y0, y1 = 0.0, 1.0
    dx = R / n_cells

    for j in range(n_cells):
        x0 = j * dx
        color = PALETTE[j % len(PALETTE)]
        ax.add_patch(Rectangle((x0, y0), dx, y1 - y0,
                               facecolor=color, edgecolor='#334155',
                               linewidth=0.6, alpha=0.30))

    # cell centers
    xc = (np.arange(n_cells) + 0.5) * dx
    ax.plot(xc, np.full_like(xc, 0.5), marker='o', markersize=2.6,
            linestyle='none', color='#334155')

    # axis line
    ax.annotate('', xy=(R * 1.06, -0.28), xytext=(-0.02 * R, -0.28),
                arrowprops=dict(arrowstyle='-|>', color='#334155', lw=1.0))
    ax.text(R * 1.06, -0.42, r'$r$', fontsize=11, ha='right', va='top',
            color='#334155')

    # tick labels
    for j in range(0, n_cells + 1, max(1, n_cells // 5)):
        x = j * dx
        ax.plot([x, x], [-0.28, -0.20], color='#334155', lw=0.7)
        ax.text(x, -0.46, r'$r_{%d}$' % j, fontsize=8.5, ha='center',
                va='top', color='#334155')

    # cell width annotation
    j_ann = n_cells // 2
    xa = j_ann * dx
    xb = (j_ann + 1) * dx
    ax.annotate('', xy=(xb, 1.18), xytext=(xa, 1.18),
                arrowprops=dict(arrowstyle='<->', color=PALETTE[0], lw=1.0))
    ax.text(0.5 * (xa + xb), 1.26, r'$\Delta r$', fontsize=10,
            ha='center', va='bottom', color=PALETTE[0])

    # cell index annotation
    ax.text(0.5 * (xa + xb), 0.5, r'$i$', fontsize=10, ha='center',
            va='center', color='#0f172a', fontweight='bold')

    # labels
    ax.text(0.5 * R, -0.62, labels.get('right', '半径展开有限体积网格'),
            ha='center', va='top', fontsize=10.5, fontweight='bold',
            color='#0f172a')


# ---------------------------------------------------------------------------
# Main figure
# ---------------------------------------------------------------------------
def main():
    radius = 2.0
    n_rings = 10
    n_cells = 20

    fig = plt.figure(figsize=(8.2, 4.2), facecolor='#FFFFFF')
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.86])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis('off')

    left = ax.inset_axes([0.00, 0.08, 0.46, 0.86])
    right = ax.inset_axes([0.50, 0.24, 0.50, 0.58])

    radial_control_volumes(left, radius=radius, n_rings=n_rings,
                           labels={'left': '圆截面控制体'})
    radial_fv_strip(right, radius=radius, n_cells=n_cells,
                    labels={'right': '半径展开有限体积网格'})

    # panel labels
    ax.text(0.02, 0.97, '(a) 圆截面控制体', transform=ax.transAxes,
            fontsize=11, fontweight='bold', ha='left', va='top',
            color='#0f172a')
    ax.text(0.52, 0.97, '(b) 半径展开有限体积网格', transform=ax.transAxes,
            fontsize=11, fontweight='bold', ha='left', va='top',
            color='#0f172a')

    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1
                    else 'radial_fv_pair.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight',
                facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
