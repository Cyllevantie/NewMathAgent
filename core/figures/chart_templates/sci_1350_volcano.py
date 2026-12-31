import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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
    # Default reference palette matched to the original volcano scatter plot
    c_yes = "#DF7B68"   # coral-salmon (target feature: Yes)
    c_no = "#757FB4"    # slate-periwinkle blue (target feature: No)
    c_ns = "#DCDDE1"    # neutral light gray (non-significant)
    c_arrow = "#394D63" # dark slate navy for directional arrows

    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            c_yes = pal[0]
            c_no = pal[1]
            c_arrow = pal[2] if len(pal) >= 3 else pal[1]
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_yes = mcolors.to_hex(cmap(0.82))
        c_no = mcolors.to_hex(cmap(0.22))
        c_arrow = mcolors.to_hex(cmap(0.15))

    return c_yes, c_no, c_ns, c_arrow


def _generate_volcano_data(seed=202604):
    rng = np.random.default_rng(seed)

    # 1. Non-significant central volcano plume (narrow dark-gray funnel peaking near y=4.2)
    n_plume = 295
    y_plume = rng.beta(1.5, 1.35, size=n_plume) * 4.40
    half_w = 0.08 + 0.165 * y_plume
    x_plume = rng.normal(0.0, half_w * 0.65, size=n_plume)
    x_plume = np.clip(x_plume, -1.18, 1.15)
    # Tight vertical wall along the right significance boundary (x ~ 0.90..1.18)
    n_wall = 68
    y_wall = rng.uniform(1.15, 4.25, size=n_wall)
    x_wall = rng.normal(0.98, 0.10, size=n_wall)
    x_wall = np.clip(x_wall, 0.68, 1.18)

    # Extra tight core around (0, 0) -> (0, 1.4)
    n_base = 65
    y_base = rng.uniform(0.02, 1.40, size=n_base)
    x_base = rng.normal(0.0, 0.06 + 0.16 * y_base, size=n_base)

    # Sparse sub-threshold points (y < 1.3, |x| > 0.6)
    x_ns_sub = np.array([
        -7.62, -3.98, -2.85, -2.55, -2.02, -1.65, -1.25, -1.05,
        0.75, 1.15, 1.38, 1.72, 2.15, 2.42, 0.35, -0.45, -1.85, -0.82,
    ])
    y_ns_sub = np.array([
        1.02, 1.22, 0.36, 0.65, 0.92, 1.14, 0.42, 0.85,
        0.38, 0.42, 0.90, 0.84, 0.88, 0.72, 0.12, 0.18, 0.80, 0.72,
    ])
    # A few high borderline non-significant gray dots near x ~ -0.9..0.8
    x_ns_hi = np.array([-0.82, -0.36, -0.62, 0.48, 0.62, -1.28, 0.92])
    y_ns_hi = np.array([4.35, 4.12, 3.85, 3.92, 4.28, 3.45, 4.05])

    x_ns = np.concatenate([x_plume, x_wall, x_base, x_ns_sub, x_ns_hi])
    y_ns = np.concatenate([y_plume, y_wall, y_base, y_ns_sub, y_ns_hi])

    # 2. Left wing (higher in treatment group, x < -1.0, y >= 1.3)
    # Dense horizontal upper band centered around x in [-6.1, -1.5], y ~ 4.0..4.75
    n_l_top = 215
    x_l_top = rng.uniform(-6.15, -1.55, size=n_l_top)
    y_l_top = rng.normal(4.32, 0.28, size=n_l_top)
    y_l_top = np.clip(y_l_top, 3.35, 5.05)

    # Tight mid-left tapered funnel edge (x hugs [-3.2, -1.2] descending toward y=1.4)
    n_l_mid = 125
    y_l_mid = rng.uniform(1.42, 3.85, size=n_l_mid)
    x_span = -1.18 - rng.beta(1.3, 2.5, size=n_l_mid) * (1.1 + 0.60 * y_l_mid)
    x_l_mid = np.clip(x_span, -4.65, -1.12)

    # Subtle spillover around x in [0.95, 1.55], y in [2.0, 3.3] matching sparse red dots
    n_l_spill = 14
    x_l_spill = rng.uniform(0.95, 1.55, size=n_l_spill)
    y_l_spill = rng.uniform(2.05, 3.35, size=n_l_spill)

    # Far-left tail (exact landmark coordinates matching reference image)
    x_l_tail = np.array([
        -10.30, -9.95, -9.80, -8.98, -8.82, -8.48, -8.25, -8.05, -7.80,
        -7.65, -7.42, -7.30, -7.05, -6.92, -6.85, -6.62, -6.45, -6.32,
        -6.18, -5.98, -5.75, -5.45, -5.05, -4.92, -4.05, -3.72, -3.38,
        -3.15, -2.55, -2.22,
    ])
    y_l_tail = np.array([
        4.04, 5.76, 4.10, 4.42, 4.26, 3.04, 4.32, 4.92, 4.60,
        4.28, 3.50, 2.78, 4.72, 4.48, 3.74, 4.15, 4.38, 4.78,
        4.55, 4.95, 2.86, 5.75, 3.32, 2.12, 1.44, 5.02, 5.76,
        1.56, 4.84, 4.90,
    ])

    x_left_all = np.concatenate([x_l_top, x_l_mid, x_l_spill, x_l_tail])
    y_left_all = np.concatenate([y_l_top, y_l_mid, y_l_spill, y_l_tail])

    # Small fraction of "No" (blue) points on the left wing, mostly near x in [-1.9, -1.1]
    p_blue_on_left = np.where(x_left_all > -1.85, 0.28, 0.04)
    p_blue_on_left = np.where(x_left_all < -3.5, 0.0, p_blue_on_left)
    is_blue_left = rng.random(len(x_left_all)) < p_blue_on_left

    # 3. Right wing (higher in control group, x > 1.0, y >= 1.3)
    # Very dense upper-right cluster (x in [1.25, 4.6], y in [3.3, 5.25])
    n_r_top = 315
    x_r_top = 1.26 + rng.beta(1.55, 2.15, size=n_r_top) * 3.65
    y_r_top = rng.normal(4.28, 0.42, size=n_r_top)
    crest = 0.26 * np.exp(-((x_r_top - 3.0) / 1.35) ** 2)
    y_r_top = np.clip(y_r_top + crest, 3.10, 5.52)

    # Lower-right wing (x in [1.25, 4.6], y in [1.4, 3.25])
    n_r_mid = 140
    y_r_mid = rng.uniform(1.42, 3.25, size=n_r_mid)
    x_r_mid = 1.24 + rng.beta(1.35, 2.25, size=n_r_mid) * 3.45
    x_r_mid = np.clip(x_r_mid, 1.22, 4.82)

    # Far-right tail and upper outliers matching reference image
    x_r_tail = np.array([
        3.90, 3.45, 3.22, 2.78, 2.25, 4.85, 5.05, 5.22, 5.45,
        5.58, 5.75, 5.88, 6.08, 6.28, 6.45, 6.82, 7.62, 5.62,
        4.82, 4.35, 3.85, 3.32,
    ])
    y_r_tail = np.array([
        5.68, 5.48, 5.32, 5.24, 5.30, 4.82, 4.46, 4.22, 4.55,
        4.28, 3.92, 4.18, 4.38, 4.12, 4.02, 4.30, 4.32, 2.75,
        1.82, 1.66, 1.48, 1.42,
    ])

    x_right_all = np.concatenate([x_r_top, x_r_mid, x_r_tail])
    y_right_all = np.concatenate([y_r_top, y_r_mid, y_r_tail])

    # Small fraction of "Yes" (coral) points mixed into right wing
    p_red_on_right = np.where((x_right_all > 1.3) & (x_right_all < 4.5) & (y_right_all < 4.5), 0.11, 0.03)
    p_red_on_right = np.where(x_right_all > 6.5, 0.0, p_red_on_right)
    is_red_right = rng.random(len(x_right_all)) < p_red_on_right

    # A couple iconic far-right coral dots visible in reference
    x_red_extra = np.array([6.20, 3.92, 2.65, 2.38, 1.72, 1.48])
    y_red_extra = np.array([4.18, 2.48, 2.32, 3.05, 3.90, 2.78])

    # Combine into final Yes / No / Non-significant arrays
    x_yes = np.concatenate([x_left_all[~is_blue_left], x_right_all[is_red_right], x_red_extra])
    y_yes = np.concatenate([y_left_all[~is_blue_left], y_right_all[is_red_right], y_red_extra])

    x_no = np.concatenate([x_right_all[~is_red_right], x_left_all[is_blue_left]])
    y_no = np.concatenate([y_right_all[~is_red_right], y_left_all[is_blue_left]])

    return (x_ns, y_ns), (x_yes, y_yes), (x_no, y_no)


