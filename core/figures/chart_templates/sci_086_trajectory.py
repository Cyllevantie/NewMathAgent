# -*- coding: utf-8 -*-
"""
长周期双变量状态相空间渐变演化轨迹图 (d00086)
复刻自 Nature 风格年份渐变色双变量相空间演化轨迹（含二维误差十字交叉线、关键节点黑环白心圆点及顶部水平年份色条）。
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.interpolate import make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None


# ── 全局中文字体与科研排版设置 ──
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors_and_cmap():
    """默认忠实原图深紫蓝→钢青→湖青→嫩草绿→明黄时间渐变；支持 NMA_FIG_CMAP / NMA_FIG_PALETTE 实时换色。"""
    default_stops = [
        (0.00, "#462C6B"),  # 1980s 深紫蓝起点
        (0.18, "#33608D"),  # 钢蓝过渡
        (0.38, "#288B8C"),  # 湖青（~2000）
        (0.58, "#39B57A"),  # 翠绿（~2005）
        (0.78, "#9AD64B"),  # 嫩黄绿（~2012）
        (1.00, "#FCE725"),  # 明黄终点（~2020）
    ]
    default_cmap = LinearSegmentedColormap.from_list("lake_lime_time", default_stops, N=256)

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            cmap = default_cmap
    elif env_pal or env_custom:
        if get_palette is not None:
            try:
                pal_colors = list(get_palette("auto"))
                if len(pal_colors) >= 2:
                    cmap = LinearSegmentedColormap.from_list("nma_pal_cmap", pal_colors[:6], N=256)
                else:
                    cmap = default_cmap
            except Exception:
                cmap = default_cmap
        else:
            cmap = default_cmap
    else:
        cmap = default_cmap

    marker_edge = "#111613"
    if env_pal or env_custom:
        if get_palette is not None:
            try:
                marker_edge = get_palette("auto")[0]
            except Exception:
                marker_edge = "#111613"

    return cmap, marker_edge


def build_trajectory_data():
    """构建贴合原图 1980s → 2001回环 → 2018右下延伸拐回 形态的合成长周期相空间演化数据（31个观测年份）。"""
    # 控制节点：(x: 系统控制变量, y: 状态响应速率, year_val, x_err, y_err)
    knots = np.array([
        [0.8,   0.055, 1985.0, 0.8,  0.068],
        [0.9,   0.062, 1986.0, 0.9,  0.072],
        [1.1,   0.080, 1987.0, 1.0,  0.076],
        [0.9,   0.100, 1988.0, 1.1,  0.082],
        [2.2,   0.106, 1989.0, 1.4,  0.085],
        [3.9,   0.140, 1990.5, 2.0,  0.086],
        [7.2,   0.178, 1992.0, 2.8,  0.087],
        [13.8,  0.220, 1993.5, 4.0,  0.085],
        [24.6,  0.260, 1995.0, 5.2,  0.083],
        [38.2,  0.300, 1996.5, 6.2,  0.080],
        [43.8,  0.328, 1997.8, 7.6,  0.078],
        [40.2,  0.351, 1999.0, 6.8,  0.076],
        [31.8,  0.362, 2000.2, 6.0,  0.075],
        [24.6,  0.362, 2001.2, 5.6,  0.074],
        [21.6,  0.351, 2002.2, 4.8,  0.072],
        [22.9,  0.333, 2003.4, 5.2,  0.074],
        [28.5,  0.310, 2004.8, 6.0,  0.078],
        [37.4,  0.296, 2006.0, 6.4,  0.084],
        [38.4,  0.281, 2007.2, 6.2,  0.088],
        [49.8,  0.256, 2008.8, 7.8,  0.095],
        [58.8,  0.232, 2010.2, 8.6,  0.102],
        [62.6,  0.210, 2011.2, 8.8,  0.104],
        [63.2,  0.191, 2012.2, 9.0,  0.104],
        [64.8,  0.175, 2013.2, 9.4,  0.104],
        [70.2,  0.160, 2014.4, 9.8,  0.102],
        [82.2,  0.148, 2015.6, 10.6, 0.098],
        [101.2, 0.136, 2016.8, 12.2, 0.096],
        [120.5, 0.126, 2018.0, 11.4, 0.095],
        [130.8, 0.115, 2019.0, 11.0, 0.098],
        [128.4, 0.105, 2019.8, 11.8, 0.102],
        [118.2, 0.097, 2020.6, 16.4, 0.116],
    ])

    x = knots[:, 0]
    y = knots[:, 1]
    t_yr = knots[:, 2]
    x_err = knots[:, 3]
    y_err = knots[:, 4]

    # 高密度平滑参数样条用于绘制渐变色丝带轨迹
    s = np.arange(len(x), dtype=float)
    s_dense = np.linspace(0, len(x) - 1, 520)
    spl_x = make_interp_spline(s, x, k=3)(s_dense)
    spl_y = make_interp_spline(s, y, k=3)(s_dense)
    spl_t = make_interp_spline(s, t_yr, k=3)(s_dense)

    return x, y, t_yr, x_err, y_err, spl_x, spl_y, spl_t


def main():
    cmap, marker_edge = resolve_colors_and_cmap()
    x, y, t_yr, x_err, y_err, spl_x, spl_y, spl_t = build_trajectory_data()

    norm = mcolors.Normalize(vmin=float(t_yr.min()), vmax=float(t_yr.max()))

    # 精确匹配原图 761×572 (ar=1.330)
    fig = plt.figure(figsize=(6.4, 4.812), facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.165, 0.785, 0.640])

    # 1. 背景极浅年份渐变装饰带（淡雅分区质感，保持原图清爽白底）
    ax.axvspan(-0.5, 48, color="#E7EFE3", alpha=0.16, zorder=0)
    ax.axvspan(48, 138, color="#CCD9D3", alpha=0.10, zorder=0)

    # 2. 先绘制半透明二维十字误差棒（颜色跟随各自年份）
    for xi, yi, ti, dxe, dye in zip(x, y, t_yr, x_err, y_err):
        col = cmap(norm(ti))
        ax.plot([xi - dxe, xi + dxe], [yi, yi], color=col, lw=1.25, alpha=0.40, solid_capstyle="round", zorder=1)
        ax.plot([xi, xi], [yi - dye, yi + dye], color=col, lw=1.25, alpha=0.40, solid_capstyle="round", zorder=1)

    # 3. 绘制平滑渐变粗轨迹主线
    points = np.array([spl_x, spl_y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    lc = LineCollection(
        segments,
        cmap=cmap,
        norm=norm,
        linewidth=5.6,
        capstyle="round",
        joinstyle="round",
        zorder=2,
    )
    lc.set_array(spl_t[:-1])
    ax.add_collection(lc)

    # 4. 绘制黑边白心年度状态节点（完全还原原图醒目环形圆点）
    ax.scatter(
        x, y,
        s=58,
        facecolor="#FFFFFF",
        edgecolor=marker_edge,
        linewidth=2.3,
        zorder=4,
    )

    # 5. 关键年份标注
    ax.text(14.5, 0.032, "1980s", fontsize=12.5, fontweight="normal", color="#1A1E1C", ha="center", va="center", zorder=5)
    ax.text(28.0, 0.398, "2001", fontsize=12.5, fontweight="normal", color="#1A1E1C", ha="center", va="center", zorder=5)
    ax.text(123.5, 0.165, "2018", fontsize=12.5, fontweight="normal", color="#1A1E1C", ha="center", va="center", zorder=5)

    # 6. 坐标轴设置与清爽顶刊无上右边框样式
    ax.set_xlim(-0.5, 138.0)
    ax.set_ylim(-0.035, 0.435)
    ax.set_xticks([0, 50, 100])
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax.tick_params(axis="both", which="major", labelsize=12.5, length=4.5, width=1.15, colors="#1A1E1C", pad=5)

    ax.set_xlabel("控制变量状态值 $u(t)$", fontsize=13.5, labelpad=9, color="#1A1E1C")
    ax.set_ylabel("响应演化速率 $y(t)$ (m/yr)", fontsize=13.5, labelpad=8, color="#1A1E1C")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#1A1E1C")
    ax.spines["bottom"].set_color("#1A1E1C")

    # 7. 顶部水平年份渐变色条（留足上下呼吸间距）
    cax = fig.add_axes([0.33, 0.870, 0.46, 0.026])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cbar.outline.set_linewidth(0.8)
    cbar.outline.set_edgecolor("#4A5552")
    cbar.set_ticks([1985, 1995, 2005, 2015, 2020])
    cbar.ax.set_xticklabels(["1985", "1995", "2005", "2015", "2020"], fontsize=9.2, color="#1A1E1C")
    cbar.ax.tick_params(length=2.8, width=0.8, pad=2)
    cax.set_title("演化年份 (Year)", fontsize=12.0, pad=5, color="#1A1E1C", fontweight="normal")

    # 左上角简洁子图编号
    fig.text(0.055, 0.892, "g", fontsize=18, fontweight="bold", color="#0F1412", ha="left", va="center")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00086.png")
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
