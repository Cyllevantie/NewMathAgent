# -*- coding: utf-8 -*-
"""d00105: 多组主成分（PCA）散点分布与左/下边缘占比曲线图（Cell 风格 1:1 复刻）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# 中文字体与出版级排版设置
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图精确采样的莫兰迪高雅色板（基底绿 / 柔玫粉 / 鼠尾草绿 / 橄榄苔绿）
_ORIG_PALETTE = ["#52BC5A", "#DE87B3", "#C0CE88", "#666C2E"]


def _resolve_palette() -> list[str]:
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4]
    return list(_ORIG_PALETTE)


def _generate_pca_data(seed: int = 2026) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """合成与原图空间密度、簇形态和边缘趋势高度一致的四组 PCA 散点数据。"""
    rng = np.random.default_rng(seed)

    # G1 基底态：左下角稀疏散布，含低 PC2 极值点
    g1_pts = np.array([
        [-41.5, -24.5],
        [-36.8, -27.5],
        [-25.5, -15.5],
        [-20.2, -15.2],
        [-4.2, -27.0],
        [-26.8, -32.2],
        [-37.5, -53.8],
        [-35.2, -55.8],
    ])
    g1_anc = np.array([5, 6, 7])  # 带黑描边的代表样本索引

    # G2 迁移态（柔玫粉）：中左上弧形密集群，略带右上方离散点
    g2_main = rng.multivariate_normal(
        mean=[-16.5, 8.8],
        cov=[[68.0, 24.0], [24.0, 58.0]],
        size=28,
    )
    g2_extra = np.array([
        [-30.8, -4.8],
        [-28.2, -8.8],
        [-18.8, 4.5],
        [-5.8, 11.8],
        [-8.2, 23.0],
        [-4.5, 23.4],
        [0.0, 22.0],
        [19.2, 18.8],
    ])
    g2_pts = np.vstack([g2_main, g2_extra])
    # 裁剪到视觉自然边界
    g2_pts[:, 0] = np.clip(g2_pts[:, 0], -33.0, 22.0)
    g2_pts[:, 1] = np.clip(g2_pts[:, 1], -10.5, 24.5)
    g2_anc = np.array([28, 30, 31])

    # G3 过渡态（鼠尾草绿）：中央偏上主簇 + 下方稀疏散点
    g3_main = rng.multivariate_normal(
        mean=[1.5, 4.0],
        cov=[[68.0, 8.0], [8.0, 48.0]],
        size=25,
    )
    g3_extra = np.array([
        [-16.2, -5.2],
        [-14.0, -7.0],
        [-10.2, -14.5],
        [-6.8, -23.8],
        [-8.5, -28.0],
        [2.8, -14.2],
        [9.8, 2.5],
        [13.2, -10.8],
        [19.5, 0.8],
    ])
    g3_pts = np.vstack([g3_main, g3_extra])
    g3_pts[:, 0] = np.clip(g3_pts[:, 0], -18.0, 21.0)
    g3_pts[:, 1] = np.clip(g3_pts[:, 1], -29.0, 17.5)
    g3_anc = np.array([25, 31, 32])

    # G4 稳态（橄榄苔绿）：右侧紧密聚类
    g4_main = rng.multivariate_normal(
        mean=[24.8, -4.5],
        cov=[[44.0, 6.0], [6.0, 52.0]],
        size=28,
    )
    g4_extra = np.array([
        [8.5, -16.8],
        [14.2, -19.8],
        [16.0, -17.8],
        [25.8, 6.2],
        [28.8, -22.8],
        [37.5, -14.5],
        [41.0, -1.8],
    ])
    g4_pts = np.vstack([g4_main, g4_extra])
    g4_pts[:, 0] = np.clip(g4_pts[:, 0], 7.5, 42.5)
    g4_pts[:, 1] = np.clip(g4_pts[:, 1], -24.0, 10.5)
    g4_anc = np.array([31, 32, 34])

    groups = [g1_pts, g2_pts, g3_pts, g4_pts]
    anchors = [g1_anc, g2_anc, g3_anc, g4_anc]
    return groups, anchors


def build_figure() -> plt.Figure:
    palette = _resolve_palette()
    c_g1, c_g2, c_g3, c_g4 = palette
    groups, anchors = _generate_pca_data()
    labels = ["G1 基底态", "G2 迁移态", "G3 过渡态", "G4 稳态"]

    # 与原图 668x631 (ar=1.059) 严格匹配
    fig = plt.figure(figsize=(6.68, 6.31), facecolor="#FFFFFF")

    gs = GridSpec(
        nrows=2,
        ncols=2,
        figure=fig,
        width_ratios=[0.18, 1.0],
        height_ratios=[1.0, 0.21],
        left=0.145,
        right=0.955,
        top=0.895,
        bottom=0.135,
        wspace=0.175,
        hspace=0.155,
    )

    ax_left = fig.add_subplot(gs[0, 0])
    ax_main = fig.add_subplot(gs[0, 1])
    ax_bot = fig.add_subplot(gs[1, 1])

    # ---------- 1. 主 PCA 散点图 ----------
    for pts, anc_idx, col, lab in zip(groups, anchors, palette, labels):
        ax_main.scatter(
            pts[:, 0],
            pts[:, 1],
            s=62,
            color=col,
            edgecolors="none",
            alpha=0.95,
            zorder=3,
            label=lab,
        )
        # 黑描边锚点（还原 Cell 顶刊代表样本高亮特征）
        anc = pts[anc_idx]
        ax_main.scatter(
            anc[:, 0],
            anc[:, 1],
            s=76,
            color=col,
            edgecolors="#111111",
            linewidths=1.35,
            zorder=5,
        )

    ax_main.set_xlim(-47, 46)
    ax_main.set_ylim(-66, 30)
    ax_main.set_xticks([-25, 0, 25])
    ax_main.set_yticks([-60, -40, -20, 0, 20])
    ax_main.tick_params(
        axis="both",
        which="major",
        labelsize=12.5,
        length=4.5,
        width=1.2,
        color="#1A1A1A",
        pad=4,
    )
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(1.4)
    ax_main.spines["bottom"].set_linewidth(1.4)
    ax_main.spines["left"].set_color("#1A1A1A")
    ax_main.spines["bottom"].set_color("#1A1A1A")

    leg = ax_main.legend(
        loc="lower right",
        bbox_to_anchor=(0.99, 0.01),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.32,
        borderaxespad=0.2,
        markerscale=0.98,
        fontsize=12.2,
    )
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")

    # ---------- 2. 左侧边缘占比曲线（G1 沿 PC2 变化） ----------
    y_grid = np.linspace(-56, 24, 240)
    # 平滑构造与原图一致的单调/双段上升占比形态
    x_curve_left = np.interp(
        y_grid,
        [-56, -40, -24, -10, 4, 24],
        [63.0, 45.0, 25.0, 12.0, 8.0, 3.0],
    )
    # 通过轻度高斯核平滑呈现自然曲线质感
    kde_pad = np.linspace(-60, 28, 300)
    kernel = np.exp(-0.5 * ((np.linspace(-3, 3, 21)) ** 2))
    kernel /= kernel.sum()
    x_smooth_left = np.convolve(
        np.interp(kde_pad, y_grid, x_curve_left),
        kernel,
        mode="same",
    )
    valid = (kde_pad >= -56) & (kde_pad <= 23.5)
    ax_left.plot(
        x_smooth_left[valid],
        kde_pad[valid],
        color=c_g1,
        linewidth=2.6,
        solid_capstyle="round",
        zorder=4,
    )

    ax_left.set_xlim(0, 66)
    ax_left.set_ylim(-66, 30)
    ax_left.set_xticks([0, 20, 40, 60])
    ax_left.set_xticklabels(["0", "20", "40", "60"], rotation=90)
    ax_left.set_yticks([])
    ax_left.tick_params(
        axis="x",
        which="major",
        labelsize=11.5,
        length=4.0,
        width=1.2,
        color="#1A1A1A",
        pad=3,
    )
    ax_left.set_ylabel("PC 2 (16.5%)", fontsize=13.5, color="#1A1A1A", labelpad=8)
    ax_left.spines["top"].set_visible(False)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["left"].set_linewidth(1.4)
    ax_left.spines["bottom"].set_linewidth(1.4)
    ax_left.spines["left"].set_color("#1A1A1A")
    ax_left.spines["bottom"].set_color("#1A1A1A")
    ax_left.text(
        0.58,
        0.74,
        "基底\n模态",
        transform=ax_left.transAxes,
        ha="center",
        va="center",
        fontsize=11.2,
        color=c_g1,
        fontweight="bold",
        linespacing=1.18,
    )

    # ---------- 3. 底部边缘密度占比曲线（三模态沿 PC1 分布） ----------
    x_grid = np.linspace(-42, 42, 260)

    # 基于真实散点 PC1 坐标做平滑 KDE，并与单调尾部结合复刻原图曲线形态
    kde_g2 = gaussian_kde(groups[1][:, 0], bw_method=0.92)(x_grid)
    kde_g3 = gaussian_kde(groups[2][:, 0], bw_method=0.95)(x_grid)

    # 将 KDE 转化为清晰可比的三模态占比百分比曲线（0..70%）
    curve_g2 = 38.0 * (kde_g2 / kde_g2.max()) * np.exp(-0.00045 * np.maximum(x_grid + 22, 0) ** 2)
    curve_g3 = 35.5 * (kde_g3 / kde_g3.max())
    # 右侧稳态单调平滑攀升至 ~68%（1:1 复刻原图趋势）
    curve_g4 = 71.0 / (1.0 + np.exp(-0.095 * (x_grid - 16.0)))
    # 轻微抬升左尾贴近 0，保持平滑
    curve_g4 = np.clip(curve_g4 - 0.6, 0.0, 69.5)

    ax_bot.plot(x_grid, curve_g2, color=c_g2, linewidth=2.6, solid_capstyle="round", zorder=3)
    ax_bot.plot(x_grid, curve_g3, color=c_g3, linewidth=2.6, solid_capstyle="round", zorder=4)
    ax_bot.plot(x_grid, curve_g4, color=c_g4, linewidth=2.6, solid_capstyle="round", zorder=5)

    ax_bot.set_xlim(-47, 46)
    ax_bot.set_ylim(-6, 73)
    ax_bot.set_xticks([-25, 0, 25])
    ax_bot.set_yticks([0, 20, 40, 60])
    ax_bot.tick_params(
        axis="both",
        which="major",
        labelsize=11.5,
        length=4.0,
        width=1.2,
        color="#1A1A1A",
        pad=3,
    )
    ax_bot.set_xlabel("PC 1 (35.7%)", fontsize=13.5, color="#1A1A1A", labelpad=5)
    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.spines["left"].set_linewidth(1.4)
    ax_bot.spines["bottom"].set_linewidth(1.4)
    ax_bot.spines["left"].set_color("#1A1A1A")
    ax_bot.spines["bottom"].set_color("#1A1A1A")

    # 斜排“样本占比 (%)”标签（紧贴左下角纵轴刻度，复刻原图排版节奏）
    fig.text(
        0.215,
        0.168,
        "样本占比 (%)",
        rotation=38,
        ha="center",
        va="center",
        fontsize=11.5,
        color="#1A1A1A",
    )

    # 三条曲线上方/下方直标
    ax_bot.text(-32.5, 56.0, "模态 A", color=c_g2, fontsize=11.2, fontweight="bold", ha="center", va="center")
    ax_bot.text(2.0, 56.0, "模态 B", color=c_g3, fontsize=11.2, fontweight="bold", ha="center", va="center")
    ax_bot.text(33.5, 25.5, "模态 C", color=c_g4, fontsize=11.0, fontweight="bold", ha="center", va="center")

    # 左上角面板标识
    fig.text(0.065, 0.935, "A", fontsize=22, fontweight="bold", color="#111111", ha="left", va="center")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00105.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
