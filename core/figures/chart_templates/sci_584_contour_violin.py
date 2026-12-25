import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference colors by default, or recolored palette when env overrides are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        col_a = pal[0]
        col_b = pal[1]
        col_accent = pal[2] if len(pal) > 2 else pal[0]
        recolor_mode = True
    else:
        col_a = "#FF0066"       # exact vivid magenta/pink from reference
        col_b = "#999999"       # exact neutral gray from reference
        col_accent = "#7BA5F5"  # crisp sky blue matching reference 'Naive'
        recolor_mode = False

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        recolor_mode = True
    else:
        cmap = None

    return col_a, col_b, col_accent, cmap, recolor_mode


def _biexp(x, cofactor=600.0):
    """Flow-style biexponential (arcsinh) transform matching linear-near-zero, log-at-high."""
    return np.arcsinh(np.asarray(x, dtype=float) / cofactor)


def _violin_profile(y, components, base_floor=0.015, tip_cap=0.86, max_half=0.40):
    """Build a smooth symmetric violin density profile mimicking Seurat/ggplot2 cut=0 shapes."""
    d = np.zeros_like(y, dtype=float)
    for mu, sigma, weight in components:
        # Reflect around 0 to create an authentic flat-bottomed distribution edge at y=0
        d += weight * (
            np.exp(-0.5 * ((y - mu) / sigma) ** 2)
            + 0.72 * np.exp(-0.5 * ((y + mu) / sigma) ** 2)
        )
    # Taper gently above tip_cap so tips close sharply into clean apexes
    mask_zero = (y < base_floor) | (y > tip_cap)
    d = np.where(mask_zero, 0.0, d)
    # Smooth shoulder at bottom base_floor -> base_floor + 0.025
    bot_taper = np.clip((y - base_floor) / 0.022, 0.0, 1.0)
    bot_taper = np.sqrt(bot_taper)
    top_taper = np.clip((tip_cap - y) / 0.055, 0.0, 1.0)
    d = d * bot_taper * (top_taper ** 0.85)
    m = d.max()
    if m > 0:
        d = d / m * max_half
    # Force exact endpoints to zero for a crisp closed polygon
    d[0] = 0.0
    d[-1] = 0.0
    return d


def _generate_flow_data(rng, mode="A"):
    """Generate synthetic 2D biexponential-space populations matching exact contour structure & gate %."""
    if mode == "A":
        # Target gate fraction ~ 75% inside [1.95, 6.25] x [3.65, 7.95]
        # Main dense upper-right cluster (positioned cleanly below-left of '75' label)
        c1 = rng.multivariate_normal([3.70, 5.55], [[0.14, 0.04], [0.04, 0.19]], size=5450)
        c1b = rng.multivariate_normal([3.35, 4.75], [[0.18, 0.08], [0.08, 0.40]], size=1950)
        # Elongated middle-lower vertical streak (below gate)
        c2 = rng.multivariate_normal([2.95, 2.25], [[0.22, 0.10], [0.10, 1.35]], size=1100)
        c2b = rng.multivariate_normal([3.10, 0.65], [[0.14, -0.02], [-0.02, 0.22]], size=550)
        # Distinct small left mid-high cluster (CD27 ~ 0, CD45RA ~ 1.5e4)
        c3 = rng.multivariate_normal([0.25, 3.85], [[0.11, -0.01], [-0.01, 0.22]], size=360)
        # Sparse diffuse background outlier cloud across left-center
        bg = rng.multivariate_normal([1.65, 2.95], [[1.65, 0.08], [0.08, 3.00]], size=590)
        pts = np.vstack([c1, c1b, c2, c2b, c3, bg])
        pts[:, 0] = np.clip(pts[:, 0], -1.8, 5.9)
        pts[:, 1] = np.clip(pts[:, 1], -1.4, 7.5)
    else:
        # Mode B: target gate fraction ~ 39% inside [1.95, 6.25] x [3.65, 7.95]
        # Dense compact gate cluster positioned cleanly below-left of '39' label
        c_gate = rng.multivariate_normal([3.45, 5.05], [[0.15, 0.09], [0.09, 0.30]], size=3750)
        # Strong lower-right bottom cluster right below gate
        c_lr = rng.multivariate_normal([2.95, 0.85], [[0.26, 0.03], [0.03, 0.30]], size=2200)
        # Connecting bridge between LR and gate
        c_br = rng.multivariate_normal([2.60, 2.50], [[0.28, 0.14], [0.14, 0.62]], size=900)
        # Prominent tight vertical left column (CD27 ~ 0, spanning 0 to 1e4.5)
        c_l_top = rng.multivariate_normal([0.25, 3.70], [[0.13, -0.01], [-0.01, 0.34]], size=1450)
        c_l_bot = rng.multivariate_normal([0.40, 1.30], [[0.16, 0.02], [0.02, 0.52]], size=1150)
        # Sparse diffuse outliers
        bg = rng.multivariate_normal([1.85, 2.85], [[1.85, 0.04], [0.04, 3.10]], size=550)
        pts = np.vstack([c_gate, c_lr, c_br, c_l_top, c_l_bot, bg])
        pts[:, 0] = np.clip(pts[:, 0], -1.8, 5.9)
        pts[:, 1] = np.clip(pts[:, 1], -1.4, 7.5)

    return pts


