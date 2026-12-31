import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np
from scipy.stats import gaussian_kde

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


def resolve_colors(n: int = 5) -> list:
    """Use exact reference colors by default; switch cleanly under theme env vars."""
    default_colors = ["#6E63A1", "#7F88C2", "#AED1C5", "#D3E27C", "#E68F62"]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= n:
            return pal[:n]
        return [pal[i % len(pal)] for i in range(n)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.14, 0.88, n)]
    return default_colors[:n]


def sample_mixture(
    rng: np.random.Generator,
    n: int,
    p_zero: float,
    mu_main: float,
    sd_main: float,
    p_mid: float = 0.0,
    mu_mid: float = 1.4,
    sd_mid: float = 0.45,
    p_high: float = 0.0,
    mu_high: float = 2.9,
    sd_high: float = 0.40,
) -> np.ndarray:
    """Generate zero-inflated multimodal signal profiles in log10(S + 1) space."""
    u = rng.random(n)
    vals = np.empty(n, dtype=float)

    m0 = u < p_zero
    m1 = (~m0) & (u < p_zero + p_mid)
    m2 = (~m0) & (~m1) & (u < p_zero + p_mid + p_high)
    m3 = (~m0) & (~m1) & (~m2)

    # Exact zero-signal baseline plus subtle near-zero scatter matching empirical distributions
    vals[m0] = np.clip(rng.normal(0.0, 0.03, size=np.sum(m0)), 0.0, 0.25)
    if np.any(m1):
        vals[m1] = rng.normal(mu_mid, sd_mid, size=np.sum(m1))
    if np.any(m2):
        vals[m2] = rng.normal(mu_high, sd_high, size=np.sum(m2))
    if np.any(m3):
        k = np.sum(m3)
        raw = rng.normal(mu_main, sd_main, size=k)
        tail_mask = rng.random(k) < 0.08
        raw[tail_mask] += rng.normal(0.28, 0.30, size=np.sum(tail_mask))
        vals[m3] = raw

    return np.clip(vals, 0.0, 3.92)


def build_datasets(n_samples: int = 3751) -> list:
    """Synthesize 4 segment panels x 5 operating-state distributions."""
    rng = np.random.default_rng(20260923)

    # Tuned so medians, quartiles, zero-bulbs, and crowns match the 20 reference violins 1:1
    # (p_zero, mu_main, sd_main, p_mid, mu_mid, sd_mid, p_high, mu_high, sd_high)
    specs = [
        (
            "0-100 单元",
            [
                (0.24, 2.22, 0.44, 0.14, 1.32, 0.42, 0.05, 2.88, 0.34),
                (0.25, 2.12, 0.43, 0.14, 1.24, 0.40, 0.04, 2.80, 0.32),
                (0.29, 2.08, 0.44, 0.14, 1.18, 0.40, 0.04, 2.75, 0.34),
                (0.41, 1.88, 0.34, 0.16, 0.92, 0.42, 0.02, 2.62, 0.30),
                (0.42, 1.82, 0.33, 0.16, 0.86, 0.40, 0.02, 2.55, 0.30),
            ],
        ),
        (
            "100-300 单元",
            [
                (0.14, 2.80, 0.35, 0.12, 1.88, 0.42, 0.04, 3.08, 0.24),
                (0.16, 2.70, 0.37, 0.13, 1.80, 0.42, 0.03, 3.00, 0.24),
                (0.20, 2.65, 0.40, 0.14, 1.72, 0.44, 0.03, 3.02, 0.25),
                (0.35, 1.98, 0.32, 0.16, 1.10, 0.42, 0.02, 2.68, 0.28),
                (0.36, 1.86, 0.32, 0.17, 1.04, 0.40, 0.015, 2.58, 0.26),
            ],
        ),
        (
            "300-500 单元",
            [
                (0.085, 3.16, 0.29, 0.10, 2.38, 0.44, 0.02, 3.38, 0.20),
                (0.095, 3.06, 0.31, 0.11, 2.25, 0.44, 0.02, 3.28, 0.21),
                (0.13, 3.12, 0.31, 0.14, 2.12, 0.45, 0.02, 3.32, 0.20),
                (0.21, 2.38, 0.33, 0.16, 1.50, 0.44, 0.02, 2.90, 0.23),
                (0.22, 2.24, 0.35, 0.16, 1.44, 0.43, 0.015, 2.82, 0.23),
            ],
        ),
        (
            "500-1000 单元",
            [
                (0.022, 3.36, 0.25, 0.075, 2.68, 0.38, 0.01, 3.55, 0.16),
                (0.025, 3.26, 0.26, 0.08, 2.58, 0.38, 0.01, 3.48, 0.16),
                (0.032, 3.33, 0.25, 0.085, 2.62, 0.38, 0.01, 3.52, 0.16),
                (0.068, 2.66, 0.30, 0.10, 2.00, 0.38, 0.01, 3.08, 0.20),
                (0.080, 2.50, 0.32, 0.10, 1.90, 0.38, 0.01, 2.94, 0.20),
            ],
        ),
    ]

    panels = []
    for title, params_list in specs:
        groups = [sample_mixture(rng, n_samples, *p) for p in params_list]
        panels.append((title, groups))
    return panels


