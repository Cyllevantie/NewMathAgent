import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return default reference palette or theme-overridden palette when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact colors sampled from reference Nature figure
    default_bar_colors = ["#1F5160", "#B5528B", "#439885"]
    # 12 regimes ordered Low (0..5) then High (6..11)
    default_regime_colors = [
        "#A7D589",  # 0 均衡型 (Japanese)
        "#49A55A",  # 1 缓冲型 (Pectin)
        "#367E40",  # 2 低阻型 (Inulin)
        "#185483",  # 3 低耗型 (Low Fat)
        "#3288B6",  # 4 缓释型 (Psyllium)
        "#A1B8D4",  # 5 轻载型 (Vegan)
        "#9D69A8",  # 6 复合型 (American)
        "#D8B7DA",  # 7 极限型 (Ketogenic)
        "#DF65B1",  # 8 微调型 (Aspartame)
        "#992443",  # 9 调制型 (Mediterranean)
        "#CF3356",  # 10 高载型 (Western)
        "#F28C3C",  # 11 峰值型 (High Fat)
    ]

    if env_pal or env_custom:
        base_pal = list(get_palette("auto"))
        if len(base_pal) < 12:
            # Interpolate/extend cleanly using a qualitative colormap cycle
            cmap_ext = plt.get_cmap("tab20")
            while len(base_pal) < 12:
                rgba = cmap_ext((len(base_pal) * 3) % 20 / 20.0)
                base_pal.append(matplotlib.colors.to_hex(rgba))
        bar_colors = [base_pal[0], base_pal[1], base_pal[2]]
        # Mix palette entries so all 12 regimes remain visually distinct
        regime_colors = [base_pal[i % len(base_pal)] for i in range(12)]
    else:
        bar_colors = default_bar_colors
        regime_colors = default_regime_colors

    cmap_name = env_cmap if env_cmap else "viridis"
    cmap = plt.get_cmap(cmap_name)
    return bar_colors, regime_colors, cmap


