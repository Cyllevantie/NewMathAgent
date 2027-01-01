# -*- coding: utf-8 -*-
"""1:1 复刻 d08871：多区域检出精度/召回曲线与序列映射比对复合面板（中文脱敏出版级）"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _blend(c_hex: str, target_hex: str = "#FFFFFF", alpha: float = 0.72) -> str:
    """将主色向 target 混合，用于换色模式下背景色块联动变色。"""
    c1 = _hex_to_rgb(c_hex)
    c2 = _hex_to_rgb(target_hex)
    r = c1[0] * (1 - alpha) + c2[0] * alpha
    g = c1[1] * (1 - alpha) + c2[1] * alpha
    b = c1[2] * (1 - alpha) + c2[2] * alpha
    return "#{:02X}{:02X}{:02X}".format(int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def _resolve_colors():
    """默认严格使用原图精确配色；检测到主题换色环境变量时全面联动替换。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            # Panel A 离散曲线色（参考原图蓝/绿/粉）
            "s_blue": "#1BA8E8",
            "s_green": "#5BC44D",
            "s_pink": "#EC8DBB",
            # Panel A 面板底色与网格
            "ax_bg": "#FFFFFF",
            "grid": "#D2D2D2",
            # Panel B 比对背景与序列条
            "align_bg": "#DBE6EC",
            "align_bg_soft": "#DBE5EA",
            "call_bg": "#FFFFFF",
            "read_fill": "#B0B2B4",
            "read_fill_alt": "#A4A5A4",
            "read_edge": "#8A8C8E",
            "read_hollow_edge": "#8C8E90",
            # 符号编码颜色 (A, T, C, G)
            "nt_A": "#39A635",
            "nt_T": "#D82A24",
            "nt_C": "#245ED0",
            "nt_G": "#C77D1F",
            # 特征轨道
            "feat_graph": "#989A9C",
            "feat_bg": "#1DB3DF",
            "feat_bench": "#151515",
            # 中间主干与重复块
            "axis_purple": "#7E3697",
            "exon_purple": "#5C1B84",
            "rep_orange": "#E98756",
            "rep_dark": "#B7482E",
            "rep_brown": "#A65F3E",
            # 高亮与指示器
            "hl_yellow": "#FBF07E",
            "hl_blue": "#A6CBE3",
            "badge_blue": "#406FCA",
            "conn_blue": "#406FCA",
            "tri_cyan": "#1BB3DF",
            "fp_red": "#D62728",
            "tp_black": "#111111",
        }

    # 换色模式：使用 get_palette("auto") 或 cmap 抽色
    if cmap_env and not (pal_env or custom_env):
        cm = plt.get_cmap(cmap_env)
        pal = [matplotlib.colors.to_hex(cm(v)) for v in (0.15, 0.45, 0.72, 0.88, 0.30, 0.60)]
    else:
        raw = get_palette("auto")
        if len(raw) < 6:
            extra = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#3B1F2B", "#44BBA4"]
            pal = list(raw) + extra
        else:
            pal = list(raw)

    c0, c1, c2, c3, c4, c5 = pal[:6]
    return {
        "recolor": True,
        "s_blue": c0,
        "s_green": c1,
        "s_pink": c2,
        "ax_bg": _blend(c0, "#FFFFFF", 0.84),
        "grid": "#D2D2D2",
        "align_bg": _blend(c0, "#FFFFFF", 0.56),
        "align_bg_soft": _blend(c1, "#FFFFFF", 0.68),
        "call_bg": _blend(c2, "#FFFFFF", 0.84),
        "read_fill": _blend(c3, "#808080", 0.45),
        "read_fill_alt": _blend(c4, "#6E6E6E", 0.45),
        "read_edge": _blend(c3, "#333333", 0.40),
        "read_hollow_edge": _blend(c0, "#444444", 0.35),
        "nt_A": c2,
        "nt_T": c0,
        "nt_C": c1,
        "nt_G": c3,
        "feat_graph": _blend(c4, "#777777", 0.45),
        "feat_bg": c1,
        "feat_bench": "#151515",
        "axis_purple": c4,
        "exon_purple": _blend(c4, "#111111", 0.35),
        "rep_orange": c3,
        "rep_dark": c0,
        "rep_brown": _blend(c3, "#332211", 0.35),
        "hl_yellow": _blend(c3, "#FFFFFF", 0.55),
        "hl_blue": _blend(c1, "#FFFFFF", 0.55),
        "badge_blue": c0,
        "conn_blue": c0,
        "tri_cyan": c1,
        "fp_red": c0,
        "tp_black": "#111111",
    }


def _draw_badge(ax, x, y, num, bg, r_x=0.011, r_y=0.0195, fs=8.8):
    """绘制圆形编号徽章（补偿坐标轴宽高比以保持正圆）。"""
    ell = mpatches.Ellipse(
        (x, y), width=r_x * 2, height=r_x * 2.47,
        facecolor=bg, edgecolor="none", zorder=18
    )
    ax.add_patch(ell)
    ax.text(x, y - 0.0008, str(num), ha="center", va="center",
            color="#FFFFFF", fontsize=fs, fontweight="bold", zorder=19)


def _draw_nt_strip(ax, x0, x1, y0, y1, colors_nt, seed, n_bases=165):
    """用矢量色块绘制通道编码。"""
    rng = np.random.default_rng(seed)
    width = (x1-x0)/n_bases
    for i, c in enumerate(rng.choice(colors_nt, n_bases)):
        ax.add_patch(Rectangle((x0+i*width,y0),width,y1-y0,facecolor=c,edgecolor="none",zorder=6))
    rect = Rectangle((x0, y0), x1 - x0, y1 - y0,
                     facecolor="none", edgecolor="#555555", lw=0.45, zorder=7)
    ax.add_patch(rect)


