# -*- coding: utf-8 -*-
"""1:1 Replication of d00146 (Nat Commun Fig. 1):
智能计算算力指数演进趋势、对数回归拟合与计算硬件能效散点对比复合面板
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

# 兼容导入 NewMathAgent 调色板接口
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# 中文字体与数学公式样式（零 RuntimeWarning）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.9


def _mix_with_white(hex_color: str, ratio: float = 0.88) -> str:
    """将十六进制颜色向白色柔化混合，用于背景分区色带。"""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "#F5F5F5"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = int(round(r + (255 - r) * ratio))
    g = int(round(g + (255 - g) * ratio))
    b = int(round(b + (255 - b) * ratio))
    return f"#{r:02X}{g:02X}{b:02X}"


def _resolve_colors() -> dict[str, object]:
    """默认忠实原图配色；若设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 则实时切换。"""
    has_override = bool(
        str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    if has_override:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "cat_colors": {
                "语言建模": pal[1],
                "视觉感知": pal[3] if len(pal) > 3 else pal[0],
                "博弈决策": pal[2],
                "语音信号": pal[4] if len(pal) > 4 else pal[0],
                "其他任务": "#222222",
            },
            "ring_color": pal[0],
            "trend_moore": pal[0],
            "trend_gpu": pal[1],
            "trend_large": pal[2],
            "bg_left": _mix_with_white(pal[2], 0.90),
            "bg_right": _mix_with_white(pal[0], 0.92),
            "arrow_color": pal[3] if len(pal) > 3 else pal[0],
            "hw_colors": {
                "数字专用芯片": pal[0],
                "混合专用芯片": pal[2],
                "可编程门阵列": pal[1],
                "图形处理器": pal[3] if len(pal) > 3 else pal[4],
            },
        }

    # 原图精确采样配色（钢蓝 #3E87B8 / 翠绿 #449D47 / 暖橙 #EA753D 等）
    return {
        "cat_colors": {
            "语言建模": "#1C7C47",
            "视觉感知": "#84479C",
            "博弈决策": "#EA8A2E",
            "语音信号": "#91C3B0",
            "其他任务": "#1F1F1F",
        },
        "ring_color": "#3E87B8",
        "trend_moore": "#5564A8",
        "trend_gpu": "#449D47",
        "trend_large": "#C34B46",
        "bg_left": "#FDF2E7",
        "bg_right": "#F1F1F8",
        "arrow_color": "#A391C2",
        "hw_colors": {
            "数字专用芯片": "#2578B5",
            "混合专用芯片": "#F08324",
            "可编程门阵列": "#3B9C3E",
            "图形处理器": "#D03330",
        },
    }


def _generate_hardware_data(rng: np.random.Generator) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """合成与原图空间密度、包络及极点分布 1:1 对应的四类计算硬件散点。"""
    # 1. 数字专用芯片（ASIC Digital）：主团 P=1e-2~1e0, S=4e1~2e4；左尾至 3e-4；右上高能效极点
    p_asic_main = 10 ** rng.normal(loc=-0.72, scale=0.62, size=94)
    eff_asic_main = 10 ** rng.normal(loc=3.55, scale=0.62, size=94)
    s_asic_main = p_asic_main * eff_asic_main
    mask = (p_asic_main >= 8e-4) & (p_asic_main <= 2.5e1) & (s_asic_main >= 2e1) & (s_asic_main <= 9e4)
    p_asic_main, s_asic_main = p_asic_main[mask], s_asic_main[mask]

    p_asic_mid = 10 ** rng.normal(loc=0.55, scale=0.52, size=28)
    eff_asic_mid = 10 ** rng.normal(loc=3.20, scale=0.65, size=28)
    s_asic_mid = p_asic_mid * eff_asic_mid
    mask2 = (p_asic_mid >= 2e-1) & (p_asic_mid <= 1.2e2) & (s_asic_mid >= 1.2e2) & (s_asic_mid <= 1.5e5)
    p_asic_mid, s_asic_mid = p_asic_mid[mask2], s_asic_mid[mask2]

    # 标志性极点（还原原图低功耗尾点与顶部高算力芯片）
    asic_anchors = np.array([
        [4.0e-4, 9.0e1], [8.0e-4, 1.5e2], [1.4e-3, 1.2e2], [1.5e-3, 7.0e1],
        [4.2e-3, 4.7e2], [2.2e-2, 2.4e4], [5.8e-2, 6.2e3], [2.1e-1, 1.6e4],
        [4.0e-1, 2.8e4], [1.1e-1, 1.6e4], [2.3e0, 3.3e4], [3.8e0, 6.4e4],
        [2.7e1, 5.2e4], [1.1e2, 4.8e4], [2.8e2, 8.2e5], [1.4e3, 6.9e5],
        [6.8e1, 1.7e2], [6.5e-3, 2.1e1], [1.8e-2, 2.3e1], [9.5e-2, 2.2e1],
    ])
    p_asic = np.concatenate([p_asic_main, p_asic_mid, asic_anchors[:, 0]])
    s_asic = np.concatenate([s_asic_main, s_asic_mid, asic_anchors[:, 1]])
    # 防止与图例框冲突（左上角 P < 1.2e-2 且 S > 5e4）
    keep = ~((p_asic < 1.5e-2) & (s_asic > 4.5e4))
    p_asic, s_asic = p_asic[keep], s_asic[keep]

    # 2. 混合专用芯片（ASIC Mixed）：离散分布在超高能效区间及中低算力区
    mixed_anchors = np.array([
        [1.0e-4, 7.2e1], [4.0e-4, 1.05e1], [9.2e-4, 4.8e2], [1.4e-2, 9.6e3],
        [2.0e-2, 4.5e1], [2.3e-2, 1.05e1], [3.8e-2, 1.7e3], [4.1e-2, 3.3e3],
        [5.8e-2, 3.7e3], [8.6e-2, 6.4e3], [9.8e-2, 4.7e3], [9.8e-2, 1.1e4],
        [1.3e-1, 1.15e2], [1.35e-1, 5.0e3], [2.5e-1, 1.25e2], [3.7e-1, 8.0e2],
        [4.8e-1, 1.1e3], [5.8e-1, 2.0e2], [1.1e0, 3.6e2], [1.6e1, 1.1e3],
        [2.6e1, 1.7e4], [4.6e1, 3.1e2], [6.5e1, 2.5e4], [1.0e1, 1.6e3],
    ])
    p_mixed, s_mixed = mixed_anchors[:, 0], mixed_anchors[:, 1]

    # 3. 可编程门阵列（FPGA）：大团聚集在 P=2~250 W, S=2e1~1e5
    p_fpga_core = 10 ** rng.normal(loc=1.22, scale=0.42, size=125)
    eff_fpga_core = 10 ** rng.normal(loc=1.88, scale=0.56, size=125)
    s_fpga_core = p_fpga_core * eff_fpga_core
    fmask = (p_fpga_core >= 1.8) & (p_fpga_core <= 2.2e2) & (s_fpga_core >= 2.2e1) & (s_fpga_core <= 1.2e5)
    p_fpga_core, s_fpga_core = p_fpga_core[fmask], s_fpga_core[fmask]

    p_fpga_hi = 10 ** rng.normal(loc=1.72, scale=0.34, size=24)
    eff_fpga_hi = 10 ** rng.normal(loc=2.92, scale=0.36, size=24)
    s_fpga_hi = p_fpga_hi * eff_fpga_hi
    fmask2 = (p_fpga_hi >= 1.5e1) & (p_fpga_hi <= 1.6e2) & (s_fpga_hi >= 4e3) & (s_fpga_hi <= 3.0e5)
    p_fpga_hi, s_fpga_hi = p_fpga_hi[fmask2], s_fpga_hi[fmask2]

    fpga_anchors = np.array([
        [5.0e-2, 1.5e1], [2.4e-1, 1.3e2], [6.8e-1, 2.0e1], [1.75e0, 1.3e1],
        [2.0e0, 5.8e1], [1.4e1, 1.6e1], [2.6e1, 3.2e1], [1.25e2, 1.3e2],
        [1.6e2, 1.3e3], [2.0e2, 7.2e3], [3.2e2, 1.05e4], [4.8e2, 1.9e4],
        [7.5e1, 2.7e5], [2.2e1, 9.2e4], [1.8e2, 4.6e4], [1.25e2, 4.9e4],
    ])
    p_fpga = np.concatenate([p_fpga_core, p_fpga_hi, fpga_anchors[:, 0]])
    s_fpga = np.concatenate([s_fpga_core, s_fpga_hi, fpga_anchors[:, 1]])

    # 4. 图形处理器（GPU）：集中于 10~300 W 区间
    gpu_anchors = np.array([
        [1.0e1, 3.1e2], [1.0e1, 1.05e3], [2.0e1, 1.9e4], [3.6e1, 1.65e4],
        [4.5e1, 2.15e4], [1.75e2, 3.6e3], [2.15e2, 6.1e3], [2.35e2, 2.15e4],
        [2.40e2, 1.25e5], [1.85e2, 4.4e4], [1.95e1, 1.75e4],
    ])
    p_gpu, s_gpu = gpu_anchors[:, 0], gpu_anchors[:, 1]

    return {
        "数字专用芯片": (p_asic, s_asic),
        "混合专用芯片": (p_mixed, s_mixed),
        "可编程门阵列": (p_fpga, s_fpga),
        "图形处理器": (p_gpu, s_gpu),
    }


def main() -> None:
    colors = _resolve_colors()
    rng = np.random.default_rng(20240815)

    # 原图 1488×1786 (ar = 0.833)
    fig = plt.figure(figsize=(8.2, 9.85), facecolor="#FFFFFF")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.44, 1.0], hspace=0.21,
                          left=0.115, right=0.975, top=0.972, bottom=0.062)

    # =====================================================================
    # 面板 a：智能计算算力指数演进趋势与分段对数回归拟合
    # =====================================================================
    ax_a = fig.add_subplot(gs[0])
    ax_a.set_xlim(1985, 2025)
    ax_a.set_ylim(1e-10, 1.35e4)
    ax_a.set_yscale("log")

    # 时代背景分区色带（界线约 2012.2）
    split_year = 2012.2
    ax_a.axvspan(1985, split_year, color=colors["bg_left"], zorder=0, lw=0)
    ax_a.axvspan(split_year, 2025, color=colors["bg_right"], zorder=0, lw=0)

    # 仅保留左/下边框，朝内刻度
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_color("#222222")
    ax_a.spines["bottom"].set_color("#222222")
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)
    ax_a.tick_params(axis="both", which="major", direction="in", length=5.5, width=0.85,
                     labelsize=10, colors="#1F2937", pad=5)
    ax_a.tick_params(axis="both", which="minor", direction="in", length=2.8, width=0.6,
                     colors="#4B5563")

    ax_a.set_xticks(np.arange(1985, 2026, 5))
    ax_a.yaxis.set_major_locator(mticker.LogLocator(base=10.0, numticks=10))
    # 主刻度每 2 个数量级显示标签
    yticks_major = [10.0 ** e for e in range(-10, 5, 2)]
    ax_a.set_yticks(yticks_major)
    ax_a.set_yticklabels([f"$10^{{{e}}}$" for e in range(-10, 5, 2)])
    ax_a.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=30))
    ax_a.yaxis.set_minor_formatter(mticker.NullFormatter())

    ax_a.set_xlabel("年份", fontsize=11.5, color="#111827", labelpad=5)
    ax_a.set_ylabel("计算性能（PFLOP·天）", fontsize=11.5, color="#111827", labelpad=6)

    # 三条分段对数线性回归虚线
    # 1) 摩尔定律：每 24 个月翻倍 (log10 slope = log10(2)/2 ≈ 0.150515)
    x_moore = np.linspace(1987.2, 2011.8, 100)
    y_moore = 1.15e-9 * (2.0 ** ((x_moore - 1987.2) / 2.0))
    ax_a.plot(x_moore, y_moore, linestyle=(0, (4.5, 3.2)), lw=2.0,
              color=colors["trend_moore"], zorder=2)

    # 2) GPU 爆发期：每 3.4 个月翻倍 (slope = 12 / 3.4 doublings/year)
    x_gpu = np.linspace(2012.2, 2019.0, 100)
    y_gpu = 3.0e-5 * (2.0 ** ((x_gpu - 2012.2) / (3.4 / 12.0)))
    ax_a.plot(x_gpu, y_gpu, linestyle=(0, (4.5, 3.2)), lw=2.0,
              color=colors["trend_gpu"], zorder=2)

    # 3) 超大规模模型期：每 2 个月翻倍 (slope = 6 doublings/year)
    x_large = np.linspace(2018.8, 2021.1, 100)
    y_large = 3.8e0 * (2.0 ** ((x_large - 2018.8) / (2.0 / 12.0)))
    ax_a.plot(x_large, y_large, linestyle=(0, (4.5, 3.2)), lw=2.0,
              color=colors["trend_large"], zorder=2)

    # 模型算力演进节点：(年份, 算力, 类别, 标注文本, dx_pt, dy_pt, ha, va)
    milestones = [
        (1987.0, 1.15e-9, "语言建模", "早期感知机", -3, 9, "left", "bottom"),
        (1989.5, 1.05e-9, "其他任务", "自主导航网络", 0, -9, "center", "top"),
        (1993.5, 2.8e-7, "博弈决策", "时序差分博弈", -4, 9, "center", "bottom"),
        (1994.5, 4.0e-9, "语音信号", "循环语音网络", 0, -9, "center", "top"),
        (1998.5, 1.1e-7, "视觉感知", "早期卷积网络", -5, 8, "center", "bottom"),
        (2005.2, 3.8e-7, "语音信号", "双向长短记忆\n语音模型", 2, -10, "center", "top"),
        (2006.5, 2.8e-5, "其他任务", "深度置信网络", 0, 11, "center", "bottom"),
        (2009.7, 4.5e-6, "语言建模", "", 0, 0, "center", "center"),
        (2010.3, 1.6e-6, "其他任务", "多层感知机突破", 4, -9, "left", "top"),
        (2012.2, 3.3e-5, "其他任务", "", 0, 0, "center", "center"),
        (2012.3, 6.2e-3, "视觉感知", "深度卷积突破", -8, 2, "right", "center"),
        (2012.5, 2.1e-3, "视觉感知", "", 0, 0, "center", "center"),
        (2014.0, 4.2e-3, "视觉感知", "", 0, 0, "center", "center"),
        (2014.6, 1.3e-2, "视觉感知", "", 0, 0, "center", "center"),
        (2014.6, 1.1e-1, "视觉感知", "", 0, 0, "center", "center"),
        (2015.4, 4.6e-2, "视觉感知", "", 0, 0, "center", "center"),
        (2015.8, 2.5e-1, "语音信号", "", 0, 0, "center", "center"),
        (2015.9, 1.3e-1, "视觉感知", "残差网络", 7, -3, "left", "center"),
        (2016.6, 5.2e0, "视觉感知", "", 0, 0, "center", "center"),
        (2016.8, 3.4e1, "语言建模", "", 0, 0, "center", "center"),
        (2016.8, 8.2e1, "语言建模", "神经机器翻译", -9, -12, "right", "center"),
        (2017.8, 4.6e2, "博弈决策", "无监督博弈 B", -9, -2, "right", "center"),
        (2017.6, 1.85e3, "博弈决策", "无监督博弈 A", -9, 0, "right", "center"),
        (2018.8, 4.2e0, "语言建模", "双向编码模型", 9, -2, "left", "center"),
        (2019.2, 2.2e1, "语言建模", "自回归模型-2", 9, -2, "left", "center"),
        (2019.7, 1.35e2, "语言建模", "", 0, 0, "center", "center"),
        (2020.2, 3.1e2, "语言建模", "", 0, 0, "center", "center"),
        (2020.2, 4.5e2, "语言建模", "超大并行编码", 9, -8, "left", "center"),
        (2020.6, 3.9e3, "语言建模", "自回归模型-3", 9, 0, "left", "center"),
    ]

    cat_colors = colors["cat_colors"]
    ring_color = colors["ring_color"]
    for yr, val, cat, label, dx, dy, ha, va in milestones:
        ax_a.scatter(
            [yr], [val], s=36, facecolor=cat_colors[cat],
            edgecolor=ring_color, linewidths=1.35, zorder=4,
        )
        if label:
            ax_a.annotate(
                label, xy=(yr, val), xytext=(dx, dy),
                textcoords="offset points", ha=ha, va=va,
                fontsize=8.4, color="#1F2937", linespacing=1.18, zorder=5,
            )

    # 三段回归斜率标签（错开避让全部节点标注，无 medium 字重警告）
    ax_a.text(2000.6, 2.2e-6, "每 24 个月翻倍\n（摩尔定律）", fontsize=9.0,
              color=colors["trend_moore"], ha="center", va="bottom",
              linespacing=1.22, fontweight="normal", zorder=5)
    ax_a.text(2016.9, 5.2e-3, "每 3.4 个月\n翻倍", fontsize=9.0,
              color=colors["trend_gpu"], ha="center", va="top",
              linespacing=1.22, fontweight="normal", zorder=5)
    ax_a.text(2021.3, 4.6e-1, "每 2 个月\n翻倍", fontsize=9.0,
              color=colors["trend_large"], ha="center", va="top",
              linespacing=1.22, fontweight="normal", zorder=5)

    # 底部时代指示箭头与标签
    ax_a.annotate(
        "", xy=(2008.2, 1.7e-9), xytext=(split_year, 1.7e-9),
        arrowprops=dict(arrowstyle="-|>", color=colors["arrow_color"], lw=1.3, mutation_scale=11),
        zorder=3,
    )
    ax_a.text(2009.4, 8.8e-10, "前 GPU 计算时代", fontsize=8.4, color="#222222",
              ha="center", va="top", zorder=5)

    ax_a.annotate(
        "", xy=(2016.3, 2.2e-8), xytext=(split_year, 2.2e-8),
        arrowprops=dict(arrowstyle="-|>", color=colors["arrow_color"], lw=1.3, mutation_scale=11),
        zorder=3,
    )
    ax_a.text(2014.4, 1.2e-8, "GPU 计算时代", fontsize=8.4, color="#222222",
              ha="center", va="top", zorder=5)

    # 面板 a 图例（无框简洁风格）
    leg_a_handles = [
        plt.Line2D([0], [0], marker="o", color="none", label=k,
                   markerfacecolor=v, markeredgecolor=v, markersize=5.2)
        for k, v in cat_colors.items()
    ]
    ax_a.legend(handles=leg_a_handles, loc="upper left", bbox_to_anchor=(0.015, 0.99),
                frameon=False, fontsize=9.0, handletextpad=0.35, labelspacing=0.45)

    # 面板标签 a（更贴合原图左上角对齐）
    fig.text(0.014, 0.976, "a", fontsize=17.5, fontweight="bold", color="#111111", va="top", ha="left")

    # =====================================================================
    # 面板 b：计算硬件算力-功耗能效双对数散点图
    # =====================================================================
    ax_b = fig.add_subplot(gs[1])
    ax_b.set_xlim(1e-4, 2.6e3)
    ax_b.set_ylim(1e1, 1.05e6)
    ax_b.set_xscale("log")
    ax_b.set_yscale("log")

    # 完整方框与浅灰主/次网格线
    for sp in ax_b.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.95)
    ax_b.set_axisbelow(True)
    ax_b.grid(True, which="major", color="#C4C7CA", linewidth=0.75, linestyle="-", zorder=0)
    ax_b.grid(True, which="minor", color="#DFDFE0", linewidth=0.45, linestyle="-", zorder=0)

    ax_b.set_xticks([10.0 ** e for e in range(-4, 4)])
    ax_b.set_xticklabels([f"$10^{{{e}}}$" for e in range(-4, 4)])
    ax_b.set_yticks([10.0 ** e for e in range(1, 7)])
    ax_b.set_yticklabels([f"$10^{{{e}}}$" for e in range(1, 7)])
    ax_b.xaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=40))
    ax_b.xaxis.set_minor_formatter(mticker.NullFormatter())
    ax_b.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=40))
    ax_b.yaxis.set_minor_formatter(mticker.NullFormatter())

    ax_b.tick_params(axis="both", which="major", direction="in", length=4.5, width=0.8,
                     labelsize=10, colors="#1F2937", pad=5)
    ax_b.tick_params(axis="both", which="minor", direction="in", length=2.2, width=0.5,
                     colors="#6B7280")

    ax_b.set_xlabel("功耗 [W]", fontsize=11.5, color="#111827", labelpad=5)
    ax_b.set_ylabel("计算速度 [GOP/s]", fontsize=11.5, color="#111827", labelpad=6)

    # 7 条等能效斜虚线（1 POP/s/W 到 1 GOP/s/W），错开右上角标签防止框重叠
    eff_lines = [
        (1e6, "1-POP/s/W", 0.21),
        (1e5, "100-TOP/s/W", 1.55),
        (1e4, "10-TOP/s/W", 15.5),
        (1e3, "1-TOP/s/W", 145.0),
        (1e2, "100-GOP/s/W", 660.0),
        (1e1, "10-GOP/s/W", 740.0),
        (1e0, "1-GOP/s/W", 740.0),
    ]
    x_diag = np.logspace(-4, 3.5, 200)
    for k, _lbl, _lx in eff_lines:
        ax_b.plot(x_diag, k * x_diag, linestyle=(0, (4.0, 2.5)), color="#111111",
                  lw=1.35, zorder=2)

    # 四类硬件散点（白边圆点，按原图层次绘制）
    hw_data = _generate_hardware_data(rng)
    hw_colors = colors["hw_colors"]
    draw_order = [
        ("数字专用芯片", 3.1, 66),
        ("混合专用芯片", 3.2, 66),
        ("可编程门阵列", 3.3, 66),
        ("图形处理器", 3.5, 68),
    ]
    for name, zo, sz in draw_order:
        px, sy = hw_data[name]
        ax_b.scatter(
            px, sy, s=sz, facecolor=hw_colors[name],
            edgecolor="#FFFFFF", linewidths=0.82, zorder=zo, label=name,
        )

    # 图例框（面板 b 左上角，带细灰边框与白底）
    leg_b = ax_b.legend(
        title="硬件类型", title_fontsize=9.2, fontsize=8.8,
        loc="upper left", bbox_to_anchor=(0.012, 0.985),
        frameon=True, facecolor="#FFFFFF", edgecolor="#CFCFCF",
        framealpha=0.94, borderpad=0.55, labelspacing=0.4,
        handletextpad=0.35, markerscale=0.9,
    )
    leg_b.get_frame().set_linewidth(0.8)
    leg_b.set_zorder(6)

    # 面板标签 b
    fig.text(0.014, 0.420, "b", fontsize=17.5, fontweight="bold", color="#111111", va="top", ha="left")

    # 绘制一次以获取精确屏幕像素斜率，再放置平行等能效标签
    fig.canvas.draw()
    p0 = ax_b.transData.transform((1.0, 1.0e2))
    p1 = ax_b.transData.transform((10.0, 1.0e3))
    diag_angle = float(np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0])))

    for k, lbl, lx in eff_lines:
        ly = k * lx
        ax_b.text(
            lx, ly, lbl, rotation=diag_angle, rotation_mode="anchor",
            ha="center", va="center", fontsize=8.6, fontweight="normal",
            color="#111111",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.0, alpha=0.88),
            zorder=5,
        )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00146.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
