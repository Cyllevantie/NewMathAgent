import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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
    has_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_recolor:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1], True
    if os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return cmap(0.25), cmap(0.75), True
    # Exact sampled fill colors from reference image
    return "#D6B1AD", "#909090", False


def _significance_stars(p_value):
    if p_value < 0.001:
        return "***"
    if p_value < 0.01:
        return "**"
    if p_value < 0.05:
        return "*"
    return "n.s."


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_ctrl, c_exp, _ = _resolve_colors()

    # Two-group continuous response duration observations (s)
    # Group A (n=13): mean ~ 1.56, SEM ~ 0.30
    g1_y = np.array(
        [0.42, 0.50, 0.58, 0.78, 0.88, 1.08, 1.28, 1.48, 1.88, 2.08, 2.20, 3.12, 4.12],
        dtype=float,
    )
    g1_dx = np.array(
        [0.10, -0.17, 0.06, 0.16, 0.04, -0.10, -0.05, 0.02, 0.04, -0.02, 0.06, 0.00, 0.00],
        dtype=float,
    )

    # Group B (n=10): mean ~ 6.36, SEM ~ 1.22
    g2_y = np.array(
        [2.10, 2.20, 2.40, 4.42, 4.92, 5.65, 8.35, 10.10, 11.50, 12.10],
        dtype=float,
    )
    g2_dx = np.array(
        [-0.18, 0.18, 0.00, 0.00, -0.17, 0.00, 0.00, 0.00, 0.00, -0.17],
        dtype=float,
    )

    x1_center, x2_center = 0.0, 1.0
    m1, sem1 = float(np.mean(g1_y)), float(np.std(g1_y, ddof=1) / np.sqrt(len(g1_y)))
    m2, sem2 = float(np.mean(g2_y)), float(np.std(g2_y, ddof=1) / np.sqrt(len(g2_y)))

    _, p_val = stats.ttest_ind(g1_y, g2_y, equal_var=True)
    sig_label = _significance_stars(float(p_val))

    # Match reference aspect ratio 287x403 (AR=0.712) after tight bbox cropping
    fig = plt.figure(figsize=(3.05, 4.03), dpi=240, facecolor="#FFFFFF")
    # Reserve explicit axes rectangle aligned with reference proportions
    ax = fig.add_axes([0.38, 0.12, 0.48, 0.65], facecolor="#FFFFFF")

    # Scatter points
    marker_size = 140
    edge_col = "#1A1A1A"
    ax.scatter(
        x1_center + g1_dx,
        g1_y,
        s=marker_size,
        c=c_ctrl,
        edgecolors=edge_col,
        linewidths=0.75,
        zorder=3,
    )
    ax.scatter(
        x2_center + g2_dx,
        g2_y,
        s=marker_size,
        c=c_exp,
        edgecolors=edge_col,
        linewidths=0.75,
        zorder=3,
    )

    # Mean horizontal bar and SEM error bar
    line_col = "#1A1A1A"
    cap_half = 0.15
    mean_half = 0.30
    for xc, mean_v, sem_v in ((x1_center, m1, sem1), (x2_center, m2, sem2)):
        ax.plot(
            [xc - mean_half, xc + mean_half],
            [mean_v, mean_v],
            color=line_col,
            linewidth=1.05,
            solid_capstyle="butt",
            zorder=2,
        )
        ax.plot(
            [xc, xc],
            [mean_v - sem_v, mean_v + sem_v],
            color=line_col,
            linewidth=1.05,
            solid_capstyle="butt",
            zorder=2,
        )
        ax.plot(
            [xc - cap_half, xc + cap_half],
            [mean_v + sem_v, mean_v + sem_v],
            color=line_col,
            linewidth=1.05,
            solid_capstyle="butt",
            zorder=2,
        )
        ax.plot(
            [xc - cap_half, xc + cap_half],
            [mean_v - sem_v, mean_v - sem_v],
            color=line_col,
            linewidth=1.05,
            solid_capstyle="butt",
            zorder=2,
        )

    # Sample size annotations
    ax.text(
        x1_center,
        5.05,
        rf"$n = {len(g1_y)}$",
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#111111",
        zorder=4,
    )
    ax.text(
        x2_center - 0.12,
        13.05,
        rf"$n = {len(g2_y)}$",
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#111111",
        zorder=4,
    )

    # Significance bar and stars above y=14 (clip_on=False so left spine ends at 14)
    y_bar = 14.55
    ax.plot(
        [0.08, 0.92],
        [y_bar, y_bar],
        color="#111111",
        linewidth=1.0,
        solid_capstyle="butt",
        clip_on=False,
    )
    ax.text(
        0.50,
        y_bar + 0.02,
        sig_label,
        ha="center",
        va="bottom",
        fontsize=14.0,
        fontweight="bold",
        color="#111111",
        clip_on=False,
    )

    # Axes styling
    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(0, 14)
    ax.set_xticks([])
    ax.set_yticks(np.arange(0, 15, 2))
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.9, pad=5, labelsize=12.5, color="#111111")
    ax.set_ylabel("响应时长 (s)", fontsize=13.5, color="#111111", labelpad=9)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_bounds(0, 14)

    # Pad figure boundary gently so saved tight PNG preserves reference aspect ratio
    fig.canvas.draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