def _draw_feature_bars(ax, x0, x1, y_center, h, positions, color, bar_w=0.0028, zorder=7):
    """在 [x0, x1] 归一化区间绘制竖条特征轨。"""
    for p in positions:
        px = x0 + p * (x1 - x0)
        ax.add_patch(Rectangle(
            (px - bar_w / 2, y_center - h / 2), bar_w, h,
            facecolor=color, edgecolor="none", zorder=zorder
        ))


def _draw_v_dots(ax, x, y_center, span=0.016, color="#222222", sz=1.8):
    """绘制竖向三点省略号，避免字体缺字。"""
    for dy in (-span / 2, 0.0, span / 2):
        ax.plot(x, y_center + dy, marker="o", markersize=sz,
                color=color, linestyle="none", zorder=14)


def _draw_panel_a(fig, pal):
    """绘制上方 Panel A：2×3 多区域召回率/精确率曲线。"""
    x_labels = ["0-0.5", "0.5-1", "1-1.5", "1.5-2", "2-3", "3-4", "4-5", "5-10", "10-16.5"]
    x = np.arange(len(x_labels))
    col_titles = ["低复杂度区域", "高复杂度区域", "极端复杂区域"]

    # 精确还原原图 2x3 数值曲线
    recall_data = [
        # 低复杂度区域
        {
            "pink":  [0.00, 0.59, 0.82, 0.945, 0.985, 0.992, 0.992, 0.993, 0.995],
            "green": [0.00, 0.60, 0.83, 0.95, 0.99, 0.99, 0.99, 0.99, 1.00],
            "blue":  [0.00, 0.58, 0.81, 0.94, 0.98, 0.99, 0.99, 0.99, 0.99],
        },
        # 高复杂度区域
        {
            "pink":  [0.00, 0.575, 0.745, 0.905, 0.925, 0.938, 0.955, 0.956, 0.958],
            "green": [0.00, 0.58, 0.75, 0.91, 0.93, 0.94, 0.95, 0.95, 0.95],
            "blue":  [0.00, 0.57, 0.74, 0.90, 0.92, 0.93, 0.95, 0.95, 0.96],
        },
        # 极端复杂区域
        {
            "pink":  [0.00, 0.33, 0.43, 0.62, 0.61, 0.62, 0.68, 0.71, 0.76],
            "green": [0.00, 0.32, 0.46, 0.62, 0.63, 0.66, 0.67, 0.66, 0.63],
            "blue":  [0.00, 0.34, 0.45, 0.58, 0.61, 0.60, 0.66, 0.68, 0.71],
        },
    ]
    precision_data = [
        # 低复杂度区域
        {
            "pink":  [0.00, 0.93, 0.996, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],
            "green": [0.00, 0.93, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],
            "blue":  [0.00, 0.92, 0.99, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],
        },
        # 高复杂度区域
        {
            "pink":  [0.00, 0.30, 0.96, 0.99, 0.985, 0.975, 0.975, 0.99, 0.975],
            "green": [0.00, 0.32, 0.96, 0.99, 0.98, 0.97, 0.97, 0.99, 0.97],
            "blue":  [0.00, 0.28, 0.94, 0.98, 0.97, 0.95, 0.95, 0.98, 0.95],
        },
        # 极端复杂区域
        {
            "pink":  [0.00, 0.31, 0.95, 1.00, 0.97, 0.91, 0.93, 0.98, 0.91],
            "green": [0.00, 0.32, 0.93, 0.96, 0.92, 0.85, 0.87, 0.93, 0.91],
            "blue":  [0.00, 0.27, 0.89, 0.94, 0.90, 0.83, 0.86, 0.92, 0.81],
        },
    ]

    # A 标识与总标题
    fig.text(0.012, 0.983, "A", fontsize=15.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.495, 0.982, r"多通道混合信号特征检出性能 ($500\times$)",
             fontsize=12.0, fontweight="bold", va="top", ha="center", color="#111111")

    col_xs = [0.128, 0.371, 0.614]
    col_w = 0.182
    row_ys = [0.822, 0.641]  # row0=召回率, row1=精确率
    row_h = 0.128
    row_ylabels = ["召回率", "精确率"]
    row_xlabels = ["预期信号占比 (%)", "观测信号占比 (%)"]

    yticks = [0.00, 0.25, 0.50, 0.75, 1.00]
    ytick_labels = ["0.00", "0.25", "0.50", "0.75", "1.00"]

    for r in range(2):
        data_row = recall_data if r == 0 else precision_data
        for c in range(3):
            ax = fig.add_axes([col_xs[c], row_ys[r], col_w, row_h])
            ax.set_facecolor(pal["ax_bg"])
            d = data_row[c]

            # 网格线置于底层
            ax.grid(True, linestyle="--", linewidth=0.85, color=pal["grid"], alpha=0.95, zorder=0)
            ax.set_axisbelow(True)

            # 粉(底层)、绿(中层)、蓝虚线(顶层)
            ax.plot(x, d["pink"], color=pal["s_pink"], lw=1.45, linestyle="-",
                    marker="o", markersize=4.6, markeredgewidth=0.4, markeredgecolor=pal["s_pink"], zorder=3)
            ax.plot(x, d["green"], color=pal["s_green"], lw=1.45, linestyle="-",
                    marker="o", markersize=4.6, markeredgewidth=0.4, markeredgecolor=pal["s_green"], zorder=4)
            ax.plot(x, d["blue"], color=pal["s_blue"], lw=1.45, linestyle="--",
                    marker="o", markersize=4.6, markeredgewidth=0.4, markeredgecolor=pal["s_blue"], zorder=5)

            ax.set_xlim(-0.22, 8.22)
            ax.set_ylim(-0.025, 1.035)
            ax.set_xticks(x)
            ax.set_xticklabels(x_labels, rotation=58, ha="center", fontsize=7.0, color="#222222")
            ax.set_yticks(yticks)
            ax.set_yticklabels(ytick_labels, rotation=90, va="center", fontsize=7.8, color="#222222")
            ax.tick_params(axis="both", length=2.8, width=0.8, color="#222222", pad=2.5)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_linewidth(0.95)
            ax.spines["bottom"].set_linewidth(0.95)
            ax.spines["left"].set_color("#222222")
            ax.spines["bottom"].set_color("#222222")

            if r == 0:
                ax.set_title(col_titles[c], fontsize=10.3, pad=5.5, color="#111111", fontweight="medium")
            if c == 0:
                ax.set_ylabel(row_ylabels[r], fontsize=10.5, labelpad=4.0, color="#111111")

        # 每行共享 x 轴标题置于中间子图下方
        x_center = col_xs[1] + col_w / 2
        fig.text(x_center, row_ys[r] - 0.031, row_xlabels[r],
                 ha="center", va="top", fontsize=10.2, color="#111111")

    # 共享图例（位于精确率行 x 标题下方）
    ax_leg = fig.add_axes([0.20, 0.566, 0.65, 0.028])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ax_leg.text(0.145, 0.50, "参考基准", ha="right", va="center", fontsize=9.8, color="#111111")
    leg_items = [
        (0.175, pal["s_blue"], "--", "基准图谱 1"),
        (0.395, pal["s_green"], "-", "基准图谱 2"),
        (0.615, pal["s_pink"], "-", "融合图谱映射"),
    ]
    for lx, lc, ls, txt in leg_items:
        ax_leg.plot([lx, lx + 0.060], [0.50, 0.50], color=lc, lw=1.9, linestyle=ls, solid_capstyle="round")
        ax_leg.plot(lx + 0.030, 0.50, marker="o", markersize=6.2, color=lc, markeredgewidth=0.4)
        ax_leg.text(lx + 0.072, 0.50, txt, ha="left", va="center", fontsize=9.6, color="#111111")


