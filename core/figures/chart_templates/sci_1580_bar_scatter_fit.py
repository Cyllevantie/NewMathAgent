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


def _resolve_colors():
    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor_active:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else pal[0]
        return c0, c0, c1, c1, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0 = cmap(0.22)
        c1 = cmap(0.78)
        return c0, c0, c1, c1, True
    # Reference swatches: red #9E1C1C, blue outline #323298, dark navy marker #010156
    return "#9E1C1C", "#9E1C1C", "#323298", "#010156", False


def _draw_panel(
    ax,
    vals_ctrl,
    vals_treat,
    x_ctrl,
    x_treat,
    ylim,
    yticks,
    ylabel,
    p_text,
    bracket_y_top,
    bracket_y_left,
    bracket_y_right,
    colors,
):
    edge_ctrl, pt_ctrl, edge_treat, pt_treat, recolor_active = colors
    vals_ctrl = np.asarray(vals_ctrl, dtype=float)
    vals_treat = np.asarray(vals_treat, dtype=float)

    mean_ctrl = vals_ctrl.mean()
    sem_ctrl = vals_ctrl.std(ddof=1) / np.sqrt(vals_ctrl.size)
    mean_treat = vals_treat.mean()
    sem_treat = vals_treat.std(ddof=1) / np.sqrt(vals_treat.size)

    bar_width = 0.56
    bar_lw = 1.45

    if recolor_active:
        import matplotlib.colors as mcolors

        fc_ctrl = (*mcolors.to_rgb(edge_ctrl), 0.14)
        fc_treat = (*mcolors.to_rgb(edge_treat), 0.14)
    else:
        fc_ctrl = "none"
        fc_treat = "none"

    ax.bar(
        [0.0],
        [mean_ctrl],
        width=bar_width,
        facecolor=fc_ctrl,
        edgecolor=edge_ctrl,
        linewidth=bar_lw,
        zorder=2,
    )
    ax.bar(
        [1.0],
        [mean_treat],
        width=bar_width,
        facecolor=fc_treat,
        edgecolor=edge_treat,
        linewidth=bar_lw,
        zorder=2,
    )

    ax.errorbar(
        [0.0],
        [mean_ctrl],
        yerr=[sem_ctrl],
        fmt="none",
        ecolor=edge_ctrl,
        elinewidth=1.45,
        capsize=5.5,
        capthick=1.45,
        zorder=3,
    )
    ax.errorbar(
        [1.0],
        [mean_treat],
        yerr=[sem_treat],
        fmt="none",
        ecolor=edge_treat,
        elinewidth=1.45,
        capsize=5.5,
        capthick=1.45,
        zorder=3,
    )

    ax.scatter(
        x_ctrl,
        vals_ctrl,
        s=46,
        marker="o",
        facecolor=pt_ctrl,
        edgecolor="#000000",
        linewidths=1.15,
        zorder=4,
    )
    ax.scatter(
        x_treat,
        vals_treat,
        s=40,
        marker="s",
        facecolor=pt_treat,
        edgecolor="#000000",
        linewidths=1.15,
        zorder=4,
    )

    # Asymmetric inverted-U bracket matching reference
    ax.plot(
        [0.0, 0.0, 1.0, 1.0],
        [bracket_y_left, bracket_y_top, bracket_y_top, bracket_y_right],
        color="#000000",
        linewidth=1.25,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=5,
    )

    ax.text(
        0.5,
        1.045,
        p_text,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#000000",
    )

    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(ylim)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels([])
    ax.set_yticks(yticks)
    ax.set_ylabel(ylabel, fontsize=10.5, color="#000000", labelpad=6, linespacing=1.28)

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.35, color="#000000", labelsize=10.5, pad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.set_facecolor("#FFFFFF")


def build_figure(out_png: Path):
    colors = _resolve_colors()
    edge_ctrl, pt_ctrl, edge_treat, pt_treat, _ = colors

    # Panel 1 data (n=5 per group): mean ≈ 7.18 ± 2.95 (SEM) vs 51.76 ± 8.42 (SEM)
    left_ctrl_y = [2.0, 4.5, 5.0, 5.8, 18.6]
    left_ctrl_x = [-0.20, 0.23, 0.00, -0.23, 0.00]
    left_treat_y = [25.0, 46.1, 48.2, 67.4, 72.1]
    left_treat_x = [1.00, 1.22, 0.78, 1.00, 1.00]

    # Panel 2 data (n=5 per group): mean ≈ 16.68 ± 3.27 (SEM) vs 39.86 ± 4.28 (SEM)
    right_ctrl_y = [7.2, 13.2, 15.0, 23.0, 25.0]
    right_ctrl_x = [0.00, 0.21, -0.22, 0.21, -0.22]
    right_treat_y = [30.2, 32.4, 40.2, 42.1, 54.4]
    right_treat_x = [0.78, 1.22, 1.00, 1.00, 1.00]

    fig = plt.figure(figsize=(5.11, 4.21), facecolor="#FFFFFF")

    # Manual axes positioning for 1:1 Nature layout proportions
    ax1 = fig.add_axes([0.235, 0.205, 0.225, 0.600])
    ax2 = fig.add_axes([0.700, 0.205, 0.225, 0.600])

    _draw_panel(
        ax1,
        left_ctrl_y,
        left_treat_y,
        left_ctrl_x,
        left_treat_x,
        ylim=(0, 80),
        yticks=[0, 20, 40, 60, 80],
        ylabel="目标群组中指标 A$^{+}$\n响应频率 (%)",
        p_text="$P$ = 0.0011",
        bracket_y_top=78.5,
        bracket_y_left=22.0,
        bracket_y_right=75.0,
        colors=colors,
    )

    _draw_panel(
        ax2,
        right_ctrl_y,
        right_treat_y,
        right_ctrl_x,
        right_treat_x,
        ylim=(0, 60),
        yticks=[0, 20, 40, 60],
        ylabel="目标群组中指标 B$^{+}$C$^{+}$\n响应频率 (%)",
        p_text="$P$ = 0.0027",
        bracket_y_top=58.8,
        bracket_y_left=27.8,
        bracket_y_right=56.6,
        colors=colors,
    )

    # Panel label 'f'
    fig.text(
        0.045,
        0.925,
        "f",
        fontsize=19,
        fontweight="bold",
        ha="left",
        va="top",
        color="#000000",
    )

    # Shared bottom legend
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=pt_ctrl,
            markeredgecolor="#000000",
            markeredgewidth=1.15,
            markersize=6.6,
            label="基准组",
        ),
        Line2D(
            [0],
            [0],
            marker="s",
            color="none",
            markerfacecolor=pt_treat,
            markeredgecolor="#000000",
            markeredgewidth=1.15,
            markersize=6.2,
            label="基准组 + 调控项",
        ),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.56, 0.045),
        ncol=2,
        frameon=False,
        fontsize=11.0,
        handletextpad=0.35,
        columnspacing=1.8,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
