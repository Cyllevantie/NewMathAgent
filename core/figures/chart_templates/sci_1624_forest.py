import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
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


def _is_recolor() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _get_colors():
    if _is_recolor():
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "EE": pal[0],
            "US": pal[1],
            "RW": pal[2],
            "WE": pal[3],
            "sq": pal[1],
            "sq_ci": pal[0],
            "dm": pal[3],
            "dm_ci": pal[3],
            "grid": "#E6E8EC",
            "ref": "#333333",
            "recolor": True,
        }
    return {
        "EE": "#A5253D",   # 东区节点
        "US": "#273E47",   # 北区枢纽
        "RW": "#0DA5A4",   # 其余区域
        "WE": "#BE6431",   # 西区节点
        "sq": "#666666",   # 区域方点
        "sq_ci": "#2E2E2E",
        "dm": "#F50D0D",   # 汇总菱形
        "dm_ci": "#F50D0D",
        "grid": "#E8E8E8",
        "ref": "#111111",
        "recolor": False,
    }


# ---------------------------------------------------------------------------
# Panel A: 13 region-stratified indicators (top -> bottom)
# (label, region_code, OR, ci_low, ci_high)
# ---------------------------------------------------------------------------
PANEL_A_ROWS = [
    ("指标簇 A-115", "US", 0.05, 0.03, 0.10),
    ("指标簇 B-177", "US", 0.06, 0.03, 0.11),
    ("指标簇 A-786", "US", 0.09, 0.06, 0.13),
    ("指标簇 C-04", "US", 0.09, 0.05, 0.15),
    ("特征组 F-137", "US", 0.17, 0.11, 0.25),
    ("特征组 G-780", "US", 0.21, 0.15, 0.30),
    ("序列单元 U-47", "RW", 0.22, 0.15, 0.32),
    ("特征组 F-884", "US", 0.40, 0.33, 0.49),
    ("节点信号 S-09", "US", 0.42, 0.34, 0.51),
    ("响应单元 P-10", "US", 0.50, 0.42, 0.58),
    ("关联项 K-11", "WE", 1.45, 1.33, 1.58),
    ("关联项 M-12", "WE", 1.49, 1.36, 1.64),
    ("增益项 L-13", "EE", 2.50, 2.02, 3.09),
]


