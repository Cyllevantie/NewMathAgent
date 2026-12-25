# -*- coding: utf-8 -*-
"""1:1 replication of d00469: 折线与活跃度热图联合面板（高密复合数据面板）。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(h))


def _blend_hex(c_low: str, c_high: str, t: float) -> tuple:
    a = _hex_to_rgb(c_low)
    b = _hex_to_rgb(c_high)
    return tuple((1.0 - t) * a + t * b)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 检测换色钩子
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env)
    palette = get_palette("auto") if use_recolor else []

    # 基础配色（默认 1:1 复刻原图采样色）
    if use_recolor and len(palette) >= 5:
        line_colors = [palette[i] for i in range(5)]
        cov_c_top = palette[0]
        cov_c_bot = palette[1]
        cov_base = "#F2F4F7"
    else:
        line_colors = ["#0B0B0B"] * 5
        cov_c_top = None
        cov_c_bot = None
        cov_base = None

    # 连续色图（默认原图采样：乳白黄 -> 橙 -> 亮红 -> 深紫红）
    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    else:
        orig_stops = [
            (0.00, "#FFFFEE"),
            (0.10, "#F8F7C9"),
            (0.22, "#FDEC9C"),
            (0.34, "#FED77A"),
            (0.46, "#FAAE58"),
            (0.57, "#F68D4B"),
            (0.68, "#F15C3E"),
            (0.78, "#EC282C"),
            (0.87, "#B81834"),
            (0.95, "#7A0E2E"),
            (1.00, "#4A081C"),
        ]
        hm_cmap = mcolors.LinearSegmentedColormap.from_list("d00469_orig", orig_stops)

    # 脱敏中文化标签
    stages = ["甲", "乙", "丙", "丁", "甲"]
    modules = ["模块 A", "模块 B", "模块 C", "模块 D", "模块 E"]
    cov_names = ["信号A", "信号B"]

    # 顶部双驱动信号灰度条采样（周期阶段甲-乙-丙-丁-甲）
    # 信号A（对应原图上排）
    e2_hex = ["#231F20", "#FBFBFB", "#EBEBEB", "#404447", "#000002"]
    # 信号B（对应原图下排）
    p4_hex = ["#8B8F92", "#2B2F32", "#000002", "#C7C8CA", "#8B8F92"]
    # 强度值 [0=浅, 1=深]，供换色模式下主题渐变复用
    e2_level = [1.0 - float(_hex_to_rgb(c).mean()) for c in e2_hex]
    p4_level = [1.0 - float(_hex_to_rgb(c).mean()) for c in p4_hex]

    # 5 条周期响应曲线（按像素标定，首尾周期闭合，单位 log2 比值）
    x_idx = np.arange(5, dtype=float)
    curves = np.array([
        [4.60, 4.50, 5.45, 3.92, 4.60],   # 模块 A
        [3.10, 2.45, 2.80, 2.15, 3.10],   # 模块 B
        [-0.60, -0.58, 0.02, -0.82, -0.60],  # 模块 C
        [-2.05, -2.18, -2.12, -2.85, -2.05], # 模块 D
        [-2.05, -3.30, -4.02, -4.38, -2.05], # 模块 E
    ])

    # 5x5 活跃度矩阵（映射至色标范围 vmin=0.058, vmax=0.082，精准还原原图每格颜色）
    # 归一化位置映射：#F8F7C9->0.10, #FDEC9C->0.22, #FED77A->0.34, #FAAE58->0.46,
    #                #F68D4B->0.57, #F15C3E->0.68, #EC282C->0.78, #7A0E2E->0.95
    vmin, vmax = 0.058, 0.082
    hm_norm = np.array([
        [0.57, 0.68, 0.57, 0.57, 0.57],  # 模块 A
        [0.57, 0.57, 0.46, 0.46, 0.57],  # 模块 B
        [0.22, 0.10, 0.10, 0.22, 0.22],  # 模块 C
        [0.10, 0.10, 0.22, 0.34, 0.10],  # 模块 D
        [0.95, 0.78, 0.34, 0.57, 0.95],  # 模块 E
    ])
    hm_data = vmin + hm_norm * (vmax - vmin)

    # 画布设置（与原图 AR=1.486 严格一致）
    fig = plt.figure(figsize=(7.43, 5.00), facecolor="#FFFFFF")

    # 子图精确归一化布局
    # Panel E 主折线图坐标系
    line_rect = [0.138, 0.138, 0.372, 0.594]  # [left, bottom, width, height]
    ax_line = fig.add_axes(line_rect)

    # Panel E 顶部双行信号指示条坐标系（与主图左右对齐）
    cov_rect = [0.138, 0.748, 0.372, 0.120]
    ax_cov = fig.add_axes(cov_rect)

    # Panel F 5x5 热图坐标系
    hm_rect = [0.718, 0.132, 0.220, 0.576]
    ax_hm = fig.add_axes(hm_rect)

    # Panel F 顶部紧凑横向色标
    cb_rect = [0.795, 0.784, 0.148, 0.038]
    ax_cb = fig.add_axes(cb_rect)

    # 全画布透明辅助层，用于绘制精确跨面板引线与中间分类标签
    ax_mid = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_mid.set_xlim(0.0, 1.0)
    ax_mid.set_ylim(0.0, 1.0)
    ax_mid.set_xticks([])
    ax_mid.set_yticks([])
    ax_mid.set_zorder(10)

    # ---------------- 1. 绘制顶部信号条 ----------------
    ax_cov.set_xlim(-0.42, 4.42)
    ax_cov.set_ylim(0.0, 2.0)
    ax_cov.set_xticks([])
    ax_cov.set_yticks([])
    for sp in ax_cov.spines.values():
        sp.set_visible(False)

    bar_w = 0.87
    bar_h = 0.83
    for j in range(5):
        xc = float(j) - bar_w / 2.0
        # 上排：信号A
        if use_recolor and cov_c_top is not None:
            fc_top = _blend_hex(cov_base, cov_c_top, 0.08 + 0.92 * e2_level[j])
        else:
            fc_top = e2_hex[j]
        rect_top = Rectangle(
            (xc, 1.0 + (1.0 - bar_h) / 2.0), bar_w, bar_h,
            facecolor=fc_top, edgecolor="none", linewidth=0.0
        )
        ax_cov.add_patch(rect_top)

        # 下排：信号B
        if use_recolor and cov_c_bot is not None:
            fc_bot = _blend_hex(cov_base, cov_c_bot, 0.08 + 0.92 * p4_level[j])
        else:
            fc_bot = p4_hex[j]
        rect_bot = Rectangle(
            (xc, (1.0 - bar_h) / 2.0), bar_w, bar_h,
            facecolor=fc_bot, edgecolor="none", linewidth=0.0
        )
        ax_cov.add_patch(rect_bot)

    # 信号条左侧标签
    fig.text(0.126, cov_rect[1] + cov_rect[3] * 0.75, cov_names[0],
             ha="right", va="center", fontsize=15.0, color="#1F1F1F")
    fig.text(0.126, cov_rect[1] + cov_rect[3] * 0.25, cov_names[1],
             ha="right", va="center", fontsize=15.0, color="#1F1F1F")

    # ---------------- 2. 绘制 Panel E 折线图 ----------------
    xlim_e = (-0.42, 4.42)
    ylim_e = (-5.0, 5.95)
    ax_line.set_xlim(*xlim_e)
    ax_line.set_ylim(*ylim_e)

    # 零基准灰色虚线
    ax_line.axhline(0.0, color="#7E7E7E", linestyle=(0, (3.2, 2.6)), linewidth=1.35, zorder=1)

    # 5 条响应折线
    for i in range(5):
        ax_line.plot(
            x_idx, curves[i],
            color=line_colors[i], linewidth=2.35,
            solid_capstyle="round", solid_joinstyle="round",
            zorder=3
        )

    # 坐标轴样式（仅保留左与下黑色实线脊线）
    ax_line.spines["top"].set_visible(False)
    ax_line.spines["right"].set_visible(False)
    ax_line.spines["left"].set_linewidth(2.0)
    ax_line.spines["left"].set_color("#262626")
    ax_line.spines["bottom"].set_linewidth(2.0)
    ax_line.spines["bottom"].set_color("#262626")

    ax_line.set_yticks([-5, 0, 5])
    ax_line.set_yticklabels(["-5", "0", "5"], fontsize=15.5, color="#1F1F1F")
    ax_line.set_xticks(x_idx)
    ax_line.set_xticklabels(stages, fontsize=15.5, color="#1F1F1F")
    ax_line.tick_params(axis="both", which="major", direction="out", length=4.8, width=1.8,
                        colors="#262626", pad=5)

    # Y 轴标题
    ax_line.set_ylabel("log2 (主域 / 辅域)", fontsize=15.5, color="#1F1F1F", labelpad=5)

    # ---------------- 3. 绘制 Panel F 热图 ----------------
    ax_hm.imshow(
        hm_data, cmap=hm_cmap, vmin=vmin, vmax=vmax,
        aspect="auto", interpolation="nearest", origin="upper"
    )
    ax_hm.set_xticks(np.arange(5))
    ax_hm.set_xticklabels(stages, fontsize=15.5, color="#1F1F1F")
    ax_hm.set_yticks([])
    ax_hm.tick_params(axis="x", length=0, pad=6)
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # ---------------- 4. 绘制 Panel F 顶部色标 ----------------
    grad = np.linspace(vmin, vmax, 256).reshape(1, -1)
    ax_cb.imshow(
        grad, cmap=hm_cmap, vmin=vmin, vmax=vmax,
        aspect="auto", extent=[vmin, vmax, 0.0, 1.0], origin="lower"
    )
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.06, 0.08])
    ax_cb.set_xticklabels(["0.06", "0.08"], fontsize=13.5, color="#1F1F1F")
    ax_cb.tick_params(axis="x", length=3.0, width=1.1, colors="#262626", pad=3)
    for sp in ax_cb.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.1)
        sp.set_color("#1A1A1A")
    ax_cb.set_title("活跃度", fontsize=15.5, color="#1F1F1F", pad=6)

    # ---------------- 5. 中间模块标签与跨面板连接引线 ----------------
    def _line_data_to_fig(xv: float, yv: float) -> tuple:
        fx = line_rect[0] + (xv - xlim_e[0]) / (xlim_e[1] - xlim_e[0]) * line_rect[2]
        fy = line_rect[1] + (yv - ylim_e[0]) / (ylim_e[1] - ylim_e[0]) * line_rect[3]
        return fx, fy

    label_xc = 0.614
    left_gap = 0.056   # 从文字中心向左留白至引线终点
    right_gap = 0.056  # 从文字中心向右留白至引线起点
    hm_left = hm_rect[0] - 0.005

    for i, name in enumerate(modules):
        # 热图第 i 行中心在画布中的 y 坐标（i=0 在顶部）
        fy_row = hm_rect[1] + (4.5 - i) / 5.0 * hm_rect[3]
        # 曲线右端点（x=4）在画布中的坐标
        fx_curve, fy_curve = _line_data_to_fig(4.0, float(curves[i, 4]))

        # 标签居中放置
        ax_mid.text(
            label_xc, fy_row, name,
            ha="center", va="center", fontsize=15.0, color="#1F1F1F"
        )
        # 左侧引线：折线右端 -> 标签左侧
        ax_mid.plot(
            [fx_curve + 0.004, label_xc - left_gap],
            [fy_curve, fy_row],
            color="#6E6B6C", linewidth=1.25, solid_capstyle="round"
        )
        # 右侧水平引线：标签右侧 -> 热图左缘
        ax_mid.plot(
            [label_xc + right_gap, hm_left],
            [fy_row, fy_row],
            color="#6E6B6C", linewidth=1.25, solid_capstyle="round"
        )

    # ---------------- 6. 面板大写字母编号 E / F ----------------
    fig.text(0.080, 0.892, "E", fontsize=21.0, fontweight="bold", color="#1A1A1A",
             ha="left", va="bottom")
    fig.text(0.635, 0.892, "F", fontsize=21.0, fontweight="bold", color="#1A1A1A",
             ha="left", va="bottom")

    # 隐形白边锚点以稳定锁定导出纵横比（与 7.43:5.00 一致）
    fig.text(0.015, 0.015, " ", fontsize=1)
    fig.text(0.985, 0.985, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
