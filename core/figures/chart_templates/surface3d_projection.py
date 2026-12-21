# -*- coding: utf-8 -*-
"""3D 曲面 + 二维投影：三维响应面与配套二维等值线投影，避免投影歧义。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

from core.figures.plot_utils import get_palette, get_colormap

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
plt.rcParams['font.size'] = 9.0

CMAP = get_colormap()
PALETTE = get_palette('auto')

INK = '#1F2937'
SPINE = '#334155'


# ----------------------------------------------------------------------------
# 演示数据
# ----------------------------------------------------------------------------
def demo_data():
    """构造一个二维参数网格上的响应面（水分 × 温度 → 扩散系数）。"""
    rng = np.random.default_rng(42)
    x = np.linspace(0.05, 2.55, 60)          # 水分
    y = np.linspace(28.0, 52.0, 60)          # 温度 (°C)
    XX, YY = np.meshgrid(x, y)
    Z = (np.exp(-((XX - 1.20) ** 2) / 0.80) * (0.60 + 0.40 * (YY - 28.0) / 24.0)
         + 0.18 * np.exp(-((XX - 2.05) ** 2) / 0.35) * ((YY - 28.0) / 24.0) ** 1.4)
    Z = Z + 0.012 * rng.standard_normal(Z.shape)
    Z = np.clip(Z, 0.0, None)
    return {'x': x, 'y': y, 'z': Z}


# ----------------------------------------------------------------------------
# 3D 曲面 + 2D 投影
# ----------------------------------------------------------------------------
def draw_surface3d_projection(fig, data):
    x = np.asarray(data['x'], float)
    y = np.asarray(data['y'], float)
    z = np.asarray(data['z'], float)

    vmin, vmax = float(np.nanmin(z)), float(np.nanmax(z))
    norm = Normalize(vmin=vmin, vmax=vmax)

    # ---- 3D 曲面面板 -------------------------------------------------------
    ax3 = fig.add_axes([0.045, 0.10, 0.545, 0.80], projection='3d')
    XX, YY = np.meshgrid(x, y)
    ax3.plot_surface(XX, YY, z, cmap=CMAP, norm=norm,
                     rcount=60, ccount=60,
                     linewidth=0.0, edgecolor='none',
                     antialiased=True, shade=True)
    ax3.view_init(elev=25, azim=45)
    ax3.set_box_aspect((1.0, 1.0, 0.62))

    ax3.set_xlabel('水分含量 C (kg/kg)', labelpad=6, fontsize=9.0)
    ax3.set_ylabel('温度 T (°C)', labelpad=6, fontsize=9.0)
    ax3.set_zlabel(r'扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$',
                   labelpad=8, fontsize=9.0)
    ax3.zaxis.get_offset_text().set_visible(False)

    ax3.tick_params(axis='x', labelsize=8.5, pad=1)
    ax3.tick_params(axis='y', labelsize=8.5, pad=1)
    ax3.tick_params(axis='z', labelsize=8.5, pad=2)

    for axis in (ax3.xaxis, ax3.yaxis, ax3.zaxis):
        axis.pane.set_facecolor((1, 1, 1, 1))
        axis.pane.set_edgecolor((0.82, 0.85, 0.88, 0.55))
        axis.pane.set_linewidth(0.6)
        axis.pane.set_alpha(1.0)
        axis.line.set_color('#9AA3AD')
        axis.line.set_linewidth(0.7)
        axis._axinfo['grid']['color'] = (0.86, 0.86, 0.86, 0.55)
        axis._axinfo['grid']['linewidth'] = 0.5

    ax3.set_title('(a) 三维响应面', loc='left', fontweight='bold',
                  fontsize=10.0, pad=6, color=INK)

    # ---- 2D 投影（等值线填充）面板 ----------------------------------------
    ax2 = fig.add_axes([0.655, 0.14, 0.255, 0.72])
    levels = np.linspace(vmin, vmax, 15)
    cf = ax2.contourf(XX, YY, z, levels=levels, cmap=CMAP, norm=norm)
    ax2.contour(XX, YY, z, levels=levels, colors='#FFFFFF',
                linewidths=0.45, alpha=0.55)

    ax2.set_xlabel('水分含量 C (kg/kg)', fontsize=9.0)
    ax2.set_ylabel('温度 T (°C)', fontsize=9.0)
    ax2.tick_params(labelsize=8.5)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    for side in ('left', 'bottom'):
        ax2.spines[side].set_color(SPINE)
        ax2.spines[side].set_linewidth(0.8)

    ax2.set_title('(b) 二维投影', loc='left', fontweight='bold',
                  fontsize=10.0, pad=6, color=INK)

    # ---- 色标 --------------------------------------------------------------
    cb = fig.colorbar(cf, ax=ax2, shrink=0.88, pad=0.03, aspect=22)
    cb.set_label(r'扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$', fontsize=9.0)
    cb.ax.tick_params(labelsize=8.5)
    cb.outline.set_edgecolor(SPINE)
    cb.outline.set_linewidth(0.6)

    return fig


# ----------------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------------
def main():
    cid = 'surface3d_projection'
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    fig = plt.figure(figsize=(7.2, 4.5), dpi=200, facecolor='#FFFFFF')
    data = demo_data()
    draw_surface3d_projection(fig, data)

    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
