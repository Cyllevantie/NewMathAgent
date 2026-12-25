import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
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


def _lighten(color, amount=0.45):
    """Blend color toward white by `amount` in [0, 1]."""
    r, g, b, _ = to_rgba(color)
    return (
        r + (1.0 - r) * amount,
        g + (1.0 - g) * amount,
        b + (1.0 - b) * amount,
    )


def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env)
    if recolor:
        pal = get_palette("auto")
        # Choose strongly contrasting slots for unmistakable recolor
        col_beta_line = pal[1] if len(pal) > 1 else pal[0]
        col_beta_fill = _lighten(col_beta_line, 0.42)
        col_delta_line = pal[3] if len(pal) > 3 else (pal[2] if len(pal) > 2 else pal[0])
        col_delta_fill = _lighten(col_delta_line, 0.45)
        col_bg_scatter = pal[2] if len(pal) > 2 else pal[0]
        col_border = col_beta_line
        col_hl_hex = col_delta_line
        col_ocean = _lighten(pal[1] if len(pal) > 1 else pal[0], 0.78)
        col_land = _lighten(pal[2] if len(pal) > 2 else pal[0], 0.90)
    else:
        col_beta_line = "#FC8C62"
        col_beta_fill = "#FCBBA5"
        col_delta_line = "#BF0102"
        col_delta_fill = "#E8A6A7"
        col_bg_scatter = "#7F9ED1"
        col_border = "#FC8D60"
        col_hl_hex = "#BF0102"
        col_ocean = "#D4D9DC"
        col_land = "#EFF4EF"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = plt.get_cmap("viridis")

    return {
        "recolor": recolor,
        "beta_line": col_beta_line,
        "beta_fill": col_beta_fill,
        "delta_line": col_delta_line,
        "delta_fill": col_delta_fill,
        "bg_scatter": col_bg_scatter,
        "border": col_border,
        "hl_hex": col_hl_hex,
        "ocean": col_ocean,
        "land": col_land,
        "cmap": cmap,
    }


def _hex_vertices(cx, cy, radius):
    """Pointy-top regular hexagon centered at (cx, cy)."""
    angles = np.deg2rad(np.array([30, 90, 150, 210, 270, 330]))
    return np.column_stack([cx + radius * np.cos(angles), cy + radius * np.sin(angles)])


def _build_region_polygon():
    """Organic coastal/bay region outline matching the inset composition."""
    pts = [
        # West & lower-west lobe (leftmost)
        (0.055, 0.31), (0.075, 0.34), (0.105, 0.33), (0.125, 0.37),
        (0.115, 0.42), (0.135, 0.46), (0.160, 0.49), (0.155, 0.54),
        (0.130, 0.58), (0.110, 0.62), (0.115, 0.66), (0.145, 0.67),
        (0.180, 0.64), (0.215, 0.61), (0.245, 0.59), (0.265, 0.62),
        # Upper-west bay indentation rising to central-north peninsula
        (0.285, 0.67), (0.280, 0.73), (0.270, 0.79), (0.275, 0.84),
        (0.295, 0.88), (0.315, 0.90), (0.340, 0.88), (0.365, 0.91),
        (0.390, 0.90), (0.410, 0.85), (0.415, 0.79), (0.405, 0.73),
        (0.425, 0.70), (0.455, 0.72), (0.475, 0.77), (0.495, 0.79),
        (0.515, 0.76), (0.520, 0.71), (0.535, 0.67), (0.560, 0.65),
        # Upper-right coastal bay curving into long eastern peninsula
        (0.575, 0.62), (0.565, 0.57), (0.585, 0.54), (0.620, 0.53),
        (0.655, 0.55), (0.695, 0.54), (0.725, 0.51), (0.755, 0.54),
        (0.790, 0.55), (0.830, 0.53), (0.865, 0.55), (0.905, 0.56),
        (0.935, 0.54), (0.955, 0.50), (0.945, 0.45), (0.960, 0.40),
        (0.945, 0.35), (0.915, 0.33), (0.875, 0.34), (0.835, 0.33),
        # Southern oceanfront coastline returning left
        (0.790, 0.32), (0.745, 0.30), (0.700, 0.29), (0.655, 0.28),
        (0.610, 0.27), (0.565, 0.26), (0.520, 0.26), (0.480, 0.27),
        (0.440, 0.29), (0.410, 0.31), (0.390, 0.28), (0.385, 0.23),
        (0.375, 0.19), (0.350, 0.18), (0.325, 0.21), (0.310, 0.26),
        # Lower-south bay & island lobe
        (0.280, 0.24), (0.255, 0.19), (0.250, 0.13), (0.225, 0.09),
        (0.185, 0.07), (0.145, 0.08), (0.115, 0.12), (0.105, 0.16),
        (0.135, 0.19), (0.155, 0.22), (0.135, 0.26), (0.095, 0.27),
    ]
    return np.array(pts)


