import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, ConnectionPatch
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import norm

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(color, factor=0.68):
    r, g, b = to_rgb(color)
    return to_hex((r * factor, g * factor, b * factor))


def _lighten(color, blend=0.82):
    r, g, b = to_rgb(color)
    return to_hex((r + (1 - r) * blend, g + (1 - g) * blend, b + (1 - b) * blend))


def _get_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#1F77B4", "#FF7F0E", "#2CA02C", "#9467BD"]
        c_long = pal[0]
        c_long_dark = _darken(pal[0], 0.65)
        c_short = pal[1]
        c_resolved = pal[2]
        c_bar_y1 = _darken(pal[3], 0.85)
        c_shade = _lighten(pal[2], 0.82)
        c_venn = _lighten(pal[3], 0.60)
        c_venn_edge = _darken(pal[3], 0.55)
        if cmap_env:
            cmap_hm = plt.get_cmap(cmap_env)
        else:
            cmap_hm = LinearSegmentedColormap.from_list(
                "custom_hm", ["#FFFFFF", _lighten(c_long, 0.35), c_long_dark]
            )
    else:
        c_long = "#E61E3C"
        c_long_dark = "#8E111D"
        c_short = "#F5961D"
        c_resolved = "#00A9E0"
        c_bar_y1 = "#7E7E7E"
        c_shade = "#D8EFF7"
        c_venn = "#B9BDC1"
        c_venn_edge = "#333333"
        if cmap_env:
            cmap_hm = plt.get_cmap(cmap_env)
        else:
            cmap_hm = LinearSegmentedColormap.from_list(
                "orig_hm", ["#FFFFFF", "#E6838E", "#C42E43", "#6B0F1A"]
            )
    return {
        "recolor": recolor,
        "long": c_long,
        "long_dark": c_long_dark,
        "short": c_short,
        "resolved": c_resolved,
        "grey_light": "#B8B8B8",
        "grey_bar": "#A6A6A6",
        "grey_y1": c_bar_y1,
        "shade": c_shade,
        "venn": c_venn,
        "venn_edge": c_venn_edge,
        "cmap_hm": cmap_hm,
    }


def _clean_spines(ax, left=True, bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.85)
        ax.spines[sp].set_color("#222222")


