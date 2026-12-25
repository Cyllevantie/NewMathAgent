# -*- coding: utf-8 -*-
"""
模板 d00049：四联双变量核密度等值热图与效应区间森林对比图
1:1 像素级复刻自 Nat Cell Biol 四联 FRET 密度热图与森林图布局
支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

# 兼容接入 NewMathAgent 实时换色体系
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

# 全局出版级中文字体与数学排版
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 10.5


def _resolve_colors_and_cmap():
    """默认 100% 忠实原图配色；存在环境变量时实时切换至 NewMathAgent 调色板/色图。"""
    has_pal_env = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))

    # 森林图默认配色（原图炭灰 + 珊瑚粉）
    forest_colors = ["#525252", "#F28E95"]
    if has_pal_env and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 2:
                forest_colors = [pal[0], pal[1]]
        except Exception:
            pass

    # 热图 12 级离散彩虹-乳黄配色（精确采样自原图）
    default_hex = [
        "#FAF6BD",  # 0: 背景浅乳黄 (0%)
        "#FDFBD0",  # 1: 极淡乳黄
        "#FEFDE6",  # 2: 象牙白
        "#EAF4FF",  # 3: 极浅冰蓝
        "#8EC5FF",  # 4: 浅天蓝
        "#4993F3",  # 5: 亮天蓝
        "#0F3EDE",  # 6: 宝蓝
        "#28C737",  # 7: 鲜绿 (5%)
        "#C8D406",  # 8: 黄绿
        "#FFD000",  # 9: 明黄
        "#FF6200",  # 10: 橙红
        "#F41C05",  # 11: 鲜红 (9%+)
    ]
    n_levels = 12
    levels = np.array([
        -0.5, 0.35, 1.0, 1.75, 2.5, 3.25, 4.05, 4.9, 5.85, 6.85, 7.85, 8.9, 10.6
    ])

    if has_cmap_env:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            base_cmap = plt.get_cmap(cmap_name)
        except Exception:
            base_cmap = plt.get_cmap("viridis")
        cmap = base_cmap.resampled(n_levels) if hasattr(base_cmap, "resampled") else plt.get_cmap(cmap_name, n_levels)
        bg_color = cmap(0.0)
    else:
        cmap = LinearSegmentedColormap.from_list("orig_fret_jet", default_hex, N=n_levels)
        bg_color = default_hex[0]

    norm = BoundaryNorm(levels, ncolors=cmap.N, clip=True)
    return forest_colors, cmap, norm, levels, bg_color


def _make_panel_density(
    rng,
    T,
    Y,
    s2_amp,
    s2_decay_t,
    s2_y0,
    s2_flare_amp,
    s3_amp,
    s3_green_patches,
    s0_amp,
    s0_onset,
    bridge_amp,
    s2_tail_amp,
):
    """
    合成逼真的双变量时间演化核密度场（%），精确还原单分子 FRET 四联热图形态：
      - t=0~22 锐利竖直红色瞬态柱
      - t=12~55 从 (y=0.02) 快速爬升至 (y=0.62) 的连续蓝绿过渡带
      - y=0.00 基态 (S0) 水平厚实红色楔形带（同心环：红-橙-黄-绿-蓝）
      - y=0.62 亚稳态 (S2) 宽厚红色主核与向右衰减尾迹（带向下微展宽）
      - y=0.79 激发态 (S3) 连续水平蓝/绿聚集带（含局域绿斑）
      - 自然相关随机微纹理，复现真实分箱直方图等值线粗糙感
    """
    Z = np.zeros_like(T, dtype=float)

    # 1. t=0~20 处贴左轴的竖直红色瞬态尖峰
    spike_core = 12.0 * np.exp(-((T - 9.0) / 10.5) ** 2) * np.exp(-((Y + 0.01) / 0.085) ** 2)
    spike_mid = 6.2 * np.exp(-((T - 13.0) / 7.5) ** 2) * np.exp(-((Y - 0.16) / 0.11) ** 2)
    Z = np.maximum(Z, spike_core)
    Z = np.maximum(Z, spike_mid)

    # 2. 快速爬升连续过渡弧线: (t=12, y=0.02) -> (t=44, y=0.62)
    t_arc = np.clip((T - 10.0) / 38.0, 0.0, 1.0)
    y_arc = -0.01 + (s2_y0 + 0.02) * (t_arc ** 0.62)
    arc_env = np.where((T >= 6.0) & (T <= 58.0), 1.0, 0.0)
    # 沿弧线强度由蓝绿平滑过渡到主峰红核
    arc_val = (3.8 + 4.8 * (t_arc ** 0.7)) * np.exp(-((Y - y_arc) / (0.044 + 0.015 * t_arc)) ** 2)
    Z = np.maximum(Z, gaussian_filter(arc_val * arc_env, sigma=(0.8, 1.1)))

    # 3. 基态 S0 (y ≈ -0.005): t=65~500 厚实红色楔形水平带
    s0_turnon = 1.0 / (1.0 + np.exp(-(T - s0_onset) / 16.0))
    # 左端略窄，向右逐步展宽至厚实红色核心
    s0_sigma_y = 0.026 + 0.028 * np.clip((T - s0_onset) / 160.0, 0.0, 1.0)
    s0_band = s0_amp * s0_turnon * np.exp(-((Y + 0.005) / s0_sigma_y) ** 2)
    # 外围略宽的柔和包络形成清晰蓝/绿/黄/橙等值环
    s0_halo = 5.4 * s0_turnon * np.exp(-((Y + 0.005) / (s0_sigma_y * 1.48)) ** 2)
    Z = np.maximum(Z, np.maximum(s0_band, s0_halo))

    # 4. 亚稳态 S2 (y ≈ 0.62): 强红核 + 向右渐细衰减尾迹
    s2_turnon = 1.0 / (1.0 + np.exp(-(T - 34.0) / 8.0))
    # 随时间指数衰减，但保持饱满红/橙/绿拖尾
    s2_env_t = s2_turnon * (0.28 + 0.72 * np.exp(-np.maximum(T - 55.0, 0.0) / s2_decay_t))
    # 主核厚度随时间微微收缩
    s2_sig_y = 0.056 * (0.72 + 0.36 * np.exp(-np.maximum(T - 45.0, 0.0) / (s2_decay_t * 1.15)))
    s2_core = s2_amp * s2_env_t * np.exp(-((Y - s2_y0) / s2_sig_y) ** 2)
    # t=30~95 处从 S2 主核左下缘平滑延伸至 S2' (0.50) 的饱满三角彗尾裙边
    s2_flare = (
        s2_flare_amp
        * np.exp(-((T - 48.0) / 34.0) ** 2)
        * np.exp(-((Y - 0.562) / 0.072) ** 2)
    )
    # 加强主核与彗尾之间的平滑填充，避免产生分离椭圆
    s2_neck = (
        (s2_flare_amp * 0.92)
        * np.exp(-((T - 64.0) / 48.0) ** 2)
        * np.exp(-((Y - 0.592) / 0.058) ** 2)
    )
    # 向右延伸的长蓝绿尾迹
    s2_tail = (
        s2_tail_amp
        * (1.0 / (1.0 + np.exp(-(T - 65.0) / 20.0)))
        * np.exp(-np.maximum(T - 180.0, 0.0) / (s2_decay_t * 1.9))
        * np.exp(-((Y - (s2_y0 + 0.005)) / 0.062) ** 2)
    )
    Z = np.maximum(Z, s2_core)
    Z = np.maximum(Z, s2_flare)
    Z = np.maximum(Z, s2_neck)
    Z = np.maximum(Z, s2_tail)

    # 5. 激发态 S3 (y ≈ 0.785): 连续饱满水平蓝/绿带
    s3_turnon = 1.0 / (1.0 + np.exp(-(T - 98.0) / 20.0))
    mod = 0.88 + 0.14 * np.sin(T * 0.036 + rng.uniform(0, 6.28)) + 0.08 * np.cos(T * 0.075)
    s3_band = s3_amp * s3_turnon * mod * np.exp(-((Y - 0.784) / 0.044) ** 2)
    Z = np.maximum(Z, s3_band)

    if s3_green_patches > 0:
        # 面板 3/4 中 S3 态的连续绿斑聚集簇
        for tc, tw, ya, amp in [
            (195.0, 62.0, 0.784, s3_green_patches),
            (305.0, 68.0, 0.785, s3_green_patches * 0.96),
            (420.0, 65.0, 0.782, s3_green_patches * 0.92),
        ]:
            patch = amp * np.exp(-((T - tc) / tw) ** 2) * np.exp(-((Y - ya) / 0.029) ** 2)
            Z = np.maximum(Z, patch)

    # 6. S2 与 S3 之间的柔和浅蓝水平桥接（Panels 3/4 更明显）
    if bridge_amp > 0:
        br_turnon = 1.0 / (1.0 + np.exp(-(T - 115.0) / 25.0))
        bridge = (
            bridge_amp
            * br_turnon
            * (0.86 + 0.14 * np.sin(T * 0.04 + 1.2))
            * np.exp(-((Y - 0.708) / 0.072) ** 2)
        )
        Z = np.maximum(Z, bridge)

    # 7. 低幅弥散背景拖尾（形成极淡乳白/象牙白柔晕）
    halo_mid = (
        1.55
        * (1.0 / (1.0 + np.exp(-(T - 45.0) / 15.0)))
        * np.exp(-((Y - 0.56) / 0.16) ** 2)
        * (0.65 + 0.35 * np.exp(-T / 320.0))
    )
    Z = np.maximum(Z, halo_mid)

    # 8. 叠加多尺度相关随机噪声，重现真实单分子 FRET 分箱粗糙毛边
    noise_coarse = gaussian_filter(rng.normal(0.0, 1.05, size=T.shape), sigma=(1.3, 2.2))
    noise_fine = gaussian_filter(rng.normal(0.0, 0.65, size=T.shape), sigma=(0.6, 0.9))
    weight = np.clip((Z - 0.6) / 3.0, 0.0, 1.0)
    Z = Z + (noise_coarse * 0.95 + noise_fine * 0.55) * weight

    # 轻度平滑使等值线干净锐利
    Z = gaussian_filter(Z, sigma=(0.55, 0.65))
    return np.clip(Z, 0.0, 11.2)


def build_figure():
    forest_colors, cmap, norm, levels, bg_color = _resolve_colors_and_cmap()
    rng = np.random.default_rng(20260401)

    # 原图 1413 x 1032 (ar = 1.369)
    fig = plt.figure(figsize=(9.5, 6.94), facecolor="#FFFFFF")

    # 顶部四联热图区 (60%) 与底部森林图区 (26%)
    gs_outer = GridSpec(
        2, 1,
        height_ratios=[1.48, 1.0],
        hspace=0.42,
        left=0.145, right=0.835,
        top=0.845, bottom=0.118,
    )

    gs_top = gs_outer[0].subgridspec(1, 4, wspace=0.072)
    gs_bot = gs_outer[1].subgridspec(1, 2, width_ratios=[0.44, 0.56], wspace=0.08)

    # 高分辨率网格保证等值线细腻流畅
    t_grid = np.linspace(0.0, 500.0, 140)
    y_grid = np.linspace(-0.085, 1.06, 120)
    T, Y = np.meshgrid(t_grid, y_grid)

    panel_specs = [
        {
            "sub": "方案 M2",
            "n": "6,557",
            "p": dict(
                s2_amp=12.6, s2_decay_t=135.0, s2_y0=0.608, s2_flare_amp=9.2,
                s3_amp=4.2, s3_green_patches=0.0,
                s0_amp=13.5, s0_onset=92.0,
                bridge_amp=1.5, s2_tail_amp=6.2,
            ),
        },
        {
            "sub": "方案 M0",
            "n": "6,923",
            "p": dict(
                s2_amp=12.4, s2_decay_t=165.0, s2_y0=0.605, s2_flare_amp=10.0,
                s3_amp=3.6, s3_green_patches=0.0,
                s0_amp=13.2, s0_onset=98.0,
                bridge_amp=1.6, s2_tail_amp=6.5,
            ),
        },
        {
            "sub": "方案 M2",
            "n": "7,701",
            "p": dict(
                s2_amp=13.6, s2_decay_t=195.0, s2_y0=0.618, s2_flare_amp=8.2,
                s3_amp=5.6, s3_green_patches=5.9,
                s0_amp=13.6, s0_onset=108.0,
                bridge_amp=3.3, s2_tail_amp=6.8,
            ),
        },
        {
            "sub": "方案 M0",
            "n": "7,436",
            "p": dict(
                s2_amp=13.8, s2_decay_t=255.0, s2_y0=0.615, s2_flare_amp=7.8,
                s3_amp=5.1, s3_green_patches=4.6,
                s0_amp=13.6, s0_onset=114.0,
                bridge_amp=3.1, s2_tail_amp=7.5,
            ),
        },
    ]

    ref_lines = [0.20, 0.50, 0.62, 0.79]
    state_labels = [
        (0.00, r"$S_0$"),
        (0.20, r"$S_1$"),
        (0.495, r"$S_2'$"),
        (0.625, r"$S_2$"),
        (0.79, r"$S_3$"),
    ]

    top_axes = []
    for idx, spec in enumerate(panel_specs):
        ax = fig.add_subplot(gs_top[0, idx])
        ax.set_facecolor(bg_color)
        top_axes.append(ax)

        Z = _make_panel_density(rng, T, Y, **spec["p"])

        ax.contourf(
            T, Y, Z,
            levels=levels,
            cmap=cmap,
            norm=norm,
            extend="both",
            antialiased=False,
        )

        # 水平虚线参考线
        for ry in ref_lines:
            ax.axhline(
                ry, color="#1F1F1F", linestyle=(0, (6, 4.5)), linewidth=0.8, zorder=4
            )

        # 样本量标注（仅 n 为斜体，数字保持紧排无数学空格）
        ax.text(
            0.91, 0.955,
            rf"$n$ = {spec['n']}",
            transform=ax.transAxes,
            ha="right", va="top",
            fontsize=9.8, color="#111111", zorder=5,
        )

        # 子面板标题
        ax.set_title(spec["sub"], fontsize=10.5, pad=6.5, color="#111111", fontweight="normal")

        ax.set_xlim(0, 500)
        ax.set_ylim(-0.085, 1.06)
        ax.set_xticks([0, 200, 400])
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, labelsize=9.8, colors="#111111")

        if idx == 0:
            ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
            ax.set_ylabel(r"响应指数 $E_{\mathrm{s}}$", fontsize=11.0, labelpad=6, color="#111111")
        else:
            ax.set_yticklabels([])

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")

    # 第 4 子图右侧状态标签 (S0 ~ S3)
    ax_last = top_axes[-1]
    for ry, slbl in state_labels:
        ax_last.text(
            1.045, ry, slbl,
            transform=ax_last.get_yaxis_transform(),
            ha="left", va="center",
            fontsize=10.8, color="#111111", clip_on=False,
        )

    # 顶部分组横线与组标题（场景 A / 场景 B）
    fig.canvas.draw()
    pos0 = top_axes[0].get_position()
    pos1 = top_axes[1].get_position()
    pos2 = top_axes[2].get_position()
    pos3 = top_axes[3].get_position()

    bar_y = pos0.y1 + 0.044
    fig.lines.append(
        plt.Line2D([pos0.x0 + 0.002, pos1.x1 - 0.002], [bar_y, bar_y], transform=fig.transFigure, color="#1A1A1A", linewidth=0.95)
    )
    fig.lines.append(
        plt.Line2D([pos2.x0 + 0.002, pos3.x1 - 0.002], [bar_y, bar_y], transform=fig.transFigure, color="#1A1A1A", linewidth=0.95)
    )
    fig.text(0.5 * (pos0.x0 + pos1.x1), bar_y + 0.011, "场景 A", ha="center", va="bottom", fontsize=11.0, color="#111111")
    fig.text(0.5 * (pos2.x0 + pos3.x1), bar_y + 0.011, "场景 B", ha="center", va="bottom", fontsize=11.0, color="#111111")

    fig.text(pos0.x0 - 0.016, pos0.y1 + 0.014, "配置:", ha="right", va="bottom", fontsize=10.5, color="#111111")

    # 四联热图下方统一水平分隔线与横轴总标题
    xbar_y = pos0.y0 - 0.056
    fig.lines.append(
        plt.Line2D([pos0.x0, pos3.x1], [xbar_y, xbar_y], transform=fig.transFigure, color="#1A1A1A", linewidth=0.85)
    )
    fig.text(0.5 * (pos0.x0 + pos3.x1), xbar_y - 0.020, "时间 (ms)", ha="center", va="top", fontsize=11.2, color="#111111")

    # 右侧离散色条（带细分隔线）
    cax = fig.add_axes([pos3.x1 + 0.056, pos0.y0 + 0.006, 0.020, pos0.height - 0.016])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(
        sm, cax=cax,
        boundaries=levels,
        values=0.5 * (levels[:-1] + levels[1:]),
        spacing="uniform",
        ticks=[0.35, 4.9, 8.9],
    )
    cb.ax.set_yticklabels(["0%", "5%", "9%"], fontsize=10.2, color="#111111")
    cb.ax.tick_params(length=4.0, width=0.8, direction="out", colors="#1A1A1A", pad=4)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#1A1A1A")
    for idx_b in range(1, len(levels) - 1):
        y_frac = idx_b / (len(levels) - 1)
        cax.axhline(
            levels[0] + y_frac * (levels[-1] - levels[0]),
            color="#333333", linewidth=0.35, alpha=0.45
        )
    cax.set_title("分布占比 (%)", fontsize=10.6, pad=10, color="#111111", loc="center")

    # ---------- Panel b (底部效应区间森林对比图) ----------
    ax_f = fig.add_subplot(gs_bot[0, 0])
    ax_f.set_position([pos0.x0 - 0.004, 0.115, 0.302, 0.255])

    forest_data = [
        (1.0, 1.22, 1.11, 1.33, 1.07, 0.965, 1.18, "0.39"),
        (0.0, 1.51, 1.44, 1.58, 1.13, 1.065, 1.198, "0.01"),
    ]

    for y_row, m2, l2, h2, m0, l0, h0, p_txt in forest_data:
        ax_f.errorbar(
            m2, y_row,
            xerr=[[m2 - l2], [h2 - m2]],
            fmt="o",
            color=forest_colors[0],
            ecolor="#707070",
            elinewidth=0.9,
            capsize=2.8,
            capthick=0.8,
            markersize=7.8,
            markeredgewidth=0.0,
            zorder=4,
        )
        ax_f.errorbar(
            m0, y_row,
            xerr=[[m0 - l0], [h0 - m0]],
            fmt="o",
            color=forest_colors[1],
            ecolor="#707070",
            elinewidth=0.9,
            capsize=2.8,
            capthick=0.8,
            markersize=7.8,
            markeredgewidth=0.0,
            zorder=4,
        )
        bar_y_f = y_row + 0.165
        ax_f.plot([m0, m2], [bar_y_f, bar_y_f], color="#1A1A1A", linewidth=0.9, zorder=3)
        ax_f.text(
            0.5 * (m0 + m2), bar_y_f + 0.045, p_txt,
            ha="center", va="bottom", fontsize=10.0, color="#111111",
        )

    ax_f.set_xlim(0.90, 1.70)
    ax_f.set_ylim(-0.46, 1.46)
    ax_f.set_xticks([1.0, 1.2, 1.4, 1.6])
    ax_f.set_yticks([0.0, 1.0])
    ax_f.set_yticklabels(["场景 B", "场景 A"], fontsize=10.8, color="#111111")
    ax_f.set_xlabel(r"收敛迁移速率 ($\mathrm{s}^{-1}$)", fontsize=11.0, labelpad=7, color="#111111")
    ax_f.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, labelsize=10.0, colors="#111111")
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(0.85)
    ax_f.spines["bottom"].set_linewidth(0.85)
    ax_f.spines["left"].set_color("#1A1A1A")
    ax_f.spines["bottom"].set_color("#1A1A1A")

    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=forest_colors[0], markeredgecolor="none", markersize=7.8, label="配置方案 M2"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=forest_colors[1], markeredgecolor="none", markersize=7.8, label="配置方案 M0"),
    ]
    ax_f.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(1.04, 0.56),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.65,
        fontsize=10.6,
    )

    # ---------- 左上角出版级子图编号 (a / b) ----------
    fig.text(0.032, 0.925, "a", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.032, 0.392, "b", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#000000")

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00049_out.png"
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(str(out_file), dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
