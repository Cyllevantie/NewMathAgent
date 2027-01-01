# -*- coding: utf-8 -*-
"""STL 分解图 — 观测/趋势、季节项与残差三面板共享时间轴。"""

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
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'
plt.rcParams['axes.labelcolor'] = '#1F2937'
plt.rcParams['font.size'] = 9.5
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 9.0
plt.rcParams['ytick.labelsize'] = 9.0
plt.rcParams['legend.fontsize'] = 9.0

PALETTE = get_palette('auto')
INK = '#1F2937'
GRID = '#E2E8F0'
LINE = '#475569'


# ----------------------------------------------------------------------------
# 演示数据
# ----------------------------------------------------------------------------
def demo_data():
    rng = np.random.default_rng(42)
    t = np.linspace(0, 60, 240)
    trend = 2.5 * np.exp(-t / 22.0) + 0.05
    seasonal = 0.06 * np.sin(2 * np.pi * t / 6.0)
    residual = rng.normal(0.0, 0.018, len(t))
    observed = trend + seasonal + residual
    return {'time': t, 'observed': observed, 'trend': trend,
            'seasonal': seasonal, 'residual': residual}


# ----------------------------------------------------------------------------
# 绘图
# ----------------------------------------------------------------------------
def _clean(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.grid(True, color=GRID, lw=0.6, alpha=0.9)
    ax.set_axisbelow(True)


def draw_stl(fig, data):
    t = np.asarray(data['time'], float).ravel()
    obs = np.asarray(data['observed'], float).ravel()
    tr = np.asarray(data['trend'], float).ravel()
    se = np.asarray(data['seasonal'], float).ravel()
    re = np.asarray(data['residual'], float).ravel()

    gs = fig.add_gridspec(3, 1, height_ratios=[2.2, 1.2, 1.0], hspace=0.14)
    axes = [fig.add_subplot(gs[i]) for i in range(3)]

    c_obs = PALETTE[0 % len(PALETTE)]
    c_trend = PALETTE[3 % len(PALETTE)]
    c_seas = PALETTE[2 % len(PALETTE)]
    c_res = PALETTE[4 % len(PALETTE)]

    # (a) 观测值与趋势
    axes[0].plot(t, obs, color=c_obs, lw=1.1, label='观测值')
    axes[0].plot(t, tr, color=c_trend, lw=1.3, ls='--', label='趋势项')
    axes[0].set_ylabel('观测值 / 趋势')
    axes[0].legend(loc='upper right', frameon=False, handlelength=2.2)
    axes[0].set_title('(a) 观测序列与趋势项', loc='left', fontsize=10.5,
                      fontweight='bold', color=INK, pad=6)

    # (b) 季节项
    axes[1].plot(t, se, color=c_seas, lw=1.0)
    axes[1].set_ylabel('季节项')
    axes[1].set_title('(b) 季节项', loc='left', fontsize=10.5,
                      fontweight='bold', color=INK, pad=6)

    # (c) 残差
    axes[2].plot(t, re, color=c_res, lw=0.9)
    axes[2].axhline(0.0, color=LINE, lw=0.8, ls=':')
    axes[2].set_ylabel('残差')
    axes[2].set_xlabel(r'时间 $t$ (h)')
    axes[2].set_title('(c) 残差项', loc='left', fontsize=10.5,
                      fontweight='bold', color=INK, pad=6)

    for ax in axes:
        _clean(ax)
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)

    return axes


# ----------------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------------
def main():
    cid = 'decomposition_stl'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig = plt.figure(figsize=(6.3, 5.2))
    draw_stl(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
