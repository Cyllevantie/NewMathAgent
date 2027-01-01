import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _mix_color(color, target, amount):
    rgb = np.array(mcolors.to_rgb(color))
    tgt = np.array(mcolors.to_rgb(target))
    return mcolors.to_hex(np.clip(rgb * (1.0 - amount) + tgt * amount, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        c_main = pal[0]
        c_base = pal[1] if len(pal) > 1 else _mix_color(c_main, "#4D4D4D", 0.35)
        c_assist = pal[2] if len(pal) > 2 else _mix_color(c_base, "#FFFFFF", 0.45)
        return {
            "main": c_main,
            "main_pale": _mix_color(c_main, "#FFFFFF", 0.45),
            "main_dot": _mix_color(c_main, "#000000", 0.14),
            "base": c_base,
            "base_dot": _mix_color(c_base, "#000000", 0.25),
            "assist": c_assist,
            "assist_dot": _mix_color(c_assist, "#000000", 0.25),
            "assist_legend": c_assist,
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_main = mcolors.to_hex(cmap(0.25))
        c_base = mcolors.to_hex(cmap(0.60))
        c_assist = mcolors.to_hex(cmap(0.85))
        return {
            "main": c_main,
            "main_pale": _mix_color(c_main, "#FFFFFF", 0.45),
            "main_dot": _mix_color(c_main, "#000000", 0.14),
            "base": c_base,
            "base_dot": _mix_color(c_base, "#000000", 0.25),
            "assist": c_assist,
            "assist_dot": _mix_color(c_assist, "#000000", 0.25),
            "assist_legend": c_assist,
        }

    # Exact reference swatches
    return {
        "main": "#9CDCFF",
        "main_pale": "#C6EBFF",
        "main_dot": "#66C5FA",
        "base": "#C2C2C2",
        "base_dot": "#8C8D8E",
        "assist": "#E6E6E6",
        "assist_dot": "#BDBDBD",
        "assist_legend": "#E6E6E6",
    }


def _draw_sig_bracket(ax, x1, x2, y, label, lw=1.3, text_pad=1.0):
    ax.plot([x1, x2], [y, y], color="#111111", linewidth=lw, solid_capstyle="butt", clip_on=False)
    ax.text(
        (x1 + x2) / 2.0,
        y + text_pad,
        label,
        ha="center",
        va="bottom",
        fontsize=12.5,
        fontweight="normal",
        color="#111111",
    )


def _style_axes(ax, show_ylabel=False):
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    if show_ylabel:
        ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=13.5, color="#111111")
        ax.set_ylabel("成功率 (%)", fontsize=14.5, labelpad=8, color="#111111")
    else:
        ax.set_yticklabels([])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.3)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.3)
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=6.0,
        width=1.3,
        color="#111111",
        pad=4,
    )
    ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=6.0,
        width=1.3,
        color="#111111",
        pad=5,
    )