def _panel_letter(fig, x, y, letter):
    fig.text(x, y, letter, fontsize=15, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_section_header(fig, x0, x1, y_line, text, fontsize=11.0, lw=1.15, linespacing=1.18):
    fig.text(
        0.5 * (x0 + x1), y_line + 0.008, text,
        ha="center", va="bottom", fontsize=fontsize, color="#111111",
        linespacing=linespacing
    )
    line = Line2D([x0, x1], [y_line, y_line], transform=fig.transFigure,
                  color="#111111", linewidth=lw, clip_on=False)
    fig.add_artist(line)


def _draw_panel_A(fig, col):
    ax = fig.add_axes([0.072, 0.728, 0.130, 0.180])
    labels = ["初始\n基线", "Y1\n基线", "Y1\n记忆组"]
    vals = [1.33, 0.79, 1.16]
    errs = [0.09, 0.10, 0.11]
    colors = ["#FFFFFF", col["grey_y1"], col["long_dark"]]

    x = np.arange(3)
    ax.bar(x, vals, width=0.72, color=colors, edgecolor="#111111", linewidth=0.9, zorder=3)
    ax.errorbar(x, vals, yerr=errs, fmt="none", ecolor="#111111", elinewidth=0.85, capsize=4.0, capthick=0.85, zorder=4)

    # Significance brackets
    ax.plot([0, 1], [1.48, 1.48], color="#111111", lw=0.85)
    ax.text(0.5, 1.485, "**", ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.plot([1, 2], [1.36, 1.36], color="#111111", lw=0.85)
    ax.text(1.5, 1.365, "*", ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.plot([0, 2], [1.62, 1.62], color="#111111", lw=0.85)
    ax.text(1.0, 1.64, "ns", ha="center", va="bottom", fontsize=9.5)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax.set_yticklabels(["0.0", "0.5", "1.0", "1.5"], fontsize=8.8)
    ax.set_ylim(0, 1.78)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylabel("速率 K (day$^{-1}$)", fontsize=9.5, labelpad=3)
    ax.set_title("恢复速率", fontsize=10.0, pad=6)
    ax.tick_params(axis="x", length=0, pad=4)
    ax.tick_params(axis="y", length=3, width=0.8)
    _clean_spines(ax)


def _draw_panel_B(fig, col, rng):
    fig.text(0.618, 0.922, "记忆域在邻近关联指标的可达性中起关键作用",
             ha="center", va="bottom", fontsize=9.8, color="#111111")

    specs = [
        ("D30 可达性 (长期)", 112, col["long"],  0.88, -0.78,  0.12, -0.05),
        ("D30 可达性 (短期)", 104, col["short"], 0.85, -0.72,  0.08, -0.10),
        ("Y1 可达性 (长期)",  112, col["long"],  0.80, -0.76, -0.15,  0.12),
        ("Y1 可达性 (短期)",  104, col["short"], 0.42, -0.45, -0.35,  0.42),
    ]

    x0_start = 0.258
    w = 0.176
    gap = 0.008
    y0 = 0.728
    h = 0.168

    for idx, (title, n, c_mem, m_s, n_s, m_e, n_e) in enumerate(specs):
        ax = fig.add_axes([x0_start + idx * (w + gap), y0, w, h])
        xs = np.arange(n)
        t = np.linspace(0, 1, n)

        # Smooth monotonic trend + slight right-tail curve
        trend_mem = m_s + (m_e - m_s) * (t ** 1.15)
        trend_nai = n_s + (n_e - n_s) * (t ** 1.15)

        if idx == 3:
            # Y1 short-term shows wider spread and slight dip/cross on right
            trend_mem = m_s + (m_e - m_s) * (t ** 1.05) + 0.08 * np.sin(t * np.pi * 2)
            trend_nai = n_s + (n_e - n_s) * (t ** 1.05) - 0.08 * np.sin(t * np.pi * 2)

        y_mem = trend_mem + rng.normal(0, 0.14, n)
        y_nai = trend_nai + rng.normal(0, 0.14, n)
        err_mem = rng.uniform(0.18, 0.56, n)
        err_nai = rng.uniform(0.18, 0.56, n)

        # Gentle right tail sharpening matching original
        right_mask = t > 0.85
        err_mem[right_mask] *= 1.15
        err_nai[right_mask] *= 1.15

        # Draw Naive first (background) then Memory
        ax.vlines(xs, y_nai - err_nai, y_nai + err_nai, color=col["grey_light"], lw=0.72, alpha=0.88, zorder=2)
        ax.scatter(xs, y_nai, s=3.0, color=col["grey_light"], linewidths=0, zorder=3)

        ax.vlines(xs, y_mem - err_mem, y_mem + err_mem, color=c_mem, lw=0.72, alpha=0.80, zorder=4)
        ax.scatter(xs, y_mem, s=3.0, color=c_mem, linewidths=0, zorder=5)

        # Subtle zero guide line
        ax.axhline(0, color="#DCDCDC", lw=0.6, zorder=1)

        # Mini top legend
        leg_handles = [
            Line2D([0], [0], color=col["grey_light"], marker="o", markersize=3.5, lw=1.4, label="基线"),
            Line2D([0], [0], color=c_mem, marker="o", markersize=3.5, lw=1.4, label="记忆组"),
        ]
        ax.legend(
            handles=leg_handles, loc="upper center", ncol=2, frameon=False,
            fontsize=7.8, handlelength=1.1, handletextpad=0.35, columnspacing=0.9,
            bbox_to_anchor=(0.5, 1.01)
        )

        ax.set_title(title, fontsize=8.8, pad=4, color="#111111")
        ax.set_xlim(-3, n + 2)
        ax.set_ylim(-2.15, 2.25)
        ax.set_xticks([])
        if idx == 0:
            ax.set_yticks([-2, 0, 2])
            ax.set_yticklabels(["-2", "0", "2"], fontsize=8.6)
            ax.set_ylabel("Z 分数化节点\n可达性指标", fontsize=9.2, labelpad=3)
            ax.tick_params(axis="y", length=3, width=0.8)
        else:
            ax.set_yticks([])

        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.75)
            sp.set_color("#444444")

    fig.text(
        0.618, 0.703, "邻近长期 (n=112) 与短期 (n=104) 记忆域的指标序列",
        ha="center", va="center", fontsize=9.2, color="#111111"
    )


def _draw_panel_C(fig, col):
    fig.text(
        0.325, 0.598, "与二次扰动后 12h 加速的 62 项指标重叠分析",
        ha="center", va="bottom", fontsize=9.6, color="#111111"
    )

    # Left: Memory domains
    ax1 = fig.add_axes([0.074, 0.454, 0.238, 0.122])
    bg_x1 = np.array([0, 1, 2, 3])
    bg_h1 = np.array([0.160, 0.145, 0.055, 0.012])
    ax1.bar(bg_x1, bg_h1, width=0.52, color="#CBCBCB", edgecolor="none", zorder=2)
    ax1.bar([1.0], [0.142], width=0.48, color="#111111", zorder=3)
    ax1.bar([32.0], [0.142], width=0.48, color=col["long_dark"], zorder=4)

    xs_fit = np.linspace(0, 8, 200)
    ys_fit = 0.032 * np.exp(-0.5 * ((xs_fit - 1.2) / 1.1) ** 2)
    ax1.plot(xs_fit, ys_fit, color="#111111", lw=0.85, zorder=3)
    ax1.axvline(3.15, color="#777777", ls="--", lw=0.85, zorder=2)

    # Arrow from expected to observed
    ax1.annotate(
        "", xy=(31.3, 0.116), xytext=(1.5, 0.116),
        arrowprops=dict(arrowstyle="<->", color="#555555", lw=0.85, shrinkA=0, shrinkB=0)
    )
    ax1.text(32.0, 0.144, "***", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color="#111111")
    ax1.text(18.5, 0.048, "32 个域重叠\n($p$ = 0.0002)", ha="center", va="center", fontsize=8.8, color="#111111")

    ax1.set_title("记忆域 (n = 934)", fontsize=9.4, pad=4)
    ax1.set_xlim(-1.5, 35.0)
    ax1.set_ylim(0, 0.175)
    ax1.set_xticks([0, 10, 20, 30])
    ax1.set_yticks([0.0, 0.05, 0.10, 0.15])
    ax1.tick_params(labelsize=8.3, length=2.8, width=0.8)
    ax1.set_ylabel("概率频率", fontsize=9.2, labelpad=3)
    _clean_spines(ax1)

    # Right: Resolved domains
    ax2 = fig.add_axes([0.354, 0.454, 0.238, 0.122])
    bg_x2 = np.array([0, 1, 2, 3])
    bg_h2 = np.array([0.125, 0.162, 0.068, 0.015])
    ax2.bar(bg_x2, bg_h2, width=0.52, color="#CBCBCB", edgecolor="none", zorder=2)
    ax2.bar([1.0], [0.142], width=0.45, color="#111111", zorder=3)
    ax2.bar([2.0], [0.142], width=0.45, color=col["resolved"], zorder=4)

    xs_fit2 = np.linspace(0, 8, 200)
    ys_fit2 = 0.030 * np.exp(-0.5 * ((xs_fit2 - 1.2) / 1.5) ** 2)
    ax2.plot(xs_fit2, ys_fit2, color="#111111", lw=0.85, zorder=3)
    ax2.axvline(3.1, color="#777777", ls="--", lw=0.85, zorder=2)

    ax2.text(5.2, 0.145, "n.s.", ha="left", va="center", fontsize=8.8, color="#111111")
    ax2.text(15.5, 0.048, "2 个域重叠\n($p$ = 0.4097)", ha="center", va="center", fontsize=8.8, color="#111111")

    ax2.set_title("消退域 (n = 934)", fontsize=9.4, pad=4)
    ax2.set_xlim(-1.5, 28.0)
    ax2.set_ylim(0, 0.175)
    ax2.set_xticks([0, 10, 20])
    ax2.set_yticks([0.0, 0.05, 0.10, 0.15])
    ax2.tick_params(labelsize=8.3, length=2.8, width=0.8)
    _clean_spines(ax2)

    fig.text(0.325, 0.425, "重叠域数量", ha="center", va="center", fontsize=9.3, color="#111111")

    # Legend below C
    leg_c = [
        Line2D([0], [0], color=col["long_dark"], lw=1.8, label="观测重叠 (记忆域)"),
        Line2D([0], [0], color=col["resolved"], lw=1.8, label="观测重叠 (消退域)"),
        Line2D([0], [0], color="#111111", lw=1.4, label="期望随机重叠 (不变域)"),
        Line2D([0], [0], color="#111111", lw=1.2, ls="--", label="显著性阈值 ($\\alpha$ = 0.05)"),
    ]
    fig.legend(
        handles=leg_c, loc="lower center", bbox_to_anchor=(0.325, 0.368),
        ncol=2, frameon=False, fontsize=8.3, handlelength=1.4,
        handletextpad=0.5, columnspacing=1.5, labelspacing=0.4
    )


def _draw_panel_D(fig, col):
    ax = fig.add_axes([0.655, 0.376, 0.330, 0.246])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.50, 0.96, "二次扰动下记忆组加速指标\n(D30 记忆组 > D30 基线)",
        ha="center", va="top", fontsize=9.0, color="#111111", linespacing=1.2
    )

    # Venn circles (visual proportions similar to original)
    c1 = Circle((0.355, 0.565), 0.145, facecolor=col["venn"], edgecolor=col["venn_edge"],
                linewidth=0.9, alpha=0.72, zorder=2)
    c2 = Circle((0.575, 0.565), 0.245, facecolor=col["venn"], edgecolor=col["venn_edge"],
                linewidth=0.9, alpha=0.72, zorder=2)
    ax.add_patch(c1)
    ax.add_patch(c2)
    # Redraw crisp edges on top
    ax.add_patch(Circle((0.355, 0.565), 0.145, facecolor="none", edgecolor=col["venn_edge"], lw=0.9, zorder=3))
    ax.add_patch(Circle((0.575, 0.565), 0.245, facecolor="none", edgecolor=col["venn_edge"], lw=0.9, zorder=3))

    ax.text(0.275, 0.565, "20", ha="center", va="center", fontsize=9.5, color="#111111", zorder=4)
    ax.text(0.415, 0.565, "42", ha="center", va="center", fontsize=9.5, color="#111111", zorder=4)
    ax.text(0.625, 0.565, "317", ha="center", va="center", fontsize=9.5, color="#111111", zorder=4)

    ax.text(0.185, 0.565, "12h\n扰动", ha="right", va="center", fontsize=8.8, color="#111111")
    ax.text(0.840, 0.565, "6h\n刺激", ha="left", va="center", fontsize=8.8, color="#111111")

    # Fork lines from overlap down to two boxes
    ax.plot([0.415, 0.415], [0.430, 0.340], color="#111111", lw=0.85, zorder=4)
    ax.plot([0.415, 0.245], [0.340, 0.268], color="#111111", lw=0.85, zorder=4)
    ax.plot([0.415, 0.725], [0.340, 0.268], color="#111111", lw=0.85, zorder=4)

    # Left bordered box (Long-term)
    b_left = Rectangle((0.025, 0.025), 0.455, 0.238, facecolor="#FFFFFF", edgecolor="#333333", lw=0.8, zorder=3)
    ax.add_patch(b_left)
    ax.text(0.188, 0.215, "邻近", ha="right", va="center", fontsize=8.5, color="#111111", zorder=4)
    ax.text(0.252, 0.215, "长期", ha="center", va="center", fontsize=8.5, fontweight="bold", color=col["long"], zorder=4)
    ax.text(0.316, 0.215, "记忆域", ha="left", va="center", fontsize=8.5, color="#111111", zorder=4)
    ax.text(0.252, 0.098, "M1, M2, M3,\nM4, M5", ha="center", va="center", fontsize=8.4, color="#222222",
            linespacing=1.28, style="italic", zorder=4)

    # Right bordered box (Short-term)
    b_right = Rectangle((0.520, 0.025), 0.455, 0.238, facecolor="#FFFFFF", edgecolor="#333333", lw=0.8, zorder=3)
    ax.add_patch(b_right)
    ax.text(0.683, 0.215, "邻近", ha="right", va="center", fontsize=8.5, color="#111111", zorder=4)
    ax.text(0.747, 0.215, "短期", ha="center", va="center", fontsize=8.5, fontweight="bold", color=col["short"], zorder=4)
    ax.text(0.811, 0.215, "记忆域", ha="left", va="center", fontsize=8.5, color="#111111", zorder=4)
    ax.text(0.747, 0.098, "S1, S2, S3", ha="center", va="center", fontsize=8.4, color="#222222",
            style="italic", zorder=4)


def _draw_broken_marks(ax, y_break=0.72, dy=0.018):
    """Draw neat double diagonal break marks '=' on left spine."""
    trans = ax.get_yaxis_transform()
    ax.plot([-0.035, 0.035], [y_break - dy, y_break - dy], transform=trans,
            color="#FFFFFF", lw=3.8, clip_on=False, zorder=10)
    for off in (-dy, dy):
        ax.plot([-0.032, 0.032], [y_break + off, y_break + off], transform=trans,
                color="#222222", lw=0.85, clip_on=False, zorder=11)


def _plot_bar_group(ax, n_metrics, naive_bars, mem_bars, naive_pts, mem_pts, c_mem,
                    shade_indices=(), broken_ticks=None, max_val=1.0):
    if shade_indices:
        for idx in shade_indices:
            ax.axvspan(idx - 0.44, idx + 0.44, color=shade_indices[idx], zorder=0, lw=0)

    x = np.arange(n_metrics)
    bw = 0.31
    off = 0.18
    ax.bar(x - off, naive_bars, width=bw, color="#A8A8A8", edgecolor="#222222", lw=0.7, zorder=2)
    ax.bar(x + off, mem_bars, width=bw, color=c_mem, edgecolor="#222222", lw=0.7, zorder=2)

    for i in range(n_metrics):
        np_y = naive_pts[i]
        mp_y = mem_pts[i]
        # Slight horizontal jitter only if overlapping vertically
        dx_n = [-0.045, 0.045] if abs(np_y[0] - np_y[1]) < 0.075 * max_val else [0.0, 0.0]
        dx_m = [-0.045, 0.045] if abs(mp_y[0] - mp_y[1]) < 0.075 * max_val else [0.0, 0.0]
        ax.scatter([i - off + dx_n[0], i - off + dx_n[1]], np_y, s=22,
                   facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.75, zorder=5)
        ax.scatter([i + off + dx_m[0], i + off + dx_m[1]], mp_y, s=22,
                   facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.75, zorder=5)

    ax.set_xlim(-0.55, n_metrics - 0.45)
    ax.set_ylim(0, max_val)
    if broken_ticks is not None:
        yt_pos, yt_lab = broken_ticks
        ax.set_yticks(yt_pos)
        ax.set_yticklabels(yt_lab, fontsize=8.0)
        _draw_broken_marks(ax, y_break=0.72, dy=0.016)
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", length=2.6, width=0.75, pad=2)
    _clean_spines(ax)


def _draw_panel_E(fig, col):
    fig.text(
        0.275, 0.292, "6h 刺激后邻近长/短期记忆域的\n加速指标响应水平",
        ha="center", va="bottom", fontsize=9.1, color="#111111", linespacing=1.18
    )

    row_labels = ["D30", "Y1", "Y2"]
    y_bottoms = [0.214, 0.140, 0.066]
    h_row = 0.066

    shade_map = {0: col["shade"], 1: col["shade"], 4: col["shade"]}

    # Normalized heights [0..1] for broken-axis panels (0..0.72 lower, 0.77..1.0 upper)
    left_data = [
        # D30
        ([0.02, 0.06, 0.03, 0.87, 0.03], [0.88, 0.48, 0.56, 0.86, 0.79],
         [(0.02, 0.02), (0.05, 0.06), (0.03, 0.03), (0.84, 0.90), (0.03, 0.03)],
         [(0.38, 0.89), (0.14, 0.58), (0.28, 0.68), (0.83, 0.90), (0.40, 0.83)]),
        # Y1
        ([0.05, 0.10, 0.13, 0.88, 0.14], [0.42, 0.16, 0.16, 0.86, 0.76],
         [(0.04, 0.06), (0.06, 0.14), (0.08, 0.17), (0.85, 0.92), (0.08, 0.20)],
         [(0.30, 0.54), (0.09, 0.22), (0.08, 0.24), (0.83, 0.92), (0.65, 0.86)]),
        # Y2
        ([0.13, 0.16, 0.10, 0.88, 0.35], [0.50, 0.78, 0.09, 0.87, 0.82],
         [(0.09, 0.18), (0.10, 0.22), (0.07, 0.14), (0.85, 0.92), (0.20, 0.50)],
         [(0.40, 0.60), (0.66, 0.86), (0.05, 0.14), (0.83, 0.92), (0.72, 0.88)]),
    ]

    # Right panels: D30 broken (0, 20, 100); Y1 & Y2 linear (0..11)
    right_data = [
        # D30 (normalized 0..1)
        ([0.04, 0.03, 0.02], [0.33, 0.84, 0.14],
         [(0.04, 0.04), (0.03, 0.03), (0.02, 0.02)],
         [(0.22, 0.42), (0.76, 0.90), (0.05, 0.24)],
         ([0.0, 0.54, 0.92], ["0", "20", "100"]), 1.0),
        # Y1 (linear 0..11)
        ([4.4, 0.8, 0.2], [5.5, 0.4, 0.2],
         [(3.8, 5.1), (0.3, 1.5), (0.2, 0.2)],
         [(4.6, 6.4), (0.2, 0.6), (0.2, 0.2)],
         None, 11.2),
        # Y2 (linear 0..11)
        ([9.3, 6.9, 0.2], [5.9, 1.0, 0.2],
         [(9.2, 9.5), (6.0, 7.8), (0.2, 0.2)],
         [(5.3, 6.5), (0.4, 1.6), (0.2, 0.2)],
         None, 11.2),
    ]

    for r in range(3):
        yb = y_bottoms[r]
        fig.text(0.035, yb + h_row * 0.5, row_labels[r], ha="center", va="center",
                 fontsize=9.2, color="#111111")

        # Left subpanel (Long-term, 5 metrics)
        ax_l = fig.add_axes([0.104, yb, 0.222, h_row])
        nb, mb, npts, mpts = left_data[r]
        _plot_bar_group(
            ax_l, 5, nb, mb, npts, mpts, col["long"],
            shade_indices=shade_map,
            broken_ticks=([0.0, 0.54, 0.92], ["0", "20", "400"]),
            max_val=1.0
        )
        if r == 2:
            ax_l.set_xticks(np.arange(5))
            ax_l.set_xticklabels(["M1", "M2", "M3", "M4", "M5"], fontsize=8.3, style="italic")
            ax_l.tick_params(axis="x", length=0, pad=3)
        else:
            ax_l.set_xticks([])

        # Right subpanel (Short-term, 3 metrics)
        ax_r = fig.add_axes([0.366, yb, 0.130, h_row])
        nb, mb, npts, mpts, bticks, mv = right_data[r]
        _plot_bar_group(
            ax_r, 3, nb, mb, npts, mpts, col["short"],
            shade_indices={},
            broken_ticks=bticks,
            max_val=mv
        )
        if bticks is None:
            ax_r.set_yticks([0, 5, 10])
            ax_r.set_yticklabels(["0", "5", "10"], fontsize=8.0)
        if r == 2:
            ax_r.set_xticks(np.arange(3))
            ax_r.set_xticklabels(["S1", "S2", "S3"], fontsize=8.3, style="italic")
            ax_r.tick_params(axis="x", length=0, pad=3)
        else:
            ax_r.set_xticks([])

    fig.text(0.062, 0.173, "指标响应丰度 (标准化)", ha="center", va="center",
             rotation=90, fontsize=9.1, color="#111111")

    # Custom legend below E (matching split red/orange swatch)
    ax_leg = fig.add_axes([0.115, 0.015, 0.37, 0.025])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    ax_leg.add_patch(Rectangle((0.06, 0.22), 0.055, 0.56, facecolor="#B2B2B2", edgecolor="#222222", lw=0.75))
    ax_leg.text(0.13, 0.50, "基线 + 6h 刺激", va="center", ha="left", fontsize=8.4, color="#111111")

    ax_leg.add_patch(Rectangle((0.50, 0.22), 0.032, 0.56, facecolor=col["long"], edgecolor="#222222", lw=0.75))
    ax_leg.add_patch(Rectangle((0.532, 0.22), 0.032, 0.56, facecolor=col["short"], edgecolor="#222222", lw=0.75))
    ax_leg.text(0.58, 0.50, "记忆组 + 6h 刺激", va="center", ha="left", fontsize=8.4, color="#111111")


def _make_gsea_curve(ranks, peak_idx, peak_val, rng, dip_end=0.0):
    """Synthesize a crisp step-like GSEA running enrichment score curve matching reference shape."""
    n = len(ranks)
    t = np.linspace(0, 1, n)
    if peak_val >= 0:
        hit_prob = np.exp(-ranks / (n * 0.20))
        hit_prob = hit_prob / hit_prob.sum()
        hits = rng.choice(n, size=44, replace=False, p=hit_prob)
        p_pos = peak_idx / n
        # Sharp early rise, gentle linear-ish taper to dip_end
        base = np.where(
            t <= p_pos,
            np.maximum(0.0, np.sin((t / max(p_pos, 1e-4)) * (np.pi / 2.0))) ** 0.75,
            np.maximum(0.0, 1.0 - (t - p_pos) / max(1.0 - p_pos, 1e-4)) ** 1.15
        )
        curve = base * peak_val + dip_end * (t ** 1.5)
        jitter = rng.normal(0, 0.012 * abs(peak_val), n)
        # Small positive steps at hits
        step = np.zeros(n)
        step[hits] = 0.032 * abs(peak_val)
        step = np.convolve(step, np.ones(3) / 3.0, mode="same")
        curve = curve + np.cumsum(jitter) * 0.18 + step
        curve[0] = 0.0
        curve = curve / (np.max(curve) + 1e-6) * peak_val
    else:
        hit_prob = np.exp(-(n - ranks) / (n * 0.30))
        hit_prob = hit_prob / hit_prob.sum()
        hits = rng.choice(n, size=44, replace=False, p=hit_prob)
        base = -(t ** 0.85) * (1.0 - 0.18 * np.maximum(0.0, t - 0.82) / 0.18)
        curve = base * abs(peak_val)
        jitter = rng.normal(0, 0.015 * abs(peak_val), n)
        curve = curve + np.cumsum(jitter) * 0.15
        curve[0] = 0.0
        curve[-1] = 0.0
        # Ensure minimum reaches peak_val smoothly
        mn = np.min(curve)
        if mn < -1e-6:
            curve = curve / abs(mn) * abs(peak_val)
    return curve, np.sort(hits)


def _draw_panel_F(fig, col, rng):
    fig.text(0.678, 0.296, "6h 刺激后记忆指标富集分析", ha="center", va="bottom",
             fontsize=9.1, color="#111111")

    n_pts = 400
    ranks = np.arange(n_pts)
    x_rank = np.linspace(0, 13800, n_pts)

    specs = [
        # (label, ylim, yticks, peak_long, peak_short, dip_s, nes_l, p_l, nes_s, p_s, pos_l, pos_s)
        ("D30", (-0.08, 0.74), [0.0, 0.2, 0.4, 0.6], 0.65, 0.50, -0.02,
         "NES = 2.07\npadj = 9.6e-4", "NES = 1.94\npadj = 1.7e-4", (0.98, 0.96), (0.08, 0.28)),
        ("Y1", (-0.12, 0.68), [0.0, 0.2, 0.4, 0.6], 0.59, 0.42, -0.08,
         "NES = 2.14\npadj = 3.2e-6", "NES = 1.55\npadj = 1.6e-2", (0.98, 0.96), (0.08, 0.30)),
        ("Y2", (-0.50, 0.36), [-0.4, -0.2, 0.0, 0.2], 0.27, -0.39, 0.0,
         "NES = 1.36\npadj = 9.4e-2", "NES = -1.52\npadj = 7.4e-2", (0.98, 0.96), (0.06, 0.32)),
    ]

    y_bottoms = [0.214, 0.140, 0.066]
    h_curve = 0.050
    h_rug = 0.016

    for r, (lab, ylim, yticks, pl, ps, dip_s, txt_l, txt_s, pos_l, pos_s) in enumerate(specs):
        yb = y_bottoms[r]
        fig.text(0.525, yb + (h_curve + h_rug) * 0.5, lab, ha="center", va="center",
                 fontsize=9.2, color="#111111")

        # Rug barcode axes (bottom strip)
        ax_r = fig.add_axes([0.576, yb, 0.205, h_rug])
        ax_c = fig.add_axes([0.576, yb + h_rug, 0.205, h_curve])

        c_l, h_l = _make_gsea_curve(ranks, 55, pl, rng, dip_end=-0.02)
        c_s, h_s = _make_gsea_curve(ranks, 65, ps, rng, dip_end=dip_s)

        # Make D30/Y1 curves smooth step-like
        ax_c.axhline(0, color="#888888", lw=0.6, ls="--", zorder=1)
        ax_c.plot(x_rank, c_l, color=col["long"], lw=1.25, zorder=3)
        ax_c.plot(x_rank, c_s, color=col["short"], lw=1.25, zorder=2)

        ax_c.text(pos_l[0], pos_l[1], txt_l, transform=ax_c.transAxes, ha="right", va="top",
                  fontsize=7.2, color=col["long"], linespacing=1.14,
                  bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.78))
        ax_c.text(pos_s[0], pos_s[1], txt_s, transform=ax_c.transAxes, ha="left", va="center",
                  fontsize=7.2, color=col["short"], linespacing=1.14,
                  bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.78))

        ax_c.set_xlim(0, 13800)
        ax_c.set_ylim(ylim)
        ax_c.set_yticks(yticks)
        ax_c.set_yticklabels([f"{y:g}" for y in yticks], fontsize=7.6)
        ax_c.set_xticks([])
        ax_c.tick_params(axis="y", length=2.4, width=0.75, pad=2)
        _clean_spines(ax_c, left=True, bottom=False)

        # Rug ticks: upper half red (long-term), lower half orange (short-term)
        ax_r.vlines(x_rank[h_l], 0.52, 0.96, color=col["long"], lw=0.65, alpha=0.88)
        ax_r.vlines(x_rank[h_s], 0.04, 0.48, color=col["short"], lw=0.65, alpha=0.88)
        ax_r.set_xlim(0, 13800)
        ax_r.set_ylim(0, 1)
        ax_r.set_yticks([])
        if r == 2:
            ax_r.set_xticks([3000, 6000, 9000, 12000])
            ax_r.set_xticklabels(["3000", "6000", "9000", "12000"], fontsize=7.6)
            ax_r.tick_params(axis="x", length=2.6, width=0.75, pad=2)
        else:
            ax_r.set_xticks([])
        _clean_spines(ax_r, left=False, bottom=True)

    fig.text(
        0.678, 0.025, "指标排序位置\n(记忆组 + 6h 刺激 > 基线 + 6h 刺激)",
        ha="center", va="center", fontsize=8.3, color="#111111", linespacing=1.22
    )


