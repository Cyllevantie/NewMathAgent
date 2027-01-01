# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
import matplotlib.ticker as mticker
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    default_colors = ["#EF3F3D", "#2B2B2E", "#B8B8BA", "#3B92D0"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4]
        return (pal * 4)[:4]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(t)) for t in (0.15, 0.38, 0.62, 0.85)]
    return default_colors


def draw_grouped_bar(ax, labels, data, colors, y_ticks, y_lim, y_label,
                     title, show_xlabel=False, use_comma=True, bar_edge="#1A1A1A",
                     bar_lw=0.75, group_width=0.80):
    n_groups = len(labels)
    n_series = 4
    x = np.arange(n_groups, dtype=float)
    bw = group_width / n_series

    for g_idx in range(n_groups):
        vals = data[g_idx]
        valid = [i for i, v in enumerate(vals) if v is not None and not np.isnan(v)]
        if len(valid) == n_series:
            offsets = (np.arange(n_series) - (n_series - 1) / 2.0) * bw
            for s_idx, off in zip(range(n_series), offsets):
                ax.bar(
                    x[g_idx] + off, vals[s_idx], width=bw,
                    color=colors[s_idx], edgecolor=bar_edge, linewidth=bar_lw,
                    zorder=3, align="center",
                )
        elif len(valid) > 0:
            # Keep compact centered bars matching missing-slot appearance in source
            m = len(valid)
            offsets = (np.arange(m) - (m - 1) / 2.0) * bw
            for s_idx, off in zip(valid, offsets):
                ax.bar(
                    x[g_idx] + off, vals[s_idx], width=bw,
                    color=colors[s_idx], edgecolor=bar_edge, linewidth=bar_lw,
                    zorder=3, align="center",
                )

    ax.set_xlim(-0.58, n_groups - 0.42)
    ax.set_ylim(y_lim[0], y_lim[1])
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=90, fontsize=9.2, color="#111111", va="top", ha="center")
    ax.set_yticks(y_ticks)
    if use_comma:
        ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.tick_params(axis="y", labelsize=9.2, length=3.0, width=0.85, pad=2.5, colors="#111111")
    ax.tick_params(axis="x", length=2.8, width=0.85, pad=2.5, colors="#111111")
    ax.set_ylabel(y_label, fontsize=9.6, color="#111111", labelpad=4.5)
    if show_xlabel:
        ax.set_xlabel("时间节点", fontsize=9.6, color="#111111", labelpad=4.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.set_facecolor("#FFFFFF")

    # Left-aligned bulleted panel title positioned slightly left of y-axis
    ax.text(
        -0.44, 1.08, f"•  {title}",
        transform=ax.transAxes, ha="left", va="bottom",
        fontsize=10.1, color="#111111", fontweight="normal", clip_on=False,
    )


def draw_replicate_panel(ax, colors, title, y_ticks, y_lim, y_label):
    # Replicate sub-bar groups at L-44 and R+1 mirroring source spatial panel
    l44_vals = [
        (0, 17050), (1, 15550), (2, 16350), (3, 16550),
        (0, 16000), (1, 15400), (2, 16700), (3, 17050),
        (0, 16950), (1, 16850), (2, 16850), (3, 16200),
        (0, 17050), (1, 16850), (2, 16850),
    ]
    r01_vals = [
        (1, 18500), (2, 14900), (3, 15800),
        None,
        (1, 14400), (2, 14850), (3, 15500),
        None,
        (1, 17500), (2, 17650), (3, 16200),
        None,
        (2, 15300), (3, 15600),
    ]

    bw = 0.045
    # Cluster 1 centered at x=0.30
    x_start = 0.0
    xs1 = []
    for i, item in enumerate(l44_vals):
        xi = x_start + i * bw
        xs1.append(xi)
        c_idx, val = item
        ax.bar(xi, val, width=bw, color=colors[c_idx], edgecolor="#1A1A1A", linewidth=0.7, zorder=3)
    c1 = np.mean(xs1)

    # Cluster 2 separated by small gap
    x_cur = xs1[-1] + bw * 2.1
    xs2 = []
    for item in r01_vals:
        if item is None:
            x_cur += bw * 0.45
            continue
        c_idx, val = item
        ax.bar(x_cur, val, width=bw, color=colors[c_idx], edgecolor="#1A1A1A", linewidth=0.7, zorder=3)
        xs2.append(x_cur)
        x_cur += bw
    c2 = np.mean(xs2)

    ax.set_xlim(-0.06, xs2[-1] + 0.06)
    ax.set_ylim(y_lim[0], y_lim[1])
    ax.set_xticks([c1, c2])
    ax.set_xticklabels(["L − 44", "R + 1"], rotation=90, fontsize=9.2, color="#111111", va="top", ha="center")
    ax.set_yticks(y_ticks)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.tick_params(axis="y", labelsize=9.2, length=3.0, width=0.85, pad=2.5, colors="#111111")
    ax.tick_params(axis="x", length=2.8, width=0.85, pad=2.5, colors="#111111")
    ax.set_ylabel(y_label, fontsize=9.6, color="#111111", labelpad=4.5)
    ax.set_xlabel("时间节点", fontsize=9.6, color="#111111", labelpad=4.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.set_facecolor("#FFFFFF")

    ax.text(
        -0.44, 1.08, f"•  {title}",
        transform=ax.transAxes, ha="left", va="bottom",
        fontsize=10.1, color="#111111", fontweight="normal", clip_on=False,
    )


def build_figure():
    # Match source aspect ratio 1413 x 1668 (AR = 0.8471)
    fig = plt.figure(figsize=(8.83125, 10.425), facecolor="#FFFFFF")
    colors = resolve_colors()

    # Invisible full-canvas anchor frame so bbox_inches="tight" preserves exact aspect ratio
    frame_anchor = mpatches.Rectangle(
        (0.0, 0.0), 1.0, 1.0,
        fill=False, edgecolor="#FFFFFF", linewidth=0.5,
        transform=fig.transFigure, clip_on=False,
    )
    fig.add_artist(frame_anchor)

    # Column section headers & horizontal divider rules
    headers = [
        (0.012, 0.319, 0.980, "底层特征"),
        (0.365, 0.658, 0.980, "动态响应"),
        (0.710, 0.980, 0.980, "环境扰动"),
        (0.012, 0.319, 0.638, "聚合产出"),
    ]
    for x0, x1, y_line, label in headers:
        fig.text(
            (x0 + x1) / 2.0, y_line + 0.006, label,
            ha="center", va="bottom", fontsize=11.6, color="#111111", fontweight="bold",
        )
        fig.add_artist(mlines.Line2D(
            [x0, x1], [y_line, y_line],
            transform=fig.transFigure, color="#111111", linewidth=1.0,
        ))

    # --- Column 1: 底层特征 & 聚合产出 ---
    # Panel 1: 单节点特征峰检测
    ax1 = fig.add_axes([0.112, 0.822, 0.184, 0.117])
    t6 = ["L − 92", "L − 44", "L − 3", "R + 1", "R + 45", "R + 82"]
    d1 = [
        [123000, 118500, 123500, 129500],
        [132500, 123500, 148500, 139000],
        [121000, 112000, 122000, 133500],
        [108500, 102500, 122500, 104000],
        [70000, 77500, 86000, 102500],
        [145500, 135000, 148000, 155500],
    ]
    draw_grouped_bar(
        ax1, t6, d1, colors,
        y_ticks=[0, 50000, 100000, 150000], y_lim=(0, 162000),
        y_label="检出峰值数", title="单节点特征峰检测", show_xlabel=True,
    )

    # Desensitized bullet notes in Col 1 middle gap
    notes_c1 = [
        "•  全量序列重构",
        "•  游离片段测绘",
        "•  边界长度评估",
        "•  簇群演化监测",
    ]
    for i, note in enumerate(notes_c1):
        fig.text(
            0.025, 0.752 - i * 0.024, note,
            ha="left", va="center", fontsize=9.8, color="#111111",
        )

    # Panel 2: 主干通道指标检测
    ax2 = fig.add_axes([0.112, 0.480, 0.198, 0.123])
    t7 = ["L − 92", "L − 44", "L − 3", "R + 1", "R + 45", "R + 82", "R + 194"]
    d2 = [
        [4250, 4800, 4700, 4900],
        [5400, 5000, 4900, 5150],
        [4150, np.nan, 4750, 4250],
        [4900, 4800, 4350, 5650],
        [np.nan, 4800, np.nan, 6850],
        [4000, 4350, 3950, 4300],
        [5650, 5950, 6000, 6200],
    ]
    draw_grouped_bar(
        ax2, t7, d2, colors,
        y_ticks=[0, 2000, 4000, 6000], y_lim=(0, 7200),
        y_label="检出指标数", title="主干通道指标检测", show_xlabel=False,
    )

    # Panel 3: 载波分量指标检测
    ax3 = fig.add_axes([0.112, 0.275, 0.190, 0.118])
    d3 = [
        [815, 780, 660, 805],
        [660, 650, 710, 710],
        [560, 460, 530, 610],
        [700, 800, np.nan, 700],
        [550, 660, 600, 675],
        [450, 400, 450, 520],
    ]
    draw_grouped_bar(
        ax3, t6, d3, colors,
        y_ticks=[0, 200, 400, 600, 800], y_lim=(0, 860),
        y_label="检出指标数", title="载波分量指标检测", show_xlabel=False,
    )

    # Panel 4: 衍生稳态指标检测
    ax4 = fig.add_axes([0.112, 0.071, 0.190, 0.118])
    d4 = [
        [655, 652, 658, 654],
        [650, 653, 656, 659],
        [651, 648, 654, 656],
        [655, 650, 647, 653],
        [651, 656, 652, 655],
        [649, 645, 658, 650],
    ]
    draw_grouped_bar(
        ax4, t6, d4, colors,
        y_ticks=[0, 200, 400, 600], y_lim=(0, 720),
        y_label="检出状态数", title="衍生稳态指标检测", show_xlabel=True,
    )

    # --- Column 2: 动态响应 ---
    # Panel 5: 全局信号序列响应
    ax5 = fig.add_axes([0.440, 0.823, 0.198, 0.117])
    d5 = [
        [10400, 11200, 12200, 12700],
        [10300, 10800, 12700, 13000],
        [13300, 19200, 19400, 18300],
        [15000, 11300, 12600, 24100],
        [18900, 12200, 8500, 10300],
        [10500, 3100, 9600, 9900],
        [13600, 8200, 11200, 11800],
    ]
    draw_grouped_bar(
        ax5, t7, d5, colors,
        y_ticks=[0, 10000, 20000], y_lim=(0, 26000),
        y_label="检出序列数", title="全局信号序列响应", show_xlabel=False,
    )

    # Panel 6: 序列修饰位点监测
    ax6 = fig.add_axes([0.440, 0.589, 0.198, 0.123])
    d6 = [
        [110, 200, 230, 240],
        [300, 120, 150, 260],
        [150, 350, 850, 1080],
        [550, 220, 210, 2060],
        [780, 220, 40, 60],
        [130, 30, 80, 110],
        [330, 80, 270, 200],
    ]
    draw_grouped_bar(
        ax6, t7, d6, colors,
        y_ticks=[0, 500, 1000, 1500, 2000], y_lim=(0, 2250),
        y_label="检出位点数", title="序列修饰位点监测", show_xlabel=False,
    )

    # Panel 7: 核心节点独立响应
    ax7 = fig.add_axes([0.440, 0.353, 0.198, 0.120])
    d7 = [
        [28100, 27900, 28000, 28100],
        [28800, 28500, 29000, 28900],
        [18200, 19500, 19100, 23600],
        [24100, 25200, 25100, 25300],
        [19700, 20200, 20500, 22600],
        [28500, 28200, 29500, 29400],
    ]
    draw_grouped_bar(
        ax7, t6, d7, colors,
        y_ticks=[0, 10000, 20000, 30000], y_lim=(0, 32000),
        y_label="检出条目数", title="核心节点独立响应", show_xlabel=False,
    )

    # Panel 8: 表层空间分布响应 (replicate sub-bars)
    ax8 = fig.add_axes([0.440, 0.115, 0.198, 0.122])
    draw_replicate_panel(
        ax8, colors, title="表层空间分布响应",
        y_ticks=[0, 5000, 10000, 15000], y_lim=(0, 20000),
        y_label="检出条目数",
    )

    # Bottom note in Col 2
    fig.text(
        0.355, 0.017, "•  边界防御谱系动态评估",
        ha="left", va="center", fontsize=9.8, color="#111111",
    )

    # --- Column 3: 环境扰动 ---
    t8 = ["L − 92", "L − 44", "L − 3", "M2", "M3", "R + 1", "R + 45", "R + 82"]

    # Panel 9: 表面环境采样 A 类因子
    ax9 = fig.add_axes([0.768, 0.822, 0.200, 0.122])
    d9 = [
        [600, 1200, 660, 1300],
        [480, 1210, 770, 1330],
        [640, 690, 590, 750],
        [700, 560, 480, 660],
        [620, 660, 730, 720],
        [420, 710, 1270, 710],
        [610, 1630, 1250, 860],
        [530, 1170, 280, 1120],
    ]
    draw_grouped_bar(
        ax9, t8, d9, colors,
        y_ticks=[0, 500, 1000, 1500], y_lim=(0, 1750),
        y_label="检出类别数", title="表面采样 A 类因子", show_xlabel=False,
    )

    # Panel 10: 表面环境采样 B 类因子
    ax10 = fig.add_axes([0.768, 0.588, 0.200, 0.123])
    d10 = [
        [29, 25, 22, 30],
        [26, 27, 21, 26],
        [24, 33, 27, 25],
        [23, 26, 22, 22],
        [20, 23, 23, 21],
        [25, 27, 25, 23],
        [26, 31, 25, 25],
        [25, 29, 20, 24],
    ]
    draw_grouped_bar(
        ax10, t8, d10, colors,
        y_ticks=[0, 10, 20, 30], y_lim=(0, 36),
        y_label="检出类别数", title="表面采样 B 类因子", show_xlabel=False,
        use_comma=False,
    )

    # Panel 11: 表面环境采样 C 类因子
    ax11 = fig.add_axes([0.768, 0.353, 0.200, 0.122])
    d11 = [
        [3470, 3490, 3480, 3490],
        [3480, 3490, 3485, 3490],
        [3475, 3490, 3380, 3410],
        [3460, 3485, 3470, 3490],
        [3465, 3485, 3470, 3485],
        [3350, 3400, 3485, 3470],
        [3480, 3490, 3480, 3490],
        [3000, 3490, 3160, 3490],
    ]
    draw_grouped_bar(
        ax11, t8, d11, colors,
        y_ticks=[0, 1000, 2000, 3000], y_lim=(0, 3700),
        y_label="检出亚型数", title="表面采样 C 类因子", show_xlabel=False,
    )
    ax11.set_xlabel("时间节点", fontsize=9.6, color="#111111", labelpad=4.5)

    # --- Legend in bottom-right ---
    leg_ax = fig.add_axes([0.715, 0.088, 0.252, 0.160])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")

    leg_ax.text(0.49, 0.87, "单元编号", ha="center", va="center", fontsize=11.4, color="#111111")
    entries = [
        (0.09, 0.50, colors[0], "U01"),
        (0.09, 0.15, colors[1], "U02"),
        (0.54, 0.50, colors[2], "U03"),
        (0.54, 0.15, colors[3], "U04"),
    ]
    for sx, sy, col, lab in entries:
        rect = mpatches.Rectangle(
            (sx, sy), 0.14, 0.22,
            facecolor=col, edgecolor="#1A1A1A", linewidth=1.15,
        )
        leg_ax.add_patch(rect)
        leg_ax.text(sx + 0.18, sy + 0.11, lab, ha="left", va="center", fontsize=10.8, color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
