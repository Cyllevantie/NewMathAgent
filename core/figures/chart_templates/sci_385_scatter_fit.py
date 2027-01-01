import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_palette:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = (list(pal) * 4)[:4]
        return {
            "base": pal[0],
            "up": pal[2],
            "down": pal[1],
            "ring": pal[3],
        }
    return {
        "base": "#006FB5",
        "up": "#29AC5E",
        "down": "#EA2C3E",
        "ring": "#B35F9B",
    }


def generate_background_points(rng):
    # Right-skewed log10 signal intensity distribution matching the dense left wedge
    n_dense = 5200
    u = rng.beta(0.62, 4.2, size=n_dense)
    x_dense = -4.80 + 3.25 * u
    # Smooth funnel spread shrinking as intensity increases
    sigma_dense = 0.08 + 0.34 * np.exp(-(x_dense + 4.80) / 0.85)
    y_dense = rng.normal(0.0, sigma_dense)

    # Extra very-low-intensity vertical wall near x in [-4.80, -4.35]
    n_wall = 2800
    x_wall = -4.80 + rng.beta(0.75, 2.2, size=n_wall) * 0.58
    y_wall = rng.laplace(0.0, 0.25, size=n_wall)
    # Trim extreme vertical tails gently
    keep_wall = (y_wall > -2.5) & (y_wall < 2.25)
    x_wall = x_wall[keep_wall]
    y_wall = y_wall[keep_wall]

    # Broad mid-to-high-intensity background scatter
    n_mid = 1400
    x_mid = -4.55 + rng.beta(1.0, 2.0, size=n_mid) * 3.05
    sigma_mid = 0.14 + 0.32 * np.exp(-(x_mid + 4.55) / 1.05)
    y_mid = rng.normal(0.0, sigma_mid)

    # Sparse unlabelled outliers in upper/lower threshold zones (exact MA visual texture)
    n_up_bg = 135
    x_up_bg = -4.27 + rng.beta(0.85, 3.0, size=n_up_bg) * 1.95
    y_up_bg = 0.58 + rng.exponential(0.28, size=n_up_bg)
    y_up_bg = np.clip(y_up_bg, 0.585, 2.25)

    n_dn_bg = 125
    x_dn_bg = -4.27 + rng.beta(0.85, 3.0, size=n_dn_bg) * 2.15
    y_dn_bg = -0.58 - rng.exponential(0.26, size=n_dn_bg)
    y_dn_bg = np.clip(y_dn_bg, -2.15, -0.585)

    # Small sparse outliers left of the significance cutoff (x < -4.28)
    n_left_out = 90
    x_lo = rng.uniform(-4.79, -4.28, size=n_left_out)
    y_lo = rng.choice([-1.0, 1.0], size=n_left_out) * (0.65 + rng.exponential(0.45, size=n_left_out))
    y_lo = np.clip(y_lo, -2.15, 1.95)

    # Hand-placed sparse unlabelled extreme dots echoing reference layout
    extra_x = np.array([
        -4.74, -4.68, -4.63, -4.55, -4.42, -4.35, -4.33,
        -4.23, -4.16, -4.13, -3.92, -3.68, -3.66, -2.19,
        -1.94, -1.73, -1.83, -1.62, -1.58, -1.75, -1.88,
        -2.08, -2.35, -2.47, -2.62, -2.86, -2.99, -2.23,
    ])
    extra_y = np.array([
        -2.70, 2.12, 1.88, 1.62, -1.96, 1.72, -1.74,
        -2.72, -2.82, -3.10, -4.48, -2.80, -3.22, -2.26,
        -0.92, -1.12, 0.43, -0.40, -0.43, 0.06, -0.22,
        0.38, 0.62, -0.60, 0.72, 1.18, 1.24, 1.26,
    ])

    xs = np.concatenate([x_dense, x_wall, x_mid, x_up_bg, x_dn_bg, x_lo, extra_x])
    ys = np.concatenate([y_dense, y_wall, y_mid, y_up_bg, y_dn_bg, y_lo, extra_y])

    # Keep inside plot bounds
    mask = (xs >= -4.79) & (xs <= -0.55) & (ys >= -5.45) & (ys <= 2.42)
    return xs[mask], ys[mask]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    rng = np.random.default_rng(20260385)

    xs, ys = generate_background_points(rng)

    # Highlighted upregulated points: (x, y, label, text_x, text_y, ha, va, has_line)
    up_points = [
        (-3.84, 2.33, "M-01", -3.77, 2.31, "left", "center", False),
        (-3.71, 1.66, "C-19", -3.63, 2.02, "left", "center", True),
        (-4.09, 1.32, "P-01", -4.18, 1.46, "right", "center", False),
        (-3.78, 1.44, "C-04", -3.64, 1.63, "left", "center", True),
        (-3.89, 1.18, "Q-02", -3.74, 1.34, "left", "center", True),
        (-3.96, 0.78, "T-10", -3.82, 1.07, "left", "center", True),
        (-4.15, 0.70, "R-06", -4.35, 1.06, "right", "center", True),
        (-4.28, 0.72, "N-04", -4.48, 1.92, "right", "center", True),
        (-4.12, 0.68, "F-05", -4.04, 1.96, "left", "center", True),
        (-3.90, 0.72, "D-04", -3.75, 0.87, "left", "center", False),
        (-3.88, 0.64, "D-02", -3.75, 0.62, "left", "center", False),
        (-3.52, 0.62, "X-12", -3.26, 1.98, "left", "center", True),
        (-3.26, 1.08, "H-03", -3.20, 1.24, "left", "center", False),
        (-3.25, 0.96, "P-02", -3.18, 0.96, "left", "center", False),
        (-3.33, 0.72, "G-02", -3.25, 0.70, "left", "center", False),
        (-2.81, 1.18, "G-01", -2.82, 1.36, "left", "center", False),
        (-2.67, 1.00, "C-06", -2.60, 1.02, "left", "center", False),
        (-2.18, 0.90, "C-08", -2.11, 0.92, "left", "center", False),
        (-0.85, 0.82, "A-01", -0.84, 1.00, "center", "bottom", False),
    ]

    # Highlighted downregulated points: (x, y, label, text_x, text_y, ha, va, has_line)
    dn_points = [
        (-4.29, -0.88, "W-02", -4.36, -0.78, "right", "center", False),
        (-4.09, -0.86, "V-13", -4.02, -0.84, "left", "center", False),
        (-3.88, -1.24, "J-03", -3.94, -1.21, "right", "center", False),
        (-4.07, -1.60, "J-05", -4.12, -1.68, "right", "center", False),
        (-4.28, -2.02, "V-09", -4.29, -2.20, "center", "top", False),
        (-3.93, -1.62, "J-04", -3.88, -1.52, "left", "center", False),
        (-3.87, -1.70, "J-06", -3.86, -1.94, "center", "top", False),
        (-3.66, -1.20, "B-02", -3.60, -1.16, "left", "center", False),
        (-3.55, -1.48, "J-02", -3.50, -1.66, "left", "center", False),
        (-3.66, -2.18, "L-32", -3.66, -2.35, "center", "top", False),
        (-3.40, -0.82, "L-01", -3.34, -0.92, "left", "center", False),
        (-3.38, -1.32, "R-08", -3.32, -1.32, "left", "center", False),
        (-3.39, -1.66, "R-18", -3.35, -1.96, "left", "center", False),
        (-3.11, -0.78, "F-01", -3.05, -0.68, "left", "center", False),
        (-3.09, -1.03, "J-01", -3.03, -1.05, "left", "center", False),
        (-3.18, -1.58, "M-02", -3.11, -1.60, "left", "center", False),
        (-2.81, -1.56, "S-04", -2.76, -1.36, "left", "center", False),
        (-2.59, -1.67, "N-07", -2.52, -1.66, "left", "center", False),
        (-2.33, -3.96, "S-01", -2.26, -3.96, "left", "center", False),
        (-2.83, -4.90, "S-02", -2.76, -4.87, "left", "center", False),
        (-2.71, -5.16, "K-01", -2.64, -5.18, "left", "center", False),
    ]

    # Exact significance boundaries matching reference MA plot
    x_cut = -4.28
    y_cut = 0.58
    up_mask = (xs >= x_cut) & (ys >= y_cut)
    dn_mask = (xs >= x_cut) & (ys <= -y_cut)
    base_mask = ~(up_mask | dn_mask)

    # Aspect ratio matches reference 914x732 (1.2486)
    fig = plt.figure(figsize=(7.6, 6.086), facecolor="#FFFFFF")
    ax = fig.add_axes([0.120, 0.138, 0.835, 0.742])
    ax.set_facecolor("#FFFFFF")

    # Zero reference dashed line
    ax.axhline(0.0, color="#555555", linestyle=(0, (6, 4.5)), linewidth=0.85, zorder=1)

    # Plot main scatter clouds (fine Nature stippled texture)
    ax.scatter(
        xs[base_mask], ys[base_mask],
        s=2.5, c=colors["base"], marker="o", linewidths=0, alpha=1.0, zorder=2, rasterized=False
    )
    ax.scatter(
        xs[up_mask], ys[up_mask],
        s=3.6, c=colors["up"], marker="o", linewidths=0, alpha=1.0, zorder=3, rasterized=False
    )
    ax.scatter(
        xs[dn_mask], ys[dn_mask],
        s=3.6, c=colors["down"], marker="o", linewidths=0, alpha=1.0, zorder=3, rasterized=False
    )

    # Plot highlighted points (solid colored core + purple open ring)
    up_x = np.array([p[0] for p in up_points])
    up_y = np.array([p[1] for p in up_points])
    dn_x = np.array([p[0] for p in dn_points])
    dn_y = np.array([p[1] for p in dn_points])

    ax.scatter(up_x, up_y, s=6.0, c=colors["up"], marker="o", linewidths=0, zorder=4)
    ax.scatter(dn_x, dn_y, s=6.0, c=colors["down"], marker="o", linewidths=0, zorder=4)
    ax.scatter(
        np.concatenate([up_x, dn_x]),
        np.concatenate([up_y, dn_y]),
        s=38, facecolors="none", edgecolors=colors["ring"], linewidths=0.95, zorder=5
    )

    # Crisp thin leader lines drawn separately from text labels for accurate layout & zero bbox bloat
    halo = [pe.withStroke(linewidth=2.0, foreground="#FFFFFF")]
    for px, py, label, tx, ty, ha, va, has_line in up_points + dn_points:
        if has_line:
            dx = tx - px
            dy = ty - py
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > 0:
                # Start slightly outside the magenta ring and end cleanly just before the text
                lx0 = px + 0.035 * (dx / dist)
                ly0 = py + 0.060 * (dy / dist)
                lx1 = tx - (0.025 if ha == "left" else (-0.025 if ha == "right" else 0.0))
                ly1 = ty - 0.08 * (dy / max(abs(dy), 1e-6))
                ax.plot([lx0, lx1], [ly0, ly1], color="#222222", linewidth=0.62, zorder=4)
        txt = ax.text(
            tx, ty, label,
            ha=ha, va=va,
            fontsize=9.1,
            fontstyle="italic",
            color="#111111",
            zorder=6,
        )
        txt.set_path_effects(halo)

    # Corner status annotations
    ax.text(
        -0.98, 2.02, "工况A\n显著上调",
        color=colors["up"], fontsize=11.0, ha="center", va="center", linespacing=1.25, zorder=6
    )
    ax.text(
        -1.02, -4.96, "基准工况\n显著上调",
        color=colors["down"], fontsize=11.0, ha="center", va="center", linespacing=1.25, zorder=6
    )

    # Axes bounds, ticks & spines
    ax.set_xlim(-4.80, -0.50)
    ax.set_ylim(-5.55, 2.45)

    ax.set_xticks([-4.5, -4.0, -3.5, -3.0, -2.5, -2.0, -1.5, -1.0])
    ax.set_yticks([-5, -4, -3, -2, -1, 0, 1, 2])
    ax.tick_params(
        axis="both", which="major", direction="in",
        top=False, right=False, length=4.8, width=0.85,
        labelsize=10.2, pad=5, colors="#111111"
    )

    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_visible(True)
        ax.spines[spine].set_color("#111111")
        ax.spines[spine].set_linewidth(0.85)

    # Localized axis titles (keep CJK outside mathtext so Microsoft YaHei renders cleanly)
    ax.set_xlabel(r"$\log_{10}$(信号强度)", fontsize=11.5, color="#111111", labelpad=8)
    ax.set_ylabel(r"$\log_{2}$(目标工况/基准工况)", fontsize=11.5, color="#111111", labelpad=8)

    # Panel label (Nature bold lowercase)
    fig.text(0.032, 0.928, "e", fontsize=19, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
