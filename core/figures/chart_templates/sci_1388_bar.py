import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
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


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ca = np.array(mcolors.to_rgb(hex_a))
    cb = np.array(mcolors.to_rgb(hex_b))
    c = np.clip((1.0 - t) * ca + t * cb, 0.0, 1.0)
    return mcolors.to_hex(c)


def _resolve_colors() -> tuple[str, str, str]:
    default_bar = "#8CAAAC"
    default_track = "#ECECEC"
    default_ink = "#111111"

    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        bar_color = mcolors.to_hex(pal[0])
        track_color = _blend_hex("#F0F0F0", bar_color, 0.14)
        return bar_color, track_color, default_ink
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        bar_color = mcolors.to_hex(cmap(0.75))
        track_color = _blend_hex("#F0F0F0", bar_color, 0.14)
        return bar_color, track_color, default_ink
    return default_bar, default_track, default_ink


def build_figure() -> plt.Figure:
    # Reference canvas: 1284 x 648 px (AR = 1.9815)
    canvas_w = 1284.0
    canvas_h = 648.0
    fig_w = 10.7
    fig_h = 5.4

    bar_color, track_color, ink_color = _resolve_colors()

    title_text = "主协议簇 A（高频调度域）"
    col_titles = ["子系统甲", "子系统乙", "子系统丙", "子系统丁", "子系统戊"]
    max_labels = ["1.4 项", "1.2 项", "0.9 项", "0.25 项", "0.19 项"]
    pct_labels = ["0.72%", "0.64%", "0.46%", "0.13%", "0.10%"]

    # Normalized bar fill ratios (7 rows x 5 columns), matched 1:1 to reference
    data = np.array(
        [
            [1.000, 1.000, 1.000, 1.000, 1.000],  # Row 0: baseline full bar
            [0.020, 0.000, 0.000, 0.000, 0.000],  # Row 1
            [0.022, 0.088, 0.000, 0.405, 0.665],  # Row 2
            [0.018, 0.046, 0.078, 0.315, 0.445],  # Row 3
            [0.029, 0.062, 0.132, 0.475, 0.624],  # Row 4
            [0.019, 0.022, 0.012, 0.098, 0.302],  # Row 5
            [0.032, 0.018, 0.000, 0.061, 0.128],  # Row 6
        ],
        dtype=float,
    )

    # Exact pixel geometry from reference image
    x_left = 60.0
    col_w = 213.0
    col_gap = 25.25
    row_ys = [136.0, 182.0, 228.0, 275.0, 320.0, 366.0, 412.0]
    row_h = 31.0
    total_right = x_left + 5 * col_w + 4 * col_gap

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, canvas_w)
    ax.set_ylim(canvas_h, 0.0)
    ax.set_axis_off()

    # Anchor full white canvas so bbox_inches="tight" preserves exact aspect ratio & margins
    ax.add_patch(
        Rectangle(
            (0.0, 0.0),
            canvas_w,
            canvas_h,
            facecolor="#FFFFFF",
            edgecolor="#FFFFFF",
            linewidth=0.0,
            zorder=0,
        )
    )

    # Main title above top thin rule
    ax.text(
        canvas_w / 2.0,
        65.0,
        title_text,
        ha="center",
        va="center",
        fontsize=15.5,
        color=ink_color,
        fontweight="normal",
        zorder=5,
    )

    # Top thin horizontal rule spanning all 5 columns
    ax.add_patch(
        Rectangle(
            (x_left, 89.0),
            total_right - x_left,
            1.8,
            facecolor=bar_color,
            edgecolor="none",
            zorder=3,
        )
    )

    # Five faceted columns of horizontal bars
    tick_top = row_ys[-1] + row_h
    tick_bot = tick_top + 19.0
    foot_len = 6.5

    for c_idx in range(5):
        cx0 = x_left + c_idx * (col_w + col_gap)
        cx1 = cx0 + col_w
        cx_mid = 0.5 * (cx0 + cx1)

        # Column header
        ax.text(
            cx_mid,
            113.5,
            col_titles[c_idx],
            ha="center",
            va="center",
            fontsize=14.2,
            color=ink_color,
            fontweight="normal",
            zorder=5,
        )

        # Background tracks and foreground bars
        for r_idx, ry in enumerate(row_ys):
            ax.add_patch(
                Rectangle(
                    (cx0, ry),
                    col_w,
                    row_h,
                    facecolor=track_color,
                    edgecolor="none",
                    zorder=1,
                )
            )
            frac = float(data[r_idx, c_idx])
            if frac > 0.0:
                ax.add_patch(
                    Rectangle(
                        (cx0, ry),
                        col_w * frac,
                        row_h,
                        facecolor=bar_color,
                        edgecolor="none",
                        zorder=2,
                    )
                )

        # Left L-shaped bracket tick (drawn as crisp lines, no Unicode box chars)
        ax.plot(
            [cx0 + 0.6, cx0 + 0.6, cx0 + 0.6 + foot_len],
            [tick_top, tick_bot, tick_bot],
            color=ink_color,
            linewidth=0.95,
            solid_capstyle="butt",
            solid_joinstyle="miter",
            zorder=4,
        )
        # Right mirrored L-shaped bracket tick
        ax.plot(
            [cx1 - 0.6, cx1 - 0.6, cx1 - 0.6 - foot_len],
            [tick_top, tick_bot, tick_bot],
            color=ink_color,
            linewidth=0.95,
            solid_capstyle="butt",
            solid_joinstyle="miter",
            zorder=4,
        )

        # Scale labels: 0 on left, max value on right, percentage centered below
        ax.text(
            cx0 + 11.5,
            tick_top + 11.5,
            "0",
            ha="left",
            va="center",
            fontsize=12.8,
            color=ink_color,
            zorder=5,
        )
        ax.text(
            cx1 - 11.5,
            tick_top + 11.5,
            max_labels[c_idx],
            ha="right",
            va="center",
            fontsize=12.8,
            color=ink_color,
            zorder=5,
        )
        ax.text(
            cx_mid,
            490.0,
            pct_labels[c_idx],
            ha="center",
            va="center",
            fontsize=12.8,
            color=ink_color,
            zorder=5,
        )

    # Bottom full-width accent band
    ax.add_patch(
        Rectangle(
            (x_left, 513.0),
            total_right - x_left,
            15.0,
            facecolor=bar_color,
            edgecolor="none",
            zorder=3,
        )
    )

    # Two-line bottom explanatory caption
    ax.text(
        canvas_w / 2.0,
        556.0,
        "单单元平均命中指标数（及占比）",
        ha="center",
        va="center",
        fontsize=13.5,
        color=ink_color,
        zorder=5,
    )
    ax.text(
        canvas_w / 2.0,
        586.0,
        "对应目标调度簇群最优匹配状态统计",
        ha="center",
        va="center",
        fontsize=13.5,
        color=ink_color,
        zorder=5,
    )

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
