import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
    """Return (series_colors, line_colors, is_themed) matching original or active theme."""
    default_colors = ["#2424C8", "#A71919", "#000000", "#000000"]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        colors = [pal[0], pal[1], pal[2], pal[3]] if len(pal) >= 4 else (pal * 4)[:4]
        return colors, colors, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        colors = [cmap(0.18), cmap(0.45), cmap(0.72), cmap(0.92)]
        return colors, colors, True
    return default_colors, ["#111111", "#111111", "#111111", "#111111"], False


def main():
    (c_s1, c_s2, c_s3, c_s4), (l_s1, l_s2, l_s3, l_s4), _is_themed = resolve_colors()

    # Exact figure proportions matching reference (914 x 493, AR = 1.854)
    fig = plt.figure(figsize=(9.14, 4.93), facecolor="#FFFFFF")

    # Panel positions derived directly from reference spine pixel coordinates
    ax_left = fig.add_axes([0.088, 0.285, 0.212, 0.434])
    ax_right = fig.add_axes([0.456, 0.294, 0.504, 0.442])

    # Subtle shared styling helper (Nature minimal clean spines)
    def style_axes(ax, spine_lw=1.15, tick_len=5.0, tick_w=1.15):
        ax.set_facecolor("#FFFFFF")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(spine_lw)
        ax.spines["bottom"].set_linewidth(spine_lw)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=tick_len,
            width=tick_w,
            color="#1A1A1A",
            labelsize=12.5,
            pad=5,
        )

    # ------------------------------------------------------------------
    # Left Panel: Longitudinal Time-Series Line Plot (样本 4)
    # ------------------------------------------------------------------
    weeks = np.array([4, 8, 12, 16, 19], dtype=float)
    y_lineage_a = np.array([25.2, 28.5, 30.1, 29.7, 28.9], dtype=float)
    y_lineage_b = np.array([1.6, 23.8, 23.1, 32.9, 38.3], dtype=float)
    y_lineage_c = np.array([18.4, 17.1, 26.8, 38.2, 42.8], dtype=float)
    y_baseline = np.array([17.0, 21.6, 25.9, 35.5, 38.3], dtype=float)

    style_axes(ax_left)
    ax_left.set_xlim(0, 20)
    ax_left.set_ylim(0, 50)
    ax_left.set_xticks([0, 4, 8, 12, 16, 20])
    ax_left.set_yticks([0, 10, 20, 30, 40, 50])
    ax_left.set_xlabel("时间\n(部署后周数)", fontsize=13, labelpad=8, color="#111111")

    # Plot lines in exact z-order matching original visual layering (black connecting lines)
    ax_left.plot(
        weeks, y_lineage_a, color=l_s1, linewidth=1.10, marker="o",
        markersize=6.2, markerfacecolor=c_s1, markeredgecolor=c_s1,
        markeredgewidth=0.6, zorder=3, label="谱系 A",
    )
    ax_left.plot(
        weeks, y_lineage_b, color=l_s2, linewidth=1.10, marker="s",
        markersize=6.0, markerfacecolor=c_s2, markeredgecolor=c_s2,
        markeredgewidth=0.6, zorder=4, label="谱系 B",
    )
    ax_left.plot(
        weeks, y_lineage_c, color=l_s3, linewidth=1.10, marker="^",
        markersize=6.4, markerfacecolor=c_s3, markeredgecolor=c_s3,
        markeredgewidth=0.6, zorder=5, label="谱系 C",
    )
    ax_left.plot(
        weeks, y_baseline, color=l_s4, linewidth=1.10, marker="o",
        markersize=6.6, markerfacecolor="#FFFFFF", markeredgecolor=c_s4,
        markeredgewidth=1.45, zorder=6, label="基准量",
    )

    # Panel title positioned above the legend just like the original
    ax_left.text(
        0.50, 1.255, "样本 4",
        transform=ax_left.transAxes,
        ha="center", va="bottom",
        fontsize=13.5, color="#111111",
    )

    # Left legend placed between title and upper data points (no frame)
    leg_left_handles = [
        Line2D([0], [0], color=l_s1, lw=1.05, marker="o", markersize=6.0,
               markerfacecolor=c_s1, markeredgecolor=c_s1, label="谱系 A"),
        Line2D([0], [0], color=l_s2, lw=1.05, marker="s", markersize=5.8,
               markerfacecolor=c_s2, markeredgecolor=c_s2, label="谱系 B"),
        Line2D([0], [0], color=l_s3, lw=1.05, marker="^", markersize=6.2,
               markerfacecolor=c_s3, markeredgecolor=c_s3, label="谱系 C"),
        Line2D([0], [0], color=l_s4, lw=1.05, marker="o", markersize=6.4,
               markerfacecolor="#FFFFFF", markeredgecolor=c_s4, markeredgewidth=1.4, label="基准量"),
    ]
    ax_left.legend(
        handles=leg_left_handles,
        loc="upper left",
        bbox_to_anchor=(-0.03, 1.215),
        frameon=False,
        fontsize=12.5,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.40,
        borderaxespad=0.0,
    )

    # ------------------------------------------------------------------
    # Right Panel: Multi-Module Grouped Scatter Plot (q)
    # ------------------------------------------------------------------
    categories = [
        "A系", "B系", "C系",
        "A系", "B系", "C系", "未标", "先导", "核心",
        "单A", "单B", "双高", "双低",
    ]
    n_cat = len(categories)
    x_base = np.arange(n_cat, dtype=float)

    # Sample values across 13 categories (exact pixel-extracted for S1/S2, matched for S3/S4)
    s1_vals = np.array([68.8, 31.2, 34.0, 59.8, 54.0, 40.6, 41.5, 54.0, 53.5, 45.3, 46.5, 48.1, 51.4])
    s2_vals = np.array([2.5, 4.2, 9.1, 0.7, 1.5, 7.6, 4.0, 0.6, 5.4, 1.1, 0.8, 1.0, 3.6])
    s3_vals = np.array([19.8, 12.0, 24.5, 19.0, 17.2, 20.0, 15.2, 12.8, 15.0, 8.8, 8.9, 11.2, 9.2])
    s4_vals = np.array([31.2, 37.0, 43.3, 23.7, 22.5, 49.5, 45.0, 21.8, 45.3, 60.0, 56.0, 64.0, 55.2])

    offsets = np.array([-0.33, -0.11, 0.11, 0.33])

    style_axes(ax_right)
    ax_right.set_xlim(-0.50, n_cat - 0.50)
    ax_right.set_ylim(0, 80)
    ax_right.set_yticks([0, 20, 40, 60, 80])
    ax_right.set_xticks(x_base)
    ax_right.set_xticklabels(categories, rotation=50, ha="right", rotation_mode="anchor", fontsize=10.5)
    ax_right.tick_params(axis="x", pad=4)
    ax_right.set_ylabel("目标信号占比 (%)", fontsize=13.5, labelpad=8, color="#111111")

    # Scatter 4 sample groups horizontally offset within each category
    ax_right.scatter(
        x_base + offsets[0], s1_vals,
        s=48, color=c_s1, edgecolor=c_s1, linewidths=0.5, zorder=4,
    )
    ax_right.scatter(
        x_base + offsets[1], s2_vals,
        s=48, color=c_s2, edgecolor=c_s2, linewidths=0.5, zorder=4,
    )
    ax_right.scatter(
        x_base + offsets[2], s3_vals,
        s=48, color=c_s3, edgecolor=c_s3, linewidths=0.5, zorder=4,
    )
    ax_right.scatter(
        x_base + offsets[3], s4_vals,
        s=46, facecolors="#FFFFFF", edgecolors=c_s4, linewidths=1.65, zorder=5,
    )

    # Vertical dashed module separators
    for x_sep in (2.5, 8.5):
        ax_right.plot(
            [x_sep, x_sep], [0.0, 81.5],
            linestyle=(0, (3.2, 2.3)), color="#1A1A1A", linewidth=1.35,
            clip_on=False, zorder=2,
        )

    # Module headers centered inside each group
    group_headers = [
        (1.0, "模块一"),
        (5.5, "模块二"),
        (10.5, "模块三"),
    ]
    for gx, gtitle in group_headers:
        ax_right.text(
            gx, 77.5, gtitle,
            ha="center", va="bottom",
            fontsize=13.5, color="#111111",
        )

    # Top 2x2 legend for Sample 1..4 (column-major layout matching original)
    leg_right_handles = [
        Line2D([0], [0], linestyle="none", marker="o", markersize=6.8,
               markerfacecolor=c_s1, markeredgecolor=c_s1, label="样本 1"),
        Line2D([0], [0], linestyle="none", marker="o", markersize=6.8,
               markerfacecolor=c_s2, markeredgecolor=c_s2, label="样本 2"),
        Line2D([0], [0], linestyle="none", marker="o", markersize=6.8,
               markerfacecolor=c_s3, markeredgecolor=c_s3, label="样本 3"),
        Line2D([0], [0], linestyle="none", marker="o", markersize=6.6,
               markerfacecolor="#FFFFFF", markeredgecolor=c_s4, markeredgewidth=1.85, label="样本 4"),
    ]
    ax_right.legend(
        handles=leg_right_handles,
        ncol=2,
        loc="lower center",
        bbox_to_anchor=(0.45, 1.075),
        frameon=False,
        fontsize=13,
        handletextpad=0.35,
        columnspacing=2.1,
        labelspacing=0.65,
        borderaxespad=0.0,
    )

    # Panel label 'q' in Nature bold style at upper left of right panel
    fig.text(
        0.376, 0.848, "q",
        fontsize=21, fontweight="bold", color="#000000",
        ha="left", va="bottom",
    )

    # Subtle outer frame anchor to preserve canvas proportions under tight bbox
    fig.text(0.015, 0.025, " ", fontsize=1, color="#FFFFFF")
    fig.text(0.985, 0.975, " ", fontsize=1, color="#FFFFFF")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
