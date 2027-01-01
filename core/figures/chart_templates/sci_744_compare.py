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


def _resolve_colors():
    """Return exact reference palette by default, or theme-swapped colors when requested."""
    ref_lineage = [
        "#F51132",  # 核心通道 (vibrant crimson red)
        "#3274B3",  # 支撑外层 (steel blue)
        "#6BA52D",  # 响应簇群 (olive lime green)
        "#914A9B",  # 调控节点 (muted purple)
        "#00D1D8",  # 基质网络 (bright cyan)
        "#F580B5",  # 混合噪点 (soft rose pink)
        "#FF8300",  # 主驱单元 (vibrant orange)
        "#B09100",  # 传导链路 (mustard olive)
    ]
    ref_bar_grey = "#9A9A9A"
    ref_meta_on = "#545454"
    ref_line_a = "#782E1E"
    ref_line_b = "#627382"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        lineage = [pal[i % len(pal)] for i in range(8)]
        return lineage, pal[0], pal[1 % len(pal)], pal[0], pal[1 % len(pal)]
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        xs = np.linspace(0.08, 0.92, 8)
        lineage = [matplotlib.colors.to_hex(cmap(x)) for x in xs]
        return lineage, lineage[1], lineage[5], lineage[0], lineage[6]

    return ref_lineage, ref_bar_grey, ref_meta_on, ref_line_a, ref_line_b


