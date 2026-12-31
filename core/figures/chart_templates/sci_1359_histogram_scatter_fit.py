import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _resolve_colors():
    """Return palette dict; strictly exact reference colors by default."""
    default = {
        "bg": "#EAEAEA",
        "grid": "#FFFFFF",
        "scatter": "#AE5557",
        "ref_black": "#0A0A0A",
        "ref_blue": "#285090",
        "hist_fill": "#555757",
        "hist_edge": "#333535",
        "spine": "#1A1A1A",
        "text": "#111111",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_scatter = mcolors.to_hex(cmap(0.22))
        c_blue = mcolors.to_hex(cmap(0.78))
        c_hist = mcolors.to_hex(cmap(0.50))
        rgb_bg = 0.88 * np.array([1.0, 1.0, 1.0]) + 0.12 * np.array(cmap(0.65)[:3])
        c_edge = mcolors.to_hex(np.clip(np.array(mcolors.to_rgb(c_hist)) * 0.65, 0, 1))
        return {
            **default,
            "bg": mcolors.to_hex(np.clip(rgb_bg, 0, 1)),
            "scatter": c_scatter,
            "ref_black": mcolors.to_hex(cmap(0.92)),
            "ref_blue": c_blue,
            "hist_fill": c_hist,
            "hist_edge": c_edge,
        }

    if pal_name or custom_raw:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#285090", "#555757"]
        c_scatter = pal[0]
        c_blue = pal[1]
        c_hist = pal[2]
        c_ref_dark = pal[3] if len(pal) > 3 else pal[1]
        rgb_bg = 0.86 * np.array([1.0, 1.0, 1.0]) + 0.14 * np.array(mcolors.to_rgb(c_blue))
        c_edge = mcolors.to_hex(np.clip(np.array(mcolors.to_rgb(c_hist)) * 0.65, 0, 1))
        return {
            **default,
            "bg": mcolors.to_hex(np.clip(rgb_bg, 0, 1)),
            "scatter": c_scatter,
            "ref_black": c_ref_dark,
            "ref_blue": c_blue,
            "hist_fill": c_hist,
            "hist_edge": c_edge,
        }

    return default


def _generate_data():
    """Synthesize deterministic paired model scores matching the reference joint & marginal distributions."""
    rng = np.random.default_rng(20250890)
    xs_list = []
    ys_list = []

    # 1. Tight near-diagonal cluster around 0.50-0.66
    n1 = 68
    x1 = rng.normal(0.575, 0.048, n1)
    x1 = np.clip(x1, 0.48, 0.69)
    y1 = x1 + rng.exponential(0.032, n1) + rng.normal(0.0, 0.008, n1)
    xs_list.append(x1)
    ys_list.append(y1)

    # 2. Mid-to-high upward improvement cloud (x in 0.49-0.72, lifted strongly above y=x)
    n2 = 44
    x2 = rng.normal(0.615, 0.062, n2)
    x2 = np.clip(x2, 0.48, 0.74)
    y2 = x2 + rng.uniform(0.06, 0.25, n2)
    xs_list.append(x2)
    ys_list.append(y2)

    # 3. High-y plateau cluster (x in 0.49-0.74, y in 0.88-0.985) creating the strong upper peak in y-hist
    n3 = 26
    x3 = rng.uniform(0.495, 0.74, n3)
    y3 = rng.uniform(0.885, 0.982, n3)
    xs_list.append(x3)
    ys_list.append(y3)

    # 4. High-x, high-y tight diagonal cluster (0.89-0.99) creating sharp peak in both histograms
    n4 = 30
    x4 = rng.normal(0.922, 0.016, n4)
    x4 = np.clip(x4, 0.892, 0.985)
    y4 = x4 + rng.normal(0.015, 0.020, n4)
    y4 = np.clip(y4, 0.875, 0.992)
    xs_list.append(x4)
    ys_list.append(y4)
    # Extra top-right tip points approaching (0.99, 0.99)
    x4_tip = np.array([0.955, 0.968, 0.976, 0.986, 0.991])
    y4_tip = np.array([0.960, 0.972, 0.982, 0.988, 0.992])
    xs_list.append(x4_tip)
    ys_list.append(y4_tip)

    # 5. Sparse bridge along 0.75-0.88 near diagonal
    n5 = 21
    x5 = rng.uniform(0.75, 0.88, n5)
    y5 = x5 + rng.normal(0.024, 0.032, n5)
    xs_list.append(x5)
    ys_list.append(y5)

    # 6. Lower-left cluster near 0.38-0.45 (stops before 0.46 to keep slight gap below 0.50 in y-hist)
    n6 = 16
    x6 = rng.normal(0.410, 0.022, n6)
    x6 = np.clip(x6, 0.365, 0.455)
    y6 = np.clip(x6 + rng.normal(0.008, 0.022, n6), 0.365, 0.450)
    xs_list.append(x6)
    ys_list.append(y6)

    # 7. Handful of low-x points with vertical lift (matching visible dots near x=0.30-0.47)
    x7 = np.array([0.305, 0.326, 0.332, 0.362, 0.372, 0.391, 0.392, 0.395, 0.422, 0.425, 0.449, 0.468, 0.483])
    y7 = np.array([0.421, 0.325, 0.354, 0.445, 0.726, 0.656, 0.535, 0.888, 0.531, 0.938, 0.594, 0.861, 0.812])
    xs_list.append(x7)
    ys_list.append(y7)

    # 8. Small set of points just below the diagonal (x > y)
    x8 = np.array([0.392, 0.420, 0.480, 0.722, 0.802, 0.928])
    y8 = np.array([0.368, 0.393, 0.442, 0.665, 0.778, 0.875])
    xs_list.append(x8)
    ys_list.append(y8)

    # 9. Extra high-end bridge near 0.80-0.88, y=0.90-0.97
    x9 = np.array([0.812, 0.858, 0.872, 0.896, 0.916, 0.935])
    y9 = np.array([0.948, 0.970, 0.912, 0.905, 0.978, 0.955])
    xs_list.append(x9)
    ys_list.append(y9)

    x = np.concatenate(xs_list)
    y = np.concatenate(ys_list)
    x = np.clip(x, 0.295, 0.995)
    y = np.clip(y, 0.315, 0.995)
    return x, y


def build_figure():
    colors = _resolve_colors()
    x, y = _generate_data()

    # Figure AR close to reference (751x744 => 1.009)
    fig = plt.figure(figsize=(6.20, 6.14), dpi=240, facecolor="#FFFFFF")

    # Explicit normalized layout matching the reference proportions closely
    left = 0.205
    bottom = 0.165
    width = 0.618
    height = 0.648  # Slightly taller than width visually matching ggplot panel in reference
    gap = 0.012
    hist_size_top = 0.128
    hist_size_right = 0.122

    ax_main = fig.add_axes([left, bottom, width, height], facecolor=colors["bg"])
    ax_top = fig.add_axes([left, bottom + height + gap, width, hist_size_top], facecolor="none")
    ax_right = fig.add_axes([left + width + gap, bottom, hist_size_right, height], facecolor="none")

    # Limits matching reference padding around [0, 1]
    lim_lo, lim_hi = -0.045, 1.045
    ax_main.set_xlim(lim_lo, lim_hi)
    ax_main.set_ylim(lim_lo, lim_hi)

    # Major and minor ticks / white ggplot-style grid lines
    major_ticks = [0.0, 0.25, 0.50, 0.75, 1.00]
    minor_ticks = [0.125, 0.375, 0.625, 0.875]

    for t in major_ticks:
        ax_main.axhline(t, color=colors["grid"], linewidth=1.15, zorder=1)
        ax_main.axvline(t, color=colors["grid"], linewidth=1.15, zorder=1)
    for t in minor_ticks:
        ax_main.axhline(t, color=colors["grid"], linewidth=0.60, zorder=1)
        ax_main.axvline(t, color=colors["grid"], linewidth=0.60, zorder=1)

    # Reference dashed lines (zorder=2, behind scatter points just like reference)
    dash_pattern = (0, (5.8, 3.6))
    lw_ref = 2.65
    ax_main.plot(
        [lim_lo, lim_hi],
        [lim_lo, lim_hi],
        color=colors["ref_black"],
        linestyle=dash_pattern,
        linewidth=lw_ref,
        zorder=2,
        solid_capstyle="butt",
    )
    ax_main.axvline(0.50, color=colors["ref_black"], linestyle=dash_pattern, linewidth=lw_ref, zorder=2)
    ax_main.axhline(0.50, color=colors["ref_black"], linestyle=dash_pattern, linewidth=lw_ref, zorder=2)
    ax_main.axvline(0.80, color=colors["ref_blue"], linestyle=dash_pattern, linewidth=lw_ref, zorder=2)
    ax_main.axhline(0.80, color=colors["ref_blue"], linestyle=dash_pattern, linewidth=lw_ref, zorder=2)

    # Scatter points (zorder=4, on top of dashed lines)
    ax_main.scatter(
        x,
        y,
        s=34,
        c=colors["scatter"],
        edgecolors="none",
        alpha=0.96,
        zorder=4,
    )

    # Axes formatting
    ax_main.set_xticks(major_ticks)
    ax_main.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=13.5, color=colors["text"])
    ax_main.set_yticks(major_ticks)
    ax_main.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=13.5, color=colors["text"])
    ax_main.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, pad=6, color=colors["spine"])

    for sp in ax_main.spines.values():
        sp.set_visible(True)
        sp.set_color(colors["spine"])
        sp.set_linewidth(0.95)

    ax_main.set_xlabel("基准模型 A 综合评分", fontsize=15.0, labelpad=10, color=colors["text"])
    ax_main.set_ylabel("改进模型 B 综合评分", fontsize=15.0, labelpad=10, color=colors["text"])

    # Marginal histograms (shared bin edges across [0.0, 1.0])
    bins = np.linspace(0.0, 1.0, 30)
    counts_x, edges_x = np.histogram(x, bins=bins)
    counts_y, edges_y = np.histogram(y, bins=bins)

    ax_top.bar(
        edges_x[:-1],
        counts_x,
        width=np.diff(edges_x),
        align="edge",
        color=colors["hist_fill"],
        edgecolor=colors["hist_edge"],
        linewidth=0.55,
    )
    ax_top.plot([0.0, 1.0], [0.0, 0.0], color=colors["hist_edge"], linewidth=0.55, clip_on=False)
    ax_top.set_xlim(lim_lo, lim_hi)
    ax_top.set_ylim(0, counts_x.max() * 1.08)
    ax_top.axis("off")

    ax_right.barh(
        edges_y[:-1],
        counts_y,
        height=np.diff(edges_y),
        align="edge",
        color=colors["hist_fill"],
        edgecolor=colors["hist_edge"],
        linewidth=0.55,
    )
    ax_right.plot([0.0, 0.0], [0.0, 1.0], color=colors["hist_edge"], linewidth=0.55, clip_on=False)
    ax_right.set_ylim(lim_lo, lim_hi)
    ax_right.set_xlim(0, counts_y.max() * 1.08)
    ax_right.axis("off")

    # Panel label 'a' and top-left condition subtitle (Chinese localized & domain-desensitized)
    fig.text(
        0.052,
        0.896,
        "a",
        fontsize=20.5,
        fontweight="bold",
        color="#000000",
        va="top",
        ha="left",
    )
    fig.text(
        left + 0.022,
        bottom + height + gap + 0.036,
        "完整序列",
        fontsize=13.5,
        fontweight="normal",
        color=colors["text"],
        va="bottom",
        ha="left",
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