def _rgba(hex_color, alpha):
    r, g, b = mcolors.to_rgb(hex_color)
    return (r, g, b, alpha)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_yes, c_no, c_ns, c_arrow = _resolve_colors()
    (x_ns, y_ns), (x_yes, y_yes), (x_no, y_no) = _generate_volcano_data()

    # Reference dimensions: 769 x 502 (AR = 1.532)
    fig = plt.figure(figsize=(7.69, 5.02), facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.215, 0.585, 0.64])
    ax.set_facecolor("#FFFFFF")

    # Scatter layers with crisp dark rims so dense cores darken naturally like the original
    edge_col = (0.04, 0.04, 0.04, 0.94)
    ms = 19.5
    lw = 0.92

    ax.scatter(
        x_ns, y_ns, s=ms,
        facecolors=[_rgba(c_ns, 0.78)], edgecolors=[edge_col],
        linewidths=lw, zorder=2,
    )
    ax.scatter(
        x_yes, y_yes, s=ms,
        facecolors=[_rgba(c_yes, 0.80)], edgecolors=[edge_col],
        linewidths=lw, zorder=3,
    )
    ax.scatter(
        x_no, y_no, s=ms,
        facecolors=[_rgba(c_no, 0.80)], edgecolors=[edge_col],
        linewidths=lw, zorder=4,
    )

    # Interleave a small top slice of coral dots so right-side red outliers sit crisply on top
    rng_top = np.random.default_rng(7)
    top_idx = rng_top.choice(len(x_yes), size=min(55, len(x_yes)), replace=False)
    ax.scatter(
        x_yes[top_idx], y_yes[top_idx], s=ms,
        facecolors=[_rgba(c_yes, 0.84)], edgecolors=[edge_col],
        linewidths=lw, zorder=5,
    )

    # Directional arrows and localized labels at the top of the plot
    arrow_y = 7.14
    arrow_kw = dict(
        arrowstyle="-|>,head_length=0.50,head_width=0.22",
        color=c_arrow,
        lw=2.3,
        mutation_scale=11.0,
        shrinkA=0,
        shrinkB=0,
    )
    ax.annotate(
        "", xy=(-10.1, arrow_y), xytext=(-0.65, arrow_y),
        arrowprops=arrow_kw, annotation_clip=False, zorder=6,
    )
    ax.annotate(
        "", xy=(10.55, arrow_y), xytext=(1.2, arrow_y),
        arrowprops=arrow_kw, annotation_clip=False, zorder=6,
    )

    ax.text(
        -5.38, 7.36, "处理组偏高",
        ha="center", va="bottom", fontsize=11.5, color="#1A1A1A",
        clip_on=False,
    )
    ax.text(
        5.88, 7.36, "对照组偏高",
        ha="center", va="bottom", fontsize=11.5, color="#1A1A1A",
        clip_on=False,
    )

    # Axes styling matching publication aesthetics
    ax.set_xlim(-15, 10)
    ax.set_ylim(0, 8)
    ax.set_xticks([-15, -10, -5, 0, 5, 10])
    ax.set_yticks([0, 2, 4, 6, 8])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2A2A2A")
    ax.spines["bottom"].set_color("#2A2A2A")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.tick_params(
        axis="both", which="major", direction="out",
        length=5.6, width=0.92, color="#2A2A2A",
        labelsize=11.0, pad=5.5, labelcolor="#1A1A1A",
    )

    ax.set_xlabel(r"$\log_2\mathrm{FC}$", fontsize=13.5, color="#1A1A1A", labelpad=8)
    ax.set_ylabel(r"$-\log_{10}P$", fontsize=13.5, color="#1A1A1A", labelpad=9)

    # Right-side legend
    handles = [
        Line2D(
            [0], [0], marker="o", linestyle="None", markersize=5.0,
            markerfacecolor=c_yes, markeredgecolor="#111111", markeredgewidth=0.9,
            label="是",
        ),
        Line2D(
            [0], [0], marker="o", linestyle="None", markersize=5.0,
            markerfacecolor=c_no, markeredgecolor="#111111", markeredgewidth=0.9,
            label="否",
        ),
        Line2D(
            [0], [0], marker="o", linestyle="None", markersize=5.0,
            markerfacecolor=c_ns, markeredgecolor="#111111", markeredgewidth=0.9,
            label="不显著",
        ),
    ]
    leg = ax.legend(
        handles=handles,
        title="属于目标特征？",
        loc="center left",
        bbox_to_anchor=(1.015, 0.29),
        frameon=False,
        fontsize=11.5,
        title_fontsize=11.5,
        handletextpad=0.55,
        labelspacing=0.84,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")
    leg.get_title().set_color("#1A1A1A")

    # Panel identifier in upper-left margin aligned beside y=8
    fig.text(
        0.055, 0.855, "i",
        fontsize=19.0, fontweight="bold", color="#111111",
        ha="left", va="baseline",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
