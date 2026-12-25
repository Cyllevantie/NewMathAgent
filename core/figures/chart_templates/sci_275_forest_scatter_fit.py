import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    has_custom = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Exact colors sampled from reference figure
    col_pos = "#1974CD"
    col_ns = "#999999"
    col_neg = "#CD3333"
    bg_empty = "#E5E5E5"

    if has_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            col_pos, col_neg, col_ns = pal[0], pal[1], pal[2]
        elif len(pal) == 2:
            col_pos, col_neg = pal[0], pal[1]
        elif len(pal) == 1:
            col_pos = pal[0]
    elif has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        col_pos = cmap(0.20)
        col_ns = cmap(0.55)
        col_neg = cmap(0.85)

    return col_pos, col_ns, col_neg, bg_empty


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    col_pos, col_ns, col_neg, bg_empty = resolve_colors()
    color_map = {"b": col_pos, "g": col_ns, "r": col_neg}

    regions = [
        "埃塞俄比亚",
        "肯尼亚",
        "坦桑尼亚",
        "乌干达",
        "加纳",
        "南非",
        "赞比亚",
        "刚果（金）",
        "卢旺达",
        "喀麦隆",
        "马达加斯加",
        "尼日利亚",
    ]
    col_titles = ["自然再生", "主动修复", "农林复合"]
    col_xlims = [(-63.0, 15.5), (-42.0, 58.0), (-9.6, 5.8)]
    col_xticks = [[-60, -40, -20, 0], [-40, -20, 0, 20, 40], [-5, 0, 5]]

    # Each cell is either None (empty gray panel) or dict:
    #   "n": sample size string
    #   "pts": dict mapping y in {0, 5, 10} -> {"c": (est, lo, hi, sig), "t": (est, lo, hi, sig)}
    #   c = circle (待干预对照, slightly above y), t = triangle (未干预对照, slightly below y)
    #   sig in {"b": 正向泄漏, "g": 不显著, "r": 负向泄漏}
    data = [
        # Row 0: Ethiopia
        [
            {
                "n": "54,113",
                "pts": {
                    0: {"c": (-0.1, -1.2, 1.0, "g"), "t": (-0.1, -1.2, 1.0, "g")},
                    5: {"c": (0.0, -1.1, 1.1, "g"), "t": (0.0, -1.1, 1.1, "g")},
                    10: {"c": (0.2, -0.9, 1.3, "g"), "t": (0.2, -0.9, 1.3, "g")},
                },
            },
            {
                "n": "13,421",
                "pts": {
                    0: {"c": (0.9, 0.1, 1.7, "r"), "t": (0.9, 0.1, 1.7, "r")},
                    5: {"c": (0.6, 0.0, 1.2, "r"), "t": (0.6, 0.0, 1.2, "r")},
                    10: {"c": (0.4, -0.4, 1.2, "g"), "t": (0.4, -0.4, 1.2, "g")},
                },
            },
            {
                "n": "420",
                "pts": {
                    0: {"c": (1.0, -0.8, 2.8, "g"), "t": (1.0, -0.8, 2.8, "g")},
                    5: {"c": (0.2, -0.9, 1.3, "g"), "t": (0.2, -0.9, 1.3, "g")},
                    10: {"c": (-0.2, -1.0, 0.6, "g"), "t": (-0.2, -1.0, 0.6, "g")},
                },
            },
        ],
        # Row 1: Kenya
        [
            {
                "n": "3,948",
                "pts": {
                    0: {"c": (-3.5, -5.2, -1.8, "b"), "t": (-3.6, -5.3, -1.9, "b")},
                    5: {"c": (-2.7, -5.2, -0.2, "b"), "t": (-2.6, -5.1, -0.1, "b")},
                    10: {"c": (-2.0, -4.0, 0.0, "g"), "t": (-2.3, -4.4, -0.2, "b")},
                },
            },
            {
                "n": "1,343",
                "pts": {
                    5: {"c": (-4.2, -5.8, -2.6, "b"), "t": (-4.0, -5.6, -2.4, "b")},
                    10: {"c": (-2.6, -4.2, -1.0, "b"), "t": (-1.9, -3.5, -0.3, "g")},
                },
            },
            {
                "n": "2,098",
                "pts": {
                    5: {"c": (-2.1, -3.0, -1.2, "b"), "t": (-3.1, -4.2, -2.0, "b")},
                    10: {"c": (-1.8, -2.7, -0.9, "b"), "t": (-2.8, -4.0, -1.6, "b")},
                },
            },
        ],
        # Row 2: Tanzania
        [
            {
                "n": "4,580",
                "pts": {
                    0: {"c": (-8.5, -20.5, 3.5, "g"), "t": (-8.5, -20.5, 3.5, "g")},
                    5: {"c": (-4.3, -8.0, -0.6, "b"), "t": (-4.3, -8.0, -0.6, "b")},
                    10: {"c": (-4.6, -7.8, -1.4, "b"), "t": (-4.6, -7.8, -1.4, "b")},
                },
            },
            {
                "n": "740",
                "pts": {
                    5: {"c": (-11.8, -37.0, 13.4, "g"), "t": (-11.8, -37.0, 13.4, "g")},
                    10: {"c": (-8.2, -15.5, -0.9, "b"), "t": (-7.8, -15.0, -0.6, "b")},
                },
            },
            {
                "n": "4,865",
                "pts": {
                    0: {"c": (-3.8, -5.7, -1.9, "b"), "t": (-3.8, -5.7, -1.9, "b")},
                    5: {"c": (-2.1, -3.1, -1.1, "b"), "t": (-2.7, -3.8, -1.6, "b")},
                    10: {"c": (-0.6, -1.4, 0.2, "g"), "t": (-1.6, -2.5, -0.7, "b")},
                },
            },
        ],
        # Row 3: Uganda
        [
            {
                "n": "612",
                "pts": {
                    0: {"c": (-26.5, -59.0, 6.0, "g")},
                    5: {"c": (-0.4, -1.9, 1.1, "g"), "t": (-0.5, -2.0, 1.0, "g")},
                    10: {"c": (-0.8, -2.2, 0.6, "g"), "t": (-1.5, -2.9, -0.1, "b")},
                },
            },
            {
                "n": "7,960",
                "pts": {
                    0: {"c": (-10.2, -12.0, -8.4, "b"), "t": (-10.2, -12.0, -8.4, "b")},
                    5: {"c": (-1.4, -3.1, 0.3, "g"), "t": (-1.4, -3.1, 0.3, "g")},
                    10: {"c": (-2.6, -4.5, -0.7, "b"), "t": (-2.4, -4.5, -0.3, "g")},
                },
            },
            {
                "n": "20,942",
                "pts": {
                    0: {"c": (-1.8, -3.6, 0.0, "g"), "t": (-1.7, -3.6, 0.2, "g")},
                    5: {"c": (1.5, 0.2, 2.9, "r"), "t": (0.3, -1.1, 1.7, "g")},
                    10: {"c": (0.8, -0.5, 2.1, "g"), "t": (-0.7, -2.0, 0.6, "g")},
                },
            },
        ],
        # Row 4: Ghana
        [
            {
                "n": "666",
                "pts": {
                    0: {"c": (-0.1, -3.2, 3.0, "g"), "t": (-0.1, -3.2, 3.0, "g")},
                    5: {"c": (0.2, -3.8, 4.2, "g"), "t": (0.2, -3.8, 4.2, "g")},
                    10: {"c": (2.1, 0.3, 3.9, "r"), "t": (2.1, 0.3, 3.9, "r")},
                },
            },
            {
                "n": "1,014",
                "pts": {
                    5: {"c": (5.8, -0.5, 12.1, "g"), "t": (5.8, -0.5, 12.1, "g")},
                    10: {"c": (6.8, 1.0, 12.6, "r"), "t": (6.8, 1.0, 12.6, "r")},
                },
            },
            None,
        ],
        # Row 5: South Africa
        [
            {
                "n": "2,439",
                "pts": {
                    5: {"c": (0.6, -8.2, 9.4, "g"), "t": (0.3, -7.8, 8.4, "g")},
                    10: {"c": (-1.6, -5.0, 1.8, "g"), "t": (-1.9, -5.2, 1.4, "g")},
                },
            },
            {
                "n": "3,958",
                "pts": {
                    0: {"c": (52.5, 51.0, 54.0, "r"), "t": (51.5, 50.0, 53.0, "r")},
                    5: {"c": (-0.5, -4.5, 3.5, "g"), "t": (-1.0, -5.0, 3.0, "g")},
                    10: {"c": (-0.2, -3.6, 3.2, "g"), "t": (-1.2, -4.6, 2.2, "g")},
                },
            },
            None,
        ],
        # Row 6: Zambia
        [
            {
                "n": "3,156",
                "pts": {
                    0: {"c": (3.6, -2.5, 9.7, "g"), "t": (4.8, -1.2, 10.8, "g")},
                    5: {"c": (-3.2, -6.2, -0.2, "b"), "t": (3.6, 0.8, 6.4, "r")},
                    10: {"c": (-2.7, -4.5, -0.9, "b"), "t": (3.6, 1.6, 5.6, "r")},
                },
            },
            None,
            None,
        ],
        # Row 7: DRC
        [
            None,
            {
                "n": "17,220",
                "pts": {
                    0: {"c": (-1.6, -3.1, -0.1, "b"), "t": (-1.6, -3.1, -0.1, "b")},
                    5: {"c": (0.8, 0.2, 1.4, "r"), "t": (0.8, 0.2, 1.4, "r")},
                    10: {"c": (-0.1, -1.0, 0.8, "g"), "t": (-0.1, -1.0, 0.8, "g")},
                },
            },
            {
                "n": "6,128",
                "pts": {
                    0: {"c": (1.4, 0.2, 2.6, "r"), "t": (1.4, 0.2, 2.6, "r")},
                    5: {"c": (2.1, 1.1, 3.1, "r"), "t": (1.6, 0.6, 2.6, "r")},
                    10: {"c": (1.9, 1.2, 2.6, "r"), "t": (1.7, 1.0, 2.4, "r")},
                },
            },
        ],
        # Row 8: Rwanda
        [
            None,
            {
                "n": "252",
                "pts": {
                    0: {"c": (-4.8, -11.5, 1.9, "g"), "t": (-4.5, -11.5, 2.5, "g")},
                    5: {"c": (-7.2, -13.5, -0.9, "b"), "t": (-7.5, -14.0, -1.0, "b")},
                    10: {"c": (-7.4, -13.6, -1.2, "b"), "t": (-7.6, -13.8, -1.4, "b")},
                },
            },
            {
                "n": "157",
                "pts": {
                    5: {"c": (-1.3, -3.5, 0.9, "g"), "t": (-2.7, -8.8, 3.4, "g")},
                    10: {"c": (1.3, -2.6, 5.2, "g"), "t": (-0.5, -5.4, 4.4, "g")},
                },
            },
        ],
        # Row 9: Cameroon
        [
            None,
            {
                "n": "32,248",
                "pts": {
                    0: {"c": (-0.9, -1.5, -0.3, "b"), "t": (-0.9, -1.5, -0.3, "b")},
                    5: {"c": (-1.1, -1.6, -0.6, "b"), "t": (-1.1, -1.6, -0.6, "b")},
                    10: {"c": (-1.4, -1.9, -0.9, "b"), "t": (-1.4, -1.9, -0.9, "b")},
                },
            },
            None,
        ],
        # Row 10: Madagascar
        [
            None,
            {
                "n": "13,340",
                "pts": {
                    0: {"c": (-6.2, -9.8, -2.6, "b"), "t": (-6.0, -9.6, -2.4, "b")},
                    5: {"c": (-1.5, -2.6, -0.4, "b"), "t": (-1.5, -2.6, -0.4, "b")},
                    10: {"c": (-0.8, -1.8, 0.2, "g"), "t": (-0.8, -1.8, 0.2, "b")},
                },
            },
            None,
        ],
        # Row 11: Nigeria
        [
            None,
            {
                "n": "3,738",
                "pts": {
                    0: {"c": (-0.3, -1.3, 0.7, "g"), "t": (-0.3, -1.3, 0.7, "g")},
                    5: {"c": (-1.2, -2.0, -0.4, "b"), "t": (-1.2, -2.0, -0.4, "b")},
                    10: {"c": (-1.4, -2.2, -0.6, "b"), "t": (-1.4, -2.2, -0.6, "b")},
                },
            },
            None,
        ],
    ]

    fig_w, fig_h = 8.47, 12.85  # ar = 0.6591 matches 1694x2570
    fig, axes = plt.subplots(
        nrows=12,
        ncols=3,
        figsize=(fig_w, fig_h),
        dpi=240,
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(
        left=0.140,
        right=0.996,
        top=0.968,
        bottom=0.073,
        wspace=0.038,
        hspace=0.0,
    )

    y_offset = 0.58

    for r in range(12):
        for c in range(3):
            ax = axes[r, c]
            cell = data[r][c]
            ax.set_xlim(col_xlims[c])
            ax.set_ylim(13.5, -3.2)

            # Vertical dotted zero reference line across all panels (including gray empty ones)
            ax.axvline(
                0,
                color="#A6A6A6",
                linestyle=(0, (1.1, 2.1)),
                linewidth=1.7,
                zorder=1,
            )

            # Panel border styling
            for spine in ax.spines.values():
                spine.set_visible(True)
                spine.set_color("#222222")
                spine.set_linewidth(0.85)

            if cell is None:
                ax.set_facecolor(bg_empty)
            else:
                ax.set_facecolor("#FFFFFF")
                for y_val, group in cell["pts"].items():
                    if "c" in group:
                        est, lo, hi, sig = group["c"]
                        col = color_map[sig]
                        yv = y_val - y_offset
                        ax.plot([lo, hi], [yv, yv], color=col, linewidth=1.9, zorder=3, solid_capstyle="butt")
                        ax.scatter(
                            [est],
                            [yv],
                            s=44,
                            marker="o",
                            color=col,
                            edgecolors="none",
                            zorder=4,
                        )
                    if "t" in group:
                        est, lo, hi, sig = group["t"]
                        col = color_map[sig]
                        yv = y_val + y_offset
                        ax.plot([lo, hi], [yv, yv], color=col, linewidth=1.9, zorder=3, solid_capstyle="butt")
                        ax.scatter(
                            [est],
                            [yv],
                            s=50,
                            marker="^",
                            color=col,
                            edgecolors="none",
                            zorder=4,
                        )

                # Sample size label at bottom-left corner
                ax.text(
                    0.032,
                    0.055,
                    f"$n$ = {cell['n']}",
                    transform=ax.transAxes,
                    ha="left",
                    va="bottom",
                    fontsize=8.8,
                    color="#222222",
                    zorder=5,
                )

            # Column titles on top row only
            if r == 0:
                ax.set_title(col_titles[c], fontsize=10.5, color="#111111", pad=10, fontweight="normal")

            # Y ticks on left column only
            if c == 0:
                ax.set_yticks([0, 5, 10])
                ax.set_yticklabels(["0", "5", "10"], fontsize=9.0, color="#222222")
                ax.tick_params(axis="y", which="major", length=3.8, width=0.8, color="#222222", pad=4)
                ax.text(
                    -0.155,
                    0.50,
                    regions[r],
                    transform=ax.transAxes,
                    ha="right",
                    va="center",
                    fontsize=9.5,
                    color="#1A1A1A",
                )
            else:
                ax.set_yticks([])
                ax.tick_params(axis="y", length=0)

            # X ticks on bottom row only
            if r == 11:
                ax.set_xticks(col_xticks[c])
                ax.set_xticklabels([str(x) for x in col_xticks[c]], fontsize=9.0, color="#222222")
                ax.tick_params(axis="x", which="major", length=3.8, width=0.8, color="#222222", pad=4)
                if c == 1:
                    ax.set_xlabel("估算林木损失变化（百分点）", fontsize=10.2, color="#111111", labelpad=6)
            else:
                ax.set_xticks([])
                ax.tick_params(axis="x", length=0)

    # Bottom horizontal legend matching original order and symbols
    legend_handles = [
        Line2D([0], [0], marker="^", color="none", markerfacecolor="#000000", markeredgecolor="none", markersize=7.5, label="未干预对照"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#000000", markeredgecolor="none", markersize=6.8, label="待干预对照"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col_pos, markeredgecolor="none", markersize=7.0, label="正向泄漏"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col_ns, markeredgecolor="none", markersize=7.0, label="不显著"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col_neg, markeredgecolor="none", markersize=7.0, label="负向泄漏"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.565, 0.005),
        ncol=5,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.65,
        fontsize=9.4,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