def _draw_inset_map(ax_ins, theme, rng):
    """Draw cartographic inset map with hexagonal tessellation and boundary."""
    ax_ins.set_xlim(0.0, 1.0)
    ax_ins.set_ylim(0.0, 1.0)
    ax_ins.set_xticks([])
    ax_ins.set_yticks([])
    for sp in ax_ins.spines.values():
        sp.set_visible(False)

    # Land base
    ax_ins.set_facecolor(theme["land"])

    # Ocean / bay water polygons (bottom-right ocean + upper-right strait + inlet)
    ocean_main = np.array([
        (0.25, 0.00), (1.00, 0.00), (1.00, 0.56), (0.94, 0.54),
        (0.86, 0.55), (0.78, 0.54), (0.69, 0.53), (0.61, 0.53),
        (0.55, 0.56), (0.50, 0.52), (0.45, 0.45), (0.42, 0.35),
        (0.38, 0.24), (0.33, 0.18), (0.27, 0.12),
    ])
    ax_ins.add_patch(Polygon(ocean_main, closed=True, facecolor=theme["ocean"], edgecolor="none", zorder=1))

    # Narrow bay channel on upper-mid-right
    bay_upper = np.array([
        (0.41, 0.72), (0.47, 0.78), (0.56, 0.85), (0.70, 0.90),
        (1.00, 0.90), (1.00, 0.50), (0.92, 0.54), (0.80, 0.53),
        (0.66, 0.52), (0.56, 0.55), (0.48, 0.62), (0.43, 0.67),
    ])
    ax_ins.add_patch(Polygon(bay_upper, closed=True, facecolor=theme["ocean"], edgecolor="none", zorder=1))

    # Thin river channel curving near left-center
    river_x = np.array([0.33, 0.34, 0.36, 0.37, 0.365, 0.355])
    river_y = np.array([1.00, 0.86, 0.72, 0.58, 0.42, 0.26])
    ax_ins.plot(river_x, river_y, color=theme["ocean"], lw=3.8, solid_capstyle="round", zorder=1.2)

    # Subtle basemap road / transit lines in background land
    road_col = _lighten(theme["ocean"], 0.18)
    for y0, y1, x0, x1 in [
        (0.18, 0.98, 0.04, 0.32), (0.42, 0.99, 0.02, 0.22),
        (0.66, 0.95, 0.01, 0.38), (0.78, 0.98, 0.10, 0.52),
        (0.05, 0.68, 0.08, 0.02), (0.12, 0.96, 0.18, 0.14),
        (0.88, 0.96, 0.38, 0.68), (0.72, 0.80, 0.03, 0.28),
        (0.04, 0.34, 0.02, 0.16), (0.52, 0.62, 0.01, 0.18),
    ]:
        ax_ins.plot([x0, x1], [y0, y1], color=road_col, lw=0.65, alpha=0.7, zorder=1.4)

    # Region polygon and clip path
    poly_pts = _build_region_polygon()
    reg_path = MplPath(poly_pts, closed=True)
    clip_patch = PathPatch(reg_path, facecolor="none", edgecolor="none")
    ax_ins.add_patch(clip_patch)

    # Pointy-top hexagonal grid clipped to region
    radius = 0.043
    dx = np.sqrt(3.0) * radius
    dy = 1.5 * radius
    peak_x, peak_y = 0.375, 0.525  # Core highlighted hexagon center

    patches = []
    vals = []
    row_idx = 0
    y = 0.02
    while y <= 0.98:
        x_off = (0.5 * dx) if (row_idx % 2 == 1) else 0.0
        x = -0.02 + x_off
        while x <= 1.02:
            verts = _hex_vertices(x, y, radius * 1.025)
            # Check if hexagon center or any vertex is inside region
            if reg_path.contains_point((x, y)) or np.any(reg_path.contains_points(verts)):
                # Intensity peaks near (peak_x, peak_y) with realistic directional decay
                dist = np.hypot((x - peak_x) / 0.22, (y - peak_y) / 0.24)
                val = np.exp(-0.78 * dist ** 1.35) + rng.normal(0.0, 0.045)
                # Boost a slight secondary north-east cluster
                dist2 = np.hypot((x - 0.39) / 0.13, (y - 0.38) / 0.13)
                val = max(val, 0.72 * np.exp(-0.9 * dist2 ** 1.4))
                val = float(np.clip(val, 0.26, 0.99))
                patches.append(Polygon(verts, closed=True))
                vals.append(val)
            x += dx
        y += dy
        row_idx += 1

    vals = np.array(vals)
    # Normalize smoothly into [0.34, 0.98] for teal -> green -> yellow inset aesthetics
    norm_vals = 0.34 + 0.64 * (vals - vals.min()) / max(vals.max() - vals.min(), 1e-6)
    colors = theme["cmap"](norm_vals)
    colors[:, 3] = 0.78

    pc = PatchCollection(patches, facecolors=colors, edgecolors="none", zorder=2.5)
    pc.set_clip_path(clip_patch)
    ax_ins.add_collection(pc)

    # Subtle internal hex grid lines
    pc_edge = PatchCollection(
        patches, facecolors="none", edgecolors=(1, 1, 1, 0.12), linewidths=0.3, zorder=2.8
    )
    pc_edge.set_clip_path(clip_patch)
    ax_ins.add_collection(pc_edge)

    # Region orange outer boundary
    reg_border = Polygon(
        poly_pts, closed=True, facecolor="none",
        edgecolor=theme["border"], linewidth=2.1, joinstyle="round", zorder=4.0,
    )
    ax_ins.add_patch(reg_border)

    # Highlight central core hexagon with thick crimson outline
    hl_verts = _hex_vertices(peak_x + 0.008, peak_y - 0.008, radius * 0.98)
    hl_patch = Polygon(
        hl_verts, closed=True, facecolor="none",
        edgecolor=theme["hl_hex"], linewidth=2.0, joinstyle="miter", zorder=5.0,
    )
    ax_ins.add_patch(hl_patch)

    # Inset title above map
    ax_ins.set_title("示例区域", fontsize=11.5, fontweight="normal", color="#1A1A1A", pad=5.5)


