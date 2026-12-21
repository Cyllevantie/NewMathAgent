# -*- coding: utf-8 -*-
"""3D 响应面 — 第三维真有变量含义（响应面、参数地形、流形）"""

import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize

from core.figures.plot_utils import get_palette, get_colormap

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.color"] = "#334155"
plt.rcParams["ytick.color"] = "#334155"
plt.rcParams["text.color"] = "#1F2937"
plt.rcParams["axes.labelcolor"] = "#1F2937"
plt.rcParams["font.size"] = 9.5

PALETTE = get_palette("auto")
CMAP = get_colormap()

INK = "#1F2937"
GRID = "#E2E8F0"
SPINE = "#334155"
ACCENT = "#1D4ED8"
LEVEL_COLOR = "#B45309"


# ----------------------------------------------------------------------------
# 合成演示数据：两参数 → 一指标的响应面
# ----------------------------------------------------------------------------
def demo_data():
    """构造一个平滑的二维响应面（水分 × 温度 → 扩散系数）。"""
    rng = np.random.default_rng(42)

    x = np.linspace(0.05, 2.55, 36)          # 水分含量
    y = np.linspace(28.0, 52.0, 36)          # 温度 (°C)
    XX, YY = np.meshgrid(x, y)

    Z = (
        np.exp(-((XX - 1.20) ** 2) / 0.80) * (0.60 + 0.40 * (YY - 28.0) / 24.0)
        + 0.18 * np.exp(-((XX - 2.05) ** 2) / 0.35) * ((YY - 28.0) / 24.0) ** 1.4
        + 0.05 * np.sin(2.2 * XX) * np.cos(0.18 * (YY - 28.0))
    )
    Z = Z + rng.normal(0.0, 0.004, size=Z.shape)
    Z = np.clip(Z, 0.0, None)

    return {"x": x, "y": y, "z": Z}


# ----------------------------------------------------------------------------
# 3D 响应面绘制
# ----------------------------------------------------------------------------
def draw_surface3d(ax, data, *, cmap=CMAP, view=(30, -60),
                   level=None, level_color=LEVEL_COLOR,
                   xlabel="水分含量 (kg/kg)", ylabel="温度 (°C)",
                   zlabel=r"扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$",
                   colorbar_label=r"扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$",
                   colorbar=True, rcount=80, ccount=80):
    """在给定的 3D Axes 上绘制响应面。"""
    x = np.asarray(data["x"], float)
    y = np.asarray(data["y"], float)
    z = np.asarray(data["z"], float)
    XX, YY = np.meshgrid(x, y)

    vmin, vmax = float(z.min()), float(z.max())
    norm = Normalize(vmin=vmin, vmax=vmax)

    surf = ax.plot_surface(
        XX, YY, z,
        cmap=cmap, norm=norm,
        rcount=rcount, ccount=ccount,
        linewidth=0.0, edgecolor="none",
        antialiased=True, shade=True,
        alpha=0.98,
    )

    if level is not None:
        try:
            ax.contour(
                XX, YY, z,
                levels=[level],
                colors=[level_color],
                linewidths=1.4,
                linestyles="-",
            )
        except Exception:
            pass

    ax.view_init(elev=view[0], azim=view[1])

    ax.set_xlabel(xlabel, labelpad=8, fontsize=9.5)
    ax.set_ylabel(ylabel, labelpad=8, fontsize=9.5)
    ax.set_zlabel(zlabel, labelpad=8, fontsize=9.5)

    ax.zaxis.get_offset_text().set_visible(False)

    ax.tick_params(axis="both", which="major", labelsize=8.5, pad=2)
    ax.tick_params(axis="z", which="major", labelsize=8.5, pad=2)

    ax.xaxis.pane.set_facecolor("#FFFFFF")
    ax.yaxis.pane.set_facecolor("#FFFFFF")
    ax.zaxis.pane.set_facecolor("#FFFFFF")
    ax.xaxis.pane.set_edgecolor(GRID)
    ax.yaxis.pane.set_edgecolor(GRID)
    ax.zaxis.pane.set_edgecolor(GRID)
    ax.xaxis._axinfo["grid"]["color"] = GRID
    ax.yaxis._axinfo["grid"]["color"] = GRID
    ax.zaxis._axinfo["grid"]["color"] = GRID
    ax.xaxis._axinfo["grid"]["linewidth"] = 0.6
    ax.yaxis._axinfo["grid"]["linewidth"] = 0.6
    ax.zaxis._axinfo["grid"]["linewidth"] = 0.6

    if colorbar:
        cb = ax.figure.colorbar(surf, ax=ax, shrink=0.62, pad=0.10, aspect=18)
        cb.set_label(colorbar_label, fontsize=9.0, labelpad=8)
        cb.ax.tick_params(labelsize=8.5)
        cb.outline.set_edgecolor(SPINE)
        cb.outline.set_linewidth(0.8)

    return surf


# ----------------------------------------------------------------------------
# 主函数
# ----------------------------------------------------------------------------
def main():
    cid = "surface3d"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    data = demo_data()

    fig = plt.figure(figsize=(7.2, 5.6), dpi=200)
    ax = fig.add_subplot(111, projection="3d")

    draw_surface3d(
        ax,
        data,
        cmap=CMAP,
        view=(30, -60),
        level=0.55,
        level_color=LEVEL_COLOR,
        xlabel="水分含量 (kg/kg)",
        ylabel="温度 (°C)",
        zlabel=r"扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$",
        colorbar_label=r"扩散系数 $D\ (\times 10^{-8}\ \mathrm{m^2/s})$",
        colorbar=True,
    )

    fig.subplots_adjust(left=0.02, right=0.90, bottom=0.04, top=0.94)

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