def _style_clean_ax(ax, bottom=True, left=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(bottom)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_linewidth(0.75)
    ax.tick_params(direction="out", width=0.75, length=3.0, labelsize=7.0, pad=2.0)


def _beeswarm_offsets(vals, x_span=0.06, bin_w=0.032, step=0.14):
    """Deterministic beeswarm-like vertical jitter packed around 0."""
    order = np.argsort(vals)
    y_out = np.zeros_like(vals, dtype=float)
    placed = []  # list of (x, y)
    for idx in order:
        xv = vals[idx]
        # Candidate y offsets radiating from 0
        cand = 0.0
        sign = 1
        k = 0
        while True:
            ok = True
            for px, py in placed:
                if abs(xv - px) < bin_w and abs(cand - py) < step:
                    ok = False
                    break
            if ok:
                y_out[idx] = cand
                placed.append((xv, cand))
                break
            k += 1
            cand = sign * ((k + 1) // 2) * step * 0.92
            sign *= -1
            if abs(cand) > 1.8:
                y_out[idx] = cand * 0.8
                placed.append((xv, y_out[idx]))
                break
    return y_out


def main():
    rng = np.random.default_rng(20260401)
    bar_colors, regime_colors, cmap = _resolve_colors()

    regimes = [
        "均衡型", "缓冲型", "低阻型", "低耗型", "缓释型", "轻载型",
        "复合型", "极限型", "微调型", "调制型", "高载型", "峰值型",
    ]
    r_color = {r: regime_colors[i] for i, r in enumerate(regimes)}

    # Synthetic underlying metrics consistent with the reference trends & reported stats
    # Order matches `regimes` index 0..11
    mass_w15 = np.array([22.0, 26.8, 28.0, 29.0, 28.4, 27.6, 34.5, 35.2, 34.8, 41.2, 40.0, 44.8])
    mass_err = np.array([0.8, 0.9, 1.0, 1.1, 0.9, 0.8, 1.4, 1.5, 1.2, 1.2, 1.3, 0.9])
    fat_pct = np.array([13.2, 12.1, 16.0, 16.3, 15.6, 13.8, 23.0, 28.5, 22.8, 31.8, 32.8, 42.6])
    fat_err = np.array([1.2, 1.5, 1.6, 1.5, 1.3, 1.2, 2.5, 2.2, 3.0, 2.0, 2.1, 1.4])
    gtt_auc = np.array([285, 330, 220, 235, 240, 260, 315, 635, 455, 605, 475, 955], dtype=float)
    gtt_err = np.array([45, 50, 35, 40, 38, 42, 65, 75, 60, 62, 55, 90], dtype=float)
    insulin = np.array([0.9, 1.7, 1.9, 5.2, 2.2, 1.7, 3.0, 3.4, 2.8, 3.2, 8.2, 7.6], dtype=float)
    ins_err = np.array([0.4, 0.5, 0.5, 1.4, 0.6, 0.6, 1.2, 1.3, 0.8, 0.9, 4.2, 3.8], dtype=float)
    met_score = np.array([0.13, 0.16, 0.18, 0.21, 0.25, 0.30, 0.35, 0.37, 0.40, 0.53, 0.55, 0.74])
    met_err = np.array([0.02, 0.025, 0.03, 0.03, 0.035, 0.03, 0.04, 0.035, 0.035, 0.03, 0.04, 0.035])

    # Figure setup matching reference aspect ratio (1841x2311, ar=0.7966)
    fig = plt.figure(figsize=(11.2, 14.05), facecolor="#FFFFFF")

    def p_label(x, y, txt):
        fig.text(x, y, txt, fontsize=11.5, fontweight="bold", ha="left", va="top", color="#000000")

    # =========================================================================
    # Panel a: Stacked bar chart (energy composition across 12 regimes)
    # =========================================================================
    ax_a = fig.add_axes([0.056, 0.846, 0.240, 0.119])
    bar_order = [
        "低耗型", "均衡型", "低阻型", "缓冲型", "缓释型", "轻载型",
        "复合型", "微调型", "高载型", "调制型", "峰值型", "极限型",
    ]
    comp_a = np.array([12, 12, 12, 13, 12, 24, 34, 35, 40, 42, 62, 83], dtype=float)
    comp_b = np.array([69, 73, 68, 67, 68, 62, 51, 50, 44, 45, 25, 3], dtype=float)
    comp_c = 100.0 - comp_a - comp_b
    xb = np.arange(len(bar_order))
    bw = 0.68
    ax_a.bar(xb, comp_a, width=bw, color=bar_colors[0], edgecolor="#222222", linewidth=0.55, label="组分A")
    ax_a.bar(xb, comp_b, width=bw, bottom=comp_a, color=bar_colors[1], edgecolor="#222222", linewidth=0.55, label="组分B")
    ax_a.bar(xb, comp_c, width=bw, bottom=comp_a + comp_b, color=bar_colors[2], edgecolor="#222222", linewidth=0.55, label="组分C")
    ax_a.set_xlim(-0.65, len(bar_order) - 0.35)
    ax_a.set_ylim(0, 114)
    ax_a.set_yticks([0, 20, 40, 60, 80, 100])
    ax_a.set_xticks(xb)
    ax_a.set_xticklabels(bar_order, rotation=90, ha="center", va="top", fontsize=6.8)
    ax_a.tick_params(axis="x", pad=2.5)
    ax_a.set_ylabel("能量占比 (%)", fontsize=7.6, labelpad=3)
    _style_clean_ax(ax_a)
    ax_a.legend(
        loc="upper center", bbox_to_anchor=(0.50, 1.07), ncol=3, frameon=False,
        fontsize=6.9, handlelength=0.95, handleheight=0.95, handletextpad=0.35, columnspacing=1.1,
    )
    p_label(0.008, 0.985, "a")

    # =========================================================================
    # Panel b: Experimental timeline schematic (domain-desensitized node icon)
    # =========================================================================
    ax_b = fig.add_axes([0.320, 0.818, 0.335, 0.148])
    ax_b.set_xlim(0, 10)
    ax_b.set_ylim(0, 5.2)
    ax_b.axis("off")

    # Minimalist sensor/module silhouette icon (replacing animal silhouette)
    icon_body = FancyBboxPatch((0.98, 1.85), 0.72, 0.42, boxstyle="round,pad=0.04,rounding_size=0.14",
                               facecolor="#111111", edgecolor="#111111", linewidth=0.5)
    ax_b.add_patch(icon_body)
    ax_b.add_patch(Circle((1.15, 2.06), 0.055, facecolor="#FFFFFF", edgecolor="none"))
    ax_b.add_patch(Circle((1.52, 2.06), 0.055, facecolor="#FFFFFF", edgecolor="none"))
    # Stylized tail/antenna lead
    ax_b.plot([0.70, 0.98], [2.25, 2.08], color="#111111", linewidth=1.2, solid_capstyle="round")
    ax_b.plot([1.70, 1.84], [2.06, 2.06], color="#111111", linewidth=1.0, solid_capstyle="round")
    ax_b.plot([1.17, 1.17], [1.76, 1.86], color="#111111", linewidth=1.1)
    ax_b.plot([1.50, 1.50], [1.76, 1.86], color="#111111", linewidth=1.1)
    ax_b.text(0.24, 2.08, "初始态\n预热期", fontsize=6.9, ha="center", va="center", linespacing=1.15)

    # Timeline horizontal bar
    y_line = 2.02
    ax_b.plot([1.96, 9.76], [y_line, y_line], color="#111111", linewidth=1.05)

    # Ticks and labels (generous horizontal spacing so zero AABB overlap)
    ticks = [
        (2.45, "第0周"),
        (5.15, "第13–15周\n基线阶段"),
        (6.85, "第0天"),
        (8.85, "第21天\n终态阶段"),
    ]
    for tx, tlab in ticks:
        ax_b.plot([tx, tx], [y_line - 0.14, y_line + 0.14], color="#111111", linewidth=1.0)
        ax_b.text(tx, y_line - 0.30, tlab, fontsize=6.6, ha="center", va="top", linespacing=1.18)

    # Input start arrow
    ax_b.annotate("", xy=(2.45, y_line + 0.20), xytext=(2.45, y_line + 0.90),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=7))
    ax_b.text(2.45, y_line + 1.05, "输入\n启动", fontsize=6.9, ha="center", va="bottom", linespacing=1.12)

    # Bracket over baseline profiling
    ax_b.plot([4.88, 4.88, 5.42, 5.42], [y_line + 0.24, y_line + 0.44, y_line + 0.44, y_line + 0.24],
              color="#111111", linewidth=0.8)
    ax_b.plot([5.15, 5.15], [y_line + 0.44, y_line + 0.62], color="#111111", linewidth=0.8)
    ax_b.text(5.15, y_line + 0.72, "状态与特征\n基线采集", fontsize=6.4, ha="center", va="bottom",
              linespacing=1.12)

    # Perturbation injection label
    ax_b.plot([6.85, 6.85], [y_line + 0.16, y_line + 0.62], color="#111111", linewidth=0.8)
    ax_b.text(6.85, y_line + 0.72, "外部扰动\n信号注入", fontsize=6.4, ha="center", va="bottom",
              linespacing=1.12)

    # End-point profiling label
    ax_b.plot([8.85, 8.85], [y_line + 0.16, y_line + 0.62], color="#111111", linewidth=0.8)
    ax_b.text(8.85, y_line + 0.72, "终态特征\n采集", fontsize=6.4, ha="center", va="bottom",
              linespacing=1.12)

    p_label(0.312, 0.985, "b")

    # =========================================================================
    # Panel c: Trajectory lines over weeks 0-15
    # =========================================================================
    ax_c = fig.add_axes([0.715, 0.822, 0.174, 0.145])
    weeks = np.array([0, 2, 4, 6, 8, 10, 12, 14, 15], dtype=float)
    legend_order_c = [
        "峰值型", "调制型", "高载型", "微调型", "复合型", "极限型",
        "轻载型", "缓释型", "低耗型", "低阻型", "缓冲型", "均衡型",
    ]
    handles_c = []
    for r in legend_order_c:
        idx = regimes.index(r)
        w0 = 19.6 + rng.normal(0, 0.35)
        w15 = mass_w15[idx]
        # Slightly convex growth curve
        frac = (weeks / 15.0) ** (0.85 + 0.08 * (idx / 11.0))
        y = w0 + (w15 - w0) * frac + rng.normal(0, 0.25, size=len(weeks))
        y[0] = w0
        y[-1] = w15
        yerr = (0.35 + 0.55 * frac) * (0.7 + 0.5 * (mass_err[idx] / 1.5))
        col = r_color[r]
        ln = ax_c.errorbar(
            weeks, y, yerr=yerr, color=col, marker="o", markersize=2.8,
            linewidth=0.95, elinewidth=0.6, capsize=1.2, capthick=0.55, label=r,
        )
        handles_c.append(ln.lines[0])

    ax_c.set_xlim(-0.8, 15.8)
    ax_c.set_ylim(15, 50)
    ax_c.set_xticks([0, 3, 6, 9, 12, 15])
    ax_c.set_yticks([20, 30, 40, 50])
    ax_c.set_xlabel("运行周期 (周)", fontsize=7.5, labelpad=2)
    ax_c.set_ylabel("系统质量 (g)", fontsize=7.5, labelpad=2)
    _style_clean_ax(ax_c)
    ax_c.legend(
        handles_c, legend_order_c, loc="upper left", bbox_to_anchor=(1.01, 1.12),
        frameon=False, fontsize=6.7, handlelength=1.4, handletextpad=0.4, labelspacing=0.46,
    )
    p_label(0.671, 0.985, "c")

    # =========================================================================
    # Panels d, e, f: Regression scatter plots with bidirectional error bars
    # =========================================================================
    def _plot_err_scatter(ax, x, xe, y, ye, xlabel, ylabel, xlim, xticks, ylim, yticks, stat_text,
                          stat_pos=(0.97, 0.04), ha="right", va="bottom", marker="o", ms=3.2):
        for i, r in enumerate(regimes):
            ax.errorbar(
                x[i], y[i], xerr=xe[i], yerr=ye[i],
                fmt=marker, color=r_color[r], markersize=ms,
                elinewidth=0.65, capsize=1.4, capthick=0.55, ecolor=r_color[r],
                markeredgecolor=r_color[r], markeredgewidth=0.4, zorder=3,
            )
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.set_xlabel(xlabel, fontsize=7.4, labelpad=2.5)
        ax.set_ylabel(ylabel, fontsize=7.4, labelpad=2.5)
        _style_clean_ax(ax)
        if stat_text:
            ax.text(stat_pos[0], stat_pos[1], stat_text, transform=ax.transAxes,
                    fontsize=6.9, ha=ha, va=va, linespacing=1.22, color="#111111")

    ax_d = fig.add_axes([0.056, 0.658, 0.130, 0.095])
    _plot_err_scatter(
        ax_d, fat_pct, fat_err, mass_w15, mass_err,
        "核心占比 (%)", "系统质量 (g)",
        (0, 50), [0, 10, 20, 30, 40, 50], (20, 50), [20, 30, 40, 50],
        "$r = 0.7902$\n$P = 0.0033$", stat_pos=(0.97, 0.05),
    )
    p_label(0.008, 0.771, "d")

    ax_e = fig.add_axes([0.246, 0.658, 0.132, 0.095])
    _plot_err_scatter(
        ax_e, gtt_auc, gtt_err, mass_w15, mass_err,
        "响应积分 (AUC)", "系统质量 (g)",
        (0, 1180), [0, 500, 1000], (20, 50), [20, 30, 40, 50],
        "$r = 0.7273$\n$P = 0.0096$", stat_pos=(0.97, 0.05),
    )
    ax_e.set_xticklabels(["0", "500", "1,000"])
    p_label(0.205, 0.771, "e")

    ax_f = fig.add_axes([0.440, 0.658, 0.135, 0.095])
    _plot_err_scatter(
        ax_f, insulin, ins_err, mass_w15, mass_err,
        "控制增益 (单位)", "系统质量 (g)",
        (0, 15.2), [0, 5, 10, 15], (20, 50), [20, 30, 40, 50],
        "$r = 0.6783$\n$P = 0.0185$", stat_pos=(0.97, 0.05),
    )
    p_label(0.399, 0.771, "f")

    # =========================================================================
    # Panel g: Horizontal beeswarm of composite score + 2-column grouped legend
    # =========================================================================
    ax_g = fig.add_axes([0.640, 0.658, 0.134, 0.095])
    all_x, all_c = [], []
    n_per = 15
    for i, r in enumerate(regimes):
        vals = np.clip(rng.normal(met_score[i], met_err[i] * 0.95, size=n_per), 0.08, 0.88)
        all_x.append(vals)
        all_c.extend([r_color[r]] * n_per)
    all_x = np.concatenate(all_x)
    all_y = _beeswarm_offsets(all_x, bin_w=0.025, step=0.13)
    ax_g.scatter(all_x, all_y, s=8.0, c=all_c, edgecolors="none", alpha=0.95, zorder=3)
    ax_g.plot([0.365, 0.365], [-1.35, 1.35], color="#111111", linewidth=1.25, zorder=4)
    ax_g.set_xlim(0.0, 1.0)
    ax_g.set_ylim(-2.1, 2.1)
    ax_g.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_g.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    ax_g.set_yticks([])
    ax_g.set_xlabel("综合状态评分", fontsize=7.4, labelpad=2.5)
    _style_clean_ax(ax_g, bottom=True, left=True)
    ax_g.spines["left"].set_linewidth(0.75)

    # 2-column grouped legend next to panel g
    ax_gl = fig.add_axes([0.790, 0.645, 0.200, 0.118])
    ax_gl.set_xlim(0, 10)
    ax_gl.set_ylim(0, 8.2)
    ax_gl.axis("off")
    ax_gl.text(0.4, 7.65, "低状态评分", fontsize=7.0, ha="left", va="top", color="#111111", linespacing=1.12)
    ax_gl.text(5.2, 7.65, "高状态评分", fontsize=7.0, ha="left", va="top", color="#111111", linespacing=1.12)
    low_group = ["均衡型", "缓冲型", "低阻型", "低耗型", "缓释型", "轻载型"]
    high_group = ["复合型", "极限型", "微调型", "调制型", "高载型", "峰值型"]
    for idx_l, name in enumerate(low_group):
        yy = 5.95 - idx_l * 1.02
        ax_gl.add_patch(Rectangle((0.45, yy - 0.30), 0.60, 0.68, facecolor=r_color[name], edgecolor="none"))
        ax_gl.text(1.30, yy + 0.04, name, fontsize=6.9, ha="left", va="center", color="#111111")
    for idx_h, name in enumerate(high_group):
        yy = 5.95 - idx_h * 1.02
        ax_gl.add_patch(Rectangle((5.25, yy - 0.30), 0.60, 0.68, facecolor=r_color[name], edgecolor="none"))
        ax_gl.text(6.10, yy + 0.04, name, fontsize=6.9, ha="left", va="center", color="#111111")
    p_label(0.618, 0.771, "g")

    # =========================================================================
    # Panel h: Bubble correlation matrix heatmap (23 rows × 14 cols)
    # =========================================================================
    row_labels_top = [
        "簇群 $C_1$ 信号",
        "簇群 $C_2$ 信号",
        "簇群 $C_3$ 信号",
        "簇群 $B$ 响应",
        "脉冲 $N$ 分量",
        "单模态 $M$ 信号",
        "低频 $M^{-}$ 分量",
        "高频 $M^{+}$ 分量",
        "通道 $P$-$C_2$ (%$C_1$)",
        "通道 $P$-$C_3$ (%$C_1$)",
        "状态 $D^{-}/D^{+}$",
    ]
    row_labels_bot = row_labels_top + ["累积响应体积"]
    row_labels = row_labels_top + row_labels_bot  # 23 rows
    n_rows = len(row_labels)

    col_labels = [
        "系统质量 (g)",
        "核心占比 (%)",
        "响应积分 (AUC)",
        "增益指标A (u)",
        "增益指标B (u)",
        "综合状态评分",
        "输入分量A (质量%)",
        "输入分量B (质量%)",
        "输入分量C (质量%)",
        "辅助分量D (质量%)",
        "输入分量A (能量%)",
        "输入分量B (能量%)",
        "输入分量C (能量%)",
        "能量密度 (kJ/g)",
    ]
    n_cols = len(col_labels)

    # Construct structured correlation matrix r in [-0.88, 0.88] matching reference pattern
    R = np.zeros((n_rows, n_cols))
    # Baseline rows (0..10)
    # Strong negative block for C1, C2, C3 against cols 0..6
    base_patterns = np.array([
        [-0.65, -0.78, -0.58, -0.82, -0.79, -0.76, -0.58,  0.72,  0.22, -0.45, -0.55,  0.74, -0.05, -0.68],
        [-0.62, -0.82, -0.56, -0.84, -0.80, -0.80, -0.62,  0.78,  0.18, -0.42, -0.60,  0.80,  0.20, -0.62],
        [-0.50, -0.62, -0.35, -0.58, -0.55, -0.59, -0.42,  0.55,  0.30, -0.35, -0.40,  0.52,  0.02, -0.50],
        [ 0.56,  0.66,  0.48,  0.76,  0.72,  0.65,  0.48, -0.62, -0.02,  0.42,  0.50, -0.60, -0.32,  0.60],
        [-0.36, -0.25, -0.32, -0.30, -0.34, -0.28, -0.18,  0.24,  0.42, -0.12, -0.18,  0.22,  0.82, -0.16],
        [ 0.58,  0.64,  0.52,  0.68,  0.62,  0.62,  0.38, -0.46,  0.42,  0.12,  0.38, -0.48,  0.54,  0.46],
        [ 0.54,  0.66,  0.50,  0.64,  0.60,  0.63,  0.40, -0.42,  0.38,  0.22,  0.44, -0.42,  0.42,  0.52],
        [ 0.44,  0.52,  0.38,  0.48,  0.46,  0.50,  0.32, -0.32,  0.68, -0.10,  0.26, -0.30,  0.56,  0.22],
        [ 0.40,  0.42,  0.35,  0.50,  0.44,  0.45,  0.35, -0.52,  0.56,  0.18,  0.30, -0.46,  0.52,  0.38],
        [ 0.62,  0.66,  0.54,  0.62,  0.60,  0.60,  0.46, -0.64,  0.44,  0.40,  0.48, -0.54,  0.30,  0.56],
        [ 0.12,  0.20,  0.15,  0.22,  0.18,  0.24,  0.15, -0.25, -0.68,  0.25,  0.14, -0.28, -0.72,  0.12],
    ])
    # End-point rows (11..22)
    end_patterns = np.array([
        [-0.68, -0.76, -0.58, -0.84, -0.82, -0.78, -0.62,  0.74,  0.14, -0.40, -0.60,  0.72, -0.12, -0.64],
        [-0.64, -0.72, -0.52, -0.80, -0.78, -0.76, -0.58,  0.70,  0.18, -0.38, -0.55,  0.68, -0.05, -0.58],
        [-0.72, -0.80, -0.60, -0.86, -0.84, -0.80, -0.64,  0.68,  0.54, -0.36, -0.58,  0.62, -0.02, -0.54],
        [ 0.18,  0.08,  0.22, -0.05,  0.02, -0.15,  0.12, -0.12,  0.30, -0.05,  0.12, -0.22,  0.16,  0.08],
        [ 0.62,  0.74,  0.55,  0.78,  0.75,  0.78,  0.62, -0.74, -0.42,  0.40,  0.72, -0.70, -0.32,  0.64],
        [ 0.42,  0.12,  0.18,  0.08,  0.05,  0.02,  0.10, -0.04,  0.05, -0.10,  0.05, -0.05,  0.02,  0.05],
        [-0.18, -0.12, -0.22, -0.54, -0.44, -0.35, -0.18,  0.14, -0.28, -0.10, -0.15,  0.18, -0.16, -0.18],
        [ 0.48,  0.32,  0.36,  0.28,  0.30,  0.22,  0.18, -0.38,  0.12, -0.14,  0.15, -0.36,  0.02,  0.18],
        [ 0.42,  0.52,  0.40,  0.56,  0.50,  0.52,  0.54, -0.68,  0.42,  0.38,  0.52, -0.54,  0.32,  0.54],
        [ 0.60,  0.64,  0.58,  0.66,  0.68,  0.68,  0.54, -0.78,  0.50,  0.42,  0.58, -0.68,  0.04,  0.58],
        [-0.78, -0.82, -0.68, -0.84, -0.82, -0.82, -0.68,  0.74,  0.50, -0.48, -0.72,  0.68,  0.18, -0.68],
        [ 0.42,  0.46,  0.32,  0.50,  0.48,  0.45,  0.42, -0.52,  0.48,  0.30,  0.44, -0.48, -0.26,  0.52],
    ])
    R[:11, :] = base_patterns
    R[11:, :] = end_patterns
    R = np.clip(R + rng.normal(0, 0.04, size=R.shape), -0.88, 0.88)

    # Convert |r| to bubble areas approximating P-value tiers
    abs_r = np.abs(R)
    # Use smooth mapping so large |r| = huge bubble, small |r| = tiny dot
    sizes = np.where(
        abs_r >= 0.70, 320 + (abs_r - 0.70) * 380,
        np.where(abs_r >= 0.50, 155 + (abs_r - 0.50) * 800,
                 np.where(abs_r >= 0.30, 52 + (abs_r - 0.30) * 500, 8 + abs_r * 105))
    )

    ax_h = fig.add_axes([0.165, 0.145, 0.376, 0.458])
    norm = Normalize(vmin=-0.80, vmax=0.80)
    xs, ys, cs, ss = [], [], [], []
    for ri in range(n_rows):
        y_coord = n_rows - 1 - ri  # top row is y=22
        for ci in range(n_cols):
            xs.append(ci)
            ys.append(y_coord)
            cs.append(R[ri, ci])
            ss.append(sizes[ri, ci])

    ax_h.scatter(xs, ys, s=ss, c=cs, cmap=cmap, norm=norm, edgecolors="#222222", linewidths=0.45, zorder=3)
    # Divider line between baseline (11 rows, y=12..22) and end-point (12 rows, y=0..11)
    ax_h.axhline(11.5, color="#333333", linewidth=0.75, zorder=2)

    ax_h.set_xlim(-0.85, n_cols - 0.15)
    ax_h.set_ylim(-0.75, n_rows - 0.25)
    ax_h.set_xticks(np.arange(n_cols))
    ax_h.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=6.8)
    ax_h.set_yticks(np.arange(n_rows))
    ax_h.set_yticklabels(row_labels[::-1], fontsize=6.9)
    ax_h.tick_params(axis="x", length=0, pad=4.0)
    ax_h.tick_params(axis="y", length=0, pad=4.0)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(0.75)
    ax_h.spines["bottom"].set_linewidth(0.75)

    # Right-side vertical brackets & group labels for panel h
    ax_hb = fig.add_axes([0.541, 0.145, 0.032, 0.458])
    ax_hb.set_xlim(0, 1)
    ax_hb.set_ylim(-0.75, n_rows - 0.25)
    ax_hb.axis("off")
    # Baseline bracket: y=11.75..22.25
    ax_hb.plot([0.12, 0.30, 0.30, 0.12], [11.78, 11.78, 22.22, 22.22], color="#222222", lw=0.7)
    ax_hb.text(0.58, 17.0, "基线态 (15周)", fontsize=7.0, rotation=90, ha="center", va="center", color="#111111")
    # End-point bracket: y=-0.25..11.22
    ax_hb.plot([0.12, 0.30, 0.30, 0.12], [-0.25, -0.25, 11.22, 11.22], color="#222222", lw=0.7)
    ax_hb.text(0.58, 5.48, "终态 (扰动后)", fontsize=7.0, rotation=90, ha="center", va="center", color="#111111")

    # Panel h legend (colorbar + P-value circles) at bottom-left
    fig.text(0.034, 0.130, "秩相关\n系数 ($r$)", fontsize=7.1, ha="center", va="top", linespacing=1.15)
    cax = fig.add_axes([0.015, 0.046, 0.017, 0.058])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_ticks([-0.5, 0.0, 0.5])
    cb.ax.tick_params(labelsize=6.6, length=2.0, width=0.6, pad=1.8)
    cb.outline.set_linewidth(0.6)

    fig.text(0.106, 0.120, "$P$ 值", fontsize=7.1, ha="center", va="top")
    ax_pl = fig.add_axes([0.080, 0.040, 0.072, 0.068])
    ax_pl.set_xlim(0, 10)
    ax_pl.set_ylim(0, 8.8)
    ax_pl.axis("off")
    p_tiers = [(6.7, 90, "<0.05"), (4.1, 185, "<0.01"), (1.3, 305, "<0.001")]
    for py, psz, plab in p_tiers:
        ax_pl.scatter([2.6], [py], s=psz, facecolors="none", edgecolors="#111111", linewidths=0.7)
        ax_pl.text(4.8, py, plab, fontsize=6.6, ha="left", va="center", color="#111111")

    p_label(0.008, 0.618, "h")

    # =========================================================================
    # Right side panels: i, j, k, l, m, n, o, p (4 rows × 2 cols)
    # =========================================================================
    # Col 1 x=[0.654, 0.785], Col 2 x=[0.858, 0.988]
    # Panel i: C2 vs metabolic score
    y_i = np.array([15.4, 13.0, 11.4, 9.0, 11.8, 10.6, 8.4, 12.1, 9.1, 8.8, 7.6, 8.3])
    ye_i = np.array([1.2, 1.3, 1.0, 1.1, 0.9, 1.1, 1.3, 1.4, 1.2, 1.1, 0.8, 0.7])
    ax_i = fig.add_axes([0.654, 0.502, 0.130, 0.104])
    _plot_err_scatter(
        ax_i, met_score, met_err * 0.6, y_i, ye_i,
        "综合状态评分", "$C_2$ 占总信号比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 20), [0, 5, 10, 15, 20],
        "$r = -0.8042$    $P = 0.0025$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_i.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.594, 0.618, "i")

    # Panel j: C3 vs metabolic score
    y_j = np.array([14.4, 13.4, 12.8, 8.2, 9.8, 10.2, 10.0, 12.0, 9.8, 11.4, 7.5, 8.8])
    ye_j = np.array([1.1, 1.1, 0.9, 0.8, 1.0, 0.9, 0.9, 1.2, 0.8, 1.1, 0.7, 0.8])
    ax_j = fig.add_axes([0.858, 0.502, 0.130, 0.104])
    _plot_err_scatter(
        ax_j, met_score, met_err * 0.6, y_j, ye_j,
        "综合状态评分", "$C_3$ 占总信号比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 20), [0, 5, 10, 15, 20],
        "$r = -0.5874$    $P = 0.0489$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_j.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.799, 0.618, "j")

    # Panel k: P-C3 of C1 vs metabolic score
    y_k = np.array([0.36, 0.52, 0.55, 1.78, 0.82, 0.64, 0.48, 0.90, 0.56, 0.94, 1.28, 1.44])
    ye_k = np.array([0.14, 0.16, 0.18, 0.65, 0.35, 0.28, 0.24, 0.28, 0.22, 0.32, 0.38, 0.30])
    ax_k = fig.add_axes([0.654, 0.345, 0.130, 0.104])
    _plot_err_scatter(
        ax_k, met_score, met_err * 0.6, y_k, ye_k,
        "综合状态评分", "$P$-$C_3$ 占 $C_1$ 比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 3.0), [0, 1, 2, 3],
        "", ms=3.1,
    )
    ax_k.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    ax_k.text(0.04, 0.95, "$r = 0.6014$", transform=ax_k.transAxes, fontsize=6.9, ha="left", va="top")
    ax_k.text(0.97, 0.05, "$P = 0.0428$", transform=ax_k.transAxes, fontsize=6.9, ha="right", va="bottom")
    p_label(0.594, 0.461, "k")

    # Panel l: Total monocytes vs metabolic score
    y_l = np.array([2.8, 3.5, 3.4, 4.1, 3.8, 3.2, 2.7, 3.6, 3.6, 4.0, 5.2, 7.5])
    ye_l = np.array([0.5, 0.5, 0.4, 0.7, 0.6, 0.4, 0.4, 0.5, 0.5, 0.6, 1.1, 1.0])
    ax_l = fig.add_axes([0.858, 0.345, 0.130, 0.104])
    _plot_err_scatter(
        ax_l, met_score, met_err * 0.6, y_l, ye_l,
        "综合状态评分", "总单模态占比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 10), [0, 2, 4, 6, 8, 10],
        "$r = 0.6154$    $P = 0.0373$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_l.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.799, 0.461, "l")

    # Panel m: Cumulative response volume trajectories (days 6-21)
    ax_m = fig.add_axes([0.654, 0.188, 0.130, 0.104])
    days = np.array([6, 8, 10, 13, 16, 19, 21], dtype=float)
    vol_end = np.array([1.22, 1.38, 1.48, 1.05, 1.25, 0.92, 1.65, 2.02, 1.88, 4.10, 2.25, 1.80])
    for i, r in enumerate(regimes):
        frac = ((days - 6.0) / 15.0) ** (1.75 + 0.12 * rng.normal())
        yv = 0.04 + (vol_end[i] - 0.04) * frac
        yv = np.maximum(yv, 0.02)
        ye = 0.03 + 0.18 * frac * (vol_end[i] / 2.0)
        ax_m.errorbar(
            days, yv, yerr=ye, color=r_color[r], marker="o", markersize=2.5,
            linewidth=0.85, elinewidth=0.55, capsize=1.0, capthick=0.5,
        )
    ax_m.set_xlim(5.2, 21.8)
    ax_m.set_ylim(0, 5.0)
    ax_m.set_xticks([6, 9, 12, 15, 18, 21])
    ax_m.set_yticks([0, 1, 2, 3, 4, 5])
    ax_m.set_xlabel("注入后天数", fontsize=7.4, labelpad=2.5)
    ax_m.set_ylabel("累积响应体积 (cm$^3$)", fontsize=7.3, labelpad=2.0)
    _style_clean_ax(ax_m)
    p_label(0.594, 0.304, "m")

    # Panel n: State ratio D-/D+ vs metabolic score
    y_n = np.array([2.32, 2.04, 1.52, 1.64, 1.32, 1.62, 1.28, 1.68, 1.06, 0.56, 1.12, 1.06])
    ye_n = np.array([0.42, 0.40, 0.38, 0.32, 0.30, 0.28, 0.25, 0.36, 0.24, 0.10, 0.22, 0.14])
    ax_n = fig.add_axes([0.858, 0.188, 0.130, 0.104])
    _plot_err_scatter(
        ax_n, met_score, met_err * 0.6, y_n, ye_n,
        "综合状态评分", "状态比 $D^{-}/D^{+}$",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 3.0), [0, 1, 2, 3],
        "$r = -0.8182$    $P = 0.0019$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_n.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.799, 0.304, "n")

    # Panel o: High-freq pulse fraction vs metabolic score
    y_o = np.array([24.0, 27.5, 31.8, 36.2, 30.2, 25.0, 29.0, 36.8, 46.2, 51.4, 24.5, 35.8])
    ye_o = np.array([4.0, 3.8, 4.5, 4.2, 3.6, 3.5, 5.2, 5.0, 8.8, 3.5, 3.8, 3.2])
    ax_o = fig.add_axes([0.654, 0.031, 0.130, 0.104])
    _plot_err_scatter(
        ax_o, met_score, met_err * 0.6, y_o, ye_o,
        "综合状态评分", "高频脉冲占比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 62), [0, 20, 40, 60],
        "$r = 0.7762$    $P = 0.0043$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_o.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.594, 0.147, "o")

    # Panel p: C1 fraction vs metabolic score
    y_p = np.array([26.2, 20.5, 16.5, 10.6, 13.8, 12.8, 14.0, 17.8, 13.0, 12.0, 6.8, 10.0])
    ye_p = np.array([2.2, 2.5, 2.4, 1.0, 1.8, 1.4, 1.6, 2.8, 1.8, 1.8, 1.0, 1.2])
    ax_p = fig.add_axes([0.858, 0.031, 0.130, 0.104])
    _plot_err_scatter(
        ax_p, met_score, met_err * 0.6, y_p, ye_p,
        "综合状态评分", "$C_1$ 占总信号比 (%)",
        (0.0, 0.82), [0.0, 0.2, 0.4, 0.6, 0.8], (0, 31), [0, 10, 20, 30],
        "$r = -0.7622$    $P = 0.0055$", stat_pos=(0.50, 0.05), ha="center", ms=3.1,
    )
    ax_p.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    p_label(0.799, 0.147, "p")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