# ---------------------------------------------------------------------------
# Panels B–K: Stratified forest plots
# rows: (label, estimate, lo, hi, text_str, is_summary)
# ---------------------------------------------------------------------------
SUBPANELS = [
    {
        "letter": "B",
        "title": "指标簇 A-115",
        "max_tick": 10,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "footer": r"$I^2$ = 94.1%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.05, 0.03, 0.10, "0.05 (0.03 - 0.1)", False),
            ("南区 (N = 127)", 0.38, 0.21, 0.69, "0.38 (0.21 - 0.69)", False),
            ("西区 (N = 367)", 0.62, 0.39, 0.98, "0.62 (0.39 - 0.98)", False),
            ("东区 (N = 43)", 3.70, 1.31, 10.45, "3.7 (1.31 - 10.45)", False),
            ("其他 (N = 42)", 0.05, 0.01, 0.27, "0.05 (0.01 - 0.27)", False),
            ("全量队列 (N = 674)", 0.32, 0.24, 0.43, "0.32 (0.24 - 0.43)", True),
            ("排除基准 (N = 579)", 0.57, 0.41, 0.80, "0.57 (0.41 - 0.8)", True),
        ],
    },
    {
        "letter": "C",
        "title": "指标簇 B-177",
        "max_tick": 6,
        "ticks": [0, 1, 2, 3, 4, 5, 6],
        "footer": r"$I^2$ = 95.7%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.06, 0.03, 0.11, "0.06 (0.03 - 0.11)", False),
            ("南区 (N = 127)", 1.09, 0.55, 2.16, "1.09 (0.55 - 2.16)", False),
            ("西区 (N = 367)", 2.27, 1.36, 3.79, "2.27 (1.36 - 3.79)", False),
            ("东区 (N = 43)", 0.93, 0.29, 2.92, "0.93 (0.29 - 2.92)", False),
            ("其他 (N = 42)", 1.10, 0.20, 5.93, "1.1 (0.2 - 5.93)", False),
            ("全量队列 (N = 674)", 0.60, 0.44, 0.82, "0.6 (0.44 - 0.82)", True),
            ("排除基准 (N = 579)", 1.59, 1.10, 2.32, "1.59 (1.1 - 2.32)", True),
        ],
    },
    {
        "letter": "D",
        "title": "指标簇 A-786",
        "max_tick": 5,
        "ticks": [0, 1, 2, 3, 4, 5],
        "footer": r"$I^2$ = 96.3%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.09, 0.06, 0.13, "0.09 (0.06 - 0.13)", False),
            ("南区 (N = 127)", 0.54, 0.36, 0.81, "0.54 (0.36 - 0.81)", False),
            ("西区 (N = 367)", 0.76, 0.56, 1.05, "0.76 (0.56 - 1.05)", False),
            ("东区 (N = 43)", 2.34, 1.14, 4.81, "2.34 (1.14 - 4.81)", False),
            ("其他 (N = 42)", 0.12, 0.04, 0.35, "0.12 (0.04 - 0.35)", False),
            ("全量队列 (N = 674)", 0.40, 0.33, 0.49, "0.4 (0.33 - 0.49)", True),
            ("排除基准 (N = 579)", 0.71, 0.56, 0.89, "0.71 (0.56 - 0.89)", True),
        ],
    },
    {
        "letter": "E",
        "title": "指标簇 C-04",
        "max_tick": 7,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7],
        "footer": r"$I^2$ = 97.0%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.09, 0.05, 0.15, "0.09 (0.05 - 0.15)", False),
            ("南区 (N = 127)", 0.54, 0.35, 0.85, "0.54 (0.35 - 0.85)", False),
            ("西区 (N = 367)", 1.18, 0.89, 1.57, "1.18 (0.89 - 1.57)", False),
            ("东区 (N = 43)", 4.42, 2.60, 7.52, "4.42 (2.6 - 7.52)", False),
            ("其他 (N = 42)", 0.11, 0.04, 0.28, "0.11 (0.04 - 0.28)", False),
            ("全量队列 (N = 674)", 0.76, 0.63, 0.93, "0.76 (0.63 - 0.93)", True),
            ("排除基准 (N = 579)", 1.09, 0.88, 1.34, "1.09 (0.88 - 1.34)", True),
        ],
    },
    {
        "letter": "F",
        "title": "特征组 F-137",
        "max_tick": 7,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7],
        "footer": r"$I^2$ = 95.2%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.17, 0.11, 0.25, "0.17 (0.11 - 0.25)", False),
            ("南区 (N = 127)", 0.85, 0.55, 1.31, "0.85 (0.55 - 1.31)", False),
            ("西区 (N = 367)", 1.22, 0.91, 1.65, "1.22 (0.91 - 1.65)", False),
            ("东区 (N = 43)", 2.45, 1.39, 4.31, "2.45 (1.39 - 4.31)", False),
            ("其他 (N = 42)", 0.28, 0.12, 0.66, "0.28 (0.12 - 0.66)", False),
            ("全量队列 (N = 674)", 0.74, 0.61, 0.90, "0.74 (0.61 - 0.9)", True),
            ("排除基准 (N = 579)", 1.13, 0.90, 1.40, "1.13 (0.9 - 1.4)", True),
        ],
    },
    {
        "letter": "G",
        "title": "特征组 G-780",
        "max_tick": 8,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7, 8],
        "footer": r"$I^2$ = 94.7%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.21, 0.15, 0.30, "0.21 (0.15 - 0.3)", False),
            ("南区 (N = 127)", 0.95, 0.65, 1.38, "0.95 (0.65 - 1.38)", False),
            ("西区 (N = 367)", 1.09, 0.83, 1.44, "1.09 (0.83 - 1.44)", False),
            ("东区 (N = 43)", 1.69, 0.77, 3.68, "1.69 (0.77 - 3.68)", False),
            ("其他 (N = 42)", 3.48, 1.50, 8.04, "3.48 (1.5 - 8.04)", False),
            ("全量队列 (N = 674)", 0.75, 0.63, 0.89, "0.75 (0.63 - 0.89)", True),
            ("排除基准 (N = 579)", 1.16, 0.94, 1.42, "1.16 (0.94 - 1.42)", True),
        ],
    },
    {
        "letter": "H",
        "title": "特征组 F-884",
        "max_tick": 10,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "footer": r"$I^2$ = 95.8%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.40, 0.33, 0.49, "0.4 (0.33 - 0.49)", False),
            ("南区 (N = 127)", 0.84, 0.67, 1.07, "0.84 (0.67 - 1.07)", False),
            ("西区 (N = 367)", 1.32, 1.07, 1.63, "1.32 (1.07 - 1.63)", False),
            ("东区 (N = 43)", 0.87, 0.59, 1.29, "0.87 (0.59 - 1.29)", False),
            ("其他 (N = 42)", 8.35, 3.61, 19.32, "8.35 (3.61 - 19.32)", False),
            ("全量队列 (N = 674)", 0.80, 0.71, 0.89, "0.8 (0.71 - 0.89)", True),
            ("排除基准 (N = 579)", 1.11, 0.96, 1.28, "1.11 (0.96 - 1.28)", True),
        ],
    },
    {
        "letter": "I",
        "title": "关联项 K-11",
        "max_tick": 7,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7],
        "footer": r"$I^2$ = 96.2%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.88, 0.76, 1.03, "0.88 (0.76 - 1.03)", False),
            ("南区 (N = 127)", 0.98, 0.88, 1.09, "0.98 (0.88 - 1.09)", False),
            ("西区 (N = 367)", 1.45, 1.33, 1.58, "1.45 (1.33 - 1.58)", False),
            ("东区 (N = 43)", 1.80, 1.35, 2.39, "1.8 (1.35 - 2.39)", False),
            ("其他 (N = 42)", 0.48, 0.37, 0.62, "0.48 (0.37 - 0.62)", False),
            ("全量队列 (N = 674)", 1.15, 1.08, 1.22, "1.15 (1.08 - 1.22)", True),
            ("排除基准 (N = 307)", 1.20, 1.13, 1.28, "1.2 (1.13 - 1.28)", True),
        ],
    },
    {
        "letter": "J",
        "title": "关联项 M-12",
        "max_tick": 7,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7],
        "footer": r"$I^2$ = 95.6%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.75, 0.63, 0.90, "0.75 (0.63 - 0.9)", False),
            ("南区 (N = 127)", 0.79, 0.69, 0.90, "0.79 (0.69 - 0.9)", False),
            ("西区 (N = 367)", 1.49, 1.36, 1.64, "1.49 (1.36 - 1.64)", False),
            ("东区 (N = 43)", 1.57, 1.20, 2.04, "1.57 (1.2 - 2.04)", False),
            ("其他 (N = 42)", 0.87, 0.67, 1.13, "0.87 (0.67 - 1.13)", False),
            ("全量队列 (N = 674)", 1.14, 1.06, 1.21, "1.14 (1.06 - 1.21)", True),
            ("排除基准 (N = 307)", 1.21, 1.13, 1.30, "1.21 (1.13 - 1.3)", True),
        ],
    },
    {
        "letter": "K",
        "title": "增益项 L-13",
        "max_tick": 7,
        "ticks": [0, 1, 2, 3, 4, 5, 6, 7],
        "footer": r"$I^2$ = 95.4%, $p$<0.001",
        "rows": [
            ("北区 (N = 95)", 0.73, 0.58, 0.92, "0.73 (0.58 - 0.92)", False),
            ("南区 (N = 127)", 1.21, 1.03, 1.41, "1.21 (1.03 - 1.41)", False),
            ("西区 (N = 367)", 0.99, 0.88, 1.11, "0.99 (0.88 - 1.11)", False),
            ("东区 (N = 43)", 2.50, 2.02, 3.09, "2.5 (2.02 - 3.09)", False),
            ("其他 (N = 42)", 0.62, 0.45, 0.85, "0.62 (0.45 - 0.85)", False),
            ("全量队列 (N = 674)", 1.11, 1.02, 1.20, "1.11 (1.02 - 1.2)", True),
            ("排除基准 (N = 631)", 1.17, 1.07, 1.27, "1.17 (1.07 - 1.27)", True),
        ],
    },
]


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.118, 0.622, 0.228, 0.308])
    ax.set_facecolor("#FFFFFF")
    if colors["recolor"]:
        ax.add_patch(
            Rectangle(
                (0, 0),
                1,
                1,
                transform=ax.transAxes,
                facecolor=colors["US"],
                alpha=0.06,
                zorder=0,
            )
        )

    n = len(PANEL_A_ROWS)
    y_positions = np.arange(n - 1, -1, -1, dtype=float)

    # Subtle full grid (ggplot theme_minimal style)
    ax.set_axisbelow(True)
    ax.grid(True, which="major", axis="both", color=colors["grid"], linewidth=0.75, zorder=1)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticks([0.5, 1.5, 2.5], minor=True)
    ax.grid(True, which="minor", axis="x", color="#F1F1F1", linewidth=0.55, zorder=1)
    ax.tick_params(axis="x", which="minor", length=0)

    # Reference line at OR = 1
    ax.axvline(1.0, color=colors["ref"], linestyle=(0, (5, 4)), linewidth=1.05, zorder=2)

    for y, (label, reg, est, lo, hi) in zip(y_positions, PANEL_A_ROWS):
        c = colors[reg]
        ax.errorbar(
            est,
            y,
            xerr=[[est - lo], [hi - est]],
            fmt="o",
            color=c,
            ecolor=c,
            elinewidth=1.7,
            capsize=3.8,
            capthick=1.35,
            markersize=5.4,
            zorder=4,
        )

    ax.set_yticks(y_positions)
    ax.set_yticklabels([r[0] for r in PANEL_A_ROWS], fontsize=7.6, color="#1A1A1A", fontweight="bold")
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", labelsize=7.5, colors="#222222", length=0, pad=3)

    ax.set_xlim(-0.08, 3.22)
    ax.set_ylim(-0.65, n - 0.35)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    ax.set_xlabel("优势比 (95% 置信区间)", fontsize=8.4, color="#1A1A1A", labelpad=5, fontweight="medium")

    # Title + subtitle matching reference alignment
    fig.text(0.232, 0.966, "分区层次核心指标", ha="center", va="center", fontsize=10.2, color="#111111", fontweight="bold")
    fig.text(0.118, 0.940, "13项指标 FDR<0.05", ha="left", va="center", fontsize=8.0, color="#222222", fontweight="medium")

    # Panel letter A
    fig.text(0.010, 0.974, "A", ha="left", va="top", fontsize=18.5, color="#000000", fontweight="bold")

    # Bottom 2x2 legend with left-side title "区域"
    fig.text(0.186, 0.538, "区域", ha="right", va="center", fontsize=8.8, color="#111111", fontweight="medium")
    handles = [
        Line2D([0], [0], color=colors["EE"], marker="o", lw=1.6, ms=5.0, label="东区节点"),
        Line2D([0], [0], color=colors["RW"], marker="o", lw=1.6, ms=5.0, label="其余区域"),
        Line2D([0], [0], color=colors["US"], marker="o", lw=1.6, ms=5.0, label="北区枢纽"),
        Line2D([0], [0], color=colors["WE"], marker="o", lw=1.6, ms=5.0, label="西区节点"),
    ]
    # Note: column-major order gives row1=(EE, US), row2=(RW, WE)
    ax.legend(
        handles=handles,
        ncol=2,
        loc="upper center",
        bbox_to_anchor=(0.56, -0.215),
        frameon=False,
        fontsize=7.6,
        handlelength=1.4,
        handletextpad=0.5,
        columnspacing=1.25,
        labelspacing=0.45,
    )


