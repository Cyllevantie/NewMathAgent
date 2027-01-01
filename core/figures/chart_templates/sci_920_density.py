# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _resolve_rating_colors():
    """Return 5 discrete rating colors A..E honoring recolor env vars."""
    default_colors = ["#52B563", "#A4CF64", "#F5D147", "#E66A5E", "#B62524"]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_name or custom_raw:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[:5]
        if len(pal) > 0:
            return [pal[i % len(pal)] for i in range(5)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 5)]
    return default_colors


def _draw_segmented_bar(ax, y, xmin, xmax, bounds, colors, height=0.58):
    """Draw a horizontal bar split by rating boundaries."""
    # bounds is strictly increasing numeric thresholds: [b0, b1, b2, b3, b4, b5]
    lo = min(xmin, xmax)
    hi = max(xmin, xmax)
    for i in range(5):
        seg_lo = max(lo, bounds[i])
        seg_hi = min(hi, bounds[i + 1])
        if seg_hi > seg_lo:
            ax.add_patch(
                mpatches.Rectangle(
                    (seg_lo, y - height / 2.0),
                    seg_hi - seg_lo,
                    height,
                    facecolor=colors[i],
                    edgecolor="none",
                    linewidth=0.0,
                    zorder=2,
                )
            )


def main():
    colors = _resolve_rating_colors()
    # Left panel: reversed axis (100 -> 0); higher score = better (grade A)
    # Using ascending internal bounds [0, 32, 48, 64, 70, 105] mapped to colors E->A
    left_bounds_asc = [-10.0, 32.0, 48.0, 64.0, 70.0, 110.0]
    left_colors_asc = list(reversed(colors))  # [E, D, C, B, A]

    # Right panel: log10 axis; lower value = better (grade A)
    # Ascending bounds mapped to colors A->E
    right_bounds_asc = [0.05, 1.6, 3.2, 6.5, 10.0, 600.0]
    right_colors_asc = colors  # [A, B, C, D, E]

    # Desensitized multi-category data:
    # (group_label, [(entity_name, n, (L_min, L_max, L_mean, L_sem), (R_min, R_max, R_mean, R_sem)), ...])
    # Note: for Left panel, L_min is the better (higher) score and L_max is the worse (lower) score.
    groups = [
        (
            "加工模块\n与组件",
            [
                ("供应商 A", 30, (97, 63, 79.5, 2.5), (0.52, 4.8, 2.5, 0.25)),
                ("供应商 B", 12, (83, 50, 65.5, 4.8), (1.55, 2.25, 1.85, 0.12)),
                ("供应商 C", 210, (99, 28, 72.5, 1.3), (0.22, 52.0, 3.5, 0.45)),
                ("供应商 D", 232, (99, 42, 73.5, 1.1), (0.53, 62.0, 4.9, 0.55)),
            ],
        ),
        (
            "调控剂\n与辅料",
            [
                ("供应商 B", 57, (83, 32, 67.0, 1.5), (1.15, 12.2, 3.25, 0.35)),
                ("供应商 E", 1, (59, 56.5, 57.8, 0.0), (1.15, 1.45, 1.28, 0.0)),
                ("供应商 D", 316, (97, 17, 61.5, 1.2), (0.57, 125.0, 4.0, 0.45)),
                ("供应商 F", 208, (83, 44, 69.0, 0.6), (0.88, 41.0, 4.9, 0.40)),
                ("供应商 G", 131, (85, 24, 54.5, 1.2), (0.72, 13.5, 2.25, 0.25)),
                ("供应商 C", 281, (87, 16, 59.5, 1.0), (0.40, 78.0, 4.4, 0.45)),
            ],
        ),
        (
            "基础耗材\n与基材",
            [
                ("供应商 D", 166, (95, 54, 73.5, 0.9), (0.95, 52.0, 6.7, 0.65)),
                ("供应商 C", 154, (89, 32, 73.0, 0.8), (0.78, 32.0, 6.9, 0.55)),
                ("供应商 G", 51, (67, 29, 46.0, 1.5), (2.60, 13.8, 4.7, 0.45)),
                ("供应商 F", 165, (77, 56, 71.0, 0.6), (6.00, 17.5, 11.8, 0.70)),
            ],
        ),
        (
            "预制集成\n单元",
            [
                ("供应商 F", 7, (73, 66, 71.0, 1.2), (2.50, 16.0, 7.9, 1.50)),
                ("供应商 B", 1, (55, 52.5, 53.8, 0.0), (1.05, 1.32, 1.18, 0.0)),
                ("供应商 A", 51, (79, 40, 64.0, 1.4), (1.32, 54.0, 10.6, 1.10)),
                ("供应商 D", 485, (85, 30, 68.0, 0.8), (0.92, 220.0, 17.0, 1.60)),
                ("供应商 C", 577, (95, 22, 66.0, 0.7), (0.68, 178.0, 12.6, 1.10)),
                ("供应商 E", 8, (45, 38, 41.5, 1.2), (41.0, 56.0, 47.5, 4.50)),
            ],
        ),
        (
            "轻载辅助\n单元",
            [
                ("供应商 H", 50, (77, 34, 55.0, 1.9), (1.90, 11.2, 3.4, 0.35)),
                ("供应商 D", 208, (93, 23, 60.0, 1.1), (0.82, 215.0, 9.8, 1.20)),
                ("供应商 C", 244, (87, 10, 61.0, 1.0), (1.02, 71.0, 11.2, 0.90)),
                ("供应商 G", 57, (87, 30, 58.0, 1.7), (2.35, 46.0, 11.5, 1.40)),
                ("供应商 E", 33, (53, 12, 42.5, 2.3), (2.70, 11.5, 6.0, 0.70)),
            ],
        ),
        (
            "混合配方\n与涂层",
            [
                ("供应商 H", 6, (47, 36, 42.5, 2.2), (4.10, 7.6, 5.4, 0.40)),
                ("供应商 C", 264, (91, 12, 46.0, 1.1), (1.45, 22.0, 6.7, 0.45)),
                ("供应商 D", 173, (87, 20, 41.0, 1.2), (0.82, 19.5, 6.6, 0.50)),
                ("供应商 B", 69, (63, 14, 33.0, 2.3), (2.40, 17.5, 7.6, 0.60)),
            ],
        ),
        (
            "紧凑型\n功能包",
            [
                ("供应商 B", 55, (81, 30, 51.0, 1.7), (3.30, 13.8, 7.3, 0.55)),
                ("供应商 E", 105, (81, 6, 46.0, 2.1), (2.25, 27.0, 7.1, 0.60)),
                ("供应商 D", 86, (91, 16, 61.5, 2.7), (1.85, 40.0, 8.3, 0.80)),
                ("供应商 H", 20, (75, 20, 43.0, 4.4), (2.10, 18.5, 7.0, 0.90)),
                ("供应商 C", 138, (89, 12, 45.5, 2.0), (1.58, 16.8, 8.5, 0.60)),
                ("供应商 F", 9, (35, 22, 28.0, 2.8), (6.00, 13.8, 8.9, 1.20)),
            ],
        ),
        (
            "低温稳态\n模块",
            [
                ("供应商 D", 50, (77, 24, 48.5, 2.0), (1.32, 15.2, 5.9, 0.50)),
                ("供应商 C", 80, (89, 31, 50.0, 1.8), (1.52, 14.5, 6.4, 0.50)),
                ("供应商 B", 42, (71, 24, 42.5, 1.6), (2.80, 19.2, 9.6, 1.00)),
                ("供应商 A", 32, (63, 24, 46.0, 2.1), (2.20, 215.0, 11.8, 5.00)),
                ("供应商 F", 9, (61, 26, 35.0, 3.3), (7.50, 13.8, 10.6, 1.30)),
            ],
        ),
        (
            "高密度\n封装件",
            [
                ("供应商 C", 135, (75, -2, 34.0, 1.3), (3.20, 48.0, 14.2, 1.20)),
                ("供应商 D", 114, (85, 12, 34.0, 1.7), (1.00, 64.0, 15.8, 1.80)),
                ("供应商 E", 429, (71, 12, 31.0, 0.7), (3.80, 46.0, 15.8, 0.70)),
                ("供应商 F", 300, (51, 16, 30.0, 0.8), (4.70, 33.0, 16.0, 1.00)),
            ],
        ),
    ]

    # Build vertical coordinates (top to bottom)
    y_cursor = 0.0
    row_positions = []
    row_labels = []
    group_spans = []  # (label, y_top, y_bot)
    all_rows = []
    gap_between_groups = 1.65

    for g_idx, (g_label, items) in enumerate(groups):
        if g_idx > 0:
            y_cursor += gap_between_groups
        y_top = y_cursor
        for name, n, l_vals, r_vals in items:
            row_positions.append(y_cursor)
            row_labels.append(f"{name} ($n$ = {n})")
            all_rows.append((y_cursor, l_vals, r_vals))
            y_cursor += 1.0
        y_bot = y_cursor - 1.0
        group_spans.append((g_label, y_top, y_bot))

    y_max = y_cursor - 1.0

    # Match source aspect ratio 2162 x 2521 = 0.8576
    fig = plt.figure(figsize=(8.6, 10.03), facecolor="#FFFFFF")

    # Main data axes positioned manually for pixel-precise balance
    ax_left = fig.add_axes([0.30, 0.02, 0.328, 0.785])
    ax_right = fig.add_axes([0.66, 0.02, 0.320, 0.785])

    # Top schematic axis
    ax_schem = fig.add_axes([0.158, 0.876, 0.422, 0.095])
    ax_schem.set_xlim(-0.34, 1.34)
    ax_schem.set_ylim(-0.72, 1.32)
    ax_schem.axis("off")

    # Schematic bar bands
    s_edges = [0.0, 0.06, 0.16, 0.455, 0.75, 1.0]
    for i in range(5):
        ax_schem.add_patch(
            mpatches.Rectangle(
                (s_edges[i], 0.0),
                s_edges[i + 1] - s_edges[i],
                0.58,
                facecolor=colors[i],
                edgecolor="none",
            )
        )
    # Example mean ± s.e.m dot inside band D
    s_mean = 0.535
    s_sem = 0.022
    ax_schem.errorbar(
        s_mean, 0.29, xerr=s_sem, fmt="o", color="#000000",
        markersize=5.2, elinewidth=1.5, capsize=3.5, capthick=1.3, zorder=5
    )
    # Top vertical arrow pointing to mean dot
    ax_schem.annotate(
        "", xy=(s_mean, 0.62), xytext=(s_mean, 0.94),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.2, mutation_scale=10)
    )
    ax_schem.text(
        s_mean, 0.98, "组合内方案\n均值评分 ± 标准误",
        ha="center", va="bottom", fontsize=8.2, color="#111111", linespacing=1.22
    )
    # Left horizontal arrow
    ax_schem.annotate(
        "", xy=(-0.005, 0.29), xytext=(-0.08, 0.29),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.2, mutation_scale=10)
    )
    ax_schem.text(
        -0.095, 0.29, "组合中最优\n(高可持续)方案",
        ha="right", va="center", fontsize=8.0, color="#111111", linespacing=1.25
    )
    # Right horizontal arrow
    ax_schem.annotate(
        "", xy=(1.005, 0.29), xytext=(1.08, 0.29),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.2, mutation_scale=10)
    )
    ax_schem.text(
        1.095, 0.29, "组合中最差\n(低可持续)方案",
        ha="left", va="center", fontsize=8.0, color="#111111", linespacing=1.25
    )
    # Bottom bracket showing range
    br_y = -0.18
    br_h = 0.14
    ax_schem.plot([0.0, 0.0, 1.0, 1.0], [br_y + br_h, br_y, br_y, br_y + br_h], color="#000000", lw=1.1)
    ax_schem.text(
        0.5, br_y - 0.12, "单一主体方案组合的评分范围",
        ha="center", va="top", fontsize=8.2, color="#111111"
    )

    # Top-right legend axis
    ax_leg = fig.add_axes([0.745, 0.878, 0.24, 0.105])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.text(
        0.02, 0.99, "颜色对应系统综合\n性能与环境分级标准",
        ha="left", va="top", fontsize=8.0, color="#111111", linespacing=1.22
    )
    leg_labels = [
        "A. 最优性能（高可持续）",
        "B. 优良性能（较可持续）",
        "C. 中等水平",
        "D. 较差性能（低可持续）",
        "E. 最差性能（极低可持续）",
    ]
    y_leg_start = 0.54
    y_leg_step = 0.125
    for idx, (col, lbl) in enumerate(zip(colors, leg_labels)):
        yy = y_leg_start - idx * y_leg_step
        ax_leg.add_patch(
            mpatches.Rectangle((0.02, yy - 0.042), 0.048, 0.088, facecolor=col, edgecolor="none")
        )
        ax_leg.text(0.088, yy + 0.002, lbl, ha="left", va="center", fontsize=7.6, color="#111111")

    # Render data bars and errorbars on both panels
    bar_h = 0.56
    for y, l_vals, r_vals in all_rows:
        l_hi, l_lo, l_mean, l_sem = l_vals
        _draw_segmented_bar(ax_left, y, l_lo, l_hi, left_bounds_asc, left_colors_asc, height=bar_h)
        if l_sem > 0:
            ax_left.errorbar(
                l_mean, y, xerr=l_sem, fmt="o", color="#000000",
                markersize=3.4, elinewidth=1.15, capsize=1.9, capthick=0.95, zorder=5
            )
        else:
            ax_left.plot(l_mean, y, marker="o", color="#000000", markersize=3.4, linestyle="none", zorder=5)

        r_lo, r_hi, r_mean, r_sem = r_vals
        _draw_segmented_bar(ax_right, y, r_lo, r_hi, right_bounds_asc, right_colors_asc, height=bar_h)
        if r_sem > 0:
            xerr_lo = max(0.0, min(r_sem, r_mean - max(0.08, r_lo * 0.95)))
            xerr_hi = r_sem
            ax_right.errorbar(
                r_mean, y, xerr=[[xerr_lo], [xerr_hi]], fmt="o", color="#000000",
                markersize=3.4, elinewidth=1.15, capsize=1.9, capthick=0.95, zorder=5
            )
        else:
            ax_right.plot(r_mean, y, marker="o", color="#000000", markersize=3.4, linestyle="none", zorder=5)

    # Configure left axis
    ax_left.set_xlim(105.0, -5.0)
    ax_left.set_ylim(y_max + 1.8, -1.6)
    ax_left.set_xticks([100, 75, 50, 25, 0])
    ax_left.set_xticklabels(["100", "75", "50", "25", "0"], fontsize=8.0, color="#111111")
    ax_left.xaxis.tick_top()
    ax_left.tick_params(axis="x", which="both", top=True, bottom=False, direction="out", length=3.5, width=0.7, pad=3.5)
    ax_left.set_yticks(row_positions)
    ax_left.set_yticklabels(row_labels, fontsize=7.6, color="#111111")
    ax_left.tick_params(axis="y", which="both", left=True, right=False, direction="out", length=3.5, width=0.7, pad=4.0)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["bottom"].set_visible(False)
    ax_left.spines["left"].set_linewidth(0.75)
    ax_left.spines["left"].set_color("#222222")
    ax_left.spines["top"].set_linewidth(0.75)
    ax_left.spines["top"].set_color("#222222")
    ax_left.set_title("综合性能评分\n（每百单位基准）", fontsize=8.8, color="#111111", pad=22, linespacing=1.22)

    # Configure right axis
    ax_right.set_xscale("log")
    ax_right.set_xlim(0.20, 480.0)
    ax_right.set_ylim(y_max + 1.8, -1.6)
    ax_right.set_xticks([1.0, 10.0, 100.0])
    ax_right.set_xticklabels(["1.0", "10", "100"], fontsize=8.0, color="#111111")
    ax_right.xaxis.tick_top()
    ax_right.tick_params(axis="x", which="major", top=True, bottom=False, direction="out", length=3.5, width=0.7, pad=3.5)
    ax_right.tick_params(axis="x", which="minor", top=False, bottom=False)
    ax_right.set_yticks(row_positions)
    ax_right.set_yticklabels([])
    ax_right.tick_params(axis="y", which="both", left=True, right=False, direction="out", length=3.5, width=0.7)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["bottom"].set_visible(False)
    ax_right.spines["left"].set_linewidth(0.75)
    ax_right.spines["left"].set_color("#222222")
    ax_right.spines["top"].set_linewidth(0.75)
    ax_right.spines["top"].set_color("#222222")
    ax_right.set_title("综合环境负荷评分\n（占日限额%，每百单位基准）", fontsize=8.8, color="#111111", pad=22, linespacing=1.22)

    # Draw vertical group brackets and labels on the far left of ax_left
    trans_group = ax_left.get_yaxis_transform()
    br_x = -0.535
    br_tick = 0.022
    for g_label, y_top, y_bot in group_spans:
        yt = y_top - 0.38
        yb = y_bot + 0.38
        ym = 0.5 * (y_top + y_bot)
        ax_left.plot(
            [br_x + br_tick, br_x, br_x, br_x + br_tick],
            [yt, yt, yb, yb],
            transform=trans_group,
            color="#222222",
            lw=0.85,
            clip_on=False,
        )
        ax_left.text(
            br_x - 0.022,
            ym,
            g_label,
            transform=trans_group,
            ha="right",
            va="center",
            rotation=90,
            fontsize=8.0,
            color="#111111",
            linespacing=1.18,
            clip_on=False,
        )

    # Tiny invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
