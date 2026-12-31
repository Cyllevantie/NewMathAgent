import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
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


def resolve_colors():
    """Return default reference palette or theme-recolored palette when env overrides are set."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_custom:
        pal = get_palette("auto")
        # Ensure at least 4 colors available
        while len(pal) < 4:
            pal = list(pal) + list(pal)
        a_left = pal[0]
        a_right = pal[1]
        b_inc = pal[1]
        b_dec = pal[0]
        # Strong visual shift for Panel C Venn fills & colorbar
        cmap_c = LinearSegmentedColormap.from_list("custom_c", ["#FFFFFF", pal[1]], N=256)
        strip_bg = "#E2E6EC"
    else:
        a_left = "#3838FC"
        a_right = "#962426"
        b_inc = "#ED585A"
        b_dec = "#6175B4"
        cmap_c = LinearSegmentedColormap.from_list(
            "ref_venn",
            [(0.0, "#FFFFFF"), (0.12, "#FDE8E8"), (0.35, "#F9ABA6"), (0.75, "#EE3739"), (1.0, "#E52023")],
            N=256,
        )
        strip_bg = "#D9D9D9"

    if recolor_cmap:
        cmap_c = plt.get_cmap(recolor_cmap)

    return {
        "a_left": a_left,
        "a_right": a_right,
        "b_inc": b_inc,
        "b_dec": b_dec,
        "cmap_c": cmap_c,
        "strip_bg": strip_bg,
        "leg_a_left": a_left if (recolor_pal or recolor_custom) else "#3952A2",
        "leg_a_right": a_right if (recolor_pal or recolor_custom) else "#8C0001",
    }


def make_figure():
    colors = resolve_colors()

    fig = plt.figure(figsize=(10.0, 12.7), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: 3x4 diverging horizontal bar facets + top-right legend card
    # =========================================================================
    # Each entry: (title, factors_top_to_bottom, left_vals, right_vals, xlim, xticks, xticklabels)
    panel_a_specs = [
        # Row 0
        (
            "定向序列特征谱",
            ["类别", "分区", "负载", "周期"],
            [48, 37, 165, 212],
            [78, 76, 200, 204],
            (-235, 235),
            [-200, -100, 0, 100, 200],
            ["200", "100", "0", "100", "200"],
        ),
        (
            "非定向序列特征谱",
            ["类别", "分区", "负载", "周期"],
            [21, 41, 1, 49],
            [21, 47, 2, 25],
            (-54, 54),
            [-50, -25, 0, 25, 50],
            ["50", "25", "0", "25", "50"],
        ),
        (
            "宽带频谱",
            ["类别", "分区", "负载", "周期"],
            [109, 60, 278, 330],
            [63, 41, 111, 116],
            (-350, 130),
            [-300, -200, -100, 0, 100],
            ["300", "200", "100", "0", "100"],
        ),
        (
            "结构模态",
            ["类别", "分区", "负载", "周期"],
            [44, 36, 25, 23],
            [22, 16, 60, 63],
            (-50, 72),
            [-50, -25, 0, 25, 50],
            ["50", "25", "0", "25", "50"],
        ),
        # Row 1
        (
            "时序响应谱",
            ["分区", "负载", "周期"],
            [305, 4, 142],
            [335, 0, 95],
            (-350, 355),
            [-200, 0, 200],
            ["200", "0", "200"],
        ),
        (
            "谐波模态",
            ["类别", "分区", "负载", "周期"],
            [11, 21, 11, 6],
            [5, 1, 21, 10],
            (-23, 23),
            [-20, -10, 0, 10, 20],
            ["20", "10", "0", "10", "20"],
        ),
        (
            "扰动响应性",
            ["分区"],
            [0],
            [12],
            (-0.3, 12.6),
            [0, 5, 10, 12],
            ["0", "5", "10", "12"],
        ),
        (
            "非定向外环特征谱",
            ["类别", "分区", "负载", "周期"],
            [72, 151, 38, 56],
            [88, 156, 33, 62],
            (-170, 170),
            [-100, 0, 100],
            ["100", "0", "100"],
        ),
        # Row 2
        (
            "调节信号量",
            ["类别", "分区", "负载", "周期"],
            [1, 1, 4, 2],
            [2, 3, 3, 2],
            (-4.4, 3.4),
            [-4, -2, 0, 2],
            ["4", "2", "0", "2"],
        ),
        (
            "复合结构模态",
            ["类别", "分区"],
            [2, 42],
            [8, 23],
            (-45, 26),
            [-40, -20, 0, 20],
            ["40", "20", "0", "20"],
        ),
        (
            "基础频段",
            ["类别", "分区", "负载", "周期"],
            [5, 10, 3, 4],
            [11, 29, 0, 3],
            (-11, 31),
            [-10, 0, 10, 20, 30],
            ["10", "0", "10", "20", "30"],
        ),
        (
            "痕量指标谱",
            ["类别"],
            [1],
            [0],
            (-1.05, 0.05),
            [-1, 0],
            ["1", "0"],
        ),
    ]

    fig.text(0.014, 0.980, "A", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.022, 0.785, "影响因子", fontsize=12.5, rotation=90, ha="center", va="center", color="#111111")
    fig.text(0.422, 0.569, "显著特征数量（BH 校正 $p < 0.2$）", fontsize=12.0, ha="center", va="center", color="#111111")

    a_x0 = 0.076
    a_plot_w = 0.132
    a_col_gap = 0.050
    a_row_tops = [0.957, 0.823, 0.689]
    a_plot_h = 0.084
    a_strip_h = 0.027

    for idx, (title, factors, left_vals, right_vals, xlim, xticks, xticklabels) in enumerate(panel_a_specs):
        r = idx // 4
        c = idx % 4
        px = a_x0 + c * (a_plot_w + a_col_gap)
        py = a_row_tops[r] - a_plot_h

        # Plot axes
        ax = fig.add_axes([px, py, a_plot_w, a_plot_h], facecolor="#FFFFFF")
        n = len(factors)
        y_pos = np.arange(n)[::-1]
        bar_h = 0.80 if n >= 3 else (0.60 if n == 2 else 0.44)

        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#EBEBEB", linewidth=0.7)
        ax.grid(axis="y", color="#F2F2F2", linewidth=0.55)

        left_arr = np.array(left_vals, dtype=float)
        right_arr = np.array(right_vals, dtype=float)
        ax.barh(y_pos, -left_arr, height=bar_h, color=colors["a_left"], edgecolor="none", zorder=3)
        ax.barh(y_pos, right_arr, height=bar_h, color=colors["a_right"], edgecolor="none", zorder=3)

        ax.axvline(0, color="#333333", linewidth=0.45, alpha=0.35, zorder=2)

        ax.set_xlim(xlim)
        if n == 1:
            ax.set_ylim(-0.65, 0.65)
        elif n == 2:
            ax.set_ylim(-0.6, 1.6)
        else:
            ax.set_ylim(-0.62, n - 0.38)

        ax.set_yticks(y_pos)
        ax.set_yticklabels(factors, fontsize=8.0, color="#111111")
        ax.set_xticks(xticks)
        ax.set_xticklabels(xticklabels, fontsize=7.6, color="#111111")
        ax.tick_params(axis="both", length=2.8, width=0.7, pad=2.2, color="#222222")

        for sp in ax.spines.values():
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.8)

        # Strip header box directly above plot
        ax_st = fig.add_axes([px, py + a_plot_h, a_plot_w, a_strip_h], facecolor=colors["strip_bg"])
        ax_st.set_xticks([])
        ax_st.set_yticks([])
        for sp in ax_st.spines.values():
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.8)
        ax_st.text(
            0.5, 0.5, title,
            fontsize=8.0, fontweight="medium", color="#111111",
            ha="center", va="center", transform=ax_st.transAxes,
        )

    # Panel A top-right legend card
    ax_la = fig.add_axes([0.774, 0.800, 0.212, 0.184], facecolor="#FFFFFF")
    ax_la.set_xlim(0, 1)
    ax_la.set_ylim(0, 1)
    ax_la.set_xticks([])
    ax_la.set_yticks([])
    for sp in ax_la.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.85)

    ax_la.text(0.50, 0.915, "指标偏高所属组：", fontsize=9.1, fontweight="bold", ha="center", va="center", color="#111111")
    ax_la.add_patch(Rectangle((0.27, 0.745), 0.24, 0.098, facecolor=colors["leg_a_left"], edgecolor="none"))
    ax_la.add_patch(Rectangle((0.57, 0.745), 0.27, 0.098, facecolor=colors["leg_a_right"], edgecolor="none"))

    # Factor rows in legend card
    leg_rows = [
        (0.648, "类别：", "甲型", "乙型"),
        (0.505, "负载：", "基准", "偏高，\n过载"),
        (0.312, "周期：", "(20-30)", "(30-40),(40-50),\n(50-60), >60"),
        (0.112, "分区：", "G0", "G1，\nG2"),
    ]
    for ry, key, val_l, val_r in leg_rows:
        ax_la.text(0.24, ry, key, fontsize=8.3, fontweight="medium", ha="right", va="center", color="#111111")
        ax_la.text(0.27, ry, val_l, fontsize=8.0, ha="left", va="center", color="#222222", linespacing=1.18)
        ax_la.text(0.57, ry, val_r, fontsize=7.9, ha="left", va="center", color="#222222", linespacing=1.18)

    # =========================================================================
    # PANEL B: 4x3 grouped horizontal bar facets + bottom-right legend
    # =========================================================================
    # Each entry: (title, (g2_inc, g2_dec), (g1_inc, g1_dec), xlim, xticks, xticklabels)
    panel_b_specs = [
        # Row 0
        ("定向序列特征谱", (8, 1), (68, 43), (0, 72), [0, 20, 40, 60], ["0", "20", "40", "60"]),
        ("非定向序列特征谱", (2, 2), (47, 41), (0, 50), [0, 10, 20, 30, 40], ["0", "10", "20", "30", "40"]),
        ("宽带频谱", (0, 0), (45, 66), (0, 70), [0, 20, 40, 60], ["0", "20", "40", "60"]),
        # Row 1
        ("结构模态", (3, 3), (14, 35), (0, 37), [0, 10, 20, 30], ["0", "10", "20", "30"]),
        ("时序响应谱", (4, 2), (345, 319), (0, 362), [0, 100, 200, 300], ["0", "100", "200", "300"]),
        ("扰动响应性", (12, 0), (0, 0), (0, 12.6), [0, 5, 10], ["0.0", "5", "10"]),
        # Row 2
        ("谐波模态", (0, 0), (1, 22), (0, 23.2), [0, 5, 10, 15, 20], ["0", "5", "10", "15", "20"]),
        ("非定向外环特征谱", (45, 20), (113, 133), (0, 140), [0, 50, 100], ["0", "50", "100"]),
        ("调节信号量", (2, 0), (1, 1), (0, 2.1), [0.0, 0.5, 1.0], ["0.0", "0.5", "1.0"]),
        # Row 3
        ("复合结构模态", (0, 4), (25, 43), (0, 45.5), [0, 10, 20, 30, 40], ["0", "10", "20", "30", "40"]),
        ("基础频段", (9, 8), (24, 6), (0, 25.5), [0, 5, 10, 15, 20], ["0", "5", "10", "15", "20"]),
    ]

    fig.text(0.014, 0.548, "B", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.490, 0.544, "各平台与对比组下的特征模式", fontsize=10.8, ha="center", va="center", color="#111111")
    fig.text(0.030, 0.398, "对比组", fontsize=12.5, rotation=90, ha="center", va="center", color="#111111")
    fig.text(0.490, 0.233, "特征数量", fontsize=11.0, ha="center", va="center", color="#111111")

    b_x0 = 0.125
    b_plot_w = 0.236
    b_col_gap = 0.012
    b_row_tops = [0.512, 0.439, 0.366, 0.293]
    b_plot_h = 0.041
    b_strip_h = 0.0185

    for idx, (title, g2_vals, g1_vals, xlim, xticks, xticklabels) in enumerate(panel_b_specs):
        r = idx // 3
        c = idx % 3
        px = b_x0 + c * (b_plot_w + b_col_gap)
        py = b_row_tops[r] - b_plot_h

        ax = fig.add_axes([px, py, b_plot_w, b_plot_h], facecolor="#FFFFFF")
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#ECECEC", linewidth=0.65)
        ax.grid(axis="y", color="#F2F2F2", linewidth=0.55)

        bh = 0.34
        # Top group: G2/G0 at y=1.0; Bottom group: G1/G0 at y=0.0
        # Within each group: inc (coral red) on top, dec (slate blue) on bottom
        g2_inc, g2_dec = g2_vals
        g1_inc, g1_dec = g1_vals

        ax.barh(1.0 + bh * 0.52, g2_inc, height=bh, color=colors["b_inc"], edgecolor="none", zorder=3)
        ax.barh(1.0 - bh * 0.52, g2_dec, height=bh, color=colors["b_dec"], edgecolor="none", zorder=3)
        ax.barh(0.0 + bh * 0.52, g1_inc, height=bh, color=colors["b_inc"], edgecolor="none", zorder=3)
        ax.barh(0.0 - bh * 0.52, g1_dec, height=bh, color=colors["b_dec"], edgecolor="none", zorder=3)

        ax.set_xlim(xlim)
        ax.set_ylim(-0.55, 1.55)
        ax.set_yticks([0.0, 1.0])
        if c == 0:
            ax.set_yticklabels(["G1/G0", "G2/G0"], fontsize=8.4, color="#111111")
            ax.tick_params(axis="y", length=2.8, width=0.7, pad=2.5, color="#222222")
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=0)

        ax.set_xticks(xticks)
        ax.set_xticklabels(xticklabels, fontsize=7.0, color="#111111")
        ax.tick_params(axis="x", length=2.5, width=0.65, pad=1.8, color="#222222")

        for sp in ax.spines.values():
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.75)

        # Strip header
        ax_st = fig.add_axes([px, py + b_plot_h, b_plot_w, b_strip_h], facecolor=colors["strip_bg"])
        ax_st.set_xticks([])
        ax_st.set_yticks([])
        for sp in ax_st.spines.values():
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.75)
        ax_st.text(
            0.5, 0.5, title,
            fontsize=8.0, fontweight="medium", color="#111111",
            ha="center", va="center", transform=ax_st.transAxes,
        )

    # Panel B legend in bottom-right slot (row 3, col 2)
    leg_bx = b_x0 + 2 * (b_plot_w + b_col_gap)
    ax_lb = fig.add_axes([leg_bx - 0.005, 0.258, 0.355, 0.062], facecolor="none")
    ax_lb.set_xlim(0, 1)
    ax_lb.set_ylim(0, 1)
    ax_lb.axis("off")

    ax_lb.text(0.02, 0.72, "G1 与 G2 相对 G0 的变化模式", fontsize=9.2, fontweight="medium", ha="left", va="center", color="#111111")
    ax_lb.add_patch(Rectangle((0.02, 0.17), 0.075, 0.30, facecolor=colors["b_inc"], edgecolor="none"))
    ax_lb.text(0.115, 0.32, "升高 (+)", fontsize=8.4, ha="left", va="center", color="#111111")
    ax_lb.add_patch(Rectangle((0.36, 0.17), 0.075, 0.30, facecolor=colors["b_dec"], edgecolor="none"))
    ax_lb.text(0.455, 0.32, "降低 (-)", fontsize=8.4, ha="left", va="center", color="#111111")

    # =========================================================================
    # PANEL C: 7 overlapping two-circle Venn diagrams + percentage colorbar
    # =========================================================================
    fig.text(0.014, 0.188, "C", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.023, 0.125, "G2/G0", fontsize=10.5, rotation=90, ha="center", va="center", color="#111111")
    fig.text(0.023, 0.056, "G1/G0", fontsize=10.5, rotation=90, ha="center", va="center", color="#111111")

    # Colorbar legend for Panel C (top-right, cleanly below Panel B legend)
    ax_cb = fig.add_axes([0.828, 0.194, 0.145, 0.044], facecolor="none")
    ax_cb.set_xlim(0, 1)
    ax_cb.set_ylim(0, 1)
    ax_cb.axis("off")
    ax_cb.text(0.04, 0.85, "占比", fontsize=8.6, ha="left", va="center", color="#111111")

    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb_img = fig.add_axes([0.834, 0.205, 0.132, 0.019])
    ax_cb_img.imshow(grad, aspect="auto", cmap=colors["cmap_c"], vmin=0, vmax=1)
    ax_cb_img.set_xticks([])
    ax_cb_img.set_yticks([])
    for sp in ax_cb_img.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.85)

    ax_cb.annotate(
        "", xy=(0.96, 0.15), xytext=(0.04, 0.15),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.1, mutation_scale=9),
    )
    ax_cb.text(0.50, -0.02, "递增", fontsize=7.6, ha="center", va="top", color="#111111")

    # (title, top_str, top_pct, mid_str, mid_pct, bot_str, bot_pct, sep)
    venn_specs = [
        ("定向序列\n特征谱", "5\n(4%)", 4.0, "4\n(3%)", 3.0, "107\n(92%)", 92.0, 0.48),
        ("非定向序列\n特征谱", "2\n(2%)", 2.0, "2\n(2%)", 2.0, "86\n(96%)", 96.0, 0.48),
        ("结构模态", "3\n(6%)", 6.0, "3\n(6%)", 6.0, "46\n(88%)", 88.0, 0.48),
        ("时序响应谱", "3\n(<1%)", 0.5, "5\n(1%)", 1.0, "659\n(99%)", 99.0, 0.48),
        ("非定向外环\n特征谱", "44\n(15%)", 15.0, "20\n(7%)", 7.0, "226\n(78%)", 78.0, 0.48),
        ("调节信号量", "1\n(33%)", 33.0, "1\n(33%)", 33.0, "1\n(33%)", 33.0, 0.30),
        ("基础频段", "5\n(16%)", 16.0, "8\n(26%)", 26.0, "18\n(58%)", 58.0, 0.46),
    ]

    v_x0 = 0.044
    v_w = 0.130
    v_gap = 0.0055
    v_y = 0.008
    v_h = 0.158
    cmap_c = colors["cmap_c"]

    for i, (title, t_str, t_pct, m_str, m_pct, b_str, b_pct, sep) in enumerate(venn_specs):
        vx = v_x0 + i * (v_w + v_gap)
        ax_v = fig.add_axes([vx, v_y, v_w, v_h], facecolor="none")
        ax_v.set_xlim(-0.55, 0.55)
        ax_v.set_ylim(-0.76, 0.76)
        ax_v.set_aspect("equal", adjustable="box")
        ax_v.axis("off")

        r = 0.49
        cy_top = sep * 0.5
        cy_bot = -sep * 0.5

        c_top_col = cmap_c(np.clip(t_pct / 100.0, 0.0, 1.0))
        c_mid_col = cmap_c(np.clip(m_pct / 100.0, 0.0, 1.0))
        c_bot_col = cmap_c(np.clip(b_pct / 100.0, 0.0, 1.0))

        # 1. Fill top circle
        patch_top = Circle((0.0, cy_top), r, facecolor=c_top_col, edgecolor="none", zorder=1)
        ax_v.add_patch(patch_top)

        # 2. Fill bottom circle
        patch_bot = Circle((0.0, cy_bot), r, facecolor=c_bot_col, edgecolor="none", zorder=2)
        ax_v.add_patch(patch_bot)

        # 3. Fill intersection lens using clip path
        clip_circle = Circle((0.0, cy_bot), r, transform=ax_v.transData)
        patch_mid = Circle((0.0, cy_top), r, facecolor=c_mid_col, edgecolor="none", zorder=3)
        patch_mid.set_clip_path(clip_circle)
        ax_v.add_patch(patch_mid)

        # 4. Crisp black outlines on top
        ax_v.add_patch(Circle((0.0, cy_top), r, facecolor="none", edgecolor="#000000", linewidth=2.0, zorder=4))
        ax_v.add_patch(Circle((0.0, cy_bot), r, facecolor="none", edgecolor="#000000", linewidth=2.0, zorder=4))

        # 5. White pill label boxes centered in each of the 3 regions
        y_lbl_top = (cy_top + r + (cy_bot + r)) * 0.5
        y_lbl_mid = 0.0
        y_lbl_bot = (cy_bot - r + (cy_top - r)) * 0.5

        box_kw = dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.96)
        ax_v.text(0.0, y_lbl_top, t_str, fontsize=7.2, ha="center", va="center", color="#111111", bbox=box_kw, zorder=5, linespacing=1.15)
        ax_v.text(0.0, y_lbl_mid, m_str, fontsize=7.2, ha="center", va="center", color="#111111", bbox=box_kw, zorder=5, linespacing=1.15)
        ax_v.text(0.0, y_lbl_bot, b_str, fontsize=7.2, ha="center", va="center", color="#111111", bbox=box_kw, zorder=5, linespacing=1.15)

        # Title above Venn circle
        fig.text(
            vx + v_w * 0.5,
            v_y + v_h + 0.002,
            title,
            fontsize=8.6,
            ha="center",
            va="bottom",
            color="#111111",
            linespacing=1.12,
        )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = make_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
