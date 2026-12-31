import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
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
    """Return (accent_color, bg_dot_color, bg_alpha) respecting theme recolor env vars."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.80), cmap(0.25), 0.58
    if pal_name or custom_cols:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return pal[0], pal[1], 0.52
        if pal:
            return pal[0], "#9DBEF3", 0.52
    # Exact reference swatches (slightly punchier cornflower blue for CJK title weight)
    return "#5F9AF7", "#C8CACC", 0.90


def _generate_volcano_data(seed: int = 202509):
    rng = np.random.default_rng(seed)

    # 1. Background grey distribution matching the asymmetric V-shaped plume
    #    with a slightly denser/steeper right shoulder and heavy ceiling at y=300
    bg_x_parts = []
    bg_y_parts = []

    # Central dense base around x=0, y=0..90
    n_base = 1750
    bx = rng.normal(0.0, 0.28, n_base)
    by = np.abs(rng.normal(0.0, 26.0, n_base)) + (np.abs(bx) ** 1.35) * 65.0
    bg_x_parts.append(bx)
    bg_y_parts.append(by)

    # Tight floor strip right on y=0 (clean rounded base, no gap below y=0)
    n_floor = 580
    fx = rng.normal(0.0, 0.24, n_floor)
    fy = rng.uniform(0.0, 3.2, n_floor)
    bg_x_parts.append(fx)
    bg_y_parts.append(fy)

    # Left arm (spread smoothly from x=-0.35 to -2.6, y=20..300)
    n_left = 1080
    t_l = rng.beta(1.45, 1.32, n_left)
    ly = 18.0 + t_l * 282.0
    lx_center = -0.36 - 1.28 * (t_l ** 1.35)
    lx_spread = 0.23 + 0.36 * t_l
    lx = lx_center + rng.normal(0.0, lx_spread, n_left)
    bg_x_parts.append(lx)
    bg_y_parts.append(ly)

    # Left outer sparse scatter
    n_lout = 180
    lox = rng.uniform(-2.7, -0.8, n_lout)
    loy = rng.uniform(45.0, 298.0, n_lout)
    bg_x_parts.append(lox)
    bg_y_parts.append(loy)

    # Right dense column / curved shoulder (x=0.35..1.15, y=30..300)
    n_rcol = 1450
    t_r = rng.beta(1.25, 1.25, n_rcol)
    ry = 20.0 + t_r * 280.0
    rx_center = 0.36 + 0.48 * (t_r ** 0.85) + 0.14 * np.sin(t_r * np.pi)
    rx_spread = 0.16 + 0.12 * t_r
    rx = rx_center + rng.normal(0.0, rx_spread, n_rcol)
    bg_x_parts.append(rx)
    bg_y_parts.append(ry)

    # Right mid-outer fan
    n_rout = 260
    rox = rng.uniform(0.65, 1.85, n_rout)
    roy = rng.uniform(35.0, 275.0, n_rout)
    mask_ro = roy > 55.0 + 40.0 * (rox - 0.65)
    bg_x_parts.append(rox[mask_ro])
    bg_y_parts.append(roy[mask_ro])

    # Narrow central valley bridge around x=0, y=15..110 (slightly sparse above 100)
    n_mid = 260
    mx = rng.normal(0.02, 0.20, n_mid)
    my = rng.uniform(10.0, 115.0, n_mid)
    bg_x_parts.append(mx)
    bg_y_parts.append(my)

    # Upper ceiling band at y=300 (left and right saturated points)
    n_cap_l = 175
    clx = rng.uniform(-3.0, -0.35, n_cap_l)
    cly = np.full(n_cap_l, 300.0)
    bg_x_parts.append(clx)
    bg_y_parts.append(cly)

    n_cap_r = 210
    crx = rng.uniform(0.62, 3.0, n_cap_r)
    cry = np.full(n_cap_r, 300.0)
    bg_x_parts.append(crx)
    bg_y_parts.append(cry)

    # A subtle discrete tie row near y≈4.5 on the right (x=1.45..2.05) + sparse far outliers
    n_tie = 14
    tx = rng.uniform(1.48, 2.08, n_tie)
    ty = np.full(n_tie, 4.6)
    bg_x_parts.append(tx)
    bg_y_parts.append(ty)

    out_x = np.array([-2.98, -2.96, -2.95, 2.98, 2.75, 1.98, 1.59, 1.12, 0.96, -1.72, -1.16])
    out_y = np.array([146.5, 300.0, 300.0, 113.0, 25.0, 92.0, 29.0, 25.0, 2.0, 3.5, 2.0])
    bg_x_parts.append(out_x)
    bg_y_parts.append(out_y)

    bg_x = np.concatenate(bg_x_parts)
    bg_y = np.concatenate(bg_y_parts)

    # Keep the interior lower-middle sides clean like the reference (clear V notch)
    keep = np.ones_like(bg_x, dtype=bool)
    # Remove stray high points right in the middle valley x in (-0.28, 0.25), y > 135
    keep &= ~((bg_x > -0.26) & (bg_x < 0.24) & (bg_y > 140.0) & (rng.random(len(bg_x)) < 0.92))
    # Keep bottom outer corners nearly empty
    keep &= ~((bg_x < -1.25) & (bg_y < 42.0) & (rng.random(len(bg_x)) < 0.94))
    keep &= ~((bg_x > 1.05) & (bg_y < 38.0) & (bg_y > 7.0) & (rng.random(len(bg_x)) < 0.93))
    # Keep far right mid-empty except occasional outliers
    keep &= ~((bg_x > 1.65) & (bg_y < 292.0) & (bg_y > 15.0) & (rng.random(len(bg_x)) < 0.88))

    bg_x = np.clip(bg_x[keep], -3.0, 3.0)
    bg_y = np.clip(bg_y[keep], 0.0, 300.0)

    # 2. Highlighted pathway/module feature dots (blue in default mode)
    hl_x_parts = []
    hl_y_parts = []

    # Tight base cluster at y=0..4.5, x in [-0.26, 0.22]
    n_hb = 82
    hl_x_parts.append(rng.normal(-0.01, 0.12, n_hb))
    hl_y_parts.append(rng.uniform(0.0, 4.2, n_hb))

    # Central low-mid cloud (y=6..90, denser right around x=0..0.28 like reference)
    n_hc = 85
    hl_x_parts.append(rng.normal(0.05, 0.18, n_hc))
    hl_y_parts.append(rng.uniform(6.0, 88.0, n_hc))

    # Right shoulder blue dots (y=50..235)
    n_hr = 34
    tr = rng.uniform(0.0, 1.0, n_hr)
    hl_x_parts.append(0.32 + 0.56 * tr + rng.normal(0.0, 0.14, n_hr))
    hl_y_parts.append(52.0 + 178.0 * tr + rng.normal(0.0, 18.0, n_hr))

    # Left arm scattered blue dots
    n_hl = 19
    tl = rng.uniform(0.0, 1.0, n_hl)
    hl_x_parts.append(-0.38 - 1.55 * tl + rng.normal(0.0, 0.18, n_hl))
    hl_y_parts.append(18.0 + 215.0 * tl + rng.normal(0.0, 22.0, n_hl))

    # Exact key dots along ceiling & interior (matching labeled positions and prominent blue dots)
    key_hl_x = np.array([
        -1.95, -1.49, -1.35, -1.01, -0.58, -1.10, -2.15, -1.45,
        0.99, 1.04, 1.30, 1.40, 1.50, 1.66, 1.75, 1.88, 2.09, 2.25, 2.34, 2.52, 2.60, 2.97,
        1.34, 1.02, 0.54, 1.48, 0.48, 1.68, 1.15, 0.89, 1.01, 0.62, 0.43,
    ])
    key_hl_y = np.array([
        300.0, 300.0, 300.0, 300.0, 189.0, 222.0, 231.0, 195.0,
        300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0, 300.0,
        267.0, 139.0, 138.0, 111.0, 50.0, 77.0, 227.0, 198.0, 160.0, 175.0, 166.0,
    ])
    hl_x_parts.append(key_hl_x)
    hl_y_parts.append(key_hl_y)

    hl_x = np.clip(np.concatenate(hl_x_parts), -3.0, 3.0)
    hl_y = np.clip(np.concatenate(hl_y_parts), 0.0, 300.0)

    return bg_x, bg_y, hl_x, hl_y


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    accent_color, bg_dot_color, bg_alpha = _resolve_colors()
    bg_x, bg_y, hl_x, hl_y = _generate_volcano_data()

    fig = plt.figure(figsize=(6.4, 6.24), facecolor="#FFFFFF")
    ax = fig.add_axes([0.195, 0.166, 0.768, 0.648], facecolor="#FFFFFF")

    # Background grey scatter
    ax.scatter(
        bg_x,
        bg_y,
        s=9.5,
        c=[bg_dot_color],
        alpha=bg_alpha,
        edgecolors="none",
        linewidths=0,
        zorder=2,
        rasterized=False,
    )

    # Highlighted blue scatter
    ax.scatter(
        hl_x,
        hl_y,
        s=18.5,
        c=[accent_color],
        alpha=0.96,
        edgecolors="none",
        linewidths=0,
        zorder=3,
        rasterized=False,
    )

    # Threshold dashed lines
    dash_color = "#222325"
    ax.axvline(-0.3, color=dash_color, linestyle=(0, (4.2, 3.2)), linewidth=1.05, zorder=4)
    ax.axvline(0.3, color=dash_color, linestyle=(0, (4.2, 3.2)), linewidth=1.05, zorder=4)
    ax.axhline(10.0, color=dash_color, linestyle=(0, (4.2, 3.2)), linewidth=1.05, zorder=4)

    # Annotations drawn with separate leader lines and text artists so text bboxes
    # reflect only the glyph area (zero false line-box overlap) and lines never cross glyphs.
    # Format: (label, text_xy, line_start_xy_or_None, line_end_xy_or_None)
    annotations = [
        # Left side (5)
        ("节点01", (-2.56, 276.0), (-2.69, 285.0), (-2.94, 299.0)),
        ("节点02", (-1.56, 276.0), (-1.71, 285.0), (-1.94, 299.0)),
        ("节点03", (-1.76, 238.0), None, None),
        ("节点04", (-0.64, 238.0), (-0.82, 248.0), (-1.34, 299.0)),
        ("节点05", (-2.60, 124.0), (-2.74, 132.5), (-2.97, 145.5)),
        # Right side (11)
        ("指标01", (0.45, 278.0), (0.68, 286.0), (0.98, 299.0)),
        ("指标02", (1.76, 281.0), None, None),
        ("指标03", (0.86, 242.0), (1.06, 250.5), (1.32, 265.5)),
        ("指标04", (2.46, 276.0), (2.63, 285.0), (2.78, 299.0)),
        ("指标05", (1.76, 242.0), (2.05, 251.0), (2.82, 299.0)),
        ("指标06", (1.72, 204.0), (2.00, 213.0), (2.94, 299.0)),
        ("指标07", (2.64, 204.0), (2.72, 214.0), (2.99, 299.0)),
        ("指标08", (1.42, 165.0), (1.27, 157.0), (1.03, 140.5)),
        ("指标09", (0.14, 116.0), (0.37, 125.0), (0.52, 136.5)),
        ("指标10", (1.88, 88.0), (1.70, 96.5), (1.49, 109.5)),
        ("指标11", (0.14, 30.0), (0.35, 38.5), (0.47, 48.5)),
    ]

    halo = [pe.withStroke(linewidth=2.3, foreground="#FFFFFF", alpha=0.90)]
    for label, text_xy, p_start, p_end in annotations:
        if p_start is not None and p_end is not None:
            ax.plot(
                [p_start[0], p_end[0]],
                [p_start[1], p_end[1]],
                color="#1E1F21",
                linewidth=0.88,
                solid_capstyle="round",
                zorder=5,
            )
        ax.text(
            text_xy[0],
            text_xy[1],
            label,
            fontsize=9.3,
            color="#1E1F21",
            ha="center",
            va="center",
            path_effects=halo,
            zorder=6,
        )

    # Axes limits, ticks, and spines
    ax.set_xlim(-3.06, 3.06)
    ax.set_ylim(-14.0, 305.0)
    ax.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax.set_yticks([0, 100, 200, 300])
    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=1.1, labelsize=13.5, colors="#373839", pad=4.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#2A2B2D")
        spine.set_linewidth(1.15)

    # Axis labels
    ax.set_xlabel(r"差异倍数：目标簇 $\mathit{vs}$ 基线簇 ($\log_2$)", fontsize=15.0, color="#0D0E10", labelpad=11)
    ax.set_ylabel(r"校正显著性 $p$ 值 ($-\log_{10}$)", fontsize=15.0, color="#0D0E10", labelpad=10)

    # Header titles in accent color (matching reference layout)
    fig.text(
        0.578,
        0.916,
        "核心模块活性调控分布",
        fontsize=16.6,
        color=accent_color,
        ha="center",
        va="center",
        fontweight="bold",
    )
    fig.text(
        0.578,
        0.863,
        "MOD:0050863",
        fontsize=15.8,
        color=accent_color,
        ha="center",
        va="center",
        fontweight="bold",
    )
    fig.text(
        0.958,
        0.848,
        r"$P = 1.3\times10^{-4}$",
        fontsize=15.8,
        color=accent_color,
        ha="right",
        va="center",
    )

    # Panel letter D (top-left bold)
    fig.text(
        0.068,
        0.916,
        "D",
        fontsize=28.0,
        fontweight="bold",
        color="#0A0A0A",
        ha="left",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