def compute_kde_profile(data: np.ndarray, y_grid: np.ndarray, bw_scale: float = 0.165) -> np.ndarray:
    """Compute smooth density curve with fixed-scale kernel so zero lobes stay crisp."""
    # Add negligible jitter solely to keep covariance strictly positive if degenerate
    kde = gaussian_kde(data, bw_method=lambda obj: bw_scale / max(np.std(data), 1e-6))
    # Cap bandwidth softly so very wide distributions retain crisp bimodal waist
    dens = kde(y_grid)
    return dens


def draw_violin_and_box(
    ax,
    x_pos: float,
    data: np.ndarray,
    color: str,
    y_grid: np.ndarray,
    width_scale: float,
    show_stars: bool,
) -> None:
    """Draw one area-normalized violin with embedded narrow boxplot and white-center median dot."""
    dens = compute_kde_profile(data, y_grid, bw_scale=0.165)
    # Trim ultra-tiny density tails for crisp publication spires
    vmax = np.max(dens)
    keep = dens >= vmax * 0.009
    if np.any(keep):
        i0 = max(0, int(np.argmax(keep)) - 1)
        i1 = min(len(y_grid), len(y_grid) - int(np.argmax(keep[::-1])) + 1)
    else:
        i0, i1 = 0, len(y_grid)

    y_sub = y_grid[i0:i1]
    w_sub = np.minimum(dens[i0:i1] * width_scale, 0.455)
    w_sub[0] = 0.0
    w_sub[-1] = 0.0

    xs = np.concatenate([x_pos - w_sub, (x_pos + w_sub)[::-1]])
    ys = np.concatenate([y_sub, y_sub[::-1]])
    poly = Polygon(
        np.column_stack([xs, ys]),
        closed=True,
        facecolor=color,
        edgecolor="#323134",
        linewidth=1.0,
        zorder=2,
    )
    ax.add_patch(poly)

    # Embedded boxplot stats
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    in_whisk = data[(data >= lo_fence) & (data <= hi_fence)]
    w_lo = float(np.min(in_whisk)) if len(in_whisk) else float(q1)
    w_hi = min(float(np.max(in_whisk)) if len(in_whisk) else float(q3), 3.60 if show_stars else 3.85)

    # Minimal subtle outlier markers matching panel 4 faint stem points
    outliers = data[data < lo_fence]
    if len(outliers) > 0:
        out_q = np.quantile(outliers, [0.15, 0.85]) if len(outliers) > 3 else outliers[:2]
        ax.scatter(
            np.full_like(out_q, x_pos),
            out_q,
            s=8.5,
            marker="D",
            facecolors=color,
            edgecolors="#303030",
            linewidths=0.55,
            zorder=3.2,
        )

    # Whisker line
    ax.plot([x_pos, x_pos], [w_lo, w_hi], color="#262626", linewidth=1.0, zorder=3.5)

    # Narrow shaded box (semi-transparent dark wash over violin fill)
    box_w = 0.175
    box_h = max(q3 - q1, 0.04)
    rect_bg = Rectangle(
        (x_pos - box_w / 2.0, q1),
        box_w,
        box_h,
        facecolor="#1C1C1E",
        edgecolor="none",
        alpha=0.18,
        zorder=4.0,
    )
    rect_fg = Rectangle(
        (x_pos - box_w / 2.0, q1),
        box_w,
        box_h,
        facecolor="none",
        edgecolor="#1E1E20",
        linewidth=1.1,
        zorder=4.2,
    )
    ax.add_patch(rect_bg)
    ax.add_patch(rect_fg)

    # Median marker: crisp white square with bold black border
    ax.plot(
        [x_pos],
        [med],
        marker="s",
        markersize=4.5,
        markerfacecolor="#FFFFFF",
        markeredgecolor="#141414",
        markeredgewidth=1.55,
        linestyle="none",
        zorder=5.0,
    )

    if show_stars:
        ax.text(
            x_pos,
            3.86,
            "****",
            ha="center",
            va="center",
            fontsize=7.8,
            color="#202020",
            fontweight="bold",
            zorder=6.0,
        )