def build_data():
    """Structured multi-cohort counts, stacked fractions, and binary metadata flags."""
    # Lineage order (bottom -> top in stacked bar, top -> bottom in legend)
    lineage_labels = [
        "核心通道",
        "支撑外层",
        "响应簇群",
        "调控节点",
        "基质网络",
        "混合噪点",
        "主驱单元",
        "传导链路",
    ]

    meta_labels = ["聚类分析", "差异分析", "丰度分析", "序列分析"]

    groups = [
        {
            "sub_label": "平台A\n干预前",
            "samples": [
                "A_264_1", "A_048", "A_319", "A_171", "A_317", "A_153",
                "A_217", "A_232", "A_197", "A_164", "A_258", "A_199",
            ],
            "counts": [4900, 4100, 3550, 3250, 2500, 1800, 1380, 920, 680, 520, 440, 410],
            "fracs": np.array([
                [0.17, 0.08, 0.13, 0.24, 0.18, 0.19, 0.01, 0.00],
                [0.49, 0.20, 0.02, 0.05, 0.22, 0.01, 0.01, 0.00],
                [0.23, 0.20, 0.04, 0.17, 0.17, 0.18, 0.01, 0.00],
                [0.57, 0.13, 0.15, 0.05, 0.08, 0.02, 0.00, 0.00],
                [0.39, 0.09, 0.27, 0.09, 0.14, 0.01, 0.01, 0.00],
                [0.73, 0.13, 0.04, 0.02, 0.06, 0.01, 0.01, 0.00],
                [0.31, 0.15, 0.05, 0.11, 0.11, 0.26, 0.01, 0.00],
                [0.80, 0.02, 0.02, 0.03, 0.11, 0.01, 0.01, 0.00],
                [0.42, 0.20, 0.03, 0.02, 0.32, 0.01, 0.00, 0.00],
                [0.42, 0.15, 0.19, 0.04, 0.19, 0.01, 0.00, 0.00],
                [0.01, 0.01, 0.39, 0.56, 0.01, 0.01, 0.01, 0.00],
                [0.45, 0.15, 0.13, 0.24, 0.01, 0.01, 0.01, 0.00],
            ]),
            "meta": np.ones((4, 12), dtype=int),
        },
        {
            "sub_label": "平台A\n干预后",
            "samples": ["A_177", "A_264_2", "A_237", "A_175"],
            "counts": [3000, 2250, 260, 150],
            "fracs": np.array([
                [0.42, 0.22, 0.06, 0.08, 0.20, 0.01, 0.01, 0.00],
                [0.16, 0.01, 0.69, 0.07, 0.05, 0.01, 0.01, 0.00],
                [0.58, 0.31, 0.01, 0.01, 0.08, 0.01, 0.00, 0.00],
                [0.28, 0.01, 0.41, 0.21, 0.08, 0.01, 0.00, 0.00],
            ]),
            "meta": np.array([
                [1, 1, 1, 1],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [1, 1, 0, 1],
            ], dtype=int),
        },
        {
            "sub_label": "平台A\n基准态",
            "samples": ["A_182_1", "A_333", "A_182_2"],
            "counts": [2450, 1100, 1020],
            "fracs": np.array([
                [0.39, 0.09, 0.02, 0.05, 0.43, 0.01, 0.01, 0.00],
                [0.60, 0.17, 0.09, 0.07, 0.03, 0.01, 0.03, 0.00],
                [0.38, 0.04, 0.11, 0.25, 0.19, 0.01, 0.02, 0.00],
            ]),
            "meta": np.array([
                [1, 1, 1],
                [1, 1, 1],
                [1, 1, 1],
                [0, 1, 1],
            ], dtype=int),
        },
        {
            "sub_label": "平台B\n筛选态",
            "samples": ["B_011", "B_006", "B_007"],
            "counts": [15500, 12800, 6300],
            "fracs": np.array([
                [0.51, 0.22, 0.08, 0.09, 0.01, 0.08, 0.01, 0.00],
                [0.57, 0.18, 0.06, 0.06, 0.02, 0.10, 0.01, 0.00],
                [0.25, 0.11, 0.22, 0.25, 0.02, 0.14, 0.01, 0.00],
            ]),
            "meta": np.array([
                [1, 1, 1],
                [1, 1, 1],
                [0, 0, 0],
                [0, 0, 0],
            ], dtype=int),
        },
        {
            "sub_label": "平台B\n基准态",
            "samples": ["B_006", "B_011", "B_007", "B_005", "B_003", "B_004"],
            "counts": [11800, 3850, 3050, 760, 660, 580],
            "fracs": np.array([
                [0.81, 0.14, 0.02, 0.01, 0.01, 0.01, 0.00, 0.00],
                [0.71, 0.25, 0.02, 0.01, 0.01, 0.00, 0.00, 0.00],
                [0.65, 0.23, 0.04, 0.03, 0.02, 0.01, 0.01, 0.01],
                [0.57, 0.35, 0.03, 0.03, 0.01, 0.01, 0.00, 0.00],
                [0.55, 0.37, 0.01, 0.05, 0.01, 0.01, 0.00, 0.00],
                [0.43, 0.26, 0.02, 0.01, 0.01, 0.01, 0.25, 0.01],
            ]),
            "meta": np.array([
                [1, 1, 1, 1, 1, 1],
                [1, 1, 1, 1, 1, 1],
                [1, 1, 1, 1, 1, 1],
                [0, 0, 0, 0, 0, 0],
            ], dtype=int),
        },
    ]

    # Normalize fractions exactly to 1.0
    for g in groups:
        row_sums = g["fracs"].sum(axis=1, keepdims=True)
        g["fracs"] = g["fracs"] / row_sums

    return lineage_labels, meta_labels, groups


