import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (color_leader, color_follower, err_leader, err_follower, line_color, line_alpha)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else pal[0]
        lc = pal[2] if len(pal) > 2 else pal[0]
        return c1, c2, c1, c2, lc, 0.36
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c1 = cmap(0.22)
        c2 = cmap(0.76)
        lc = cmap(0.48)
        return c1, c2, c1, c2, lc, 0.36

    # Default 1:1 Nature reference swatches
    c1 = "#C1A4CC"
    c2 = "#A4D09D"
    e1 = "#A884B8"
    e2 = "#84BE7C"
    lc = "#525252"
    return c1, c2, e1, e2, lc, 0.28


def _generate_group(rng, n, left_target, right_target, left_std, right_std, corr,
                    left_skew=0.0, right_skew=0.0, outliers=None):
    """Generate paired synthetic samples matching target mean, spread, and correlation."""
    z1 = rng.normal(size=n)
    z2 = corr * z1 + np.sqrt(max(0.0, 1.0 - corr ** 2)) * rng.normal(size=n)

    if left_skew > 0:
        z1 = z1 + left_skew * (np.clip(z1, 0, None) ** 2 - 0.5)
    if right_skew > 0:
        z2 = z2 + right_skew * (np.clip(z2, 0, None) ** 2 - 0.5)

    # Standardize then scale to target std and shift to target mean
    x = (z1 - np.mean(z1)) / (np.std(z1) + 1e-12) * left_std + left_target
    y = (z2 - np.mean(z2)) / (np.std(z2) + 1e-12) * right_std + right_target

    if outliers:
        for idx, (ox, oy) in enumerate(outliers):
            if idx < n:
                x[idx] = ox
                y[idx] = oy
        # Soft re-center to preserve target means
        x += left_target - np.mean(x)
        y += right_target - np.mean(y)

    return x, y


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_lead, c_foll, e_lead, e_foll, c_line, line_alpha = _resolve_colors()
    ink = "#292929"

    rng = np.random.default_rng(2026)
    n = 36

    # 4 groups: (Leader Δθ, Leader Δd, Follower Δθ, Follower Δd)
    g0_l, g0_r = _generate_group(
        rng, n, left_target=7.10, right_target=4.30,
        left_std=2.35, right_std=1.50, corr=0.68,
        left_skew=0.35, right_skew=0.10,
        outliers=[(13.6, 7.0), (12.0, 5.8), (11.2, 5.1), (3.85, 2.2)],
    )
    g1_l, g1_r = _generate_group(
        rng, n, left_target=8.55, right_target=4.85,
        left_std=3.45, right_std=2.50, corr=0.58,
        left_skew=0.30, right_skew=0.10,
        outliers=[(17.5, 8.7), (15.3, 7.2), (14.8, 6.8), (0.75, 0.85), (-0.65, -1.50)],
    )
    g2_l, g2_r = _generate_group(
        rng, n, left_target=1.42, right_target=3.25,
        left_std=1.35, right_std=2.05, corr=0.72,
        left_skew=0.38, right_skew=0.45,
        outliers=[(5.4, 9.4), (4.6, 8.2), (3.9, 6.6), (-0.6, -0.1)],
    )
    g3_l, g3_r = _generate_group(
        rng, n, left_target=-0.38, right_target=2.75,
        left_std=1.45, right_std=2.35, corr=0.64,
        left_skew=0.12, right_skew=0.50,
        outliers=[(2.3, 10.9), (1.7, 7.9), (-2.5, -0.35), (-2.8, 0.35)],
    )

    # Ensure visual floor of slope lines stays clear of vertical '***' markers
    g0_l = np.clip(g0_l, 3.6, 13.9)
    g0_r = np.clip(g0_r, 1.1, 7.3)
    g1_r = np.clip(g1_r, -1.55, 8.9)
    g2_l = np.clip(g2_l, -0.8, 5.6)
    g2_r = np.clip(g2_r, -0.3, 9.6)
    g3_l = np.clip(g3_l, -2.9, 2.5)
    g3_r = np.clip(g3_r, -0.5, 11.1)

    groups = [(g0_l, g0_r), (g1_l, g1_r), (g2_l, g2_r), (g3_l, g3_r)]
    sig_flags = [
        (True, True),
        (True, True),
        (True, True),
        (False, True),
    ]
    x_labels = [
        "主导端 $\\Delta\\theta$",
        "主导端 $\\Delta d$",
        "跟随端 $\\Delta\\theta$",
        "跟随端 $\\Delta d$",
    ]

    # Slightly smaller aspect ratio matching reference 461x581 (AR=0.793)
    fig, ax = plt.subplots(figsize=(4.25, 5.35), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.25, right=0.94, top=0.84, bottom=0.20)

    centers = np.arange(4, dtype=float)
    offset = 0.20
    bar_w = 0.33

    # Plot bars, error bars, paired lines, and significance stars
    for i, (vl, vr) in enumerate(groups):
        xl = centers[i] - offset
        xr = centers[i] + offset

        mean_l = float(np.mean(vl))
        mean_r = float(np.mean(vr))
        sem_l = float(np.std(vl, ddof=1) / np.sqrt(len(vl)))
        sem_r = float(np.std(vr, ddof=1) / np.sqrt(len(vr)))

        # Grouped bars
        ax.bar(
            xl, mean_l, width=bar_w, color=c_lead, edgecolor="none",
            linewidth=0, zorder=2,
        )
        ax.bar(
            xr, mean_r, width=bar_w, color=c_foll, edgecolor="none",
            linewidth=0, zorder=2,
        )

        # Error bars (matching subtle T-caps on top & bottom)
        ax.errorbar(
            xl, mean_l, yerr=sem_l, fmt="none",
            ecolor=e_lead, elinewidth=1.45, capsize=3.8, capthick=1.45, zorder=3,
        )
        ax.errorbar(
            xr, mean_r, yerr=sem_r, fmt="none",
            ecolor=e_foll, elinewidth=1.45, capsize=3.8, capthick=1.45, zorder=3,
        )

        # Paired slope lines connecting left bar center to right bar center
        for a, b in zip(vl, vr):
            ax.plot(
                [xl, xr], [a, b],
                color=c_line, alpha=line_alpha, linewidth=1.25,
                solid_capstyle="round", zorder=4,
            )

        # Significance asterisks vertically centered below y=0
        sl, sr = sig_flags[i]
        star_y = -3.45
        if sl:
            ax.text(
                xl, star_y, "***",
                ha="center", va="center", rotation=90,
                fontsize=12.5, fontweight="bold", color=ink, zorder=5,
            )
        if sr:
            ax.text(
                xr, star_y, "***",
                ha="center", va="center", rotation=90,
                fontsize=12.5, fontweight="bold", color=ink, zorder=5,
            )

    # Zero baseline
    ax.axhline(0.0, color=ink, linewidth=0.9, zorder=2.5)

    # Right-aligned P-value annotation inside upper-right
    ax.text(
        1.01, 0.77,
        "***$P < 2.1 \\times 10^{-8}$,\n$P < 3.1 \\times 10^{-10}$\n角色间差异",
        transform=ax.transAxes,
        ha="right", va="top",
        fontsize=12.0, color=ink, linespacing=1.35, zorder=6,
    )

    # Legend above axes
    handles = [
        Patch(facecolor=c_lead, edgecolor="none", label="主导端选择"),
        Patch(facecolor=c_foll, edgecolor="none", label="跟随端选择"),
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.01, 0.99),
        frameon=False,
        fontsize=12.5,
        handlelength=2.1,
        handleheight=0.95,
        handletextpad=0.6,
        labelspacing=0.35,
    )

    # Axes formatting
    ax.set_xlim(-0.56, 3.56)
    ax.set_ylim(-5.0, 22.0)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_yticklabels(["0", "5", "10", "15", "20"], fontsize=12.5, color=ink)
    ax.set_xticks(centers)
    ax.set_xticklabels(
        x_labels,
        rotation=45,
        ha="right",
        va="top",
        rotation_mode="anchor",
        fontsize=12.0,
        color=ink,
    )
    ax.set_ylabel("对数优势比（缩放值）", fontsize=13.5, color=ink, labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(ink)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color(ink)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, colors=ink, pad=4)

    # Panel label 'r' at top-left matching reference
    fig.text(0.05, 0.95, "r", fontsize=21, fontweight="bold", color=ink, ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