def draw_schematic(fig) -> None:
    """Draw the top segment schematic bar, break mark, and dashed zoom lines."""
    ax_s = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax_s.set_xlim(0.0, 1.0)
    ax_s.set_ylim(0.0, 1.0)
    ax_s.axis("off")

    # Panel letter
    ax_s.text(0.068, 0.916, "E", ha="center", va="center", fontsize=19.0, fontweight="bold", color="#181818")

    # Gray main segment bar & short trailing terminal bar
    bar_y, bar_h = 0.824, 0.070
    main_x0, main_w = 0.348, 0.376
    end_x0, end_w = 0.768, 0.056

    ax_s.add_patch(Rectangle((main_x0, bar_y), main_w, bar_h, facecolor="#E0E0E0", edgecolor="none"))
    ax_s.add_patch(Rectangle((end_x0, bar_y), end_w, bar_h, facecolor="#E0E0E0", edgecolor="none"))

    # Schematic labels (fully Chinese & domain-desensitized)
    ax_s.text(
        main_x0 + main_w / 2.0,
        bar_y + bar_h / 2.0,
        "目标区段",
        ha="center",
        va="center",
        fontsize=13.2,
        fontweight="bold",
        color="#181818",
    )
    ax_s.text(main_x0, 0.915, "起点", ha="center", va="center", fontsize=11.8, fontweight="bold", color="#181818")
    ax_s.text(main_x0 + main_w, 0.915, "1000", ha="center", va="center", fontsize=11.8, fontweight="bold", color="#181818")
    ax_s.text(end_x0 + end_w / 2.0, 0.915, "终点", ha="center", va="center", fontsize=11.8, fontweight="bold", color="#181818")

    # Axis break connector (horizontal bridge + double diagonal slashes)
    ym = bar_y + bar_h / 2.0
    ax_s.plot([main_x0 + main_w + 0.002, end_x0 - 0.002], [ym, ym], color="#181818", linewidth=1.75)
    for cx in (0.742, 0.752):
        ax_s.plot([cx - 0.006, cx + 0.006], [ym + 0.023, ym - 0.023], color="#181818", linewidth=1.75)

    # Dashed zoom lines to outer top corners of the 2x2 subplot grid
    ax_s.plot(
        [main_x0 - 0.002, 0.146],
        [bar_y + 0.002, 0.728],
        color="#1A1A1A",
        linewidth=1.65,
        linestyle=(0, (5.2, 3.6)),
    )
    ax_s.plot(
        [main_x0 + main_w + 0.002, 0.946],
        [bar_y + 0.002, 0.728],
        color="#1A1A1A",
        linewidth=1.65,
        linestyle=(0, (5.2, 3.6)),
    )

    # Shared Y-axis label split into two single-line calls to avoid mathtext+newline rotation drift
    ax_s.text(
        0.053,
        0.413,
        "$\\log_{10}$ 累计信号",
        ha="center",
        va="center",
        rotation=90,
        rotation_mode="anchor",
        fontsize=12.4,
        fontweight="bold",
        color="#1A1A1A",
    )
    ax_s.text(
        0.080,
        0.413,
        "响应强度 +1",
        ha="center",
        va="center",
        rotation=90,
        rotation_mode="anchor",
        fontsize=12.4,
        fontweight="bold",
        color="#1A1A1A",
    )

    # Left condition label aligned with bottom x-tick labels
    ax_s.text(0.128, 0.077, "工况", ha="right", va="center", fontsize=11.8, fontweight="bold", color="#1A1A1A")

    # Sample count annotation bottom-right
    ax_s.text(0.946, 0.022, "n=3751", ha="right", va="bottom", fontsize=11.6, fontweight="bold", color="#181818")