def _draw_subpanel(fig, rect, spec, colors):
    x0, y0, w, h = rect
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_facecolor("#FFFFFF")

    if colors["recolor"]:
        ax.add_patch(
            Rectangle(
                (0, 0),
                1,
                1,
                transform=ax.transAxes,
                facecolor=colors["sq"],
                alpha=0.055,
                zorder=0,
            )
        )

    rows = spec["rows"]
    n = len(rows)
    y_pos = np.arange(n - 1, -1, -1, dtype=float)
    M = float(spec["max_tick"])
    xmin = -0.09 * M
    axis_right = 1.035 * M
    xmax_total = 1.56 * M
    text_x = 1.075 * M

    # Vertical dashed reference line at OR = 1
    ax.axvline(1.0, color=colors["ref"], linestyle=(0, (4.5, 3.5)), linewidth=0.9, zorder=1)

    # Solid black divider line between region rows (index 4 -> y=2) and summary rows (index 5 -> y=1)
    ax.plot([xmin, xmax_total], [1.5, 1.5], color="#000000", linewidth=1.05, zorder=2, clip_on=False)

    # Plot rows
    for y, (label, est, lo, hi, txt, is_sum) in zip(y_pos, rows):
        if is_sum:
            ax.plot([lo, hi], [y, y], color=colors["dm_ci"], linewidth=1.05, zorder=3)
            ax.plot(
                est,
                y,
                marker="D",
                color=colors["dm"],
                markersize=4.7,
                markeredgewidth=0.35,
                markeredgecolor=colors["dm"],
                linestyle="None",
                zorder=4,
            )
        else:
            clip_hi = min(hi, axis_right)
            if hi > axis_right:
                ax.plot([lo, clip_hi - 0.02 * M], [y, y], color=colors["sq_ci"], linewidth=1.0, zorder=3)
                ax.annotate(
                    "",
                    xy=(axis_right + 0.005 * M, y),
                    xytext=(clip_hi - 0.05 * M, y),
                    arrowprops=dict(arrowstyle="-|>", color=colors["sq_ci"], lw=0.9, mutation_scale=6.5),
                    zorder=3,
                )
            else:
                ax.plot([lo, hi], [y, y], color=colors["sq_ci"], linewidth=1.0, zorder=3)
            ax.plot(
                est,
                y,
                marker="s",
                color=colors["sq"],
                markersize=5.6,
                markeredgewidth=0.3,
                markeredgecolor="#4D4D4D",
                linestyle="None",
                zorder=4,
            )

        ax.text(
            text_x,
            y,
            txt,
            ha="left",
            va="center",
            fontsize=6.55,
            color="#111111",
            zorder=5,
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels([r[0] for r in rows], fontsize=6.8, color="#111111", fontweight="bold")
    ax.tick_params(axis="y", length=2.6, width=0.8, color="#111111", pad=3.5)

    ax.set_xticks(spec["ticks"])
    ax.set_xticklabels([str(t) for t in spec["ticks"]], fontsize=6.7, color="#111111")
    ax.tick_params(axis="x", length=2.6, width=0.8, color="#111111", pad=2.2)

    ax.set_xlim(xmin, xmax_total)
    ax.set_ylim(-0.62, n - 0.35)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_bounds(xmin, axis_right)

    # Center "优势比" strictly beneath the tick span [0, max_tick]
    tick_center_frac = (0.5 * M - xmin) / (xmax_total - xmin)
    ax.text(
        tick_center_frac,
        -0.175,
        "优势比",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=7.35,
        color="#111111",
        fontweight="medium",
    )

    # Heterogeneity footer right-aligned below the value column (ample gap above next row title)
    ax.text(
        0.995,
        -0.215,
        spec["footer"],
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=7.75,
        color="#111111",
        style="italic",
    )

    # Title centered above the entire panel
    ax.text(
        0.50,
        1.045,
        spec["title"],
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=10.2,
        color="#000000",
        fontweight="bold",
    )

    # Panel letter at top-left of the panel slot (left of y-labels)
    fig.text(
        x0 - 0.088,
        y0 + h + 0.030,
        spec["letter"],
        ha="left",
        va="top",
        fontsize=18.2,
        color="#000000",
        fontweight="bold",
    )


def build_figure(out_png: Path):
    colors = _get_colors()
    fig = plt.figure(figsize=(13.19, 7.00), facecolor="#FFFFFF")

    _draw_panel_a(fig, colors)

    # 3-column × 4-row slot geometry matching d09179.jpg (3284x1743, AR=1.884)
    col_x = [0.098, 0.436, 0.774]
    col_w = 0.214
    row_y = [0.798, 0.552, 0.306, 0.060]
    row_h = 0.145

    panel_slots = [
        (0, 1),  # B -> row 0, col 1
        (0, 2),  # C -> row 0, col 2
        (1, 1),  # D -> row 1, col 1
        (1, 2),  # E -> row 1, col 2
        (2, 0),  # F -> row 2, col 0
        (2, 1),  # G -> row 2, col 1
        (2, 2),  # H -> row 2, col 2
        (3, 0),  # I -> row 3, col 0
        (3, 1),  # J -> row 3, col 1
        (3, 2),  # K -> row 3, col 2
    ]

    for spec, (r, c) in zip(SUBPANELS, panel_slots):
        _draw_subpanel(fig, (col_x[c], row_y[r], col_w, row_h), spec, colors)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
