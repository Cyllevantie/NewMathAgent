# -*- coding: utf-8 -*-
"""diagnostic_strip — 主图 + 残差条带

预测/拟合图同时交代误差与偏差：上方为主拟合面板，下方为共享 x 轴的残差条带。
"""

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
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
                                   'PingFang SC', 'DejaVu Sans']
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
plt.rcParams['font.size'] = 9.5

PALETTE = get_palette('auto')

INK = '#1F2937'
LINE = '#475569'
GRID = '#E2E8F0'


def _clean(ax):
    """统一坐标轴外观：隐藏上/右边框，浅色网格。"""
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(direction='out', length=3.2, width=0.8, labelsize=9.0)


def demo_data():
    """合成演示数据：指数衰减的观测曲线 + 带系统偏差的预测。"""
    rng = np.random.default_rng(42)
    x = np.linspace(0, 60, 120)
    observed = 2.5 * np.exp(-x / 18.0) + 0.05
    # 预测值：随机噪声 + 轻微系统性偏差（残差随 x 缓慢漂移）
    bias = 0.012 * np.sin(x / 14.0) + 0.0006 * x
    predicted = observed + rng.normal(0, 0.035, len(x)) + bias
    residual = observed - predicted
    return {'x': x, 'y': observed, 'predicted': predicted, 'residual': residual}


def draw(fig, data):
    """在给定 figure 上绘制主拟合面板与残差条带。"""
    x = np.asarray(data['x'], float).ravel()
    y = np.asarray(data['y'], float).ravel()
    predicted = np.asarray(data['predicted'], float).ravel()
    residual = np.asarray(data['residual'], float).ravel()

    gs = fig.add_gridspec(2, 1, height_ratios=[3.2, 1.0], hspace=0.10)
    ax = fig.add_subplot(gs[0])
    axr = fig.add_subplot(gs[1], sharex=ax)

    # ---- 主面板：观测曲线 + 预测曲线 ----
    ax.plot(x, y, color=PALETTE[0], lw=1.6, label='观测值', zorder=3)
    ax.plot(x, predicted, color=PALETTE[1], lw=1.2, ls='--',
            label='模型预测', zorder=2)
    ax.fill_between(x, y, predicted, color=PALETTE[1], alpha=0.10, linewidth=0,
                    zorder=1)
    ax.set_ylabel(r'含水率 $M\ (\mathrm{kg/kg})$')
    ax.legend(loc='upper right', frameon=False, fontsize=9.0,
              handlelength=2.2, borderaxespad=0.4)
    _clean(ax)
    ax.tick_params(labelbottom=False)

    # ---- 残差条带 ----
    axr.axhline(0.0, color=LINE, lw=0.9, zorder=2)
    axr.scatter(x, residual, s=12, color=PALETTE[3], alpha=0.65,
                linewidth=0, zorder=3)
    axr.margins(y=0.18)
    axr.set_xlabel(r'时间 $t\ (\mathrm{h})$')
    axr.set_ylabel(r'残差 $\Delta M$')
    _clean(axr)

    return ax, axr


def main():
    cid = 'diagnostic_strip'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig = plt.figure(figsize=(6.3, 4.6), dpi=200)
    draw(fig, demo_data())

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
