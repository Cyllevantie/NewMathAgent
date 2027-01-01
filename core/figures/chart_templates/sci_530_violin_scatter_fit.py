import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (category_colors[5], violin_fill_hex, is_recolor)."""
    default_cats = ["#4E79A7", "#59A14F", "#F28E2C", "#E15759", "#B07AA1"]
    default_fill = "#D9D9D9"

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        raw_pal = list(get_palette("auto"))
        if len(raw_pal) < 5:
            raw_pal = (raw_pal * 5)[:5]
        cats = [mcolors.to_hex(c) for c in raw_pal[:5]]
        # Soft harmonious tint for violin bodies during theme recolor
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            rgb = np.array(cm(0.32)[:3])
        else:
            rgb = np.array(mcolors.to_rgb(cats[0]))
        tint_rgb = 0.62 * np.ones(3) + 0.38 * rgb
        fill = mcolors.to_hex(tint_rgb)
        return cats, fill, True

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        cats = [mcolors.to_hex(cm(v)) for v in np.linspace(0.12, 0.88, 5)]
        tint_rgb = 0.62 * np.ones(3) + 0.38 * np.array(cm(0.45)[:3])
        fill = mcolors.to_hex(tint_rgb)
        return cats, fill, True

    return default_cats, default_fill, False


def _build_synthetic_data(rng):
    """Build 5 metric distributions matching the reference violin shapes, means, and group makeup."""
    categories = [
        "关联连接",
        "主干映射（A类）",
        "主干映射（B类）",
        "局部反馈",
        "跨域桥接",
    ]
    metrics = ["指标 1", "指标 2", "指标 3", "指标 4", "指标 5"]

    # Carefully matched value arrays per category for each metric:
    # (category_index, values)
    raw = [
        # 0: ICVF-like (mean ~0.346, range [0.058, 0.520], wide bulb at ~0.40, thin lower tail)
        [
            (0, [0.520, 0.476, 0.456, 0.440, 0.422, 0.415, 0.408, 0.404, 0.401, 0.398,
                 0.395, 0.392, 0.387, 0.382, 0.376, 0.369, 0.358, 0.348, 0.342, 0.332,
                 0.320, 0.305, 0.285, 0.275, 0.244]),
            (1, [0.462, 0.457, 0.418, 0.412, 0.408, 0.402, 0.399, 0.396, 0.390, 0.381,
                 0.366, 0.344, 0.330, 0.312, 0.242, 0.236, 0.214, 0.212, 0.209]),
            (2, [0.410, 0.404, 0.400, 0.394, 0.388, 0.380, 0.362, 0.354, 0.338, 0.334,
                 0.328, 0.319, 0.298, 0.280]),
            (3, [0.326, 0.315, 0.261, 0.206, 0.194, 0.098, 0.072, 0.058]),
            (4, [0.416, 0.402, 0.349]),
        ],
        # 1: MKT-like (mean ~0.326, range [0.045, 0.486], broad upper bulb at ~0.38, narrow tail)
        [
            (0, [0.486, 0.478, 0.456, 0.436, 0.420, 0.405, 0.399, 0.396, 0.392, 0.388,
                 0.384, 0.379, 0.375, 0.368, 0.363, 0.355, 0.346, 0.336, 0.318, 0.294,
                 0.278, 0.244, 0.204, 0.186]),
            (1, [0.456, 0.450, 0.432, 0.402, 0.400, 0.397, 0.393, 0.386, 0.376, 0.360,
                 0.340, 0.325, 0.286, 0.282, 0.222, 0.165, 0.133]),
            (2, [0.402, 0.394, 0.389, 0.384, 0.374, 0.350, 0.346, 0.340, 0.334, 0.328,
                 0.324, 0.290]),
            (3, [0.214, 0.149, 0.141, 0.140, 0.054, 0.050, 0.045]),
            (4, [0.427, 0.415]),
        ],
        # 2: RTOP-like (mean ~0.288, range [0.005, 0.492], widest at ~0.34, long narrow tail)
        [
            (0, [0.492, 0.478, 0.426, 0.422, 0.414, 0.406, 0.395, 0.378, 0.366, 0.354,
                 0.346, 0.336, 0.330, 0.326, 0.323, 0.320, 0.316, 0.294, 0.284, 0.272,
                 0.258, 0.240, 0.150, 0.058]),
            (1, [0.374, 0.368, 0.362, 0.358, 0.354, 0.349, 0.342, 0.336, 0.325, 0.318,
                 0.290, 0.246, 0.210, 0.208, 0.008, 0.005]),
            (2, [0.352, 0.346, 0.336, 0.302, 0.299, 0.296, 0.291, 0.286, 0.282, 0.276,
                 0.270, 0.220]),
            (3, [0.169, 0.120, 0.114, 0.082, 0.043, 0.036]),
            (4, [0.377, 0.366]),
        ],
        # 3: MD-like (mean ~0.125, range [0.000, 0.273], clear bimodal hourglass)
        [
            (0, [0.273, 0.248, 0.236, 0.228, 0.222, 0.220, 0.218, 0.212, 0.206, 0.201,
                 0.197, 0.192, 0.186, 0.181, 0.172, 0.162, 0.145, 0.068, 0.018, 0.012,
                 0.004, 0.000]),
            (1, [0.222, 0.210, 0.198, 0.186, 0.182, 0.178, 0.166, 0.158, 0.112, 0.106,
                 0.080, 0.076, 0.068, 0.056, 0.050, 0.046, 0.028, 0.012, 0.008, 0.002]),
            (2, [0.204, 0.196, 0.188, 0.168, 0.162, 0.156, 0.152, 0.148, 0.145, 0.143,
                 0.088, 0.058]),
            (3, [0.124, 0.024, 0.021, 0.016, 0.014, 0.010, 0.007, 0.004]),
            (4, [0.184, 0.174]),
        ],
        # 4: FA-like (mean ~0.074, range [0.000, 0.174], diamond peak at ~0.075, flat base at 0)
        [
            (0, [0.174, 0.126, 0.118, 0.106, 0.098, 0.092, 0.086, 0.082, 0.078, 0.076,
                 0.074, 0.071, 0.068, 0.065, 0.062, 0.058, 0.054, 0.048, 0.026, 0.014,
                 0.008, 0.003]),
            (1, [0.168, 0.158, 0.141, 0.140, 0.138, 0.128, 0.112, 0.102, 0.094, 0.086,
                 0.076, 0.068, 0.054, 0.046, 0.004, 0.001]),
            (2, [0.106, 0.096, 0.092, 0.088, 0.084, 0.081, 0.078, 0.075, 0.071, 0.064,
                 0.056, 0.042]),
            (3, [0.060, 0.044, 0.032, 0.018, 0.014, 0.006, 0.002, 0.000]),
            (4, [0.118, 0.026]),
        ],
    ]

    datasets = []
    for metric_groups in raw:
        ys = []
        cs = []
        for c_idx, vals in metric_groups:
            ys.extend(vals)
            cs.extend([c_idx] * len(vals))
        ys = np.asarray(ys, dtype=float)
        cs = np.asarray(cs, dtype=int)
        # Shuffle draw order so overlapping points interleave naturally
        perm = rng.permutation(len(ys))
        datasets.append((ys[perm], cs[perm]))

    return metrics, categories, datasets


def main():
    rng = np.random.default_rng(42)
    metrics, categories, datasets = _build_synthetic_data(rng)
    cat_colors, violin_fill, is_recolor = _resolve_colors()

    # Match reference aspect ratio (1807 / 1238 = 1.4596) and outer whitespace after tight crop
    fig = plt.figure(figsize=(7.68, 5.00), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.155, 0.185, 0.745, 0.705], facecolor="#FFFFFF")

    max_half_width = 0.455
    bw_factors = [0.33, 0.34, 0.36, 0.36, 0.33]

    for i, (ys, cs) in enumerate(datasets):
        y_min = float(np.min(ys))
        y_max = float(np.max(ys))
        y_mean = float(np.mean(ys))

        # Mirror-free standard Gaussian KDE trimmed strictly to [y_min, y_max]
        kde = gaussian_kde(ys, bw_method=bw_factors[i])
        y_grid = np.linspace(y_min, y_max, 240)
        dens = kde(y_grid)
        d_max = float(np.max(dens))
        half_w = (dens / d_max) * max_half_width

        # Violin polygon (flat-capped at data min/max, matching ggplot2 trim=TRUE)
        x_poly = np.concatenate([i - half_w, (i + half_w)[::-1]])
        y_poly = np.concatenate([y_grid, y_grid[::-1]])
        ax.fill(
            x_poly,
            y_poly,
            facecolor=violin_fill,
            edgecolor="#000000",
            linewidth=1.15,
            zorder=1,
            joinstyle="round",
        )

        # Horizontal mean bar clipped exactly to the violin contour width at y_mean
        bar_hw = float(np.interp(y_mean, y_grid, half_w))
        ax.plot(
            [i - bar_hw, i + bar_hw],
            [y_mean, y_mean],
            color="#000000",
            linewidth=2.05,
            solid_capstyle="butt",
            zorder=2,
        )

        # Jittered scatter points constrained naturally inside/near violin envelope
        local_hw = np.interp(ys, y_grid, half_w)
        jitter_cap = np.minimum(local_hw * 0.72, 0.138)
        jitter_cap = np.where(local_hw < 0.08, np.minimum(local_hw * 0.92 + 0.018, 0.095), jitter_cap)
        raw_j = rng.uniform(-1.0, 1.0, size=len(ys))
        xs = i + raw_j * jitter_cap

        point_colors = [cat_colors[c] for c in cs]
        ax.scatter(
            xs,
            ys,
            s=38,
            c=point_colors,
            edgecolors="none",
            alpha=0.90,
            zorder=3,
            linewidths=0.0,
        )

    # Panel label "C" matching reference top-left placement
    fig.text(
        0.048,
        0.916,
        "C",
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Axes ticks, limits, and labels
    ax.set_xlim(-0.68, 4.68)
    ax.set_ylim(-0.025, 0.548)
    ax.set_xticks(np.arange(len(metrics)))
    ax.set_xticklabels(metrics, fontsize=12.0, color="#000000")
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_yticklabels(["0.0", "0.1", "0.2", "0.3", "0.4", "0.5"], fontsize=12.0, color="#000000")

    ax.set_xlabel("结构表征指标", fontsize=13.2, color="#000000", labelpad=8)
    ax.set_ylabel(r"时间效应量 ($\Delta R^2_{\mathrm{adj}}$)", fontsize=13.2, color="#000000", labelpad=7)

    # Clean classic spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.1, pad=5, colors="#000000")

    # Legend in upper-right inside axes, matching reference geometry
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markersize=8.2,
            markerfacecolor=cat_colors[idx],
            markeredgecolor="none",
            label=label,
        )
        for idx, label in enumerate(categories)
    ]
    leg = ax.legend(
        handles=handles,
        title="通道类别",
        loc="upper right",
        bbox_to_anchor=(0.965, 1.005),
        frameon=False,
        alignment="left",
        labelspacing=0.30,
        handletextpad=0.38,
        borderaxespad=0.25,
        fontsize=10.5,
    )
    leg.get_title().set_fontsize(11.0)
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color("#000000")
    leg._legend_box.align = "left"

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.34, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved: {out_png} (recolor={is_recolor})")


if __name__ == "__main__":
    main()
