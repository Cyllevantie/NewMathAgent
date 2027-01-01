"""1:1 publication-grade replication of d09159 (multi-state risk score forest plot).

Fully domain-desensitized and Chinese-localized standalone matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _blend_with_white(hex_color: str, alpha: float) -> tuple[float, float, float]:
    """Blend a hex color with white at the given opacity."""
    c = matplotlib.colors.to_rgb(hex_color)
    return tuple(c[i] * alpha + 1.0 * (1.0 - alpha) for i in range(3))


def main() -> None:
    out_png = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Detect dynamic recoloring mode
    is_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if is_recolor:
        pal = get_palette("auto")
        col_adj = pal[0]
        col_bas = pal[1] if len(pal) > 1 else "#6C8EBF"
        stripe_color = _blend_with_white(pal[2] if len(pal) > 2 else pal[0], 0.16)
        col_ref = pal[0]
    else:
        col_adj = "#000000"
        col_bas = "#A2B1C6"
        stripe_color = "#EBEBEB"
        col_ref = "#4D4D4D"

    col_text = "#111111"

    # Domain-desensitized Chinese labels (6 target states x 6 composite risk scores)
    groups = [
        "瞬态波动",
        "低频衰减",
        "高敏振荡",
        "过载应激态",
        "双极偏移",
        "失耦异常",
    ]
    sub_labels = [
        "瞬态波动评分",
        "低频衰减评分",
        "高敏振荡评分",
        "过载应激评分",
        "双极偏移评分",
        "失耦异常评分",
    ]

    # Data format: per group (6 rows): (adj_est, adj_lo, adj_hi, bas_est, bas_lo, bas_hi)
    # Carefully digitized from the reference log-OR forest plot (OR ticks at 10**(k*0.025))
    data = [
        # 0: 瞬态波动 (top group)
        [
            (1.244, 1.210, 1.279, 1.390, 1.352, 1.430),
            (1.227, 1.184, 1.271, 1.441, 1.402, 1.482),
            (1.073, 1.036, 1.111, 1.318, 1.281, 1.356),
            (1.043, 1.008, 1.080, 1.320, 1.284, 1.358),
            (1.044, 1.012, 1.077, 1.190, 1.158, 1.223),
            (1.037, 1.005, 1.070, 1.154, 1.121, 1.188),
        ],
        # 1: 低频衰减
        [
            (1.014, 1.004, 1.024, 1.136, 1.126, 1.146),
            (1.253, 1.239, 1.268, 1.360, 1.348, 1.372),
            (1.083, 1.071, 1.095, 1.268, 1.256, 1.280),
            (1.030, 1.020, 1.041, 1.221, 1.210, 1.232),
            (1.037, 1.027, 1.048, 1.152, 1.142, 1.162),
            (1.036, 1.026, 1.046, 1.130, 1.120, 1.140),
        ],
        # 2: 高敏振荡
        [
            (1.001, 0.991, 1.011, 1.112, 1.102, 1.122),
            (1.185, 1.170, 1.200, 1.318, 1.305, 1.331),
            (1.176, 1.161, 1.191, 1.308, 1.295, 1.321),
            (1.012, 1.000, 1.024, 1.190, 1.178, 1.202),
            (1.006, 0.995, 1.017, 1.122, 1.111, 1.133),
            (1.053, 1.041, 1.065, 1.134, 1.122, 1.146),
        ],
        # 3: 过载应激态
        [
            (1.029, 1.017, 1.041, 1.146, 1.133, 1.159),
            (1.219, 1.201, 1.237, 1.332, 1.314, 1.350),
            (1.056, 1.042, 1.070, 1.234, 1.220, 1.248),
            (1.063, 1.048, 1.078, 1.237, 1.222, 1.252),
            (1.050, 1.037, 1.063, 1.152, 1.139, 1.165),
            (1.016, 1.003, 1.029, 1.108, 1.095, 1.121),
        ],
        # 4: 双极偏移
        [
            (1.019, 0.980, 1.060, 1.200, 1.160, 1.241),
            (1.278, 1.218, 1.341, 1.510, 1.460, 1.562),
            (1.022, 0.978, 1.068, 1.338, 1.292, 1.385),
            (1.061, 1.014, 1.110, 1.348, 1.302, 1.396),
            (1.342, 1.290, 1.396, 1.540, 1.490, 1.592),
            (1.135, 1.092, 1.180, 1.362, 1.312, 1.414),
        ],
        # 5: 失耦异常 (bottom group)
        [
            (0.880, 0.822, 0.946, 1.020, 0.958, 1.086),
            (1.112, 1.020, 1.212, 1.314, 1.242, 1.390),
            (1.000, 0.926, 1.080, 1.254, 1.182, 1.330),
            (1.060, 0.978, 1.149, 1.214, 1.140, 1.293),
            (1.230, 1.144, 1.322, 1.616, 1.520, 1.718),
            (1.750, 1.630, 1.880, 1.948, 1.825, 2.078),
        ],
    ]

    # Exact tick locations (log10 spacing = 0.025) and labels matching original
    tick_locs = 10.0 ** (np.arange(-4, 14) * 0.025)
    tick_labels = [
        "0.79", "0.84", "0.89", "0.94", "1.00", "1.06",
        "1.12", "1.19", "1.26", "1.33", "1.41", "1.50",
        "1.58", "1.68", "1.78", "1.88", "2.00", "2.11",
    ]

    # Figure sized to match reference AR = 2165 / 1742 = 1.2428 after tight bbox
    fig = plt.figure(figsize=(9.65, 7.24), facecolor="#FFFFFF")
    # Axes positioned directly to match original layout proportions
    ax = fig.add_axes([0.160, 0.075, 0.818, 0.870])
    ax.set_facecolor("#FFFFFF")

    # Compute y positions from top (group 0) to bottom (group 5)
    n_groups = len(groups)
    n_sub = len(sub_labels)
    row_step = 1.0
    group_gap = 1.65  # blank header + breathing room between groups
    total_height = n_groups * n_sub * row_step + (n_groups - 1) * group_gap

    # Vertical dodge between the two models (subtle, clean separation)
    # In the original image, the slate-blue Basic model sits just slightly above center
    # and the black Adjusted model sits just slightly below center
    dodge = 0.0  # wait: check reference — they are slightly offset! Let's check:
    # Basic model sits slightly higher than Adjusted on overlapping rows
    dodge_bas = 0.14
    dodge_adj = -0.14

    y_tick_positions = []
    y_tick_texts = []
    group_header_ys = []

    y_top = total_height - 0.5
    x_stripe_lo = tick_locs[0]
    x_stripe_hi = tick_locs[-1]

    for g_idx, g_name in enumerate(groups):
        g_start_y = y_top - g_idx * (n_sub * row_step + group_gap)
        group_header_ys.append(g_start_y + 1.02)

        for r_idx in range(n_sub):
            yc = g_start_y - r_idx * row_step
            y_tick_positions.append(yc)
            y_tick_texts.append(sub_labels[r_idx])

            # Alternating light gray horizontal background stripe (rows 0, 2, 4)
            if r_idx % 2 == 0:
                rect = mpatches.Rectangle(
                    (x_stripe_lo, yc - 0.5),
                    x_stripe_hi - x_stripe_lo,
                    1.0,
                    facecolor=stripe_color,
                    edgecolor="none",
                    zorder=0,
                )
                ax.add_patch(rect)

            adj_est, adj_lo, adj_hi, bas_est, bas_lo, bas_hi = data[g_idx][r_idx]

            # Adjusted model (black, lower offset)
            ax.plot(
                [adj_lo, adj_hi],
                [yc + dodge_adj, yc + dodge_adj],
                color=col_adj,
                linewidth=1.55,
                solid_capstyle="butt",
                zorder=3,
            )
            ax.scatter(
                [adj_est],
                [yc + dodge_adj],
                s=34,
                color=col_adj,
                edgecolors="none",
                zorder=4,
            )

            # Basic model (slate blue, upper offset)
            ax.plot(
                [bas_lo, bas_hi],
                [yc + dodge_bas, yc + dodge_bas],
                color=col_bas,
                linewidth=1.55,
                solid_capstyle="butt",
                zorder=3,
            )
            ax.scatter(
                [bas_est],
                [yc + dodge_bas],
                s=34,
                color=col_bas,
                edgecolors="none",
                zorder=4,
            )

    # Vertical reference line at OR = 1.00 (behind dots/bars, in front of stripes)
    ax.axvline(
        1.0,
        color=col_ref,
        linewidth=0.85,
        linestyle="-",
        zorder=1,
    )

    # Log x-scale and exact tick configuration
    ax.set_xscale("log")
    # Subtle extension left of 0.79 matching reference spine geometry
    ax.set_xlim(10.0 ** (-4.75 * 0.025), 10.0 ** (13.0 * 0.025))
    ax.set_xticks(tick_locs)
    ax.set_xticklabels(tick_labels, fontsize=8.0, color=col_text)
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.tick_params(
        axis="x",
        which="major",
        length=4.5,
        width=0.75,
        color="#222222",
        pad=4,
    )
    ax.set_xlabel("比值比 (OR)", fontsize=9.0, color=col_text, labelpad=6)

    # Y-axis limits
    y_min = -0.65
    y_max = total_height + 0.95
    ax.set_ylim(y_min, y_max)

    # Disable default y ticks and draw crisp right-aligned labels manually
    ax.set_yticks([])
    ax.tick_params(axis="y", length=0)

    # X coordinate in axes fraction for right-aligned labels (clean gap before 0.79 stripe)
    label_x_ax = -0.028
    trans = ax.get_yaxis_transform()
    for yc, label in zip(y_tick_positions, y_tick_texts):
        ax.text(
            label_x_ax,
            yc,
            label,
            transform=trans,
            ha="right",
            va="center",
            fontsize=8.2,
            color=col_text,
            clip_on=False,
        )

    for g_name, gy in zip(groups, group_header_ys):
        ax.text(
            label_x_ax,
            gy,
            g_name,
            transform=trans,
            ha="right",
            va="center",
            fontsize=9.0,
            fontweight="normal",
            color=col_text,
            clip_on=False,
        )

    # Spines: only bottom spine visible
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.8)

    # Top-centered inline legend matching original styling (horizontal line + filled circle)
    legend_handles = [
        Line2D(
            [0],
            [0],
            color=col_adj,
            lw=1.6,
            marker="o",
            markersize=5.6,
            markerfacecolor=col_adj,
            markeredgecolor="none",
            label="全六项评分联合校正",
        ),
        Line2D(
            [0],
            [0],
            color=col_bas,
            lw=1.6,
            marker="o",
            markersize=5.6,
            markerfacecolor=col_bas,
            markeredgecolor="none",
            label="基准模型",
        ),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 0.992),
        ncol=2,
        frameon=False,
        handlelength=1.7,
        handletextpad=0.55,
        columnspacing=1.9,
        fontsize=8.7,
        labelcolor=col_text,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