def _draw_flow_panel(ax, pts, gate_rect, gate_pct, right_label, right_color,
                     show_naive=False, accent_color="#7BA5F5", cmap=None, recolor_mode=False):
    """Render a crisp FlowJo-style contour plot with outlier dots and gate rectangle."""
    xmin, xmax = -2.50, 6.60
    ymin, ymax = -2.05, 8.25

    nx, ny = 150, 150
    gx = np.linspace(xmin, xmax, nx)
    gy = np.linspace(ymin, ymax, ny)
    H, xedges, yedges = np.histogram2d(pts[:, 0], pts[:, 1], bins=[nx, ny], range=[[xmin, xmax], [ymin, ymax]])
    Z = gaussian_filter(H.T, sigma=1.75)

    # Normalize Z to [0, 1] for stable geometric contour levels
    zmax = Z.max()
    if zmax > 0:
        Zn = Z / zmax
    else:
        Zn = Z

    # Interpolate density at each sample point to separate outliers from contoured core
    xi = (pts[:, 0] - xmin) / (xmax - xmin) * (nx - 1)
    yi = (pts[:, 1] - ymin) / (ymax - ymin) * (ny - 1)
    z_pts = map_coordinates(Zn, [yi, xi], order=1, mode="nearest")

    # Outer contour threshold matching classic 5% probability contour style
    thresh_outer = 0.038 if not recolor_mode else 0.032
    outlier_mask = z_pts < thresh_outer

    # Plot outlier dots first
    if recolor_mode and cmap is not None:
        dot_color = cmap(0.18)
        ax.scatter(
            pts[outlier_mask, 0], pts[outlier_mask, 1],
            s=1.0, c=[dot_color], alpha=0.55, linewidths=0, edgecolors="none",
            rasterized=True, zorder=1
        )
    else:
        ax.scatter(
            pts[outlier_mask, 0], pts[outlier_mask, 1],
            s=0.75, c="#111111", alpha=0.82, linewidths=0, edgecolors="none",
            rasterized=True, zorder=1
        )

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    XX, YY = np.meshgrid(xc, yc)

    if recolor_mode and cmap is not None:
        # Rich filled colormap contours when recolor mode is active
        fill_levels = np.array([0.032, 0.06, 0.10, 0.15, 0.22, 0.30, 0.40, 0.52, 0.65, 0.78, 0.90, 1.02])
        ax.contourf(XX, YY, Zn, levels=fill_levels, cmap=cmap, alpha=0.92, zorder=2)
        line_levels = fill_levels[::2]
        ax.contour(XX, YY, Zn, levels=line_levels, colors=["#1F2933"], linewidths=0.55, zorder=3)
    else:
        # Authentic Nature/FlowJo white-backed dense black contour rings
        ax.contourf(XX, YY, Zn, levels=[thresh_outer, 1.05], colors=["#FFFFFF"], zorder=2)
        # Tightly spaced contour levels produce the iconic dense black ring clusters
        line_levels = np.array([
            0.038, 0.060, 0.088, 0.125, 0.170, 0.225,
            0.290, 0.365, 0.450, 0.545, 0.645, 0.745, 0.840, 0.925
        ])
        ax.contour(XX, YY, Zn, levels=line_levels, colors=["#050505"], linewidths=0.88, zorder=3)

    # Gate box rectangle
    gx0, gy0, gw, gh = gate_rect
    rect = mpatches.Rectangle(
        (gx0, gy0), gw, gh,
        fill=False, edgecolor="#111111", linewidth=0.95, zorder=5
    )
    ax.add_patch(rect)

    # Gate percentage inside top-right corner of the box (crisp white clearance)
    ax.text(
        gx0 + gw - 0.28, gy0 + gh - 0.26,
        f"{gate_pct}",
        ha="right", va="top", fontsize=11.5, fontweight="normal", color="#111111",
        bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.90),
        zorder=6
    )

    if show_naive:
        ax.text(
            -1.95, 7.65, "基态区",
            ha="left", va="top", fontsize=12.5, fontweight="normal", color=accent_color,
            zorder=6
        )

    # Right-side rotated group label ("A 组" / "B 组")
    ax.text(
        1.10, 0.50, right_label,
        transform=ax.transAxes,
        rotation=-90, ha="center", va="center",
        fontsize=12.8, fontweight="normal", color=right_color
    )

    # Axes bounds & clean full box spines
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    for sp in ["top", "right", "bottom", "left"]:
        ax.spines[sp].set_color("#111111")
        ax.spines[sp].set_linewidth(0.95)

    # Authentic FlowJo biexponential Y ticks
    y_major_vals = [-1000, 0, 1000, 1e4, 1e5, 1e6]
    y_major_pos = _biexp(y_major_vals)
    y_major_labels = [r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$", r"$10^6$"]
    ax.set_yticks(y_major_pos)
    ax.set_yticklabels(y_major_labels, fontsize=11.0, color="#111111")

    # Y minor ticks between decades
    y_minor = []
    for dec in [1e3, 1e4, 1e5]:
        for k in [2, 3, 4, 5, 6, 7, 8, 9]:
            y_minor.append(dec * k)
    for k in [200, 400, 600, 800]:
        y_minor.append(k)
        y_minor.append(-k)
    ax.set_yticks(_biexp(y_minor), minor=True)

    # Authentic FlowJo biexponential X ticks
    x_major_vals = [0, 1e4, 1e5]
    x_major_pos = _biexp(x_major_vals)
    x_major_labels = ["0", r"$10^4$", r"$10^5$"]
    ax.set_xticks(x_major_pos)
    ax.set_xticklabels(x_major_labels, fontsize=11.0, color="#111111")

    x_minor = [-1000, -500, 500, 1000]
    for dec in [1e3, 1e4]:
        for k in [2, 3, 4, 5, 6, 7, 8, 9]:
            x_minor.append(dec * k)
    x_minor.append(2e5)
    ax.set_xticks(_biexp(x_minor), minor=True)

    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.9, colors="#111111", pad=3)
    ax.tick_params(axis="both", which="minor", direction="out", length=2.2, width=0.65, colors="#222222")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    col_a, col_b, col_accent, cmap, recolor_mode = _resolve_colors()
    rng = np.random.default_rng(20260405)

    # Match reference image aspect ratio 743 x 575 (AR = 1.2922)
    fig = plt.figure(figsize=(7.43, 5.75), facecolor="#FFFFFF")

    # ── Panel g: 3 stacked paired violin plots ───────────────────────────
    # Coordinates directly mapped from reference spine positions
    gx_left = 0.236
    g_width = 0.190
    g_height = 0.184
    g_bottoms = [0.606, 0.398, 0.192]  # top (早期), middle (中期), bottom (晚期)

    y_grid = np.linspace(0.0, 0.88, 360)

    violin_specs = [
        # (stage_label, left_components_A, left_cap, right_components_B, right_cap)
        (
            "早期阶段",
            [(0.035, 0.055, 0.95), (0.14, 0.070, 0.36), (0.58, 0.115, 0.88), (0.63, 0.075, 0.38)],
            0.84,
            [(0.035, 0.052, 0.95), (0.17, 0.082, 0.35), (0.57, 0.120, 0.94), (0.64, 0.072, 0.42)],
            0.85,
        ),
        (
            "中期阶段",
            [(0.07, 0.085, 0.85), (0.20, 0.078, 0.46), (0.53, 0.110, 1.05), (0.61, 0.072, 0.32)],
            0.80,
            [(0.03, 0.038, 1.08), (0.12, 0.060, 0.20), (0.35, 0.165, 0.16), (0.56, 0.085, 0.17)],
            0.88,
        ),
        (
            "晚期阶段",
            [(0.07, 0.075, 0.98), (0.19, 0.078, 0.62), (0.38, 0.078, 0.46), (0.58, 0.082, 0.26)],
            0.85,
            [(0.03, 0.038, 1.05), (0.16, 0.090, 0.34), (0.35, 0.130, 0.24), (0.54, 0.120, 0.16)],
            0.87,
        ),
    ]

    for idx, ((label, comp_a, cap_a, comp_b, cap_b), bot) in enumerate(zip(violin_specs, g_bottoms)):
        ax = fig.add_axes([gx_left, bot, g_width, g_height])
        ax.set_facecolor("#FFFFFF")

        da = _violin_profile(y_grid, comp_a, base_floor=0.010, tip_cap=cap_a, max_half=0.41)
        db = _violin_profile(y_grid, comp_b, base_floor=0.010, tip_cap=cap_b, max_half=0.41)

        # Left violin (A组) centered at x=0
        ax.fill_betweenx(
            y_grid, -da, da,
            facecolor=col_a, edgecolor="#1F1F1F", linewidth=0.72, zorder=3
        )
        # Right violin (B组) centered at x=1
        ax.fill_betweenx(
            y_grid, 1.0 - db, 1.0 + db,
            facecolor=col_b, edgecolor="#1F1F1F", linewidth=0.72, zorder=3
        )

        # Stage label to the right of each pair, matching reference positioning
        ax.text(
            1.58, 0.43, label,
            ha="left", va="center", fontsize=11.5, color="#111111",
            clip_on=False
        )

        ax.set_xlim(-0.58, 1.56)
        ax.set_ylim(-0.04, 0.90)
        ax.set_yticks([0.0, 0.4, 0.8])
        ax.set_yticklabels(["0", "0.4", "0.8"], fontsize=11.0, color="#111111")
        ax.set_xticks([])

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#111111")
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(0.95)
        ax.tick_params(axis="y", direction="out", length=4.5, width=0.9, colors="#111111", pad=3)

        # Underlines + group labels below the bottom violin plot
        if idx == 2:
            ax.plot([-0.44, 0.44], [-0.14, -0.14], color="#111111", linewidth=0.9, clip_on=False)
            ax.plot([0.56, 1.44], [-0.14, -0.14], color="#111111", linewidth=0.9, clip_on=False)
            ax.text(
                0.0, -0.34, "A 组",
                ha="center", va="center", fontsize=11.5, fontweight="bold",
                color=col_a, clip_on=False
            )
            ax.text(
                1.0, -0.34, "B 组",
                ha="center", va="center", fontsize=11.5, fontweight="bold",
                color=col_b, clip_on=False
            )

    # Panel g shared Y label ("基态评分")
    fig.text(
        0.155, 0.490, "基态评分",
        rotation=90, ha="center", va="center", fontsize=12.8, color="#111111"
    )

    # Panel g headers ("基准系统" & "通道 C 信号 →")
    fig.text(0.242, 0.892, "基准系统", ha="left", va="center", fontsize=12.8, color="#111111")
    fig.text(0.242, 0.830, "通道 C 信号", ha="left", va="center", fontsize=12.0, color="#111111")
    arr_g = mpatches.FancyArrowPatch(
        (0.398, 0.829), (0.468, 0.829),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=4.5,head_width=2.5",
        linewidth=1.0, color="#111111", mutation_scale=1.0
    )
    fig.add_artist(arr_g)

    # Vertical subtle rule separating panel g annotations from panel h (matches ref x=422/743)
    rule_line = plt.Line2D(
        [0.558, 0.558], [0.225, 0.770],
        transform=fig.transFigure, color="#111111", linewidth=0.95
    )
    fig.add_artist(rule_line)

    # ── Panel h: 2 stacked FlowJo-style contour + scatter plots ──────────
    hx_left = 0.672
    h_width = 0.225
    h_height = 0.289
    h_bot_top = 0.498
    h_bot_low = 0.191

    pts_a = _generate_flow_data(rng, mode="A")
    pts_b = _generate_flow_data(rng, mode="B")

    # Shared gate rectangle in biexp coordinates: x in [1.95, 6.25], y in [3.65, 7.95]
    gate_rect = (1.95, 3.65, 4.30, 4.30)

    # Compute exact gate percentages (rounded) for internal consistency
    def _gate_pct(pts, rect):
        x0, y0, w, h = rect
        inside = (pts[:, 0] >= x0) & (pts[:, 0] <= x0 + w) & (pts[:, 1] >= y0) & (pts[:, 1] <= y0 + h)
        return int(round(100.0 * inside.mean()))

    pct_a = _gate_pct(pts_a, gate_rect)
    pct_b = _gate_pct(pts_b, gate_rect)

    ax_h1 = fig.add_axes([hx_left, h_bot_top, h_width, h_height])
    ax_h1.set_facecolor("#FFFFFF")
    _draw_flow_panel(
        ax_h1, pts_a, gate_rect, pct_a, "A 组", col_a,
        show_naive=True, accent_color=col_accent, cmap=cmap, recolor_mode=recolor_mode
    )
    ax_h1.set_xticklabels([])

    ax_h2 = fig.add_axes([hx_left, h_bot_low, h_width, h_height])
    ax_h2.set_facecolor("#FFFFFF")
    _draw_flow_panel(
        ax_h2, pts_b, gate_rect, pct_b, "B 组", col_b,
        show_naive=False, accent_color=col_accent, cmap=cmap, recolor_mode=recolor_mode
    )

    # Panel h shared Y & X axis labels
    fig.text(
        0.583, 0.490, "通道 A 强度",
        rotation=90, ha="center", va="center", fontsize=12.6, color="#111111"
    )
    fig.text(
        hx_left + h_width * 0.50, 0.088, "通道 B 强度",
        ha="center", va="center", fontsize=12.6, color="#111111"
    )

    # Panel h headers ("通道 C 信号 →" & "中期阶段")
    fig.text(0.658, 0.875, "通道 C 信号", ha="left", va="center", fontsize=12.0, color="#111111")
    arr_h = mpatches.FancyArrowPatch(
        (0.814, 0.874), (0.884, 0.874),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=4.5,head_width=2.5",
        linewidth=1.0, color="#111111", mutation_scale=1.0
    )
    fig.add_artist(arr_h)
    fig.text(hx_left + h_width * 0.50, 0.822, "中期阶段", ha="center", va="center", fontsize=12.2, color="#111111")

    # Bold lowercase panel labels g and h
    fig.text(0.068, 0.895, "g", ha="center", va="center", fontsize=24.0, fontweight="bold", color="#000000")
    fig.text(0.578, 0.895, "h", ha="center", va="center", fontsize=24.0, fontweight="bold", color="#000000")

    # Anchor corners lightly in pure white so bbox_inches="tight" preserves the exact 743x575 canvas aspect ratio
    fig.add_artist(plt.Line2D([0.01, 0.99], [0.01, 0.01], transform=fig.transFigure, color="#FFFFFF", linewidth=0.1, alpha=0.01))
    fig.add_artist(plt.Line2D([0.01, 0.99], [0.99, 0.99], transform=fig.transFigure, color="#FFFFFF", linewidth=0.1, alpha=0.01))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
