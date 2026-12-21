# -*- coding: utf-8 -*-
"""streamfield — 向量场/流场：流线方向与强度可视化"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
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
plt.rcParams['font.size'] = 9.5

CMAP = get_colormap()
PALETTE = get_palette('auto')

INK = '#1F2937'
SPINE = '#334155'


# ----------------------------------------------------------------------------
# 合成演示数据
# ----------------------------------------------------------------------------
def demo_data():
    rng = np.random.default_rng(42)
    x = np.linspace(-2.0, 2.0, 48)
    y = np.linspace(-2.0, 2.0, 40)
    X, Y = np.meshgrid(x, y)

    # 旋转衰减涡旋 + 轻微扰动，形成有方向与强度梯度的流场
    decay = np.exp(-(X ** 2 + Y ** 2) / 2.0)
    u = -Y * decay
    v = X * decay

    # 叠加一个弱的剪切分量，使流线形态更丰富
    u = u + 0.15 * np.sin(np.pi * Y / 2.0) * decay
    v = v + 0.10 * np.cos(np.pi * X / 2.0) * decay

    # 极小的随机扰动（保持物理场平滑）
    u = u + 0.01 * rng.standard_normal(u.shape)
    v = v + 0.01 * rng.standard_normal(v.shape)

    return {
        'x': x,
        'y': y,
        'u': u,
        'v': v,
        'density': 1.5,
        'colorbar_label': r'流速 $|\mathbf{u}|\ /\ (\mathrm{m/s})$',
        'xlabel': r'$x\ /\ \mathrm{m}$',
        'ylabel': r'$y\ /\ \mathrm{m}$',
    }


# ----------------------------------------------------------------------------
# 绘图
# ----------------------------------------------------------------------------
def draw_streamfield(ax, data):
    x = np.asarray(data['x'], float).ravel()
    y = np.asarray(data['y'], float).ravel()
    u = np.asarray(data['u'], float)
    v = np.asarray(data['v'], float)

    if u.shape == (len(x), len(y)) and u.shape != (len(y), len(x)):
        u, v = u.T, v.T

    speed = np.hypot(u, v)
    lo, hi = float(np.nanmin(speed)), float(np.nanmax(speed))
    norm = mpl.colors.Normalize(vmin=lo, vmax=hi if hi > lo else lo + 1e-12)

    ax.streamplot(
        x, y, u, v,
        color=speed,
        cmap=CMAP,
        norm=norm,
        density=float(data.get('density', 1.4)),
        linewidth=0.85,
        arrowsize=0.85,
        zorder=2,
    )

    sm = mpl.cm.ScalarMappable(norm=norm, cmap=CMAP)
    sm.set_array([])
    cb = ax.figure.colorbar(sm, ax=ax, shrink=0.85, pad=0.03)
    cb.set_label(data.get('colorbar_label', r'流速 $|\mathbf{u}|$'), fontsize=9.5)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    cb.ax.tick_params(labelsize=8.5, width=0.8, color=SPINE)
    cb.outline.set_edgecolor(SPINE)
    cb.outline.set_linewidth(0.8)

    ax.set_xlabel(data.get('xlabel', r'$x$'), fontsize=10)
    ax.set_ylabel(data.get('ylabel', r'$y$'), fontsize=10)
    ax.set_xlim(x.min(), x.max())
    ax.set_ylim(y.min(), y.max())
    ax.set_box_aspect(1)

    ax.tick_params(labelsize=8.5, width=0.8, length=3.5, color=SPINE)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(SPINE)
    ax.spines['bottom'].set_color(SPINE)
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)

    return ax


# ----------------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------------
def main():
    cid = 'streamfield'
    out_path = (
        os.environ.get('NMA_FIG_OUT_PNG')
        or os.environ.get('NMA_FIG_OUT_PDF')
        or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png')
    )

    fig = plt.figure(figsize=(5.6, 5.0), dpi=200)
    ax = fig.add_subplot(111)

    data = demo_data()
    draw_streamfield(ax, data)

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
