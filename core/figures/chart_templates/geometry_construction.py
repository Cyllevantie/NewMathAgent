# -*- coding: utf-8 -*-
"""几何构造图：三角形、辅助线、垂足、角度弧与尺寸标注的通用画布。"""
from __future__ import annotations

import math
import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 10.0
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0
plt.rcParams['legend.fontsize'] = 9.0
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'

INK = '#1F2937'
MUTED = '#64748B'
SPINE = '#334155'


def _color(name, fallback):
    """Resolve a semantic color name or pass through a literal color."""
    if name is None:
        return fallback
    s = str(name).strip().lower()
    table = {
        'ink': INK,
        'muted': MUTED,
        'slate': '#64748B',
        'blue': PALETTE[0],
        'orange': PALETTE[1],
        'teal': PALETTE[2],
        'green': PALETTE[3],
        'purple': PALETTE[4],
        'red': PALETTE[5 % len(PALETTE)],
        'none': 'none',
    }
    if s in table:
        return table[s]
    return name


def geom_panel(ax, spec):
    """Draw a declarative 2-D geometry diagram from a mapping spec."""
    ink = INK
    muted = MUTED
    accent = PALETTE[0]

    # ---- regions -----------------------------------------------------------
    for region in spec.get('regions') or []:
        kind = str(region.get('kind') or 'polygon').lower()
        edge = _color(region.get('edge'), accent)
        face = _color(region.get('face'), '#DBEAFE')
        fill_alpha = float(region.get('alpha', 0.38))
        edge_alpha = float(region.get('edge_alpha', fill_alpha))
        face_is_none = str(region.get('face') or '').strip().lower() in {'', 'none'}
        face_color = 'none' if face_is_none else mpl.colors.to_rgba(face, fill_alpha)
        common = {
            'facecolor': face_color,
            'edgecolor': mpl.colors.to_rgba(edge, edge_alpha),
            'lw': float(region.get('lw', 1.0)),
            'ls': region.get('ls', '-'),
            'zorder': float(region.get('zorder', 1)),
        }
        patch = None
        if kind == 'circle':
            center = region.get('center') or (0.0, 0.0)
            patch = patches.Circle((float(center[0]), float(center[1])),
                                   float(region['r']), **common)
        elif kind == 'polygon':
            xy = np.asarray(region.get('xy') or [], float)
            if len(xy) >= 3:
                patch = patches.Polygon(xy, closed=True, **common)
        elif kind in {'sector', 'annulus'}:
            center = region.get('center') or (0.0, 0.0)
            outer = float(region.get('r_outer', region.get('r', 1.0)))
            inner = float(region.get('r_inner', 0.0)) if kind == 'annulus' else 0.0
            t1 = float(region.get('theta1', 0.0))
            t2 = float(region.get('theta2', 360.0))
            if t2 < t1:
                t1, t2 = t2, t1
            patch = patches.Wedge((float(center[0]), float(center[1])),
                                  outer, t1, t2, width=outer - inner, **common)
        if patch is None:
            continue
        ax.add_patch(patch)
        if region.get('label'):
            pos = region.get('label_pos') or region.get('center') or (0.0, 0.0)
            ax.text(float(pos[0]), float(pos[1]), str(region['label']),
                    ha=region.get('label_ha', 'center'),
                    va=region.get('label_va', 'center'),
                    fontsize=float(region.get('label_size', 9.0)),
                    color=region.get('label_color', ink),
                    zorder=float(region.get('zorder', 1)) + 5,
                    bbox={'facecolor': 'white', 'edgecolor': 'none',
                          'alpha': 0.55, 'pad': 0.8})

    # ---- straight lines ----------------------------------------------------
    for line in spec.get('lines') or []:
        xs = np.asarray(line.get('x') or [], float)
        ys = np.asarray(line.get('y') or [], float)
        if xs.size < 2 or xs.size != ys.size:
            continue
        color = _color(line.get('color'), ink)
        lw = float(line.get('lw', 1.3))
        ls = line.get('ls', '-')
        label = line.get('legend_label') or line.get('label')
        ax.plot(xs, ys, color=color, lw=lw, ls=ls,
                alpha=float(line.get('alpha', 1.0)),
                marker=line.get('marker'), ms=float(line.get('ms', 4.0)),
                label=str(label) if label else None,
                zorder=float(line.get('zorder', 3)))

    # ---- arrows ------------------------------------------------------------
    for arrow in spec.get('arrows') or []:
        start = arrow.get('start') or arrow.get('p0')
        end = arrow.get('end') or arrow.get('p1')
        if not start or not end:
            continue
        color = _color(arrow.get('color'), accent)
        ax.annotate('', xy=(float(end[0]), float(end[1])),
                    xytext=(float(start[0]), float(start[1])),
                    arrowprops={'arrowstyle': arrow.get('style', '-|>'),
                                'color': color,
                                'lw': float(arrow.get('lw', 1.1)),
                                'mutation_scale': float(arrow.get('scale', 9))},
                    zorder=float(arrow.get('zorder', 4)))

    # ---- circular arcs -----------------------------------------------------
    for arc in spec.get('arcs') or []:
        center = arc.get('center') or (0.0, 0.0)
        radius = float(arc.get('r', 1.0))
        color = _color(arc.get('color'), muted)
        ax.add_patch(patches.Arc(
            (float(center[0]), float(center[1])), 2 * radius, 2 * radius,
            theta1=float(arc.get('theta1', 0.0)),
            theta2=float(arc.get('theta2', 360.0)),
            color=color, lw=float(arc.get('lw', 1.0)),
            ls=arc.get('ls', '-'),
            zorder=float(arc.get('zorder', 3))))

    # ---- points ------------------------------------------------------------
    for point in spec.get('points') or []:
        x = float(point['x'])
        y = float(point['y'])
        color = _color(point.get('color'), ink)
        size = float(point.get('size', 22.0))
        marker = point.get('marker', 'o')
        unfilled = marker in {'x', '+', '1', '2', '3', '4'}
        scatter_kw = {'s': size, 'marker': marker, 'color': color,
                      'zorder': float(point.get('zorder', 6))}
        if point.get('hollow'):
            scatter_kw.update(facecolor='none', edgecolor=color,
                              linewidths=float(point.get('edge_width', 1.0)))
        elif not unfilled:
            scatter_kw.update(edgecolor=point.get('edge', 'white'),
                              linewidth=float(point.get('edge_width', 0.6)))
        ax.scatter([x], [y], **scatter_kw)
        text_value = point.get('text', point.get('label'))
        if text_value:
            ax.text(x + float(point.get('dx', 0.0)),
                    y + float(point.get('dy', 0.0)),
                    str(text_value),
                    ha=point.get('ha', 'left'), va=point.get('va', 'center'),
                    fontsize=float(point.get('fontsize', 9.5)),
                    color=point.get('text_color', color),
                    zorder=float(point.get('zorder', 6)) + 1)

    # ---- angle arcs --------------------------------------------------------
    for angle in spec.get('angles') or []:
        center = angle.get('center') or (0.0, 0.0)
        radius = float(angle.get('r', 1.0))
        a0 = float(angle.get('a0', 0.0))
        a1 = float(angle.get('a1', 90.0))
        if a1 < a0:
            a0, a1 = a1, a0
        color = _color(angle.get('color'), muted)
        ax.add_patch(patches.Arc((float(center[0]), float(center[1])),
                                 2 * radius, 2 * radius, theta1=a0, theta2=a1,
                                 color=color, lw=float(angle.get('lw', 1.0)),
                                 zorder=float(angle.get('zorder', 4))))
        if angle.get('text'):
            mid = np.deg2rad((a0 + a1) / 2.0)
            ax.text(float(center[0]) + 1.22 * radius * np.cos(mid),
                    float(center[1]) + 1.22 * radius * np.sin(mid),
                    str(angle['text']), ha='center', va='center',
                    fontsize=float(angle.get('fontsize', 9.0)),
                    color=color, zorder=float(angle.get('zorder', 4)) + 1)

    # ---- dimensions --------------------------------------------------------
    for dim in spec.get('dims') or []:
        p0 = dim.get('p0') or dim.get('start')
        p1 = dim.get('p1') or dim.get('end')
        if not p0 or not p1:
            continue
        color = _color(dim.get('color'), muted)
        shrink = float(dim.get('shrink', 2.0))
        ax.add_patch(FancyArrowPatch(
            (float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1])),
            arrowstyle='<->', mutation_scale=float(dim.get('scale', 8)),
            color=color, lw=float(dim.get('lw', 0.9)),
            shrinkA=shrink, shrinkB=shrink,
            zorder=float(dim.get('zorder', 4))))
        if dim.get('text'):
            dim_bbox = {'facecolor': 'white', 'edgecolor': 'none',
                        'alpha': 0.78, 'pad': 0.5}
            ax.annotate(str(dim['text']),
                        xy=((float(p0[0]) + float(p1[0])) / 2,
                            (float(p0[1]) + float(p1[1])) / 2),
                        xytext=(0, float(dim.get('offset', 7))),
                        textcoords='offset points',
                        ha=dim.get('ha', 'center'),
                        va=dim.get('va', 'bottom'),
                        fontsize=float(dim.get('fontsize', 9.0)),
                        color=color, zorder=float(dim.get('zorder', 4)) + 1,
                        bbox=dim_bbox)

    # ---- text boxes --------------------------------------------------------
    for text in spec.get('texts') or []:
        ax.text(float(text['x']), float(text['y']), str(text.get('text', '')),
                ha=text.get('ha', 'center'), va=text.get('va', 'center'),
                fontsize=float(text.get('fontsize', 9.0)),
                color=_color(text.get('color'), ink),
                rotation=float(text.get('rotation', 0.0)),
                zorder=float(text.get('zorder', 7)))

    # ---- frame -------------------------------------------------------------
    if spec.get('xlim') is not None:
        ax.set_xlim(*[float(v) for v in spec['xlim']])
    if spec.get('ylim') is not None:
        ax.set_ylim(*[float(v) for v in spec['ylim']])
    if spec.get('equal', True):
        ax.set_aspect('equal', adjustable='box')
    if not spec.get('axis', True):
        ax.axis('off')
    else:
        ax.set_xticks([])
        ax.set_yticks([])
        for side in ('top', 'right'):
            ax.spines[side].set_visible(False)
        for side in ('left', 'bottom'):
            ax.spines[side].set_color(SPINE)
            ax.spines[side].set_linewidth(0.8)
    ax.margins(0.03)
    return ax


