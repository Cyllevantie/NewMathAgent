# -*- coding: utf-8 -*-
"""时间片条带图：多行离散时间片，按状态着色并标注时刻。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.5
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0
plt.rcParams['legend.fontsize'] = 9.0
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'

SPINE_COLOR = '#334155'


def _style_axes(ax):
    ax.set_facecolor('#FFFFFF')
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(SPINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE_COLOR, width=0.8, length=3.5)


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    slots = options.get('slots') or []
    if not slots:
        raise ValueError('时间片条带图需要 slots 列表')

    states = list(options.get('states') or
                  dict.fromkeys(str(s.get('state', '')) for s in slots))

    semantic = {
        'available': PALETTE[0], '可用': PALETTE[0],
        'limited': PALETTE[3 % len(PALETTE)], '受限': PALETTE[3 % len(PALETTE)],
        'blocked': PALETTE[5 % len(PALETTE)], '不可用': PALETTE[5 % len(PALETTE)],
        'unavailable': PALETTE[5 % len(PALETTE)],
    }
    explicit = options.get('colors') or {}
    color_of = {}
    for i, name in enumerate(states):
        key = str(name).lower()
        color_of[name] = explicit.get(name,
                                       semantic.get(key, PALETTE[i % len(PALETTE)]))

    label_of = options.get('state_labels') or {}
    rows = int(options.get('rows', 1))
    row_labels = options.get('row_labels') or []

    for row in range(rows):
        y = float(rows - 1 - row)
        for slot in slots:
            if int(slot.get('row', 0)) != row:
                continue
            start = float(slot['start'])
            end = float(slot['end'])
            state = str(slot.get('state', ''))
            ax.add_patch(Rectangle(
                (start, y + 0.18), max(end - start, 1e-9), 0.64,
                facecolor=color_of.get(state, PALETTE[0]),
                edgecolor=options.get('edge', 'white'),
                linewidth=float(options.get('lw', 0.35)),
                alpha=float(options.get('alpha', 0.92)), zorder=3))
            if slot.get('label'):
                ax.text((start + end) / 2.0, y + 0.5, str(slot['label']),
                        ha='center', va='center', color='white',
                        fontsize=8.5, zorder=4)

    ax.set_xlim(*[float(v) for v in options.get('xlim', [0, 1])])
    ax.set_ylim(-0.2, rows)
    if row_labels:
        ax.set_yticks([float(rows - 1 - r) + 0.5 for r in range(rows)])
        ax.set_yticklabels([str(row_labels[r]) for r in range(rows)])
    else:
        ax.set_yticks([])
    ax.set_xlabel(options.get('xlabel') or '时间 / h')
    _style_axes(ax)
    ax.grid(axis='x', color='#CBD5E1', linewidth=0.6, alpha=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)

    handles = [Patch(facecolor=color_of[name], edgecolor='none',
                     label=str(label_of.get(name, name))) for name in states]
    if handles:
        ax.legend(handles=handles,
                  loc=options.get('legend_loc', 'upper center'),
                  bbox_to_anchor=(0.5, 1.22), ncol=len(handles),
                  frameon=False, handlelength=1.1, columnspacing=1.2)
    ax.margins(x=0.01)
    return ax


def demo_data():
    rng = __import__('numpy').random.default_rng(42)
    slots = []
    # 行 0：设备可用性时间片
    for hour in range(72):
        state = 'available'
        if 18 <= hour < 23:
            state = 'limited'
        if 40 <= hour < 42:
            state = 'blocked'
        slots.append({'start': hour, 'end': hour + 1, 'state': state,
                      'row': 0, 'label': ''})
    # 行 1：任务 A 剩余时间条带
    for hour in range(0, 30):
        state = 'available' if hour < 22 else 'limited'
        slots.append({'start': hour, 'end': hour + 1, 'state': state,
                      'row': 1, 'label': ''})
    # 行 2：任务 B 剩余时间条带
    for hour in range(12, 52):
        state = 'available'
        if 30 <= hour < 36:
            state = 'limited'
        if 44 <= hour < 46:
            state = 'blocked'
        slots.append({'start': hour, 'end': hour + 1, 'state': state,
                      'row': 2, 'label': ''})
    # 行 3：维护窗口
    for hour in range(0, 72):
        state = 'blocked' if 60 <= hour < 66 else 'available'
        slots.append({'start': hour, 'end': hour + 1, 'state': state,
                      'row': 3, 'label': ''})
    return {
        'slots': slots,
        'states': ['available', 'limited', 'blocked'],
        'state_labels': {
            'available': '可用',
            'limited': '受限',
            'blocked': '不可用',
        },
        'rows': 4,
        'row_labels': ['设备可用性', '任务 A', '任务 B', '维护窗口'],
        'xlim': [0.0, 72.0],
        'xlabel': '时间 / h',
    }


def main() -> None:
    cid = 'time_slot_strip'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig = plt.figure(figsize=(7.6, 3.2), facecolor='#FFFFFF')
    ax = fig.add_axes([0.13, 0.22, 0.83, 0.60])
    draw(ax, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