def _make_heatmap(n_rows, n_cols, strength, rng):
    x = np.linspace(-2, 2, n_cols)
    # Row intensities sorted descending
    row_amp = np.sort(rng.gamma(shape=1.4, scale=0.45, size=n_rows))[::-1]
    row_amp = row_amp / (row_amp.max() + 1e-6) * strength
    widths = rng.uniform(0.11, 0.22, size=n_rows)
    center = rng.normal(0.0, 0.04, size=n_rows)
    mat = np.zeros((n_rows, n_cols))
    for i in range(n_rows):
        prof = row_amp[i] * np.exp(-0.5 * ((x - center[i]) / widths[i]) ** 2)
        noise = rng.exponential(0.04, size=n_cols) * (0.4 + 0.6 * strength)
        mat[i] = prof + noise
    return np.clip(mat, 0, 1.0)


def _draw_panel_G(fig, col, rng):
    fig.text(0.903, 0.300, "关键因子 (+6h 刺激)", ha="center", va="bottom",
             fontsize=9.2, color="#111111")

    x_cols = [0.838, 0.910]
    w_col = 0.066
    col_titles = ["Y1 基线", "Y1 记忆组"]

    # Y layout: top profile, middle long-term hm, bottom short-term hm (generous gap above colorbar)
    y_prof, h_prof = 0.224, 0.056
    y_hm_l, h_hm_l = 0.151, 0.069
    y_hm_s, h_hm_s = 0.079, 0.068

    x_prof = np.linspace(-2, 2, 100)

    # Colored vertical sidebar indicators for Long-term and Short-term
    ax_sb = fig.add_axes([0.824, y_hm_s, 0.010, h_hm_l + h_hm_s + 0.004])
    ax_sb.set_xlim(0, 1)
    ax_sb.set_ylim(0, 1)
    ax_sb.axis("off")
    ax_sb.add_patch(Rectangle((0, 0.505), 1, 0.495, facecolor=col["long"], edgecolor="none"))
    ax_sb.add_patch(Rectangle((0, 0.0), 1, 0.485, facecolor=col["short"], edgecolor="none"))
    fig.text(0.816, y_hm_l + h_hm_l * 0.5, "长期", ha="center", va="center",
             rotation=90, fontsize=8.0, color="#111111")
    fig.text(0.816, y_hm_s + h_hm_s * 0.5, "短期", ha="center", va="center",
             rotation=90, fontsize=8.0, color="#111111")

    for i in range(2):
        # 1. Profile plot
        ax_p = fig.add_axes([x_cols[i], y_prof, w_col, h_prof])
        peak_l = 460 if i == 0 else 820
        peak_s = 280 if i == 0 else 470
        y_l = peak_l * np.exp(-0.5 * (x_prof / 0.20) ** 2) + rng.normal(22, 10, len(x_prof))
        y_s = peak_s * np.exp(-0.5 * (x_prof / 0.24) ** 2) + rng.normal(20, 9, len(x_prof))
        y_l = np.clip(y_l, 0, 920)
        y_s = np.clip(y_s, 0, 920)

        ax_p.plot(x_prof, y_l, color=col["long"], lw=1.05, zorder=3)
        ax_p.plot(x_prof, y_s, color=col["short"], lw=1.05, zorder=2)
        ax_p.set_xlim(-2, 2)
        ax_p.set_ylim(0, 960)
        ax_p.set_xticks([])
        ax_p.set_title(col_titles[i], fontsize=8.0, pad=3, color="#111111")
        if i == 0:
            ax_p.set_yticks([0, 400, 800])
            ax_p.set_yticklabels(["0", "400", "800"], fontsize=7.6)
            ax_p.tick_params(axis="y", length=2.4, width=0.75, pad=2)
        else:
            ax_p.set_yticks([])
        for sp in ax_p.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.7)
            sp.set_color("#333333")

        # 2. Long-term heatmap
        ax_hl = fig.add_axes([x_cols[i], y_hm_l, w_col, h_hm_l])
        mat_l = _make_heatmap(95, 70, 0.78 if i == 0 else 1.00, rng)
        ax_hl.imshow(mat_l, aspect="auto", cmap=col["cmap_hm"], vmin=0.05, vmax=0.76,
                     interpolation="nearest", extent=[-2, 2, 0, 1])
        ax_hl.set_xticks([])
        ax_hl.set_yticks([])
        for sp in ax_hl.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.7)
            sp.set_color("#333333")

        # 3. Short-term heatmap
        ax_hs = fig.add_axes([x_cols[i], y_hm_s, w_col, h_hm_s])
        mat_s = _make_heatmap(90, 70, 0.62 if i == 0 else 0.92, rng)
        ax_hs.imshow(mat_s, aspect="auto", cmap=col["cmap_hm"], vmin=0.05, vmax=0.76,
                     interpolation="nearest", extent=[-2, 2, 0, 1])
        ax_hs.set_xticks([0])
        ax_hs.set_xticklabels(["$\\pm$2kb"], fontsize=7.6)
        ax_hs.tick_params(axis="x", length=0, pad=2.5)
        ax_hs.set_yticks([])
        for sp in ax_hs.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.7)
            sp.set_color("#333333")

    # Colorbar at bottom (well separated from ±2kb labels)
    cax = fig.add_axes([0.838, 0.020, 0.138, 0.011])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=col["cmap_hm"], extent=[0, 1200, 0, 1])
    cax.set_yticks([])
    cax.set_xticks([0, 600, 1200])
    cax.set_xticklabels(["0", "600", "1200"], fontsize=7.5)
    cax.tick_params(axis="x", length=2.0, width=0.65, pad=1.5)
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.6)
        sp.set_color("#444444")
    fig.text(0.907, 0.036, "信号富集强度 (RPKM)", ha="center", va="bottom",
             fontsize=7.6, color="#111111", style="italic")