def _generate_kde_samples(rng):
    """Synthesize smooth sample distributions matching panel b & c summary stats."""
    # Panel b: beta distribution, n = 75, mean = 0.881, sharp peak ~5.2
    comp_b = np.concatenate([
        rng.normal(0.885, 0.044, 52),
        rng.normal(0.955, 0.042, 13),
        rng.normal(0.755, 0.055, 7),
        np.array([0.55, 0.65, 1.11]),
    ])
    comp_b += 0.881 - np.mean(comp_b)

    # Panel c: delta distribution, n = 735, mean = 0.784, peak ~3.5, left tail
    comp_c = np.concatenate([
        rng.normal(0.805, 0.088, 520),
        rng.normal(0.875, 0.070, 90),
        rng.normal(0.655, 0.085, 85),
        rng.normal(0.500, 0.085, 25),
        rng.normal(0.300, 0.075, 10),
        rng.normal(0.145, 0.045, 5),
    ])
    comp_c = np.clip(comp_c, 0.02, 1.30)
    comp_c += 0.784 - np.mean(comp_c)
    return comp_b, comp_c


def build_figure(out_png: Path):
    rng = np.random.default_rng(20250419)
    theme = _resolve_theme()

    # Exact aspect ratio 1827 / 744 = 2.4556
    fig = plt.figure(figsize=(12.18, 4.96), facecolor="#FFFFFF")

    # Precise panel coordinates matching reference geometry
    ax_a = fig.add_axes([0.050, 0.118, 0.556, 0.855])
    ax_b = fig.add_axes([0.662, 0.598, 0.330, 0.375])
    ax_c = fig.add_axes([0.662, 0.118, 0.330, 0.390])

    # ==================== PANEL A ====================
    x_min, x_max = -5.42, 3.28
    y_min, y_max = -4.72, 2.38
    ax_a.set_xlim(x_min, x_max)
    ax_a.set_ylim(y_min, y_max)

    # Background dense cloud (all regions)
    n_bg = 14000
    x_bg = rng.normal(0.0, 1.05, n_bg)
    x_bg = np.clip(x_bg, -4.6, 3.1)
    # Slightly wider spread on negative side matching scaling heteroskedasticity
    noise_std = 0.24 + 0.10 * np.maximum(-x_bg, 0.0) / 2.2
    y_bg = 0.82 * x_bg + rng.normal(0.0, noise_std, n_bg)
    # Add sparse lower-left outliers along slope ~0.75-0.9
    n_out = 2800
    x_out = rng.normal(-0.8, 1.45, n_out)
    y_out = 0.80 * x_out + rng.normal(0.0, 0.42, n_out)
    x_all = np.concatenate([x_bg, x_out])
    y_all = np.concatenate([y_bg, y_out])

    ax_a.scatter(
        x_all, y_all,
        s=9, color=theme["bg_scatter"], alpha=0.055 if not theme["recolor"] else 0.11,
        edgecolors="none", rasterized=True, zorder=1,
    )

    # Regression lines
    x_line = np.linspace(x_min, x_max, 200)
    # Reference slope 1.0 dashed black line
    ax_a.plot(
        x_line, 1.0 * x_line,
        color="#1A1A1A", linestyle=(0, (6, 4.5)), linewidth=1.15, zorder=2.5,
    )
    # Partition-level slope 0.90 solid line
    ax_a.plot(
        x_line, 0.90 * x_line,
        color=theme["beta_line"], alpha=0.72, linewidth=1.8, zorder=3.0,
    )
    # Unit-level slope 0.75 solid line
    ax_a.plot(
        x_line, 0.75 * x_line,
        color=theme["delta_line"], alpha=0.72, linewidth=1.55, zorder=3.1,
    )

    # Highlighted sample region points colored by viridis/cmap
    n_hl = 310
    x_hl = np.concatenate([
        rng.normal(-1.45, 0.38, 40),
        rng.normal(-0.45, 0.38, 85),
        rng.normal(0.18, 0.30, 105),
        rng.normal(0.72, 0.32, 60),
        rng.normal(1.22, 0.25, 20),
    ])
    x_hl = np.clip(x_hl, -2.35, 1.68)
    y_hl = 0.75 * x_hl + rng.normal(0.0, 0.08 + 0.055 * (x_hl < -0.5), n_hl)
    # Match slight downward bend near extreme right and tight core
    y_hl = np.where(x_hl > 0.75, y_hl - 0.14 * (x_hl - 0.75), y_hl)
    y_hl = np.where(x_hl < -0.8, 0.80 * x_hl + rng.normal(-0.04, 0.14, n_hl), y_hl)
    # Color strictly mapped to x-position (viridis: purple -> blue -> teal -> green -> yellow)
    c_hl = (x_hl - x_hl.min()) / (x_hl.max() - x_hl.min())
    c_hl = np.clip(c_hl + rng.normal(0.0, 0.02, n_hl), 0.0, 1.0)
    order = np.argsort(c_hl)
    ax_a.scatter(
        x_hl[order], y_hl[order],
        c=c_hl[order], cmap=theme["cmap"], vmin=0.0, vmax=1.0,
        s=22, alpha=0.92, edgecolors="none", zorder=4.0,
    )

    # Equations in top-left of panel a
    ax_a.text(
        -4.82, 1.76,
        r"$\Delta \log_{10}(M) = 0.9\,\Delta \log_{10}(N)$",
        fontsize=11.5, color=theme["beta_line"], zorder=5,
    )
    ax_a.text(
        -4.82, 1.24,
        r"$\Delta \log_{10}(m) = 0.75\,\Delta \log_{10}(n)$",
        fontsize=11.5, color=theme["delta_line"], zorder=5,
    )

    # Axis ticks & labels
    ax_a.set_xticks([-4, -2, 0, 2])
    ax_a.set_yticks([-4, -2, 0, 2])
    ax_a.tick_params(axis="both", labelsize=10.5, length=4.2, width=0.8, color="#222222", pad=4.5)
    ax_a.set_xlabel("对数规模（相对区域均值偏差）", fontsize=11.5, labelpad=6.5, color="#111111")
    ax_a.set_ylabel("对数响应（相对区域均值偏差）", fontsize=11.5, labelpad=7.0, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # Inset map in bottom-right of panel a
    ax_ins = ax_a.inset_axes([0.525, 0.015, 0.460, 0.405])
    _draw_inset_map(ax_ins, theme, rng)

    # ==================== PANEL B (KDE beta) ====================
    comp_b, comp_c = _generate_kde_samples(rng)
    xg = np.linspace(0.02, 1.32, 420)

    kde_b = gaussian_kde(comp_b, bw_method=0.22)
    yb = kde_b(xg)
    # Normalize peak slightly so it reaches ~5.18 matching reference visually
    yb = yb * (5.18 / max(yb.max(), 1e-6))

    ax_b.fill_between(xg, 0, yb, color=theme["beta_fill"], alpha=0.68, zorder=2)
    ax_b.plot(xg, yb, color=theme["beta_line"], linewidth=1.35, zorder=3)

    # Mean vertical lines: solid beta (0.881), dashed delta (0.784)
    mean_b, mean_c = 0.881, 0.784
    ax_b.plot([mean_b, mean_b], [0, 5.18], color=theme["beta_line"], linewidth=2.1, zorder=4)
    ax_b.plot([mean_c, mean_c], [0, 5.20], color=theme["delta_line"], linestyle=(0, (4.5, 3.0)), linewidth=1.55, zorder=4)

    # Significance bracket above lines
    br_y = 5.34
    br_h = 0.14
    ax_b.plot([mean_c, mean_c, mean_b, mean_b], [br_y - br_h, br_y, br_y, br_y - br_h],
              color="#222222", linewidth=0.9, zorder=5)
    ax_b.text((mean_c + mean_b) / 2.0, br_y + 0.02, "***", ha="center", va="bottom",
              fontsize=10.5, color="#111111", zorder=5)

    # Annotations with crisp arrows
    ax_b.annotate(
        "Welch $t = 8.53$\n($P = 6 \\times 10^{-14}$)",
        xy=(mean_c - 0.008, 5.05), xytext=(0.515, 3.65),
        ha="center", va="center", fontsize=9.8, color="#111111",
        linespacing=1.28,
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=10),
        zorder=5,
    )
    ax_b.annotate(
        "$\\bar{\\beta} = 0.881$\n[0.861, 0.901]\n($n = 75$)",
        xy=(mean_b + 0.032, 2.75), xytext=(1.115, 4.18),
        ha="center", va="center", fontsize=9.8, color="#111111",
        linespacing=1.25,
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=10),
        zorder=5,
    )

    ax_b.set_xlim(-0.04, 1.36)
    ax_b.set_ylim(-0.02, 5.82)
    ax_b.set_yticks([0, 1, 2, 3, 4, 5])
    ax_b.set_xticks([])
    ax_b.tick_params(axis="y", labelsize=10.2, length=4.0, width=0.8, color="#222222", pad=4.5)
    ax_b.set_ylabel("概率密度", fontsize=11.0, labelpad=7.0, color="#111111")
    ax_b.set_xlabel("分区级标度指数 $\\beta$ 分布", fontsize=11.2, labelpad=6.0, color="#111111")
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["top"].set_linewidth(0.85)
    ax_b.spines["right"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_visible(False)
    for s in ("left", "top", "right"):
        ax_b.spines[s].set_color("#222222")

    # ==================== PANEL C (KDE delta) ====================
    kde_c = gaussian_kde(comp_c, bw_method=0.18)
    yc = kde_c(xg)
    yc = yc * (3.52 / max(yc.max(), 1e-6))

    ax_c.fill_between(xg, 0, yc, color=theme["delta_fill"], alpha=0.82, zorder=2)
    ax_c.plot(xg, yc, color=theme["delta_line"], linewidth=1.45, zorder=3)

    # Mean vertical lines: solid delta (0.784), dashed beta (0.881)
    ax_c.plot([mean_c, mean_c], [0, 3.45], color=theme["delta_line"], linewidth=2.15, zorder=4)
    ax_c.plot([mean_b, mean_b], [0, 3.50], color=theme["beta_line"], linestyle=(0, (4.5, 3.0)), linewidth=1.55, zorder=4)

    # Significance bracket above lines
    br_yc = 3.60
    br_hc = 0.095
    ax_c.plot([mean_c, mean_c, mean_b, mean_b], [br_yc - br_hc, br_yc, br_yc, br_yc - br_hc],
              color="#222222", linewidth=0.9, zorder=5)
    ax_c.text((mean_c + mean_b) / 2.0, br_yc + 0.02, "***", ha="center", va="bottom",
              fontsize=10.5, color="#111111", zorder=5)

    # Annotations
    ax_c.annotate(
        "$\\bar{\\delta} = 0.784$\n[0.774, 0.794]\n($n = 735$)",
        xy=(mean_c - 0.015, 1.98), xytext=(0.495, 2.90),
        ha="center", va="center", fontsize=9.8, color="#111111",
        linespacing=1.25,
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.0, mutation_scale=10),
        zorder=5,
    )
    ax_c.text(
        0.035, 0.78,
        "$F = 0.39$ ($P = 2 \\times 10^{-6}$)",
        ha="left", va="center", fontsize=9.7, color="#111111", zorder=5,
    )

    ax_c.set_xlim(-0.04, 1.36)
    ax_c.set_ylim(-0.08, 3.96)
    ax_c.set_xticks([0.0, 0.5, 1.0])
    ax_c.set_xticklabels(["0", "0.5", "1.0"])
    ax_c.set_yticks([0, 1, 2, 3])
    ax_c.tick_params(axis="both", labelsize=10.2, length=4.0, width=0.8, color="#222222", pad=4.5)
    ax_c.set_ylabel("概率密度", fontsize=11.0, labelpad=7.0, color="#111111")
    ax_c.set_xlabel("单元级标度指数 $\\delta$ 分布", fontsize=11.2, labelpad=6.5, color="#111111")
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # ==================== PANEL LABELS (a, b, c) ====================
    fig.text(0.008, 0.968, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.620, 0.968, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.620, 0.512, "c", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    build_figure(out_png)


if __name__ == "__main__":
    main()