def render(out_png: Path):
    lineage_labels, meta_labels, groups = build_data()
    lineage_colors, bar_grey, meta_on, line_a, line_b = _resolve_colors()

    fig = plt.figure(figsize=(10.07, 6.09), facecolor="#FFFFFF")

    # Full-canvas invisible background axes for annotations and aspect locking
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg.set_xlim(0.0, 1.0)
    bg.set_ylim(0.0, 1.0)
    bg.set_xticks([])
    bg.set_yticks([])
    # Corner anchors lock bbox_inches="tight" strictly to exact 10.07 x 6.09 AR
    bg.scatter([0.001, 0.999], [0.001, 0.999], s=1, color="#FFFFFF", linewidths=0, zorder=0)

    # Panel letter
    bg.text(0.042, 0.905, "b", fontsize=22, fontweight="bold", color="#000000",
            va="center", ha="left", family="DejaVu Sans")

    # Horizontal layout coordinates for 5 cohort groups
    x_start = 0.146
    x_end = 0.780
    gap = 0.0085
    counts_per_group = [len(g["samples"]) for g in groups]
    # Use small internal padding per axes so outer bars match reference tightly
    pad_units = 0.22
    total_units = sum(n + 2 * pad_units for n in counts_per_group)
    avail_w = (x_end - x_start) - gap * (len(groups) - 1)
    unit_w = avail_w / total_units

    # Vertical row bounds (generous gap between Row 1 and Row 2 so "1" ticks never touch)
    y_top_bot, y_top_h = 0.768, 0.142
    y_mid_bot, y_mid_h = 0.580, 0.156
    y_met_bot, y_met_h = 0.400, 0.168

    group_spans = []
    cur_x = x_start

    for g_idx, g in enumerate(groups):
        n = len(g["samples"])
        gw = (n + 2 * pad_units) * unit_w
        group_spans.append((cur_x, cur_x + gw))
        xs = np.arange(n)
        xlim = (-0.5 - pad_units, n - 0.5 + pad_units)

        # ---- Row 1: Log-scale count bars ----
        ax_top = fig.add_axes([cur_x, y_top_bot, gw, y_top_h], facecolor="#FFFFFF")
        ax_top.bar(xs, g["counts"], width=0.73, color=bar_grey, edgecolor="#000000",
                   linewidth=0.75, zorder=2)
        ax_top.set_yscale("log")
        ax_top.set_ylim(1.0, 28000.0)
        ax_top.set_xlim(*xlim)
        ax_top.set_xticks([])
        for sp in ax_top.spines.values():
            sp.set_visible(True)
            sp.set_color("#000000")
            sp.set_linewidth(0.95)
        if g_idx == 0:
            ax_top.set_yticks([1, 10, 100, 1000, 10000])
            ax_top.set_yticklabels(["1", "10", "100", "1,000", "10,000"],
                                   fontsize=9.5, color="#000000")
            ax_top.tick_params(axis="y", length=3.0, width=0.85, pad=3.0, color="#000000")
            ax_top.tick_params(axis="y", which="minor", length=0)
        else:
            ax_top.set_yticks([])
            ax_top.tick_params(axis="y", which="both", length=0)

        # ---- Row 2: 100% stacked fraction bars ----
        ax_mid = fig.add_axes([cur_x, y_mid_bot, gw, y_mid_h], facecolor="#FFFFFF")
        bottom = np.zeros(n, dtype=float)
        for c_idx in range(len(lineage_labels)):
            vals = g["fracs"][:, c_idx]
            ax_mid.bar(xs, vals, width=0.73, bottom=bottom,
                       color=lineage_colors[c_idx], edgecolor="#000000",
                       linewidth=0.65, zorder=2)
            bottom = bottom + vals
        ax_mid.set_ylim(0.0, 1.0)
        ax_mid.set_xlim(*xlim)
        ax_mid.set_xticks([])
        for sp in ax_mid.spines.values():
            sp.set_visible(True)
            sp.set_color("#000000")
            sp.set_linewidth(0.95)
        if g_idx == 0:
            ax_mid.set_yticks([0.0, 0.5, 1.0])
            ax_mid.set_yticklabels(["0", "0.5", "1"], fontsize=10.5, color="#000000")
            ax_mid.tick_params(axis="y", length=3.0, width=0.85, pad=3.0, color="#000000")
        else:
            ax_mid.set_yticks([])
            ax_mid.tick_params(axis="y", length=0)

        # ---- Row 3: Binary metadata tile grid ----
        ax_met = fig.add_axes([cur_x, y_met_bot, gw, y_met_h], facecolor="#FFFFFF")
        # Draw crisp tiles filling the full axes height across n columns
        ax_met.set_xlim(-0.5, n - 0.5)
        ax_met.set_ylim(0.0, 4.0)
        meta = g["meta"]
        for r_idx in range(4):
            y_row = 3 - r_idx  # top row is r_idx=0
            for c_idx in range(n):
                val = meta[r_idx, c_idx]
                fc = meta_on if val == 1 else "#FFFFFF"
                rect = mpatches.Rectangle(
                    (c_idx - 0.5, y_row), 1.0, 1.0,
                    facecolor=fc, edgecolor="#000000", linewidth=0.85, zorder=2
                )
                ax_met.add_patch(rect)
        ax_met.set_yticks([])
        ax_met.set_xticks(xs)
        ax_met.set_xticklabels(g["samples"], rotation=90, fontsize=10.5,
                               color="#000000", ha="center", va="top")
        ax_met.tick_params(axis="x", length=0, pad=5.0)
        for sp in ax_met.spines.values():
            sp.set_visible(True)
            sp.set_color("#000000")
            sp.set_linewidth(0.95)

        cur_x += gw + gap

    # ---- Right-side row labels ----
    x_rlabel = x_end + 0.011
    bg.text(x_rlabel, y_top_bot + y_top_h * 0.5, "观测数量",
            fontsize=13.0, color="#000000", va="center", ha="left")
    bg.text(x_rlabel, y_mid_bot + y_mid_h * 0.5, "组分占比",
            fontsize=13.0, color="#000000", va="center", ha="left")

    for r_idx, lbl in enumerate(meta_labels):
        y_center = y_met_bot + y_met_h * ((3 - r_idx + 0.5) / 4.0)
        bg.text(x_rlabel, y_center, lbl,
                fontsize=11.0, color="#000000", va="center", ha="left")

    # ---- Two-level bottom grouping brackets & labels ----
    y_l1 = 0.270
    y_l2 = 0.200
    # Level 1: G0+G1 (异常工况组), G2+G3+G4 (基准对照组)
    x_a0, x_a1 = group_spans[0][0], group_spans[1][1]
    x_b0, x_b1 = group_spans[2][0], group_spans[4][1]

    bg.plot([x_a0, x_a1], [y_l1, y_l1], color=line_a, linewidth=1.35, solid_capstyle="butt")
    bg.text((x_a0 + x_a1) * 0.5, y_l1 - 0.017, "异常工况组",
            fontsize=12.0, color="#000000", va="top", ha="center")

    bg.plot([x_b0, x_b1], [y_l1, y_l1], color=line_b, linewidth=1.35, solid_capstyle="butt")
    bg.text((x_b0 + x_b1) * 0.5, y_l1 - 0.017, "基准对照组",
            fontsize=12.0, color="#000000", va="top", ha="center")

    # Level 2: individual group brackets
    for g_idx, (gx0, gx1) in enumerate(group_spans):
        lc = line_a if g_idx < 2 else line_b
        bg.plot([gx0, gx1], [y_l2, y_l2], color=lc, linewidth=1.35, solid_capstyle="butt")
        bg.text((gx0 + gx1) * 0.5, y_l2 - 0.016, groups[g_idx]["sub_label"],
                fontsize=11.0, color="#000000", va="top", ha="center", linespacing=1.25)

    # ---- Bottom-right legend ----
    leg_x = x_end + 0.018
    leg_title_y = 0.358
    bg.text(leg_x, leg_title_y, "簇群类别", fontsize=12.5, fontweight="normal",
            color="#000000", va="center", ha="left")

    sw_w = 0.016
    sw_h = 0.025
    row_step = 0.0385
    y_first = leg_title_y - 0.043
    for idx, (lbl, col) in enumerate(zip(lineage_labels, lineage_colors)):
        yc = y_first - idx * row_step
        patch = mpatches.Rectangle(
            (leg_x, yc - sw_h * 0.5), sw_w, sw_h,
            facecolor=col, edgecolor="none", zorder=3
        )
        bg.add_patch(patch)
        bg.text(leg_x + sw_w + 0.008, yc, lbl,
                fontsize=11.5, color="#000000", va="center", ha="left")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    render(out_png)


if __name__ == "__main__":
    main()
