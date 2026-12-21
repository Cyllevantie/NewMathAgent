# -*- coding: utf-8 -*-
"""敏感性龙卷风图 — 各参数相对基准的正负偏移与量级（按影响排序）。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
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
plt.rcParams['xtick.labelsize'] = 9.5
plt.rcParams['ytick.labelsize'] = 9.5
plt.rcParams['axes.labelsize'] = 10.5
plt.rcParams['legend.fontsize'] = 9.5

PALETTE = get_palette('auto')

INK = '#1F2937'
MUTED = '#94A3B8'
GRID = '#E2E8F0'


# ----------------------------------------------------------------------------
# 数据
# ----------------------------------------------------------------------------
def demo_data():
    """合成敏感性分析数据：参数 × (低值, 高值)，围绕基准值。"""
    params = [
        '扩散系数',
        '对流传质系数',
        '初始含水率',
        '环境相对湿度',
        '网格尺寸',
        '时间步长',
    ]
    baseline = 51.0
    low = baseline + np.array([-3.20, -2.10, -1.40, -0.80, -0.30, -0.20])
    high = baseline + np.array([3.00, 1.80, 1.20, 0.60, 0.25, 0.15])
    return {
        'params': params,
        'low': low,
        'high': high,
        'baseline': baseline,
        'xlabel': '干燥时间 / h',
    }


# ----------------------------------------------------------------------------
# 绘图
# ----------------------------------------------------------------------------
def sensitivity_tornado(ax, parameters, low, high, baseline, *,
                        xlabel=None, sort=True, value_fmt='{:+.2f}',
                        top_n=None, limits=None):
    """龙卷风图：每个参数的低/高取值相对基准的偏移，按摆幅排序。"""
    parameters = [str(p) for p in parameters]
    low = np.asarray(low, float).ravel()
    high = np.asarray(high, float).ravel()
    if not (len(parameters) == len(low) == len(high)):
        raise ValueError('parameters, low and high must have equal length')

    lo, hi = np.minimum(low, high), np.maximum(low, high)
    if np.any(lo > baseline) or np.any(hi < baseline):
        raise ValueError('baseline must lie within low/high')

    order = np.argsort(-(hi - lo)) if sort else np.arange(len(parameters))
    if top_n is not None and int(top_n) > 0:
        order = order[:int(top_n)]

    y = np.arange(len(order))
    c_low = PALETTE[7 % len(PALETTE)]   # 负向（降低）
    c_high = PALETTE[0 % len(PALETTE)]  # 正向（升高）

    # 条形：基准左侧为负向，右侧为正向
    ax.barh(y, baseline - lo[order], left=lo[order], color=c_low, alpha=0.55,
            height=0.62, edgecolor='white', linewidth=0.5, zorder=2)
    ax.barh(y, hi[order] - baseline, left=baseline, color=c_high, alpha=0.55,
            height=0.62, edgecolor='white', linewidth=0.5, zorder=2)

    # 端点标记
    ax.scatter(lo[order], y, s=20, color=c_low, edgecolor='white',
               linewidth=0.4, zorder=3)
    ax.scatter(hi[order], y, s=20, color=c_high, edgecolor='white',
               linewidth=0.4, zorder=3)

    # 基准线
    ax.axvline(float(baseline), color=INK, lw=0.9, ls='--', zorder=1)

    # 容差参考线
    for limit in limits or []:
        ax.axvline(float(limit), color=MUTED, ls='--', lw=0.85, zorder=1)

    # 数值标注
    span = float(np.nanmax(hi) - np.nanmin(lo))
    fs = max(8.5, plt.rcParams['xtick.labelsize'] * 0.90)
    for i, idx in enumerate(order):
        if (hi[idx] - lo[idx]) < 0.08 * max(span, 1e-12):
            continue
        if abs(float(lo[idx]) - baseline) > 1e-12:
            ax.annotate(value_fmt.format(lo[idx] - baseline),
                        xy=(lo[idx], i), xytext=(3, 0),
                        textcoords='offset points', ha='left', va='center',
                        fontsize=fs, color=c_low,
                        bbox={'facecolor': 'white', 'edgecolor': 'none',
                              'alpha': 0.85, 'pad': 0.3})
        if abs(float(hi[idx]) - baseline) > 1e-12:
            ax.annotate(value_fmt.format(hi[idx] - baseline),
                        xy=(hi[idx], i), xytext=(-3, 0),
                        textcoords='offset points', ha='right', va='center',
                        fontsize=fs, color=c_high,
                        bbox={'facecolor': 'white', 'edgecolor': 'none',
                              'alpha': 0.85, 'pad': 0.3})

    ax.set_yticks(y, [parameters[i] for i in order])
    ax.invert_yaxis()
    ax.margins(x=0.12)
    ax.set_xlabel(xlabel if xlabel is not None else '指标值')

    # 网格与边框
    ax.grid(axis='x', color=GRID, lw=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.tick_params(axis='both', length=3.5, width=0.8)

    # 图例（无边框）
    from matplotlib.patches import Patch
    handles = [
        Patch(facecolor=c_low, alpha=0.55, edgecolor='white',
              label='参数取低值'),
        Patch(facecolor=c_high, alpha=0.55, edgecolor='white',
              label='参数取高值'),
    ]
    ax.legend(handles=handles, loc='lower right', frameon=False,
              handlelength=1.4, borderaxespad=0.6)

    return ax


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def main():
    cid = 'sensitivity_tornado'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = demo_data()

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    sensitivity_tornado(
        ax,
        data['params'], data['low'], data['high'], data['baseline'],
        xlabel=data['xlabel'],
        sort=True,
        value_fmt='{:+.2f}',
        limits=[data['baseline'] - 2.5, data['baseline'] + 2.5],
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