def demo_data():
    a, b, c = (-4.0, 0.0), (4.0, 0.0), (0.2, 5.0)
    foot = (0.2, 0.0)
    return {
        'xlim': [-6.0, 6.0],
        'ylim': [-2.0, 7.0],
        'axis': False,
        'regions': [
            {'kind': 'circle', 'center': [0.1, 1.05], 'r': 4.16,
             'face': 'none', 'edge': 'slate', 'alpha': 1.0, 'lw': 0.9,
             'ls': '--', 'label': '外接圆', 'label_pos': [-2.2, 6.4]},
        ],
        'lines': [
            {'x': [a[0], b[0], c[0], a[0]],
             'y': [a[1], b[1], c[1], a[1]], 'color': 'blue', 'lw': 1.8,
             'label': '三角形'},
            {'x': [c[0], foot[0]], 'y': [c[1], foot[1]], 'color': 'orange',
             'lw': 1.0, 'ls': '--', 'label': '高'},
            {'x': [a[0], c[0]], 'y': [a[1], c[1]], 'color': 'teal',
             'lw': 1.0, 'ls': ':', 'label': '边 AC'},
        ],
        'points': [
            {'x': a[0], 'y': a[1], 'marker': 'o', 'color': 'blue',
             'text': 'A', 'dx': -0.45, 'dy': -0.35},
            {'x': b[0], 'y': b[1], 'marker': 'o', 'color': 'blue',
             'text': 'B', 'dx': 0.3, 'dy': -0.35},
            {'x': c[0], 'y': c[1], 'marker': 'o', 'color': 'blue',
             'text': 'C', 'dx': 0.3, 'dy': 0.3},
            {'x': foot[0], 'y': foot[1], 'marker': 's', 'color': 'orange',
             'size': 20, 'text': 'H', 'dx': -0.18, 'dy': 0.32,
             'ha': 'right', 'text_color': 'orange'},
        ],
        'angles': [
            {'center': a, 'r': 1.2, 'a0': 0.0, 'a1': 51.3,
             'text': r'$\alpha$', 'color': 'teal'},
            {'center': foot, 'r': 0.7, 'a0': 0.0, 'a1': 90.0,
             'text': r'$90^\circ$', 'color': 'orange'},
        ],
        'dims': [
            {'p0': a, 'p1': b, 'text': '底边 c', 'offset': -22},
            {'p0': c, 'p1': foot, 'text': '高 h', 'offset': 8},
        ],
        'texts': [
            {'x': -5.6, 'y': 6.4,
             'text': '辅助线只保留证明所需的几条',
             'ha': 'left', 'va': 'top', 'fontsize': 8.5, 'color': 'muted'},
        ],
    }


def main():
    fig = plt.figure(figsize=(5.4, 4.8), facecolor='#FFFFFF')
    ax = fig.add_axes([0.09, 0.12, 0.84, 0.80])
    ax.set_facecolor('#FFFFFF')
    geom_panel(ax, demo_data())

    cid = 'geometry_construction'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