def main() -> None:
    colors = resolve_colors(5)
    panels = build_datasets(3751)
    y_grid = np.linspace(-0.42, 4.02, 340)

    # Precompute width scale gently so plump crowns match Mol Cell scale without shrinking
    max_dens = 0.0
    for _, groups in panels:
        for g in groups:
            d = compute_kde_profile(g, y_grid, bw_scale=0.165)
            max_dens = max(max_dens, float(np.max(d)))
    width_scale = 0.455 / max(0.72 * max_dens, 1e-6)

    fig = plt.figure(figsize=(9.6, 5.91), facecolor="#FFFFFF")

    # 2x2 subplot layout matched 1:1 to reference geometry (960x591)
    # Columns: left=[0.146..0.533], right=[0.558..0.945] (width=0.387 each, gap=0.025)
    # Rows: top=[0.448..0.720], bottom=[0.106..0.378] (height=0.272 each, gap=0.070)
    rects = [
        [0.146, 0.448, 0.387, 0.272],
        [0.559, 0.448, 0.387, 0.272],
        [0.146, 0.106, 0.387, 0.272],
        [0.559, 0.106, 0.387, 0.272],
    ]
    x_positions = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    x_labels = ["对照", "10分", "30分", "2时", "6时"]

    for idx, (title, groups) in enumerate(panels):
        ax = fig.add_axes(rects[idx])
        ax.set_facecolor("#FFFFFF")
        is_left = idx % 2 == 0
        is_bottom = idx >= 2

        for j, (xp, grp, col) in enumerate(zip(x_positions, groups, colors)):
            draw_violin_and_box(
                ax,
                float(xp),
                grp,
                col,
                y_grid,
                width_scale=width_scale,
                show_stars=(j >= 1),
            )

        ax.set_title(title, fontsize=12.2, fontweight="bold", color="#1A1A1A", pad=5.5)
        ax.set_xlim(0.42, 5.58)
        ax.set_ylim(-0.48, 4.28)
        ax.set_xticks(x_positions)
        ax.set_yticks([0, 1, 2, 3, 4])

        if is_bottom:
            ax.set_xticklabels(x_labels, fontsize=11.2, fontweight="bold", color="#1A1A1A")
        else:
            ax.set_xticklabels([])

        if is_left:
            ax.set_yticklabels(["0", "1", "2", "3", "4"], fontsize=11.0, fontweight="bold", color="#1A1A1A")
        else:
            ax.set_yticklabels([])

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=3.4,
            width=0.95,
            colors="#2B2B2B",
            pad=4.0,
        )
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.95)
            sp.set_color("#363636")

    draw_schematic(fig)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d09237.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use fixed canvas size (no bbox_inches='tight' cropping distortion) or tight with full-fig axes
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