def build_figure():
    colors = _resolve_colors()

    # Exact aspect ratio match to 1148x689 (AR=1.666) after tight cropping
    fig = plt.figure(figsize=(9.5, 6.1), facecolor="#FFFFFF")

    # Left panel & Right panel manual axes placement matching reference layout
    ax_l = fig.add_axes([0.115, 0.210, 0.370, 0.640])
    ax_r = fig.add_axes([0.520, 0.210, 0.440, 0.640])

    # Panel label 'c'
    fig.text(0.032, 0.916, "c", fontsize=19, fontweight="bold", ha="left", va="center", color="#000000")

    # ------------------------------------------------------------------
    # Left panel: 标准基准集 A
    # ------------------------------------------------------------------
    x_l = np.array([0.0, 1.0, 2.0])
    h_l = np.array([76.5, 52.3, 41.8])
    yerr_l = np.array([
        [4.5, 5.0, 4.9],  # lower error
        [4.0, 5.0, 5.0],  # upper error
    ])
    bar_colors_l = [colors["main"], colors["base"], colors["base"]]

    ax_l.bar(x_l, h_l, width=0.67, color=bar_colors_l, edgecolor="none", zorder=2)
    ax_l.errorbar(
        x_l,
        h_l,
        yerr=yerr_l,
        fmt="none",
        ecolor="#111111",
        elinewidth=1.45,
        capsize=0,
        zorder=4,
    )

    _draw_sig_bracket(ax_l, 0.0, 1.0, 90.0, "***", lw=1.35, text_pad=0.35)
    _draw_sig_bracket(ax_l, 1.0, 2.0, 65.5, "**", lw=1.35, text_pad=0.35)

    ax_l.set_xlim(-0.52, 2.52)
    ax_l.set_xticks(x_l)
    ax_l.set_xticklabels(
        [
            "方案A\n2019截止集\n$n$ = 428",
            "基线法B\n通用版\n$n$ = 428",
            "基线法C\n全量版\n$n$ = 427",
        ],
        fontsize=12.5,
        color="#111111",
        linespacing=1.28,
    )
    ax_l.set_title("标准基准集 A（静态场景）", fontsize=14.2, pad=16, color="#111111")
    _style_axes(ax_l, show_ylabel=True)

    # ------------------------------------------------------------------
    # Right panel: 复合序列基准集
    # ------------------------------------------------------------------
    bw = 0.29
    step = 0.325
    centers = np.array([0.0, 0.99, 2.08])

    # Group 1 (2 bars)
    g1_x = np.array([centers[0] - step / 2.0, centers[0] + step / 2.0])
    g1_h = np.array([39.5, 19.0])
    g1_err = np.array([[11.0, 3.5], [13.0, 4.5]])
    ax_r.bar(g1_x, g1_h, width=bw, color=[colors["main"], colors["base"]], edgecolor="none", zorder=2)
    ax_r.errorbar(g1_x, g1_h, yerr=g1_err, fmt="none", ecolor="#111111", elinewidth=1.45, capsize=0, zorder=4)
    _draw_sig_bracket(ax_r, g1_x[0], g1_x[1], 75.2, "**", lw=1.35, text_pad=0.35)

    # Group 2 (2 bars)
    g2_x = np.array([centers[1] - step / 2.0, centers[1] + step / 2.0])
    g2_h = np.array([64.8, 28.3])
    g2_err = np.array([[8.6, 7.8], [7.4, 9.2]])
    ax_r.bar(g2_x, g2_h, width=bw, color=[colors["main"], colors["base"]], edgecolor="none", zorder=2)
    ax_r.errorbar(g2_x, g2_h, yerr=g2_err, fmt="none", ecolor="#111111", elinewidth=1.45, capsize=0, zorder=4)
    _draw_sig_bracket(ax_r, g2_x[0], g2_x[1], 75.2, "***", lw=1.35, text_pad=0.35)

    # Group 3 (3 bars with overlaid n=8 individual case dots)
    g3_x = np.array([centers[2] - step, centers[2], centers[2] + step])
    dots_assist = np.array([35.2, 38.5, 54.0, 54.0, 54.0, 61.5, 69.2, 71.0])
    jitter_assist = np.array([-0.015, -0.010, -0.095, 0.000, 0.088, 0.005, 0.012, -0.065])

    dots_main = np.array([34.8, 40.8, 41.2, 44.2, 47.0, 49.6, 58.6, 65.8])
    jitter_main = np.array([0.002, -0.068, 0.018, 0.010, -0.025, 0.004, 0.008, 0.006])

    dots_base = np.array([21.2, 25.0, 25.2, 31.8, 35.0, 46.2, 49.0, 51.6])
    jitter_base = np.array([0.005, -0.072, 0.020, 0.002, -0.008, 0.022, -0.030, 0.014])

    g3_h = np.array([dots_assist.mean(), dots_main.mean(), dots_base.mean()])
    g3_err = np.array([
        [g3_h[0] - 45.3, g3_h[1] - 41.5, g3_h[2] - 28.2],
        [62.5 - g3_h[0], 55.5 - g3_h[1], 44.2 - g3_h[2]],
    ])

    ax_r.bar(
        g3_x,
        g3_h,
        width=bw,
        color=[colors["assist"], colors["main_pale"], colors["base"]],
        edgecolor="none",
        zorder=2,
    )

    # Overlaid individual points
    ax_r.scatter(
        g3_x[0] + jitter_assist,
        dots_assist,
        s=52,
        color=colors["assist_dot"],
        alpha=0.72,
        edgecolors="none",
        zorder=3,
    )
    ax_r.scatter(
        g3_x[1] + jitter_main,
        dots_main,
        s=52,
        color=colors["main_dot"],
        alpha=0.72,
        edgecolors="none",
        zorder=3,
    )
    ax_r.scatter(
        g3_x[2] + jitter_base,
        dots_base,
        s=52,
        color=colors["base_dot"],
        alpha=0.72,
        edgecolors="none",
        zorder=3,
    )

    # Error bars on top of dots
    ax_r.errorbar(
        g3_x,
        g3_h,
        yerr=g3_err,
        fmt="none",
        ecolor="#111111",
        elinewidth=1.45,
        capsize=0,
        zorder=4,
    )

    # Legend inside top-left of right panel
    legend_handles = [
        mpatches.Patch(facecolor=colors["main"], edgecolor="none", label="方案A"),
        mpatches.Patch(facecolor=colors["base"], edgecolor="none", label="基线法D"),
        mpatches.Patch(facecolor=colors["assist_legend"], edgecolor="none", label="辅助法E（含人工先验）"),
    ]
    ax_r.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.012, 1.032),
        frameon=False,
        fontsize=10.8,
        handlelength=0.90,
        handleheight=0.80,
        handletextpad=0.50,
        labelspacing=0.18,
        borderpad=0.10,
    )

    ax_r.set_xlim(-0.46, 2.74)
    ax_r.set_xticks(centers)
    ax_r.set_xticklabels(
        [
            "基准库B\n双模组合一\n$n$ = 25",
            "基准库B\n双模组合二\n$n$ = 38",
            "基准集C\n独立序列\n$n$ = 8",
        ],
        fontsize=12.5,
        color="#111111",
        linespacing=1.28,
    )
    ax_r.set_title("多模态序列基准集", fontsize=14.2, pad=16, color="#111111")
    _style_axes(ax_r, show_ylabel=False)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