def main():
    rng = np.random.default_rng(20260411)
    col = _get_colors()

    fig = plt.figure(figsize=(10.5, 10.87), facecolor="#FFFFFF")

    # White anchor corners to lock exact aspect ratio under bbox_inches='tight'
    fig.text(0.004, 0.004, " ", fontsize=1)
    fig.text(0.996, 0.996, " ", fontsize=1)

    # Top Section Banner (A & B)
    _draw_section_header(fig, 0.020, 0.985, 0.958,
                         "持久状态记忆支撑跨周期恢复能力提升（持续至少一年）",
                         fontsize=11.4, lw=1.2)
    _panel_letter(fig, 0.018, 0.950, "A")
    _panel_letter(fig, 0.228, 0.950, "B")

    _draw_panel_A(fig, col)
    _draw_panel_B(fig, col, rng)

    # Middle Section Banners (C & D)
    _draw_section_header(fig, 0.020, 0.625, 0.624,
                         "记忆域而非消退域与二次扰动下的\n加速响应高度关联",
                         fontsize=10.3, lw=1.1, linespacing=1.18)
    _draw_section_header(fig, 0.665, 0.985, 0.624,
                         "绝大多数恢复加速记忆指标\n同样在二次刺激下重现",
                         fontsize=10.3, lw=1.1, linespacing=1.18)
    _panel_letter(fig, 0.018, 0.616, "C")
    _panel_letter(fig, 0.652, 0.616, "D")

    _draw_panel_C(fig, col)
    _draw_panel_D(fig, col)

    # Bottom Section Banner (E, F, G)
    _draw_section_header(fig, 0.020, 0.985, 0.332,
                         "长期状态记忆域赋予系统对二次扰动的长周期敏感性",
                         fontsize=11.2, lw=1.15)
    _panel_letter(fig, 0.018, 0.324, "E")
    _panel_letter(fig, 0.506, 0.324, "F")
    _panel_letter(fig, 0.790, 0.324, "G")

    _draw_panel_E(fig, col)
    _draw_panel_F(fig, col, rng)
    _draw_panel_G(fig, col, rng)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
