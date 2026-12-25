# -*- coding: utf-8 -*-
"""d00461: 石墨烯双极性与硅注入电流族曲线（Nature 1:1 纯代码复刻，中文脱敏版）"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from matplotlib.ticker import LogLocator, NullFormatter
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格使用原图精确配色；环境变量换色模式下切换主题色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2], True
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return cm(0.18), cm(0.56), cm(0.84), True

    # 原图精确配色：纯蓝、纯红、中性灰
    return "#1010FF", "#FF0B0B", "#888888", False


def _build_graphene_hole_curves():
    """生成石墨烯空穴注入 6 条电流族曲线（x ∈ [-4.50, -1.24]）。"""
    # x 节点与原图方块位置一一对应
    x = np.array([-4.50, -4.20, -3.90, -3.60, -3.30, -3.00, -2.70, -2.40, -2.10, -1.80, -1.50, -1.32, -1.24])
    x_dense = np.linspace(-4.50, -1.24, 160)

    # 6 条曲线从最浅 (k=0, V_DS=-3.45 V) 到最深 (k=5, V_DS=-3.70 V) 的锚点 log10(I)
    x_anc = np.array([-4.50, -3.90, -3.30, -2.70, -2.10, -1.70, -1.45, -1.32, -1.24])
    y_anc_top = np.array([-10.22, -10.50, -10.80, -11.15, -11.65, -12.22, -12.88, -13.52, -14.88])
    y_anc_bot = np.array([-11.42, -11.72, -12.06, -12.44, -12.92, -13.35, -13.75, -14.12, -14.90])

    # 在中间区域稍做自然分离，末尾向 -1.24 处急剧收敛
    fracs = np.array([0.00, 0.21, 0.42, 0.62, 0.81, 1.00])
    alphas = np.linspace(0.42, 1.00, 6)
    curves = []
    for k, (f, a) in enumerate(zip(fracs, alphas)):
        y_anc = y_anc_bot + f * (y_anc_top - y_anc_bot)
        # 末段陡降微调，使高偏压曲线在 -1.5~-1.3 处略微更饱满
        y_anc[5] += 0.08 * (f - 0.5)
        y_anc[6] += 0.14 * (f - 0.5)
        y_anc[7] += 0.04 * (f - 0.5)
        # 最浅曲线末段在 -1.30 处终止于 ~5e-14，最深曲线直达 ~1.3e-15
        pchip = PchipInterpolator(x_anc, y_anc)
        if k == 0:
            xm = x[x <= -1.45]
            xd = x_dense[x_dense <= -1.45]
        elif k == 1:
            xm = x[x <= -1.30]
            xd = x_dense[x_dense <= -1.30]
        else:
            xm = x
            xd = x_dense
        curves.append((xd, 10.0 ** pchip(xd), xm, 10.0 ** pchip(xm), a))
    return curves


def _build_graphene_electron_curves():
    """生成石墨烯电子注入 6 条电流族曲线（x ∈ [2.80, 3.79]）。"""
    rng = np.random.default_rng(461)
    x_anc = np.array([2.80, 2.86, 2.94, 3.04, 3.16, 3.30, 3.46, 3.63, 3.79])
    # 6 条曲线从最深 (k=5, V_DS=4.2 V) 到最浅 (k=0, V_DS=3.7 V)
    y_anc_top = np.array([-13.85, -13.00, -12.15, -11.42, -10.95, -10.70, -10.55, -10.46, -10.38])
    y_anc_4   = np.array([-14.15, -13.25, -12.40, -11.75, -11.35, -11.10, -10.94, -10.84, -10.78])
    y_anc_3   = np.array([-14.28, -13.45, -12.75, -12.22, -11.88, -11.62, -11.44, -11.32, -11.24])
    y_anc_2   = np.array([-14.42, -13.78, -13.15, -12.72, -12.42, -12.16, -11.98, -11.82, -11.72])
    y_anc_1   = np.array([-14.80, -14.12, -13.55, -13.15, -12.90, -12.68, -12.48, -12.34, -12.24])
    y_anc_bot = np.array([-15.38, -14.26, -13.78, -13.58, -13.38, -13.20, -13.04, -12.94, -12.92])

    all_anc = [y_anc_bot, y_anc_1, y_anc_2, y_anc_3, y_anc_4, y_anc_top]
    alphas = np.linspace(0.42, 1.00, 6)

    # 标记点 x 位置（低 x 处更密集，高 x 处均匀）
    xm_common = np.array([2.80, 2.84, 2.89, 2.95, 3.04, 3.16, 3.31, 3.47, 3.63, 3.79])
    curves = []
    for k, (y_anc, a) in enumerate(zip(all_anc, alphas)):
        pchip = PchipInterpolator(x_anc, y_anc)
        if k == 0:
            # 最低偏压曲线在噪声底附近呈现真实测量抖动（3.2 以上抬高避开虚线箭头）
            xm = np.array([2.81, 2.86, 2.91, 2.97, 3.05, 3.13, 3.22, 3.30, 3.39, 3.48, 3.57, 3.66, 3.79])
            ym = pchip(xm) + np.array([
                0.0, 0.22, -0.32, -0.45, 0.14, -0.22, -0.18, 0.24, -0.12, 0.02, 0.10, 0.24, -0.02
            ])
            xd, yd = xm, 10.0 ** ym
        elif k == 1:
            xm = xm_common
            ym = pchip(xm) + rng.normal(0.0, 0.035, size=xm.size)
            ym[0] = -14.88
            xd = np.linspace(xm[0], xm[-1], 120)
            yd = 10.0 ** PchipInterpolator(xm, ym)(xd)
        else:
            xm = xm_common
            ym = pchip(xm)
            xd = np.linspace(xm[0], xm[-1], 120)
            yd = 10.0 ** pchip(xd)
        curves.append((xd, yd, xm, 10.0 ** ym, a))
    return curves


def _build_silicon_electron_curves():
    """生成硅电子注入 3 条三角标记族曲线（x ∈ [4.30, 7.48]，倒 V 型峰值）。"""
    # 低偏压曲线 (V_DS = 5.4 V)，峰值在 (5.48, 2.2e-14)
    x0 = np.array([4.32, 4.46, 4.60, 4.74, 4.86, 4.98, 5.10, 5.22, 5.34, 5.44, 5.56, 5.68, 5.82, 5.96, 6.10, 6.26, 6.40, 6.54])
    y0 = 10.0 ** np.array([
        -14.82, -14.68, -14.54, -14.38, -14.24, -14.12, -14.00, -13.86, -13.76, -13.68,
        -13.66, -13.72, -13.84, -14.00, -14.16, -14.38, -14.60, -14.84
    ])

    # 中偏压曲线 (V_DS = 5.8 V)，峰值在 (5.92, 1.05e-13)
    x1 = np.array([4.42, 4.56, 4.70, 4.82, 4.94, 5.06, 5.18, 5.30, 5.42, 5.54, 5.66, 5.76, 5.86, 5.96, 6.08, 6.22, 6.38, 6.58, 6.80])
    y1 = 10.0 ** np.array([
        -14.78, -14.60, -14.44, -14.30, -14.16, -14.04, -13.92, -13.78, -13.64, -13.48,
        -13.30, -13.16, -13.06, -13.00, -13.04, -13.16, -13.38, -13.66, -13.86
    ])
    # 中偏压曲线右翼伴随的少量微圆点
    x1_dots = np.array([6.04, 6.28, 6.52, 6.72])
    y1_dots = 10.0 ** np.array([-13.06, -13.30, -13.62, -13.78])

    # 高偏压曲线 (V_DS = 6.2 V)，峰值在 (6.34, 3.2e-13)
    x2 = np.array([4.50, 4.64, 4.78, 4.90, 5.02, 5.14, 5.26, 5.38, 5.50, 5.62, 5.74, 5.86, 5.98, 6.08, 6.18, 6.27, 6.36, 6.46, 6.57, 6.70, 6.90, 7.10, 7.30, 7.48])
    y2 = 10.0 ** np.array([
        -14.74, -14.56, -14.38, -14.24, -14.10, -13.96, -13.84, -13.70, -13.56, -13.40,
        -13.24, -13.08, -12.90, -12.74, -12.58, -12.51, -12.49, -12.52, -12.60, -12.72,
        -12.88, -13.08, -13.30, -13.50
    ])
    return [(x0, y0, 0.72), (x1, y1, 0.78), (x2, y2, 0.86)], (x1_dots, y1_dots)


def _draw_mixed_color_label(fig, renderer, x_start_fig, y_fig, segments, fontsize=11.5):
    """在图坐标系中绘制多色拼接文字，逐段测量宽度避免任何重叠。"""
    fig_w_px = fig.get_figwidth() * fig.dpi
    pad_px = 2.0
    cur_x = x_start_fig
    for txt, col, weight in segments:
        t = fig.text(
            cur_x, y_fig, txt,
            color=col, fontsize=fontsize, fontweight=weight,
            va="center", ha="left", zorder=10,
        )
        bb = t.get_window_extent(renderer=renderer)
        cur_x += (bb.width + pad_px) / fig_w_px


def _axes_arrow(ax, xy_start_data, xy_end_data, rad, color):
    """在显示/轴坐标中绘制平滑虚线弧形箭头（避免对数 y 轴扭曲）。"""
    disp_to_axes = ax.transAxes.inverted()
    p0 = disp_to_axes.transform(ax.transData.transform(xy_start_data))
    p1 = disp_to_axes.transform(ax.transData.transform(xy_end_data))
    arr = FancyArrowPatch(
        p0, p1,
        transform=ax.transAxes,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=6.8,head_width=3.8",
        lw=1.7,
        linestyle=(0, (3.2, 2.5)),
        color=color,
        clip_on=False,
        zorder=7,
    )
    ax.add_patch(arr)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    blue_col, red_col, gray_col, is_recolor = _resolve_colors()

    # 原图尺寸 1071x868, AR=1.2339；匹配精确边框比例
    fig = plt.figure(figsize=(7.40, 6.00), facecolor="#FFFFFF")

    # 精确边框坐标（紧凑贴合原图留白比例）
    ax_left = 0.188
    ax_right = 0.962
    ax_bottom = 0.160
    ax_top = 0.922
    ax_total_w = ax_right - ax_left
    ax_h = ax_top - ax_bottom

    # 断轴间隙位于 41.22% ~ 42.59% 处
    left_frac = 0.412
    gap_frac = 0.015
    right_frac = 1.0 - left_frac - gap_frac

    ax1 = fig.add_axes([ax_left, ax_bottom, ax_total_w * left_frac, ax_h])
    ax2 = fig.add_axes([ax_left + ax_total_w * (left_frac + gap_frac), ax_bottom, ax_total_w * right_frac, ax_h], sharey=ax1)

    ymin, ymax = 3.2e-16, 6.0e-10
    ax1.set_xlim(-5.0, -1.20)
    ax2.set_xlim(2.68, 8.0)
    ax1.set_ylim(ymin, ymax)

    for ax in (ax1, ax2):
        ax.set_yscale("log")
        ax.set_facecolor("#FFFFFF")
        ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=0.95, labelsize=12.5, colors="#111111", pad=5)
        ax.tick_params(axis="both", which="minor", direction="out", length=2.8, width=0.75, colors="#111111")
        ax.spines["top"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["top"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")

    ax1.spines["left"].set_linewidth(0.95)
    ax1.spines["left"].set_color("#111111")
    ax1.spines["right"].set_visible(False)

    ax2.spines["right"].set_linewidth(0.95)
    ax2.spines["right"].set_color("#111111")
    ax2.spines["left"].set_visible(False)

    # 刻度设置
    ax1.set_xticks([-5, -4, -3, -2])
    ax1.set_xticklabels(["−5", "−4", "−3", "−2"])
    ax1.tick_params(axis="x", which="minor", bottom=False, top=False)
    ax1.tick_params(axis="y", which="both", right=False)

    ax2.set_xticks([3, 4, 5, 6, 7, 8])
    ax2.set_xticklabels(["3", "4", "5", "6", "7", "8"])
    ax2.tick_params(axis="x", which="minor", bottom=False, top=False)
    ax2.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)

    ax1.yaxis.set_major_locator(LogLocator(base=10.0, numticks=10))
    ax1.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10))
    ax1.yaxis.set_minor_formatter(NullFormatter())
    ax1.set_yticks([1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10])
    ax1.set_yticklabels([r"$10^{-15}$", r"$10^{-14}$", r"$10^{-13}$", r"$10^{-12}$", r"$10^{-11}$", r"$10^{-10}$"])

    # 断轴斜线 //
    break_x1 = ax_left + ax_total_w * left_frac
    break_x2 = ax_left + ax_total_w * (left_frac + gap_frac)
    dx_b = 0.0085
    dy_b = 0.022
    for bx in (break_x1, break_x2):
        for by in (ax_bottom, ax_top):
            fig.lines.append(matplotlib.lines.Line2D(
                [bx - dx_b, bx + dx_b], [by - dy_b, by + dy_b],
                transform=fig.transFigure, color="#111111", lw=1.05, clip_on=False, zorder=12,
            ))

    # 绘制石墨烯空穴注入曲线（左图蓝系方块）
    for xd, yd, xm, ym, a in _build_graphene_hole_curves():
        ax1.plot(xd, yd, color=blue_col, lw=2.6, alpha=a, solid_capstyle="round", zorder=3)
        ax1.plot(
            xm, ym, linestyle="none", marker="s", markersize=7.8,
            markerfacecolor=blue_col, markeredgecolor="none", alpha=a, zorder=4,
        )

    # 绘制石墨烯电子注入曲线（右图红系方块）
    for xd, yd, xm, ym, a in _build_graphene_electron_curves():
        ax2.plot(xd, yd, color=red_col, lw=2.3, alpha=a, solid_capstyle="round", zorder=3)
        ax2.plot(
            xm, ym, linestyle="none", marker="s", markersize=7.6,
            markerfacecolor=red_col, markeredgecolor="none", alpha=a, zorder=4,
        )

    # 绘制硅电子注入曲线（右图灰系上三角）
    si_curves, (x1_dots, y1_dots) = _build_silicon_electron_curves()
    for xs, ys, a in si_curves:
        ax2.plot(
            xs, ys, linestyle="none", marker="^", markersize=9.4,
            markerfacecolor=gray_col, markeredgecolor="none", alpha=a, zorder=3,
        )
    ax2.plot(
        x1_dots, y1_dots, linestyle="none", marker="o", markersize=4.0,
        markerfacecolor=gray_col, markeredgecolor="none", alpha=0.68, zorder=2,
    )

    # 虚线弧形趋势箭头（红箭头完全置于噪声红曲线右下方空白区）
    _axes_arrow(ax1, (-1.94, 6.2e-15), (-4.60, 8.8e-13), rad=0.26, color=blue_col)
    _axes_arrow(ax2, (3.24, 5.8e-15), (4.06, 2.2e-13), rad=-0.20, color=red_col)

    # 坐标轴标签与子图编号
    fig.text(
        0.042, 0.928, "f",
        fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left",
    )
    ax1.set_ylabel(
        r"|注入电流| ($\mathrm{A\;\mu m^{-1}}$)",
        fontsize=13.5, color="#111111", labelpad=8,
    )
    fig.text(
        0.5 * (ax_left + ax_right), 0.068,
        r"$V_{\mathrm{GS}} - V_{\mathrm{th}}$ 或 $V_{\mathrm{GS}} - V_{\mathrm{Dirac}}$ (V)",
        fontsize=13.5, color="#111111", ha="center", va="center",
    )

    # 内部注释文字
    ax1.text(
        -2.42, 7.6e-11, "单调递增 ↑",
        fontsize=12.2, color="#111111", ha="center", va="center", zorder=8,
    )
    ax1.text(
        -3.32, 1.55e-14,
        "$V_{\\mathrm{DS}}$ (空穴):\n−3.45 V 至 −3.7 V",
        fontsize=12.0, color="#111111", ha="center", va="center", linespacing=1.35, zorder=8,
    )
    ax1.text(
        -3.32, 2.55e-15,
        "$V_{\\mathrm{DS}}$ (电子):\n3.7 V 至 4.2 V",
        fontsize=12.0, color="#111111", ha="center", va="center", linespacing=1.35, zorder=8,
    )

    ax2.text(
        6.45, 2.45e-12, "硅\n(电子)",
        fontsize=12.8, color="#111111", ha="center", va="center", linespacing=1.28, zorder=8,
    )
    ax2.text(
        5.50, 6.2e-15, "$V_{\\mathrm{DS}}$:",
        fontsize=11.0, color="#111111", ha="center", va="center", zorder=8,
    )
    ax2.text(
        5.50, 2.15e-15, "5.4 V 至 6.2 V",
        fontsize=10.6, color="#111111", ha="center", va="center", zorder=8,
    )

    # 顶部多色拼接标题“石墨烯 (空穴 与 电子)”
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    _draw_mixed_color_label(
        fig, renderer,
        x_start_fig=ax_left + 0.088,
        y_fig=0.872,
        segments=[
            ("石墨烯 (", "#111111", "normal"),
            ("空穴", blue_col, "normal"),
            (" 与 ", "#111111", "normal"),
            ("电子", red_col, "normal"),
            (")", "#111111", "normal"),
        ],
        fontsize=13.2,
    )

    # 隐形角点锚点保证 bbox_inches="tight" 输出长宽比精确贴合原图 (1.234)
    fig.text(0.002, 0.998, ".", color="#FFFFFF", alpha=0.0, fontsize=1)
    fig.text(0.998, 0.002, ".", color="#FFFFFF", alpha=0.0, fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