def _draw_panel_b(fig, pal):
    """绘制下方 Panel B：多尺度序列映射比对视图（① 直接映射、③ 误配对比、中间主干、② 融合映射回投）。"""
    fig.text(0.012, 0.565, "B", fontsize=15.5, fontweight="bold", va="top", ha="left", color="#111111")

    # 覆盖整个下半区的归一化画布
    ax = fig.add_axes([0.0, 0.0, 1.0, 0.568])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    nt_colors = [pal["nt_A"], pal["nt_T"], pal["nt_C"], pal["nt_G"]]
    rng = np.random.default_rng(42)

    # 左侧总竖排标题
    ax.text(0.015, 0.530, "多通道混合信号映射比对视图", rotation=90,
            ha="center", va="center", fontsize=10.4, color="#111111")

    # =========================================================================
    # 一、顶部左面板 ①（直接映射至基准 1）
    # =========================================================================
    b1_x0, b1_x1 = 0.118, 0.456
    b1_y0, b1_y1 = 0.618, 0.852  # 比对主框
    b1_call_y = 0.668

    # 顶部坐标轴与数值
    ax.text(b1_x0 - 0.012, 0.941, "基准 1", ha="right", va="center", fontsize=8.3, color="#111111")
    ax.plot([b1_x0, b1_x1], [0.958, 0.958], color="#222222", lw=0.75)
    for frac, lbl in [(0.14, "1,252,000"), (0.41, "1,252,200"), (0.69, "1,252,400"), (0.96, "1,252,600")]:
        tx = b1_x0 + frac * (b1_x1 - b1_x0)
        ax.plot([tx, tx], [0.958, 0.965], color="#222222", lw=0.75)
        ax.text(tx, 0.971, lbl, ha="center", va="bottom", fontsize=7.0, color="#222222")

    # 碱基/通道编码条带
    _draw_nt_strip(ax, b1_x0, b1_x1, 0.936, 0.946, nt_colors, seed=101, n_bases=150)

    # 三条特征轨
    track_ys_top = [0.914, 0.892, 0.872]
    track_labels = ["图谱 3 特征点", "背景库特征点", "目标基准集合"]
    for ty, tl in zip(track_ys_top, track_labels):
        ax.text(b1_x0 - 0.012, ty, tl, ha="right", va="center", fontsize=7.8, color="#222222")

    g3_1 = [0.06, 0.075, 0.14, 0.19, 0.24, 0.30, 0.35, 0.39, 0.44, 0.56, 0.58, 0.62,
            0.70, 0.72, 0.75, 0.79, 0.82, 0.85, 0.89, 0.94, 0.97, 0.99]
    hg_1 = [0.16, 0.32, 0.37, 0.53, 0.56, 0.59, 0.64, 0.69, 0.79, 0.82, 0.85, 0.88, 0.93, 0.97]
    bm_1 = [0.05, 0.18, 0.21, 0.28, 0.41, 0.52, 0.78, 0.80, 0.91]
    _draw_feature_bars(ax, b1_x0, b1_x1, track_ys_top[0], 0.014, g3_1, pal["feat_graph"], bar_w=0.0028)
    _draw_feature_bars(ax, b1_x0, b1_x1, track_ys_top[1], 0.014, hg_1, pal["feat_bg"], bar_w=0.0028)
    _draw_feature_bars(ax, b1_x0, b1_x1, track_ys_top[2], 0.014, bm_1, pal["feat_bench"], bar_w=0.0026)

    # 支持特征的小倒三角
    for p in [0.07, 0.10, 0.965]:
        ax.plot(b1_x0 + p * (b1_x1 - b1_x0), b1_y1 + 0.007, marker="v",
                markersize=4.5, color=pal["tri_cyan"], markeredgecolor="none", zorder=10)

    # 主框背景与底部目标检出集合白条
    ax.add_patch(Rectangle((b1_x0, b1_y0), b1_x1 - b1_x0, b1_y1 - b1_y0,
                           facecolor=pal["call_bg"], edgecolor="#222222", lw=0.85, zorder=2))
    ax.add_patch(Rectangle((b1_x0 + 0.001, b1_y0 + 0.001), b1_x1 - b1_x0 - 0.002, b1_call_y - b1_y0,
                           facecolor=pal["call_bg"], edgecolor="none", zorder=3))
    # 中部白空隙区域（更多序列）
    ax.add_patch(Rectangle((b1_x0 + 0.001, 0.684), b1_x1 - b1_x0 - 0.002, 0.032,
                           facecolor=pal["call_bg"], edgecolor="none", zorder=3))
    ax.text(b1_x0 + 0.022, b1_y0 + 0.019, "目标检出集合", ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)
    ax.text(b1_x0 + 0.215, 0.700, "更多序列", ha="center", va="center", fontsize=7.5, color="#222222", zorder=8)
    _draw_v_dots(ax, b1_x0 + 0.172, 0.700, span=0.016, color="#222222", sz=1.8)

    # 堆叠序列条（左侧空心低置信，中右灰条）
    b1_reads_hollow = [
        (0.01, 0.22, 0.836), (0.01, 0.23, 0.824), (0.01, 0.21, 0.808),
        (0.01, 0.24, 0.792), (0.01, 0.20, 0.776), (0.01, 0.22, 0.760),
        (0.01, 0.23, 0.744), (0.01, 0.21, 0.728), (0.01, 0.20, 0.675),
    ]
    for s, e, ry in b1_reads_hollow:
        ax.add_patch(Rectangle(
            (b1_x0 + s * (b1_x1 - b1_x0), ry), (e - s) * (b1_x1 - b1_x0), 0.013,
            facecolor="#EFEFEF", edgecolor=pal["read_hollow_edge"], lw=0.65, zorder=4
        ))

    b1_reads_grey = [
        (0.35, 0.56, 0.836), (0.36, 0.62, 0.824), (0.37, 0.58, 0.808),
        (0.38, 0.64, 0.792), (0.39, 0.60, 0.776), (0.40, 0.57, 0.760),
        (0.12, 0.37, 0.730), (0.12, 0.38, 0.716),
        (0.81, 0.99, 0.836), (0.82, 0.99, 0.824), (0.83, 0.99, 0.808),
        (0.84, 0.99, 0.792), (0.85, 0.99, 0.776), (0.86, 0.99, 0.760),
        (0.87, 0.99, 0.744), (0.88, 0.99, 0.728),
        (0.42, 0.88, 0.674), (0.62, 0.98, 0.674),
    ]
    b1_reads_grey.extend((0.65+k*.006,0.80+k*.005,0.835-k*.009) for k in range(8))
    b1_reads_grey.extend((0.41,0.64,0.748-k*.009) for k in range(3))
    for s, e, ry in b1_reads_grey:
        fc = pal["read_fill"] if rng.random() > 0.35 else pal["read_fill_alt"]
        ax.add_patch(Rectangle(
            (b1_x0 + s * (b1_x1 - b1_x0), ry), (e - s) * (b1_x1 - b1_x0), 0.013,
            facecolor=fc, edgecolor="none", lw=0, zorder=4
        ))

    # 竖向失配条与假阳性 × 标记
    b1_mismatches = [
        (0.075, 0.765, 0.854, pal["nt_T"]),
        (0.235, 0.716, 0.750, pal["nt_G"]),
        (0.495, 0.720, 0.855, pal["nt_T"]),
        (0.968, 0.725, 0.855, pal["nt_C"]),
    ]
    for mp, my0, my1, mc in b1_mismatches:
        mx = b1_x0 + mp * (b1_x1 - b1_x0)
        for seg_y in np.linspace(my0, my1 - 0.014, 6):
            ax.add_patch(Rectangle((mx - 0.0014, seg_y), 0.0028, 0.011,
                                   facecolor=mc, edgecolor="none", zorder=6))
    for fp_x, fp_y in [(0.075, 0.752), (0.235, 0.706), (0.968, 0.714), (0.495, 0.650)]:
        ax.plot(b1_x0 + fp_x * (b1_x1 - b1_x0), fp_y, marker="x", markersize=4.8,
                markeredgewidth=1.4, color=pal["fp_red"], zorder=9)
    # 底部 call set 竖线
    for cp in [0.02, 0.495, 0.99]:
        ax.add_patch(Rectangle((b1_x0 + cp * (b1_x1 - b1_x0) - 0.0012, b1_y0 + 0.005),
                               0.0024, 0.015, facecolor=pal["feat_bench"], edgecolor="none", zorder=7))

    # 左侧竖排标注 ①
    _draw_badge(ax, 0.088, 0.613, 1, pal["badge_blue"], r_x=0.010, r_y=0.0175, fs=8.3)
    ax.text(0.088, 0.758, "直接映射至基准 1", rotation=90,
            ha="center", va="center", fontsize=9.2, fontweight="bold", color="#222222")

    # =========================================================================
    # 二、顶部右面板 ③（直接映射至基准 1，另一重复块）
    # =========================================================================
    b3_x0, b3_x1 = 0.478, 0.925
    b3_y0, b3_y1 = 0.618, 0.852
    b3_call_y = 0.668

    # 顶部坐标轴
    ax.plot([b3_x0, b3_x1], [0.958, 0.958], color="#222222", lw=0.75)
    for frac, lbl in [(0.11, "1,263,700"), (0.34, "1,263,900"), (0.58, "1,264,100"), (0.81, "1,264,300")]:
        tx = b3_x0 + frac * (b3_x1 - b3_x0)
        ax.plot([tx, tx], [0.958, 0.965], color="#222222", lw=0.75)
        ax.text(tx, 0.971, lbl, ha="center", va="bottom", fontsize=7.0, color="#222222")

    _draw_nt_strip(ax, b3_x0, b3_x1, 0.936, 0.946, nt_colors, seed=202, n_bases=175)

    g3_3 = [0.02, 0.05, 0.09, 0.13, 0.17, 0.22, 0.28, 0.34, 0.41, 0.49, 0.56, 0.63, 0.71, 0.78, 0.86]
    hg_3 = [0.03, 0.07, 0.12, 0.18, 0.24, 0.30, 0.36, 0.43, 0.50, 0.58]
    bm_3 = [0.04, 0.08, 0.16, 0.21, 0.33, 0.47, 0.53, 0.61, 0.69, 0.76, 0.82]
    _draw_feature_bars(ax, b3_x0, b3_x1, track_ys_top[0], 0.014, g3_3, pal["feat_graph"], bar_w=0.0026)
    _draw_feature_bars(ax, b3_x0, b3_x1, track_ys_top[1], 0.014, hg_3, pal["feat_bg"], bar_w=0.0026)
    _draw_feature_bars(ax, b3_x0, b3_x1, track_ys_top[2], 0.014, bm_3, pal["feat_bench"], bar_w=0.0024)

    for p in [0.065, 0.145]:
        ax.plot(b3_x0 + p * (b3_x1 - b3_x0), b3_y1 + 0.007, marker="v",
                markersize=4.5, color=pal["tri_cyan"], markeredgecolor="none", zorder=10)

    ax.add_patch(Rectangle((b3_x0, b3_y0), b3_x1 - b3_x0, b3_y1 - b3_y0,
                           facecolor=pal["align_bg"], edgecolor="#222222", lw=0.85, zorder=2))
    ax.add_patch(Rectangle((b3_x0 + 0.001, b3_y0 + 0.001), b3_x1 - b3_x0 - 0.002, b3_call_y - b3_y0,
                           facecolor=pal["call_bg"], edgecolor="none", zorder=3))
    ax.text(b3_x0 + 0.018, b3_y0 + 0.019, "目标检出集合", ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)

    # 阶梯斜向堆叠序列条
    for k in range(21):
        ry = 0.840 - k * 0.0085
        if ry < b3_call_y + 0.002:
            break
        s = max(0.0, 0.04 + k * 0.022 - (k % 3) * 0.015)
        e = min(0.99, s + 0.50 - (k % 4) * 0.04)
        ax.add_patch(Rectangle(
            (b3_x0 + s * (b3_x1 - b3_x0), ry), (e - s) * (b3_x1 - b3_x0), 0.011,
            facecolor=pal["read_fill"] if k % 2 == 0 else pal["read_fill_alt"],
            edgecolor="none", zorder=4
        ))

    for k in range(13):
        for x0,x1 in [(0.01,0.30),(0.79,0.99)]:
            dx=k*0.024
            left=x0+dx
            right=min(0.997,x1+dx)
            if left < right:
                ax.add_patch(Rectangle((b3_x0+left*(b3_x1-b3_x0),0.84-k*0.0085),(right-left)*(b3_x1-b3_x0),0.009,facecolor=pal["read_fill"],edgecolor="none",zorder=4))
    # 竖向失配条与假阳性 ×
    b3_mm = [
        (0.068, 0.842, 0.856, pal["nt_T"]),
        (0.142, 0.832, 0.856, pal["nt_C"]),
        (0.320, 0.778, 0.856, pal["nt_G"]),
        (0.460, 0.708, 0.856, pal["nt_G"]),
        (0.515, 0.678, 0.856, pal["nt_A"]),
        (0.680, 0.758, 0.856, pal["nt_G"]),
    ]
    for mp, my0, my1, mc in b3_mm:
        mx = b3_x0 + mp * (b3_x1 - b3_x0)
        ax.add_patch(Rectangle((mx - 0.0014, my0), 0.0028, my1 - my0,
                               facecolor=mc, edgecolor="none", zorder=6))
    for fp_x, fp_y in [(0.068, 0.836), (0.142, 0.822), (0.320, 0.768),
                       (0.460, 0.668), (0.515, 0.656), (0.680, 0.748)]:
        ax.plot(b3_x0 + fp_x * (b3_x1 - b3_x0), fp_y, marker="x", markersize=4.6,
                markeredgewidth=1.35, color=pal["fp_red"], zorder=9)
    for cp in [0.04, 0.32, 0.46, 0.515, 0.68]:
        ax.add_patch(Rectangle((b3_x0 + cp * (b3_x1 - b3_x0) - 0.0011, b3_y0 + 0.005),
                               0.0022, 0.014, facecolor=pal["feat_bench"], edgecolor="none", zorder=7))

    # 右侧竖排标注
    ax.text(0.937, 0.752, "直接映射至基准 1", rotation=90,
            ha="center", va="center", fontsize=9.4, fontweight="bold", color=pal["conn_blue"])

    # =========================================================================
    # 三、中间主干通道概览轨（区段 12 / 主干通道 1）
    # =========================================================================
    ov_x0, ov_x1 = 0.088, 0.925
    ov_y_axis = 0.520
    ov_y_rep0, ov_y_rep1 = 0.468, 0.494

    # 坐标与标签
    ax.text(ov_x0, 0.546, "区段 12", ha="left", va="center", fontsize=8.8, fontweight="bold", color="#111111")
    ax.plot([ov_x0, ov_x1], [0.533, 0.533], color="#222222", lw=0.75)
    for frac, lbl in [(0.19, "1,250,000"), (0.41, "1,255,000"), (0.63, "1,260,000"), (0.85, "1,265,000")]:
        tx = ov_x0 + frac * (ov_x1 - ov_x0)
        ax.plot([tx, tx], [0.533, 0.540], color="#222222", lw=0.75)
        ax.text(tx, 0.543, lbl, ha="center", va="bottom", fontsize=7.6, color="#111111")

    ax.text(ov_x0, 0.506, "主干通道 1", ha="left", va="center", fontsize=8.4, color="#111111")
    # 紫色主干线及均匀小箭头
    ax.plot([ov_x0 - 0.015, ov_x1 + 0.025], [ov_y_axis, ov_y_axis], color=pal["axis_purple"], lw=1.25, zorder=4)
    for ax_pos in np.linspace(ov_x0, ov_x1 + 0.01, 24):
        ax.plot([ax_pos - 0.005, ax_pos, ax_pos - 0.005],
                [ov_y_axis + 0.004, ov_y_axis, ov_y_axis - 0.004],
                color=pal["axis_purple"], lw=0.75, zorder=4)
    # 紫色节点方块（外显子抽象）
    for ef, ew in [(0.10, 0.008), (0.31, 0.005), (0.44, 0.006), (0.56, 0.006), (0.59, 0.009), (0.68, 0.007), (0.89, 0.006)]:
        ax.add_patch(Rectangle((ov_x0 + ef * (ov_x1 - ov_x0), ov_y_axis - 0.009),
                               ew, 0.018, facecolor=pal["exon_purple"], edgecolor="none", zorder=5))

    # 橙/砖红重复块及方向折线
    rep_blocks = [
        (0.01, 0.08, pal["rep_orange"], "重复块 4", "<"),
        (0.09, 0.35, pal["rep_orange"], "重复块 3", "<"),
        (0.36, 0.39, pal["rep_orange"], "", ""),
        (0.41, 0.43, pal["rep_dark"], "", ""),
        (0.45, 0.47, pal["rep_dark"], "", ""),
        (0.49, 0.51, pal["rep_orange"], "", ""),
        (0.54, 0.56, pal["rep_dark"], "", ""),
        (0.66, 0.90, pal["rep_orange"], "重复块 3", ">"),
    ]
    for s, e, rc, rlabel, rdir in rep_blocks:
        rx0 = ov_x0 + s * (ov_x1 - ov_x0)
        rx1 = ov_x0 + e * (ov_x1 - ov_x0)
        ax.add_patch(Rectangle((rx0, ov_y_rep0), rx1 - rx0, ov_y_rep1 - ov_y_rep0,
                               facecolor=rc, edgecolor="none", zorder=4))
        if rlabel:
            ax.text((rx0 + rx1) / 2, (ov_y_rep0 + ov_y_rep1) / 2 + 0.001, rlabel,
                    ha="center", va="center", fontsize=6.6, color="#111111", zorder=6)
        if rdir:
            step = 0.012
            for cx in np.arange(rx0 + 0.01, rx1 - 0.008, step):
                if rdir == "<":
                    ax.plot([cx + 0.003, cx, cx + 0.003],
                            [ov_y_rep0 - 0.005, ov_y_rep0 - 0.0085, ov_y_rep0 - 0.012],
                            color="#222222", lw=0.65, zorder=5)
                else:
                    ax.plot([cx - 0.003, cx, cx - 0.003],
                            [ov_y_rep0 - 0.005, ov_y_rep0 - 0.0085, ov_y_rep0 - 0.012],
                            color="#222222", lw=0.65, zorder=5)

    # 黄色高亮框 (对应 ① 与 ②) 与蓝色高亮框 (对应 ③)
    hy_x0, hy_x1 = ov_x0 + 0.235 * (ov_x1 - ov_x0), ov_x0 + 0.272 * (ov_x1 - ov_x0)
    hb_x0, hb_x1 = ov_x0 + 0.728 * (ov_x1 - ov_x0), ov_x0 + 0.768 * (ov_x1 - ov_x0)
    hl_y0, hl_y1 = 0.456, 0.556

    ax.add_patch(Rectangle((hy_x0, hl_y0), hy_x1 - hy_x0, hl_y1 - hl_y0,
                           facecolor=pal["hl_yellow"], edgecolor="#222222", lw=0.9, alpha=0.45, zorder=7))
    ax.add_patch(Rectangle((hb_x0, hl_y0), hb_x1 - hb_x0, hl_y1 - hl_y0,
                           facecolor=pal["hl_blue"], edgecolor="#222222", lw=0.9, alpha=0.45, zorder=7))

    # 徽章 1, 2, 3（高亮区上下）
    _draw_badge(ax, (hy_x0 + hy_x1) / 2, hl_y1 + 0.022, 1, pal["badge_blue"], r_x=0.011, r_y=0.0195, fs=8.8)
    _draw_badge(ax, (hy_x0 + hy_x1) / 2, hl_y0 - 0.022, 2, pal["badge_blue"], r_x=0.011, r_y=0.0195, fs=8.8)
    _draw_badge(ax, (hb_x0 + hb_x1) / 2, hl_y1 + 0.022, 3, pal["badge_blue"], r_x=0.011, r_y=0.0195, fs=8.8)

    # 放大连接线：蓝色连接 ①/③；黑色箭头连接 ②
    ax.plot([hy_x0, b1_x0], [hl_y1, b1_y0], color=pal["conn_blue"], lw=1.25, zorder=6)
    ax.plot([hy_x1, b1_x1], [hl_y1, b1_y0], color=pal["conn_blue"], lw=1.25, zorder=6)
    ax.plot([hb_x0, b3_x0], [hl_y1, b3_y0], color=pal["conn_blue"], lw=1.25, zorder=6)
    ax.plot([hb_x1, b3_x1], [hl_y1, b3_y0], color=pal["conn_blue"], lw=1.25, zorder=6)

    # =========================================================================
    # 四、底部宽面板 ②（融合图谱映射并回投基准 1）
    # =========================================================================
    b2_x0, b2_x1 = 0.088, 0.925
    b2_y0, b2_y1 = 0.022, 0.307
    b2_call_y = 0.092

    # 顶部坐标轴与向下连接箭头
    ax.annotate("", xy=(b2_x0 + 0.005, 0.440), xytext=(hy_x0, hl_y0),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.05))
    ax.annotate("", xy=(b2_x1 - 0.005, 0.440), xytext=(hy_x1, hl_y0),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.05))

    ax.text(b2_x0 - 0.008, 0.383, "基准 1", ha="right", va="center", fontsize=8.3, color="#111111")
    ax.plot([b2_x0, b2_x1], [0.398, 0.398], color="#222222", lw=0.75)
    for frac, lbl in [(0.11, "1,252,000"), (0.37, "1,252,200"), (0.63, "1,252,400"), (0.89, "1,252,600")]:
        tx = b2_x0 + frac * (b2_x1 - b2_x0)
        ax.plot([tx, tx], [0.398, 0.405], color="#222222", lw=0.75)
        ax.text(tx, 0.409, lbl, ha="center", va="bottom", fontsize=7.0, color="#222222")

    _draw_nt_strip(ax, b2_x0, b2_x1, 0.378, 0.388, nt_colors, seed=303, n_bases=260)

    track_ys_bot = [0.363, 0.342, 0.320]
    for ty, tl in zip(track_ys_bot, track_labels):
        ax.text(b2_x0 + 0.012, ty, tl, ha="left", va="center", fontsize=7.6, color="#222222")

    g3_2 = [0.16, 0.21, 0.25, 0.31, 0.36, 0.41, 0.45, 0.51, 0.57, 0.62, 0.68, 0.72, 0.75, 0.78, 0.81, 0.85, 0.90, 0.95]
    hg_2 = [0.22, 0.27, 0.33, 0.48, 0.53, 0.58, 0.64, 0.69, 0.74, 0.79, 0.83, 0.87, 0.92]
    bm_2 = [0.19, 0.24, 0.46, 0.52, 0.66, 0.77, 0.88]
    _draw_feature_bars(ax, b2_x0, b2_x1, track_ys_bot[0], 0.015, g3_2, pal["feat_graph"], bar_w=0.0024)
    _draw_feature_bars(ax, b2_x0, b2_x1, track_ys_bot[1], 0.015, hg_2, pal["feat_bg"], bar_w=0.0024)
    _draw_feature_bars(ax, b2_x0, b2_x1, track_ys_bot[2], 0.015, bm_2, pal["feat_bench"], bar_w=0.0022)

    for p in [0.51, 0.56, 0.60, 0.66, 0.69, 0.72, 0.78, 0.81, 0.85, 0.88, 0.92, 0.95]:
        ax.plot(b2_x0 + p * (b2_x1 - b2_x0), b2_y1 + 0.008, marker="v",
                markersize=4.5, color=pal["tri_cyan"], markeredgecolor="none", zorder=10)

    # 主框背景与底部空白带（更多不含目标特征序列）
    ax.add_patch(Rectangle((b2_x0, b2_y0), b2_x1 - b2_x0, b2_y1 - b2_y0,
                           facecolor=pal["align_bg"], edgecolor="#222222", lw=0.85, zorder=2))
    ax.add_patch(Rectangle((b2_x0 + 0.001, b2_y0 + 0.001), b2_x1 - b2_x0 - 0.002, 0.100,
                           facecolor=pal["call_bg"], edgecolor="none", zorder=3))
    ax.text(b2_x0 + 0.115, b2_y0 + 0.017, "目标检出集合", ha="left", va="center", fontsize=7.6, color="#222222", zorder=8)
    ax.text(0.68, 0.105, "更多不含目标特征序列", ha="center", va="center", fontsize=8.0, color="#222222", zorder=8)
    _draw_v_dots(ax, 0.31, 0.105, span=0.022, color="#222222", sz=1.9)
    _draw_v_dots(ax, 0.52, 0.105, span=0.022, color="#222222", sz=1.9)
    _draw_v_dots(ax, 0.83, 0.105, span=0.022, color="#222222", sz=1.9)

    # 密集堆叠序列条（三波斜向堆叠，视觉还原度 1:1）
    for k in range(20):
        ry = 0.296 - k * 0.0088
        if ry < 0.128:
            break
        # 左波
        s1 = max(0.0, 0.01 + k * 0.011)
        e1 = min(0.45, s1 + 0.28 + (k % 3) * 0.03)
        ax.add_patch(Rectangle((b2_x0 + s1 * (b2_x1 - b2_x0), ry), (e1 - s1) * (b2_x1 - b2_x0),
                               0.0083, facecolor=pal["read_fill"], edgecolor="none", lw=0, zorder=4))
        # 中波
        s2 = max(0.32, 0.35 + k * 0.009)
        e2 = min(0.75, s2 + 0.29 - (k % 2) * 0.02)
        ax.add_patch(Rectangle((b2_x0 + s2 * (b2_x1 - b2_x0), ry), (e2 - s2) * (b2_x1 - b2_x0),
                               0.0068, facecolor=pal["read_fill_alt"] if k % 3 == 0 else pal["read_fill"],
                               edgecolor="none", lw=0, zorder=4))
        # 右波
        s3 = max(0.68, 0.72 + (k % 6) * 0.012)
        e3 = 0.995 if k < 9 else s3
        ax.add_patch(Rectangle((b2_x0 + s3 * (b2_x1 - b2_x0), ry), (e3 - s3) * (b2_x1 - b2_x0),
                               0.0083, facecolor=pal["read_fill"], edgecolor="none", lw=0, zorder=4))

        # 稀疏随机微色点模拟局部测序噪声
        for _ in range(2):
            nx = b2_x0 + rng.uniform(0.08, 0.94) * (b2_x1 - b2_x0)
            nc = nt_colors[int(rng.integers(0, 4))]
            ax.add_patch(Rectangle((nx, ry + 0.0005), 0.0022, 0.0056, facecolor=nc, edgecolor="none", zorder=5))

    # 底部白色区域少量背景序列条
    for s, e, ry in [(0.16, 0.36, 0.072), (0.20, 0.42, 0.064), (0.58, 0.79, 0.070), (0.76, 0.97, 0.065)]:
        ax.add_patch(Rectangle((b2_x0 + s * (b2_x1 - b2_x0), ry), (e - s) * (b2_x1 - b2_x0),
                               0.0083, facecolor=pal["read_fill"], edgecolor="none", zorder=4))

    # 突出真阳性竖向特征列
    b2_tp_cols = [
        (0.242, 0.140, 0.306, pal["nt_C"]),
        (0.495, 0.140, 0.306, pal["nt_T"]),
        (0.518, 0.155, 0.306, pal["nt_A"]),
        (0.570, 0.130, 0.306, pal["nt_T"]),
        (0.652, 0.162, 0.306, pal["nt_T"]),
        (0.688, 0.155, 0.306, pal["nt_A"]),
        (0.778, 0.200, 0.306, pal["nt_T"]),
        (0.795, 0.205, 0.306, pal["nt_C"]),
        (0.835, 0.200, 0.306, pal["nt_T"]),
    ]
    for x0 in (0.769,0.786,0.808,0.823,0.851,0.865):
        b2_tp_cols.append((x0,0.227,0.303,nt_colors[int(rng.integers(1,3))]))
    for mp, my0, my1, mc in b2_tp_cols:
        if mp>0.48:
            ax.add_patch(Rectangle((b2_x0+mp*(b2_x1-b2_x0)-0.0014,0.055),0.0028,0.024,facecolor=mc,edgecolor="none",zorder=6))
        mx = b2_x0 + mp * (b2_x1 - b2_x0)
        ax.add_patch(Rectangle((mx - 0.0014, my0), 0.0028, my1 - my0,
                               facecolor=mc, edgecolor="none", zorder=6))

    # 真阳性黑色向上三角 ▲
    for tp_x, tp_y in [(0.242, 0.133), (0.495, 0.132), (0.570, 0.123), (0.795, 0.197)]:
        ax.plot(b2_x0 + tp_x * (b2_x1 - b2_x0), tp_y, marker="^",
                markersize=4.8, color=pal["tp_black"], markeredgecolor="none", zorder=10)
    # 底部 call set 竖线
    for cp in [0.242, 0.495, 0.570, 0.780, 0.795, 0.835, 0.96]:
        ax.add_patch(Rectangle((b2_x0 + cp * (b2_x1 - b2_x0) - 0.0011, b2_y0 + 0.004),
                               0.0022, 0.017, facecolor=pal["feat_bench"], edgecolor="none", zorder=7))

    # 左侧竖排标注 ②
    _draw_badge(ax, 0.060, 0.043, 2, pal["badge_blue"], r_x=0.010, r_y=0.0175, fs=8.3)
    ax.text(0.056, 0.170, "融合图谱映射\n并回投基准 1", rotation=90,
            ha="center", va="center", fontsize=8.8, fontweight="bold", color="#222222", linespacing=1.18)
    # 右侧竖排标注
    ax.text(0.937, 0.160, "含目标特征序列", rotation=90,
            ha="center", va="center", fontsize=8.8, color=pal["conn_blue"])

    # 最右侧跨层蓝色折线箭头（② -> ③）
    arr_x = 0.958
    ax.plot([b2_x1 + 0.004, arr_x, arr_x, b3_x1 + 0.016],
            [0.240, 0.240, 0.742, 0.742],
            color=pal["conn_blue"], lw=1.25, zorder=6)
    ax.annotate("", xy=(b3_x1 + 0.003, 0.742), xytext=(b3_x1 + 0.025, 0.742),
                arrowprops=dict(arrowstyle="->", color=pal["conn_blue"], lw=1.25), zorder=7)
    _draw_badge(ax, 0.976, 0.305, 3, pal["badge_blue"], r_x=0.010, r_y=0.0175, fs=8.2)
    ax.text(0.976, 0.495, "直接映射至基准 1 时误配至另一重复块 3",
            rotation=90, ha="center", va="center", fontsize=8.5, color=pal["conn_blue"])

    # =========================================================================
    # 五、底部统一图例栏
    # =========================================================================
    ly = 0.006
    ax.plot(0.155, ly, marker="^", markersize=6.2, color=pal["tp_black"], linestyle="none")
    ax.text(0.168, ly, "正确检出特征", ha="left", va="center", fontsize=8.6, color="#111111")

    ax.plot(0.312, ly, marker="x", markersize=6.2, markeredgewidth=1.6, color=pal["fp_red"], linestyle="none")
    ax.text(0.325, ly, "误报特征", ha="left", va="center", fontsize=8.6, color="#111111")

    ax.plot(0.470, ly, marker="v", markersize=6.2, color=pal["tri_cyan"], linestyle="none")
    ax.text(0.483, ly, "序列支持的背景库特征", ha="left", va="center", fontsize=8.6, color="#111111")

    # 符号编码彩色字母
    ax.text(0.755, ly, "通道编码: ", ha="right", va="center", fontsize=8.6, color="#111111")
    for idx_c, (ch, cc) in enumerate([("1,", pal["nt_A"]), ("2,", pal["nt_T"]), ("3,", pal["nt_C"]), ("4", pal["nt_G"])]):
        ax.text(0.761 + idx_c * 0.021, ly, ch, ha="left", va="center",
                fontsize=8.8, fontweight="bold", color=cc)


def main():
    pal = _resolve_colors()
    # 精确匹配原图宽高比 1600 / 2230 = 0.7175
    fig = plt.figure(figsize=(10.0, 14.26), dpi=240, facecolor="#FFFFFF")

    _draw_panel_a(fig, pal)
    _draw_panel_b(fig, pal)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
