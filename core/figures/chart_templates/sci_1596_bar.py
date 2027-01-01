import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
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
    """Return (decreased_color, increased_color) respecting theme recolor env vars."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        c_inc = pal[0]
        c_dec = pal[1] if len(pal) > 1 else pal[0]
        return c_dec, c_inc
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(0.20), cmap(0.85)
    return "#8DACD3", "#A00404"


def main():
    c_dec, c_inc = resolve_colors()
    ink = "#111111"
    spine_color = "#222222"

    # (label, visual_length_on_axis, feature_count)
    # Ordered top -> bottom within each group, matching reference geometry.
    decreased_items = [
        ("状态修饰调控", 3.94, 29),
        ("核心聚簇子域", 1.57, 8),
        ("边界端延伸", 1.92, 4),
        ("周期校验节点", 1.92, 7),
        ("运行周期进程", 1.57, 5),
        ("界面通道输运", 1.92, 9),
        ("内向摄取过程", 1.53, 6),
        ("级联腔网转运", 2.37, 5),
        ("内网集成组件", 2.40, 6),
        ("载包析出过程", 1.74, 5),
        ("载包介导传输", 1.74, 16),
    ]

    increased_items = [
        ("结构支撑网络", 1.71, 14),
        ("选择性回收机制", 1.78, 5),
        ("滞留包封单元", 1.36, 5),
        ("外部边界空间", 1.88, 20),
        ("特征位点标记", 1.53, 8),
        ("序列纠错修复", 1.64, 5),
        ("分段重构复合体", 2.89, 6),
        ("核心散斑聚簇", 3.34, 8),
        ("高维构型组织", 2.86, 13),
        ("核心控制中枢", 7.14, 47),
    ]

    n_dec = len(decreased_items)
    n_inc = len(increased_items)
    n_total = n_dec + n_inc

    # Exact figure proportions matching 589x868 (AR = 0.6786)
    fig = plt.figure(figsize=(5.89, 8.68), facecolor="#FFFFFF")

    # Axes geometry mapped from reference pixel coordinates:
    # spine x=0 at fig_x = 0.4643; 1 unit = 28.7 / 589 = 0.04873 fig width
    # bar centers y=20..0 mapped between fig_y=0.7506 and fig_y=0.1700 (pitch=0.02903)
    xlim = (-8.6, 9.4)
    ylim = (-0.90, 20.65)
    unit_w = 28.7 / 589.0
    pitch_h = 25.2 / 868.0
    ax_left = 0.4643 + xlim[0] * unit_w
    ax_width = (xlim[1] - xlim[0]) * unit_w
    ax_bottom = 0.1700 + ylim[0] * pitch_h
    ax_height = (ylim[1] - ylim[0]) * pitch_h

    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    bar_h = 0.93

    # Decreased bars (extending left from x=0)
    for i, (label, val, count) in enumerate(decreased_items):
        y = n_total - 1 - i
        ax.barh(y, -val, height=bar_h, left=0.0, color=c_dec, edgecolor="none", zorder=2)
        # Count number left of bar
        ax.text(
            -val - 0.30,
            y,
            str(count),
            ha="right",
            va="center",
            fontsize=11.6,
            fontweight="bold",
            color=ink,
            zorder=4,
        )
        # Term label right of center line
        ax.text(
            0.32,
            y,
            label,
            ha="left",
            va="center",
            fontsize=11.3,
            color=ink,
            zorder=4,
        )

    # Increased bars (extending right from x=0)
    for j, (label, val, count) in enumerate(increased_items):
        y = n_inc - 1 - j
        ax.barh(y, val, height=bar_h, left=0.0, color=c_inc, edgecolor="none", zorder=2)
        # Term label left of center line
        ax.text(
            -0.32,
            y,
            label,
            ha="right",
            va="center",
            fontsize=11.3,
            color=ink,
            zorder=4,
        )
        # Count number right of bar
        ax.text(
            val + 0.30,
            y,
            str(count),
            ha="left",
            va="center",
            fontsize=11.6,
            fontweight="bold",
            color=ink,
            zorder=4,
        )

    # Central vertical spine (drawn above bars for crisp junction)
    ax.plot([0.0, 0.0], [ylim[0], n_total - 0.48], color=spine_color, lw=1.15, zorder=5, clip_on=False)

    # Custom broken horizontal axis at y_ax = ylim[0] (-0.90)
    y_ax = ylim[0]
    tick_down = 0.48
    cap_up = 0.36
    cap_down = 0.36
    gap_start = 5.00
    gap_end = 5.77
    axis_end = 6.74
    tick_6_x = 5.91

    # Left continuous segment: [-5, 5]
    ax.plot([-5.0, gap_start], [y_ax, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    # Ticks at -5 and 0
    ax.plot([-5.0, -5.0], [y_ax - tick_down, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    ax.plot([0.0, 0.0], [y_ax - tick_down, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    # Axis break vertical caps at 5.00 and 5.77
    ax.plot([gap_start, gap_start], [y_ax - cap_down, y_ax + cap_up], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    ax.plot([gap_end, gap_end], [y_ax - cap_down, y_ax + cap_up], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    # Right segment: [5.77, 6.74]
    ax.plot([gap_end, axis_end], [y_ax, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    # Ticks at 6 and 12
    ax.plot([tick_6_x, tick_6_x], [y_ax - tick_down, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)
    ax.plot([axis_end, axis_end], [y_ax - tick_down, y_ax], color=spine_color, lw=1.0, zorder=5, clip_on=False)

    # Tick labels (uniform STIX rendering so minus sign and digits share baseline)
    label_y = y_ax - tick_down - 0.28
    tick_specs = [
        (-5.0, r"$-5$"),
        (0.0, r"$0$"),
        (5.0, r"$5$"),
        (tick_6_x, r"$6$"),
        (axis_end, r"$12$"),
    ]
    for tx, ttxt in tick_specs:
        ax.text(
            tx,
            label_y,
            ttxt,
            ha="center",
            va="top",
            fontsize=12.8,
            color=ink,
            clip_on=False,
        )

    # X-axis title
    ax.text(
        0.75,
        label_y - 1.32,
        r"$-\log P$值",
        ha="center",
        va="top",
        fontsize=13.5,
        color=ink,
        clip_on=False,
    )

    # Opposing directional arrows above the top bar
    y_arrow = n_total + 0.22
    arrow_kw = dict(arrowstyle="-|>,head_length=6.8,head_width=3.6", lw=2.1, color=ink, mutation_scale=1.0, shrinkA=0, shrinkB=0)
    arr_left = FancyArrowPatch((-0.18, y_arrow), (-3.55, y_arrow), clip_on=False, zorder=5, **arrow_kw)
    arr_right = FancyArrowPatch((0.55, y_arrow), (4.45, y_arrow), clip_on=False, zorder=5, **arrow_kw)
    ax.add_patch(arr_left)
    ax.add_patch(arr_right)

    # Sub-headers: Decreased / Increased (colored matching bars)
    y_sub = n_total + 0.78
    ax.text(
        -1.86,
        y_sub,
        "降低",
        ha="center",
        va="bottom",
        fontsize=13.5,
        color=c_dec,
        fontweight="medium",
        clip_on=False,
    )
    ax.text(
        2.45,
        y_sub,
        "升高",
        ha="center",
        va="bottom",
        fontsize=13.5,
        color=c_inc,
        fontweight="medium",
        clip_on=False,
    )

    # Panel label "d" and two-line main title (tightly matched to reference header block)
    fig.text(0.085, 0.905, "d", fontsize=22, fontweight="bold", color=ink, ha="left", va="center")
    fig.text(0.475, 0.892, "基态非典型响应特征", fontsize=14.2, color=ink, ha="center", va="center")
    fig.text(0.475, 0.856, "干预工况 对比 对照工况", fontsize=13.5, color=ink, ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
