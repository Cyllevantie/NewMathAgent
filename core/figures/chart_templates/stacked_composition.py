# -*- coding: utf-8 -*-
"""stacked_composition — 堆叠组成图（组成/占比，各类别总和有明确意义）"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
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
plt.rcParams['xtick.labelsize'] = 9.5
plt.rcParams['ytick.labelsize'] = 9.5
plt.rcParams['axes.labelsize'] = 10.5
plt.rcParams['legend.fontsize'] = 9.0

PALETTE = get_palette('auto')
INK = '#1F2937'
GRID = '#E2E8F0'


# ----------------------------------------------------------------------------
# 数据
# ----------------------------------------------------------------------------
def demo_data():
    """合成演示数据：自由水 / 结合水 / 残余 随干燥时间的变化。"""
    categories = ['0 h', '12 h', '24 h', '48 h']
    components = {
        '自由水': [2.00, 1.20, 0.60, 0.20],
        '结合水': [0.50, 0.45, 0.40, 0.35],
        '残余组分': [0.10, 0.10, 0.10, 0.10],
    }
    return {
        'categories': categories,
        'components': components,
        'normalize': True,
        'ylabel': '相对组成 / %',
    }


# ----------------------------------------------------------------------------
# 绘图
# ----------------------------------------------------------------------------
def stacked_composition(ax, categories, components, *, ylabel=None,
                        normalize=False, legend=True, hatches=None,
                        show_values=False, value_components=None,
                        value_fmt='{:.1f}', value_min=0.0,
                        label_size=None, show_total=False,
                        total_fmt='{:.1f}'):
    """堆叠组成图；仅当各组分之和具有明确物理意义时使用。"""
    cats = list(categories)
    names = list(components)
    cols = [PALETTE[i % len(PALETTE)] for i in range(len(names))]

    mat = np.vstack([np.asarray(components[n], dtype=float) for n in names])
    if mat.shape[1] != len(cats):
        raise ValueError('components 必须与 categories 长度一致')

    if normalize:
        total = mat.sum(axis=0)
        mat = 100.0 * mat / np.where(total == 0, 1.0, total)

    hatch_pool = ['', '///', '...', '\\\\\\', 'xx', '++']
    hatch_values = list(hatch_pool if hatches is None else hatches)
    labelled = set(str(n) for n in (value_components or names))

    bottom = np.zeros(len(cats))
    x = np.arange(len(cats))

    for i, name in enumerate(names):
        face = cols[i]
        ax.bar(x, mat[i], bottom=bottom, color=face,
               edgecolor=INK, linewidth=0.45,
               hatch=(hatch_values[i % len(hatch_values)] if hatch_values else ''),
               label=str(name), zorder=2)

        if show_values and str(name) in labelled:
            rgb = mcolors.to_rgb(face)
            light = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
            ink = 'white' if light < 0.55 else INK
            for j, value in enumerate(mat[i]):
                if abs(float(value)) < float(value_min):
                    continue
                ax.text(x[j], bottom[j] + value / 2.0,
                        value_fmt.format(float(value)),
                        ha='center', va='center', color=ink, zorder=5,
                        fontsize=float(label_size or
                                       plt.rcParams['xtick.labelsize'] * 0.82))
        bottom += mat[i]

    if show_total:
        for j, value in enumerate(bottom):
            ax.text(x[j], value, total_fmt.format(float(value)),
                    ha='center', va='bottom', color=INK, zorder=5,
                    fontsize=float(label_size or
                                   plt.rcParams['xtick.labelsize'] * 0.86))

    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylabel(ylabel or ('占比 / %' if normalize else '数值'))

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.grid(axis='y', color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)

    if normalize:
        ax.set_ylim(0, 100)

    if legend:
        ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0),
                  ncol=min(len(names), 4), frameon=False,
                  borderaxespad=0.2, handlelength=1.4,
                  columnspacing=1.2)
    return ax


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def main():
    data = demo_data()

    fig, ax = plt.subplots(figsize=(6.3, 4.4))
    stacked_composition(
        ax,
        data['categories'],
        data['components'],
        ylabel=data['ylabel'],
        normalize=data['normalize'],
        legend=True,
        show_values=True,
        value_fmt='{:.1f}',
        value_min=3.0,
        show_total=False,
    )

    fig.tight_layout()

    cid = 'stacked_composition'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
