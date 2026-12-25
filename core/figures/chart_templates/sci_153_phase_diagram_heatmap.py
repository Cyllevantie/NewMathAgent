# -*- coding: utf-8 -*-
"""
d00153: 温度—载流子浓度二维有序/无序相变相图与临界熔化边界热图
1:1 复刻自 Nature Physics 风格单面板相图，支持实时换色 (NMA_FIG_CMAP / NMA_FIG_PALETTE)。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 从原图 inferno 色阶反演采样得到的 11×21 二维有序响应场矩阵 (T=0→50 K, n_e=1.77→8.79)
X_EDGES = np.array([
    1.773, 2.082, 2.429, 2.776, 3.123, 3.470, 3.798, 4.145, 4.492, 4.839,
    5.166, 5.513, 5.860, 6.207, 6.535, 6.882, 7.229, 7.557, 7.904, 8.251,
    8.598, 8.790,
])
T_EDGES = np.array([0.0, 3.25, 7.5, 12.5, 17.5, 22.5, 27.5, 32.5, 37.5, 42.5, 47.5, 50.0])

Z_DATA = np.array([
    [0.324, 0.346, 0.330, 0.322, 0.308, 0.270, 0.256, 0.228, 0.208, 0.192, 0.160, 0.141, 0.116, 0.097, 0.083, 0.082, 0.070, 0.060, 0.050, 0.042, 0.049],
    [0.261, 0.256, 0.288, 0.277, 0.275, 0.267, 0.249, 0.219, 0.196, 0.156, 0.122, 0.100, 0.084, 0.092, 0.075, 0.080, 0.086, 0.067, 0.039, 0.063, 0.053],
    [0.197, 0.234, 0.242, 0.242, 0.244, 0.239, 0.230, 0.206, 0.166, 0.124, 0.111, 0.102, 0.083, 0.077, 0.075, 0.072, 0.072, 0.042, 0.032, 0.038, 0.058],
    [0.183, 0.214, 0.203, 0.202, 0.194, 0.177, 0.156, 0.119, 0.092, 0.072, 0.056, 0.053, 0.055, 0.063, 0.056, 0.044, 0.053, 0.034, 0.038, 0.030, 0.033],
    [0.132, 0.153, 0.156, 0.130, 0.132, 0.128, 0.120, 0.096, 0.074, 0.069, 0.066, 0.069, 0.066, 0.067, 0.055, 0.052, 0.067, 0.036, 0.038, 0.033, 0.033],
    [0.100, 0.111, 0.111, 0.134, 0.111, 0.111, 0.111, 0.082, 0.082, 0.075, 0.069, 0.056, 0.052, 0.041, 0.052, 0.038, 0.033, 0.028, 0.030, 0.027, 0.024],
    [0.078, 0.072, 0.061, 0.058, 0.067, 0.060, 0.052, 0.050, 0.041, 0.042, 0.038, 0.030, 0.042, 0.044, 0.028, 0.025, 0.036, 0.032, 0.028, 0.017, 0.028],
    [0.063, 0.064, 0.044, 0.044, 0.050, 0.055, 0.053, 0.049, 0.044, 0.046, 0.042, 0.053, 0.024, 0.027, 0.030, 0.020, 0.030, 0.027, 0.022, 0.019, 0.024],
    [0.053, 0.047, 0.038, 0.022, 0.014, 0.017, 0.017, 0.019, 0.022, 0.022, 0.016, 0.020, 0.013, 0.016, 0.016, 0.013, 0.017, 0.019, 0.019, 0.019, 0.013],
    [0.034, 0.028, 0.025, 0.016, 0.016, 0.014, 0.019, 0.010, 0.013, 0.013, 0.016, 0.016, 0.013, 0.024, 0.024, 0.020, 0.022, 0.027, 0.025, 0.011, 0.025],
    [0.041, 0.030, 0.022, 0.017, 0.017, 0.024, 0.025, 0.028, 0.022, 0.020, 0.016, 0.013, 0.016, 0.022, 0.022, 0.019, 0.013, 0.028, 0.016, 0.014, 0.016],
])


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        colors = get_palette("auto")
        if isinstance(colors, (list, tuple)) and len(colors) >= 2:
            return LinearSegmentedColormap.from_list("nma_custom_seq", list(colors)[:6])
    return plt.get_cmap("inferno")


def main():
    # 画布纵横比严格对齐原图 634×718 (ar = 0.8830)
    fig_w, fig_h = 4.40, 4.983
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 主坐标轴精确几何比例
    ax = fig.add_axes([0.2145, 0.1922, 0.7192, 0.5696], facecolor="#FFFFFF")

    # 独立顶部横向色条精确几何比例
    cb_ax = fig.add_axes([0.2744, 0.7730, 0.5726, 0.0167])

    cmap = _resolve_cmap()

    # 离散网格热图 (左侧 0~1.773 保持纯白无测量区)
    mesh = ax.pcolormesh(
        X_EDGES,
        T_EDGES,
        Z_DATA,
        cmap=cmap,
        vmin=0.0,
        vmax=0.4,
        shading="flat",
        edgecolors="face",
        linewidth=0.25,
        antialiased=False,
        zorder=1,
    )

    # 相界左侧极细分隔边，还原原图微弱边界质感
    ax.plot([X_EDGES[0], X_EDGES[0]], [0, 50], color="#8E8696", lw=0.65, alpha=0.65, zorder=2)

    # 临界熔化边界拟合虚线 (y = 32.859 - 1.699 * (x - 2.944)^2)
    x_bound = np.linspace(X_EDGES[0], 7.341, 240)
    y_bound = 32.859 - 1.699 * (x_bound - 2.944) ** 2
    ax.plot(
        x_bound,
        y_bound,
        linestyle=(0, (3.2, 2.0)),
        linewidth=1.35,
        color="#FFFFFF",
        solid_capstyle="butt",
        zorder=4,
    )

    # 热致熔化箭头与标注
    ax.annotate(
        "",
        xy=(2.58, 39.2),
        xytext=(2.58, 29.8),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            color="#FFFFFF",
            lw=1.15,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=5,
    )
    ax.text(
        2.34,
        41.6,
        "热致熔化",
        color="#FFFFFF",
        fontsize=10.2,
        fontweight="normal",
        ha="left",
        va="center",
        zorder=5,
    )

    # 量子熔化箭头与标注
    ax.annotate(
        "",
        xy=(7.72, 7.2),
        xytext=(6.24, 7.2),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            color="#FFFFFF",
            lw=1.15,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=5,
    )
    ax.text(
        7.68,
        12.5,
        "量子\n熔化",
        color="#FFFFFF",
        fontsize=10.2,
        linespacing=1.24,
        ha="center",
        va="center",
        zorder=5,
    )

    # 右上角状态参量符号
    ax.text(
        8.66,
        48.6,
        r"$\mathrm{U_X}$",
        color="#FFFFFF",
        fontsize=10.4,
        ha="right",
        va="top",
        zorder=5,
    )

    # 坐标轴范围与刻度
    ax.set_xlim(0.0, 8.79)
    ax.set_ylim(0.0, 50.0)
    ax.set_xticks([0, 2, 4, 6, 8])
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=0.85,
        color="#1A1A1A",
        labelcolor="#111111",
        labelsize=10.8,
        pad=5.0,
    )
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#1A1A1A")
        spine.set_linewidth(0.85)

    ax.set_xlabel(r"载流子浓度 $n_{\mathrm{e}}$ ($\times 10^{11}\ \mathrm{cm}^{-2}$)", fontsize=11.6, color="#111111", labelpad=8.5)
    ax.set_ylabel("温度 (K)", fontsize=11.6, color="#111111", labelpad=7.0)

    # 顶部独立横向色条
    cbar = fig.colorbar(mesh, cax=cb_ax, orientation="horizontal")
    cbar.set_ticks([0.0, 0.4])
    cbar.set_ticklabels(["0", "0.4"])
    cb_ax.xaxis.set_ticks_position("top")
    cb_ax.xaxis.set_label_position("top")
    cb_ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=5.5,
        width=0.85,
        color="#1A1A1A",
        labelcolor="#111111",
        labelsize=10.8,
        pad=4.5,
    )
    cbar.outline.set_edgecolor("#1A1A1A")
    cbar.outline.set_linewidth(0.85)
    cb_ax.set_xlabel(r"响应强度 $I_{\mathrm{U_X}}$ ($\mathrm{V}^{-1}$)", fontsize=11.4, color="#111111", labelpad=9.5)

    # 左上角子图编号 c (对齐原图色条标题高度与无衬线粗体比例)
    fig.text(
        0.062,
        0.928,
        "c",
        fontsize=19.5,
        fontfamily="DejaVu Sans",
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # 白色极微锚点锁定导出画布与原图 634×718 完全一致的留白与纵横比
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF")
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00153.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
