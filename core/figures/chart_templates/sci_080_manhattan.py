# -*- coding: utf-8 -*-
"""
d00080 - 序列关键区间局部放大显著性曼哈顿图与关联强度图（LocusZoom 风格）
1:1 复刻原图结构：
- 上半主面板：高密度黑边相关性分档散点 + 标志性拱形显著性簇 + 紫晶菱形主峰标注 + 双垂直区间虚线 + 水平显著性阈值虚线
- 背景轻量化参考：淡雅低透明局部耦合率平滑曲线（不喧宾夺主，贴合原图极简通透质感）
- 右上袖珍无框图例：5 档关联强度 r^2 色点
- 下半注释轨：两行子区间结构蓝条与橙色特征竖棒 + 贯穿底基线 + 序列坐标 (Mb)
支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

# ==================== 中文字体与全局出版级排版配置 ====================
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 兼容导入 NewMathAgent 实时配色接口
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None


def resolve_colors():
    """默认 100% 忠实原图取色；环境变量存在时切换至 NewMathAgent 实时调色板。"""
    use_external_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_external_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if use_external_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        c_blue = pal[0]
        c_cyan = pal[1]
        c_green = pal[2]
        c_orange = pal[3]
        c_red = pal[4]
        c_lead = pal[5]
        c_track = pal[0]
        c_exon = pal[3]
    elif use_external_cmap:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        cm = plt.get_cmap(cmap_name)
        c_blue = matplotlib.colors.to_hex(cm(0.15))
        c_cyan = matplotlib.colors.to_hex(cm(0.35))
        c_green = matplotlib.colors.to_hex(cm(0.55))
        c_orange = matplotlib.colors.to_hex(cm(0.75))
        c_red = matplotlib.colors.to_hex(cm(0.92))
        c_lead = matplotlib.colors.to_hex(cm(0.98))
        c_track = c_blue
        c_exon = c_orange
    else:
        # 严格从原图采样并校准的 LocusZoom 经典色系
        c_blue = "#3E61BF"    # r^2 < 0.2 (宝蓝)
        c_cyan = "#04DFDF"    # 0.2 <= r^2 < 0.4 (青色)
        c_green = "#03AB03"   # 0.4 <= r^2 < 0.6 (翠绿)
        c_orange = "#F59417"  # 0.6 <= r^2 < 0.8 (琥珀橙)
        c_red = "#F01A1A"     # r^2 >= 0.8 (亮红)
        c_lead = "#9A1AF5"    # 主峰紫晶菱形
        c_track = "#2C6396"   # 底部区间注释轨钢蓝
        c_exon = "#DF6F22"    # 底部特征竖棒橙

    if use_external_cmap:
        recomb_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_recomb = matplotlib.colors.to_hex(recomb_cmap(0.28))
    else:
        recomb_cmap = LinearSegmentedColormap.from_list(
            "locus_orig", [c_blue, c_cyan, c_green, c_orange, c_red]
        )
        c_recomb = "#6D93B8"

    return {
        "bins": [c_blue, c_cyan, c_green, c_orange, c_red],
        "lead": c_lead,
        "track": c_track,
        "exon": c_exon,
        "recomb": c_recomb,
        "cmap": recomb_cmap,
        "edge": "#0A0D12",
        "grid": "#A7A8AA",
        "ink": "#1C2530",
    }


def synthesize_locus_data(seed: int = 42):
    """精巧构造与原图分布高度一致的序列显著性散点、主峰弧线与耦合率曲线。"""
    rng = np.random.default_rng(seed)

    xs, ys, tiers = [], [], []  # tier: 0=blue, 1=cyan, 2=green, 3=orange, 4=red

    # 1. 底部高密度背景带（宝蓝 tier=0）：x ∈ [0.03, 0.96]
    n_bg = 680
    bx = rng.uniform(0.03, 0.96, n_bg)
    # 两处轻微隆起与右半宽缓台阶，复刻原图底部地平线起伏
    envelope = (
        0.045
        + 0.038 * np.exp(-((bx - 0.34) / 0.055) ** 2)
        + 0.028 * np.exp(-((bx - 0.62) / 0.075) ** 2)
        + 0.018 * (bx > 0.65)
    )
    by = 0.015 + np.abs(rng.normal(0, 1.0, n_bg)) * envelope
    # 右端略微收低，避免过散
    by = np.clip(by, 0.012, 0.24)
    xs.append(bx)
    ys.append(by)
    tiers.append(np.zeros(n_bg, dtype=int))

    # 2. 中下两处标志性宝蓝凸起簇（分别在 x≈0.34 和 x≈0.50~0.65）
    c1_x = rng.normal(0.32, 0.028, 70)
    c1_y = rng.uniform(0.08, 0.28, 70)
    c2_x = rng.normal(0.51, 0.045, 95)
    c2_y = rng.uniform(0.05, 0.25, 95)
    c3_x = rng.normal(0.62, 0.022, 40)
    c3_y = rng.uniform(0.10, 0.28, 40)
    # 少量右下散落点（如原图 x≈0.91, y≈0.19 附近孤点）
    extra_x = np.array([0.845, 0.858, 0.905, 0.942, 0.955])
    extra_y = np.array([0.195, 0.175, 0.198, 0.115, 0.085])

    xs.extend([c1_x, c2_x, c3_x, extra_x])
    ys.extend([c1_y, c2_y, c3_y, extra_y])
    tiers.extend([
        np.zeros(len(c1_x), dtype=int),
        np.zeros(len(c2_x), dtype=int),
        np.zeros(len(c3_x), dtype=int),
        np.zeros(len(extra_x), dtype=int),
    ])

    # 3. 零星青色过渡散点（tier=1）：x ∈ [0.27, 0.49]
    cyan_x = np.array([0.278, 0.340, 0.345, 0.358, 0.375, 0.398, 0.402, 0.448, 0.480])
    cyan_y = np.array([0.145, 0.250, 0.205, 0.155, 0.228, 0.618, 0.615, 0.260, 0.048])
    # 添加 1 颗底部偏高翠绿孤点（如原图 x≈0.47, y≈0.22）
    mid_g_x = np.array([0.468])
    mid_g_y = np.array([0.222])
    xs.extend([cyan_x, mid_g_x])
    ys.extend([cyan_y, mid_g_y])
    tiers.extend([np.ones(len(cyan_x), dtype=int), np.full(1, 2, dtype=int)])

    # 4. 标志性拱形显著性簇（严格位于两条垂直虚线 x ∈ [0.36, 0.64] 之间）
    # 4a. 左侧上升绿点小串 (x: 0.37 ~ 0.395, y: 0.51 ~ 0.56)
    t_left = np.linspace(0, 1, 9)
    lg_x = 0.368 + 0.024 * t_left + rng.normal(0, 0.0025, len(t_left))
    lg_y = 0.515 + 0.036 * t_left + rng.normal(0, 0.006, len(t_left))

    # 4b. 翠绿色主拱形弧线 (x: 0.388 -> 0.638, 顶部平坦微拱后右端优雅下坠)
    t_arc = np.linspace(0, 1, 34)
    ag_x = 0.386 + 0.252 * t_arc + rng.normal(0, 0.003, len(t_arc))
    ag_y = (
        0.775
        - 0.032 * np.sin(np.pi * t_arc * 1.45)
        - 0.145 * (np.maximum(t_arc - 0.62, 0.0) / 0.38) ** 1.65
        + rng.normal(0, 0.008, len(t_arc))
    )
    # 补几颗左侧拱肩翠绿点
    sh_x = np.array([0.386, 0.392, 0.395, 0.402, 0.415, 0.422])
    sh_y = np.array([0.720, 0.758, 0.805, 0.735, 0.768, 0.790])

    # 4c. 琥珀橙色簇 (tier=3)：位于拱顶左侧 (x: 0.40 ~ 0.455, y: 0.80 ~ 0.88)
    or_x = np.array([0.404, 0.415, 0.426, 0.438, 0.448, 0.454, 0.460])
    or_y = np.array([0.822, 0.842, 0.848, 0.862, 0.858, 0.818, 0.798])

    # 4d. 亮红色竖直紧邻主峰簇 (tier=4)：位于 x≈0.462~0.474, y: 0.79 ~ 0.91
    rd_x = np.array([0.458, 0.463, 0.467, 0.470, 0.472, 0.465, 0.469, 0.474])
    rd_y = np.array([0.882, 0.892, 0.862, 0.838, 0.816, 0.795, 0.812, 0.845])

    xs.extend([lg_x, ag_x, sh_x, or_x, rd_x])
    ys.extend([lg_y, ag_y, sh_y, or_y, rd_y])
    tiers.extend([
        np.full(len(lg_x), 2, dtype=int),
        np.full(len(ag_x), 2, dtype=int),
        np.full(len(sh_x), 2, dtype=int),
        np.full(len(or_x), 3, dtype=int),
        np.full(len(rd_x), 4, dtype=int),
    ])

    all_x = np.concatenate(xs)
    all_y = np.concatenate(ys)
    all_t = np.concatenate(tiers)

    # 紫晶菱形主峰坐标
    lead_x, lead_y = 0.474, 0.935

    # 平滑局部耦合率/重组率参考曲线（极淡雅置于背景层）
    rc_x = np.linspace(0.02, 0.97, 220)
    rc_y = (
        0.10
        + 0.44 * np.exp(-((rc_x - 0.355) / 0.028) ** 2)
        + 0.56 * np.exp(-((rc_x - 0.642) / 0.032) ** 2)
        + 0.16 * np.exp(-((rc_x - 0.16) / 0.06) ** 2)
        + 0.12 * np.exp(-((rc_x - 0.82) / 0.05) ** 2)
    )

    return all_x, all_y, all_t, (lead_x, lead_y), (rc_x, rc_y)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00080.png"
    )
    pal = resolve_colors()
    x, y, tier, (lead_x, lead_y), (rc_x, rc_y) = synthesize_locus_data(seed=2025)

    # 严格复刻原图纵横比 513:477 (ar=1.0755)
    fig = plt.figure(figsize=(5.13, 4.77), facecolor="#FFFFFF")
    gs = GridSpec(
        2, 1,
        height_ratios=[4.35, 1.05],
        hspace=0.08,
        left=0.145, right=0.955, top=0.875, bottom=0.125
    )

    # ==================== 上半主面板：显著性曼哈顿图 ====================
    ax = fig.add_subplot(gs[0])
    ax.set_facecolor("#FFFFFF")

    # 背景淡雅局部耦合率曲线（低透明度不喧宾夺主，贴合热点区间边界）
    ax.plot(
        rc_x, rc_y,
        color=pal["recomb"], linewidth=1.15, alpha=0.28, zorder=1
    )

    # 显著性水平阈值虚线 & 两条垂直区间界限虚线
    ax.axhline(0.555, color=pal["grid"], linestyle=(0, (3.2, 2.8)), linewidth=1.75, zorder=2)
    ax.axvline(0.358, color=pal["grid"], linestyle=(0, (3.2, 2.8)), linewidth=1.75, zorder=2)
    ax.axvline(0.635, color=pal["grid"], linestyle=(0, (3.2, 2.8)), linewidth=1.75, zorder=2)

    # 分层绘制散点（背景宝蓝 -> 青 -> 翠绿 -> 琥珀橙 -> 亮红，全部粗黑边）
    sizes = [46, 56, 60, 62, 64]
    for t_idx in range(5):
        mask = tier == t_idx
        if np.any(mask):
            ax.scatter(
                x[mask], y[mask],
                s=sizes[t_idx],
                c=pal["bins"][t_idx],
                edgecolors=pal["edge"],
                linewidths=1.28,
                zorder=3 + t_idx,
            )

    # 顶部主峰紫晶菱形点
    ax.scatter(
        [lead_x], [lead_y],
        s=92,
        marker="D",
        c=pal["lead"],
        edgecolors=pal["edge"],
        linewidths=1.35,
        zorder=10,
    )

    # 短黑引导线 + 主峰标注
    ax.annotate(
        "主峰位点",
        xy=(lead_x + 0.011, lead_y + 0.008),
        xytext=(lead_x + 0.088, lead_y + 0.025),
        fontsize=12.6,
        fontweight="normal",
        color=pal["ink"],
        va="center",
        ha="left",
        arrowprops=dict(
            arrowstyle="-",
            color=pal["edge"],
            linewidth=1.25,
            shrinkA=1,
            shrinkB=2,
        ),
        zorder=11,
    )

    # 右上角极袖珍无框相关性 r^2 色点图例（稳居水平虚线上方，绝不压线）
    legend_handles = [
        Line2D([0], [0], marker="D", color="none", markerfacecolor=pal["lead"],
               markeredgecolor=pal["edge"], markeredgewidth=0.9, markersize=4.9, label="主峰"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["bins"][4],
               markeredgecolor=pal["edge"], markeredgewidth=0.8, markersize=4.7, label="0.8–1.0"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["bins"][3],
               markeredgecolor=pal["edge"], markeredgewidth=0.8, markersize=4.7, label="0.6–0.8"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["bins"][2],
               markeredgecolor=pal["edge"], markeredgewidth=0.8, markersize=4.7, label="0.4–0.6"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["bins"][1],
               markeredgecolor=pal["edge"], markeredgewidth=0.8, markersize=4.7, label="0.2–0.4"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["bins"][0],
               markeredgecolor=pal["edge"], markeredgewidth=0.8, markersize=4.7, label="0.0–0.2"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        title=r"$r^2$",
        title_fontsize=7.8,
        fontsize=6.5,
        loc="upper right",
        bbox_to_anchor=(1.01, 0.96),
        frameon=False,
        handletextpad=0.22,
        labelspacing=0.16,
        borderpad=0.15,
    )
    leg.get_title().set_color(pal["ink"])
    for txt in leg.get_texts():
        txt.set_color("#475569")

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.03)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=14.0, color=pal["ink"], labelpad=8)
    ax.set_title("局部放大显著性曼哈顿图", fontsize=14.2, color=pal["ink"], pad=9, fontweight="normal")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(pal["ink"])
    ax.spines["bottom"].set_color(pal["ink"])
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)

    # ==================== 下半注释轨：子区间结构轨道 ====================
    ax_g = fig.add_subplot(gs[1], sharex=ax)
    ax_g.set_facecolor("#FFFFFF")

    # 行 1：左侧长子区间蓝条 + 右侧中子区间蓝条
    ax_g.plot([0.002, 0.418], [0.70, 0.70], color=pal["track"], linewidth=2.6, solid_capstyle="butt")
    exons_left = [0.032, 0.038, 0.043, 0.059, 0.066, 0.072, 0.088, 0.285, 0.300, 0.340, 0.352, 0.365, 0.376, 0.418]
    for ex in exons_left:
        ax_g.plot([ex, ex], [0.60, 0.80], color=pal["exon"], linewidth=1.15)

    ax_g.plot([0.535, 0.640], [0.70, 0.70], color=pal["track"], linewidth=2.6, solid_capstyle="butt")
    exons_right = [0.538, 0.562, 0.571, 0.586, 0.598, 0.608, 0.638]
    for ex in exons_right:
        ax_g.plot([ex, ex], [0.60, 0.80], color=pal["exon"], linewidth=1.15)

    # 行 2：中央短子区间蓝条
    ax_g.plot([0.480, 0.514], [0.22, 0.22], color=pal["track"], linewidth=2.5, solid_capstyle="butt")
    exons_mid = [0.482, 0.491, 0.502, 0.513]
    for ex in exons_mid:
        ax_g.plot([ex, ex], [0.12, 0.32], color=pal["exon"], linewidth=1.15)

    ax_g.set_ylim(0.0, 1.0)
    ax_g.set_yticks([])
    ax_g.set_xticks([])
    ax_g.set_xlabel("序列区间坐标 (Mb)", fontsize=13.5, color=pal["ink"], labelpad=8)

    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)
    ax_g.spines["left"].set_visible(False)
    ax_g.spines["bottom"].set_color(pal["ink"])
    ax_g.spines["bottom"].set_linewidth(1.0)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
