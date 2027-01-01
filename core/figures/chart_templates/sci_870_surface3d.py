# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Ellipse, FancyArrowPatch, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import matplotlib.patheffects as pe
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import Voronoi

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color & theme helpers
# ---------------------------------------------------------------------------
def _make_themes():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if recolor_mode:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
    else:
        pal = None

    # Panel A elevation colormap (terrain: deep navy/blue -> green -> olive -> taupe -> off-white)
    orig_elev_a = LinearSegmentedColormap.from_list(
        "orig_elev_a",
        [
            (0.00, "#2B2D7A"),
            (0.14, "#3F63B5"),
            (0.28, "#4DA85A"),
            (0.44, "#97BE76"),
            (0.60, "#7E783D"),
            (0.75, "#9C8470"),
            (0.88, "#C6C1BE"),
            (1.00, "#F7F7F7"),
        ],
    )

    # Panel B 3D block elevation colormap (light mint -> green -> olive-gold -> sienna -> dark brown)
    orig_elev_b = LinearSegmentedColormap.from_list(
        "orig_elev_b",
        [
            (0.00, "#D9F7DF"),
            (0.18, "#B4DE91"),
            (0.36, "#7BA649"),
            (0.54, "#5C7E2E"),
            (0.70, "#B78F27"),
            (0.84, "#9B4118"),
            (1.00, "#4B1406"),
        ],
    )

    # Panels C & D velocity diverging colormap (crimson -> red-orange -> peach -> cream -> sky blue -> royal blue)
    orig_vel = LinearSegmentedColormap.from_list(
        "orig_vel",
        [
            (0.00, "#8C000A"),
            (0.14, "#C82D2E"),
            (0.28, "#E36851"),
            (0.42, "#F6C9B0"),
            (0.50, "#F9F7F4"),
            (0.62, "#9CD2F2"),
            (0.76, "#4A90E2"),
            (0.90, "#1D44C4"),
            (1.00, "#0A1E9C"),
        ],
    )

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        elev_a_cmap = base_cmap
        elev_b_cmap = base_cmap
        vel_cmap = base_cmap.reversed()
    elif recolor_mode:
        elev_a_cmap = LinearSegmentedColormap.from_list("rec_elev_a", [pal[0], pal[2], pal[4], "#F3F4F6"])
        elev_b_cmap = LinearSegmentedColormap.from_list("rec_elev_b", ["#EEF2F7", pal[2], pal[1], pal[0]])
        vel_cmap = LinearSegmentedColormap.from_list("rec_vel", [pal[0], pal[1], "#F8F8F8", pal[3], pal[2]])
    else:
        elev_a_cmap = orig_elev_a
        elev_b_cmap = orig_elev_b
        vel_cmap = orig_vel

    if recolor_mode:
        colors = {
            "catchment": pal[0],
            "inset_dot": pal[1],
            "stream": pal[2],
            "arrow_quick": pal[0],
            "arrow_sub": pal[1],
            "arrow_regolith": pal[2],
            "arrow_fractured": pal[0],
            "geophone": pal[3],
            "precip": pal[2],
            "label_quick": "#FFE45E",
            "label_sub": "#FFE45E",
            "card_border": pal[0],
        }
    else:
        colors = {
            "catchment": "#2246B8",
            "inset_dot": "#4E79B7",
            "stream": "#8FC7F2",
            "arrow_quick": "#D6492E",
            "arrow_sub": "#C83E28",
            "arrow_regolith": "#80CCF7",
            "arrow_fractured": "#D45127",
            "geophone": "#2146B0",
            "precip": "#4EA2DF",
            "label_quick": "#FFE64D",
            "label_sub": "#FFE64D",
            "card_border": "#1F262E",
        }

    return elev_a_cmap, elev_b_cmap, vel_cmap, colors


# ---------------------------------------------------------------------------
# Procedural helpers
# ---------------------------------------------------------------------------
def _hillshade(z, dx=1.0, dy=1.0, azimuth=315.0, altitude=42.0):
    gy, gx = np.gradient(z, dy, dx)
    slope = np.pi / 2.0 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az = np.radians(azimuth)
    alt = np.radians(altitude)
    hs = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(hs, 0.0, 1.0)


def _draw_glossy_curved_arrow(ax, pts, width_start, width_end, head_len, head_width,
                              facecolor, edgecolor="#FFFFFF", lw=0.6, alpha=0.95,
                              zorder=20, shadow=False):
    """Draw a smooth tapered curved ribbon arrow along a polyline of control points."""
    pts = np.asarray(pts, dtype=float)
    # Parameterize and resample smoothly via cubic-like averaging (Catmull-Rom)
    t_orig = np.linspace(0, 1, len(pts))
    n_s = 60
    t_new = np.linspace(0, 1, n_s)
    xs = np.interp(t_new, t_orig, pts[:, 0])
    ys = np.interp(t_new, t_orig, pts[:, 1])
    # Smooth interior points
    for _ in range(6):
        xs[1:-1] = 0.25 * xs[:-2] + 0.5 * xs[1:-1] + 0.25 * xs[2:]
        ys[1:-1] = 0.25 * ys[:-2] + 0.5 * ys[1:-1] + 0.25 * ys[2:]

    curve = np.column_stack([xs, ys])
    diffs = np.gradient(curve, axis=0)
    norms = np.hypot(diffs[:, 0], diffs[:, 1])[:, None]
    norms = np.where(norms < 1e-9, 1.0, norms)
    tang = diffs / norms
    perp = np.column_stack([-tang[:, 1], tang[:, 0]])

    # Arc length
    ds = np.hypot(np.diff(xs), np.diff(ys))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    total_s = s[-1]
    body_end_s = max(total_s - head_len, total_s * 0.55)
    body_mask = s <= body_end_s
    idx_end = int(np.searchsorted(s, body_end_s))
    idx_end = np.clip(idx_end, 2, n_s - 2)

    frac = np.clip(s[:idx_end + 1] / max(body_end_s, 1e-9), 0.0, 1.0)
    half_w = 0.5 * (width_start * (1.0 - frac) + width_end * frac)

    left_edge = curve[:idx_end + 1] + perp[:idx_end + 1] * half_w[:, None]
    right_edge = curve[:idx_end + 1] - perp[:idx_end + 1] * half_w[:, None]

    head_base = curve[idx_end]
    head_left = head_base + perp[idx_end] * (0.5 * head_width)
    head_right = head_base - perp[idx_end] * (0.5 * head_width)
    tip = curve[-1]

    poly_pts = np.vstack([left_edge, head_left, tip, head_right, right_edge[::-1]])

    if shadow:
        off = np.array([0.004, -0.006]) * max(width_start, width_end) * 18.0
        sh = Polygon(poly_pts + off, closed=True, facecolor="#1A1A1A", edgecolor="none",
                     alpha=0.22, zorder=zorder - 1)
        ax.add_patch(sh)

    patch = Polygon(poly_pts, closed=True, facecolor=facecolor, edgecolor=edgecolor,
                    linewidth=lw, alpha=alpha, joinstyle="round", zorder=zorder)
    ax.add_patch(patch)
    return patch


# ---------------------------------------------------------------------------
# Panel A: Elevation map + seismic lines + catchment + inset schematic map
# ---------------------------------------------------------------------------
def _build_panel_a(fig, elev_cmap, colors):
    ax = fig.add_axes([0.098, 0.525, 0.312, 0.435])

    rng = np.random.default_rng(42)
    nx, ny = 340, 380
    xmin, xmax = 569040.0, 569405.0
    ymin, ymax = 4842140.0, 4842555.0
    x = np.linspace(xmin, xmax, nx)
    y = np.linspace(ymin, ymax, ny)
    X, Y = np.meshgrid(x, y)

    # Normalized coords
    u = (X - xmin) / (xmax - xmin)
    v = (Y - ymin) / (ymax - ymin)

    # Smooth valley rising towards top-left and top-right with ridge in northwest
    valley_cx = 0.54 - 0.10 * (v - 0.4)
    dist_v = np.abs(u - valley_cx)
    elev = (
        1600.0
        + 44.0 * v
        + 48.0 * (dist_v ** 1.25)
        - 24.0 * np.exp(-((u - 0.56) ** 2 / 0.055 + (v - 0.22) ** 2 / 0.065))
        - 32.0 * np.exp(-((u - 0.88) ** 2 / 0.040 + (v - 0.16) ** 2 / 0.055))
        + 16.0 * np.exp(-((u - 0.14) ** 2 / 0.075 + (v - 0.86) ** 2 / 0.075))
        + 14.0 * np.sin(2.8 * np.pi * u + 0.5) * np.cos(1.7 * np.pi * v) * 0.25
        + 16.0 * np.exp(-((u - 0.84) ** 2 / 0.055 + (v - 0.90) ** 2 / 0.045))
    )
    # Add multi-scale natural topography & tree-canopy LiDAR speckles
    n_coarse = gaussian_filter(rng.normal(0, 1.0, (ny, nx)), sigma=14)
    n_med = gaussian_filter(rng.normal(0, 1.0, (ny, nx)), sigma=4.5)
    n_fine = gaussian_filter(rng.normal(0, 1.0, (ny, nx)), sigma=1.15)
    # Canopy clusters slightly stronger on NW / upper slope and SW
    canopy_mask = np.clip(0.35 + 0.65 * (v - 0.25) + 0.4 * (0.45 - u), 0.15, 1.0)
    elev_full = elev + 12.0 * n_coarse + 3.5 * n_med
    elev_surf = elev_full + (1.8 * n_fine) * canopy_mask

    # Compute hillshade
    hs = _hillshade(elev_surf, dx=(xmax - xmin) / nx, dy=(ymax - ymin) / ny, azimuth=310, altitude=40)
    norm = Normalize(vmin=1558, vmax=1678)
    rgb = elev_cmap(norm(elev_full))[..., :3]
    # Soft vegetation/tree micro-darkening
    canopy_dots = (n_fine > 1.25) & (rng.random((ny, nx)) < 0.45 * canopy_mask)
    shade = 0.66 + 0.46 * hs
    rgb_shaded = np.clip(rgb * shade[..., None], 0.0, 1.0)
    rgb_shaded[canopy_dots] *= 0.62

    ax.imshow(rgb_shaded, origin="lower", extent=[xmin, xmax, ymin, ymax], aspect="auto", zorder=1)

    # Catchment polygon (organic irregular boundary matching reference)
    catch_pts = np.array([
        [569188, 4842450], [569205, 4842442], [569225, 4842428], [569258, 4842417],
        [569278, 4842402], [569288, 4842378], [569284, 4842350], [569291, 4842330],
        [569288, 4842304], [569280, 4842278], [569268, 4842254], [569254, 4842251],
        [569242, 4842264], [569232, 4842278], [569218, 4842294], [569206, 4842312],
        [569191, 4842332], [569179, 4842354], [569173, 4842378], [569169, 4842405],
        [569175, 4842428], [569188, 4842450],
    ], dtype=float)
    ax.add_patch(Polygon(catch_pts, closed=True, facecolor=colors["catchment"],
                         edgecolor=colors["catchment"], alpha=0.10, linewidth=0.0, zorder=2))
    ax.plot(catch_pts[:, 0], catch_pts[:, 1], color=colors["catchment"], linewidth=1.6, zorder=3)

    # Seismic / survey lines L1–L9 (solid + dashed end extensions)
    lines = [
        # (solid_pts, dash_starts, dash_ends)
        # L1 -- L6 main NW-SE diagonal
        ([[569088, 4842544], [569315, 4842195]],
         [[569088, 4842544], [569116, 4842544]],
         [[569315, 4842195], [569334, 4842178]]),
        # L2 top-right steep N-S line
        ([[569294, 4842474], [569285, 4842192]],
         [[569294, 4842474], [569286, 4842494]],
         None),
        # L3 SW-NE diagonal
        ([[569148, 4842260], [569336, 4842419]],
         [[569148, 4842260], [569175, 4842246]],
         None),
        # L4 NW-SE upper line
        ([[569143, 4842421], [569354, 4842327]],
         [[569143, 4842421], [569138, 4842442]],
         None),
        # L5 lower horizontal line
        ([[569084, 4842307], [569338, 4842304]],
         None,
         [[569338, 4842304], [569353, 4842278]]),
        # L7 bottom-left steep line
        ([[569180, 4842162], [569254, 4842426]],
         [[569180, 4842162], [569204, 4842170]],
         None),
        # L8 upper horizontal line
        ([[569128, 4842385], [569379, 4842381]],
         None,
         [[569379, 4842381], [569383, 4842350]]),
        # L9 short diagonal joining L4 near west
        ([[569158, 4842362], [569171, 4842418]],
         [[569158, 4842362], [569145, 4842348]],
         None),
    ]
    for solid, d1, d2 in lines:
        sp = np.asarray(solid)
        ax.plot(sp[:, 0], sp[:, 1], color="#111111", linewidth=1.85, solid_capstyle="round", zorder=5)
        for dash in (d1, d2):
            if dash is not None:
                dp = np.asarray(dash)
                ax.plot(dp[:, 0], dp[:, 1], color="#111111", linewidth=1.35,
                        linestyle=(0, (3.2, 2.2)), zorder=5)

    # Line labels L1–L9 placed cleanly with white halo
    halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.82)]
    line_labels = [
        ("L1", 569122, 4842544, "left", "center"),
        ("L2", 569278, 4842497, "right", "center"),
        ("L3", 569179, 4842238, "left", "center"),
        ("L4", 569362, 4842336, "left", "center"),
        ("L5", 569359, 4842274, "left", "center"),
        ("L6", 569334, 4842173, "center", "top"),
        ("L7", 569209, 4842168, "left", "center"),
        ("L8", 569135, 4842347, "right", "center"),
        ("L9", 569139, 4842446, "center", "bottom"),
    ]
    for txt, lx, ly, ha, va in line_labels:
        ax.text(lx, ly, txt, fontsize=10.0, color="#111111", fontweight="bold",
                ha=ha, va=va, path_effects=halo, zorder=7)

    # Monitoring stations (white star & white cross)
    ax.scatter([569236], [4842293], marker="*", s=190, facecolor="#FFFFFF",
               edgecolor="#FFFFFF", linewidths=0.5, zorder=8)
    ax.scatter([569315], [4842287], marker="X", s=85, facecolor="#FFFFFF",
               edgecolor="#FFFFFF", linewidths=0.4, zorder=8)

    # Generic / desensitized regional schematic inset map (no real-world state/country)
    inset = ax.inset_axes([0.725, 0.665, 0.255, 0.315])
    inset.set_facecolor("#F9FAFB")
    outer_poly = np.array([
        [0.10, 0.08], [0.88, 0.08], [0.88, 0.56], [0.76, 0.58], [0.68, 0.64],
        [0.54, 0.72], [0.46, 0.80], [0.36, 0.86], [0.31, 0.94], [0.16, 0.94],
        [0.16, 0.60], [0.10, 0.52], [0.10, 0.08],
    ])
    inset.add_patch(Polygon(outer_poly, closed=True, facecolor="#D3D6DB",
                            edgecolor="#4A5058", linewidth=1.0, zorder=2))
    # Abstract grid-subdivision lines inside region
    sub_segs = [
        ([0.16, 0.36], [0.82, 0.82]),
        ([0.16, 0.44], [0.72, 0.72]),
        ([0.13, 0.58], [0.60, 0.60]),
        ([0.10, 0.88], [0.42, 0.42]),
        ([0.10, 0.88], [0.24, 0.24]),
        ([0.28, 0.28], [0.08, 0.54]),
        ([0.46, 0.46], [0.08, 0.48]),
        ([0.65, 0.65], [0.08, 0.62]),
        ([0.36, 0.36], [0.42, 0.72]),
        ([0.56, 0.56], [0.24, 0.60]),
        ([0.74, 0.74], [0.08, 0.42]),
        ([0.24, 0.24], [0.54, 0.86]),
    ]
    for xs_s, ys_s in sub_segs:
        inset.plot(xs_s, ys_s, color="#FFFFFF", linewidth=0.55, zorder=3)
    inset.scatter([0.31], [0.32], s=48, facecolor=colors["inset_dot"],
                  edgecolor="#1E3A6E", linewidth=0.8, zorder=5)
    # Crisp North arrow
    inset.annotate("", xy=(0.82, 0.90), xytext=(0.82, 0.71),
                   arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32",
                                   color="#111111", lw=1.2), zorder=6)
    inset.text(0.82, 0.92, "N", fontsize=7.5, fontweight="bold", ha="center", va="bottom", color="#111111")
    inset.set_xlim(0.0, 1.0)
    inset.set_ylim(0.0, 1.03)
    inset.set_xticks([])
    inset.set_yticks([])
    for sp in inset.spines.values():
        sp.set_edgecolor("#4A5058")
        sp.set_linewidth(0.8)

    # Legend box inside Panel A (bottom-left)
    leg_box = FancyBboxPatch((0.015, 0.020), 0.305, 0.222,
                             boxstyle="round,pad=0.008,rounding_size=0.012",
                             transform=ax.transAxes, facecolor="#E6EEF2",
                             edgecolor="#1A2229", linewidth=1.2, alpha=0.82, zorder=9)
    ax.add_patch(leg_box)

    leg_items = [
        ("patch", colors["catchment"], "集水区"),
        ("line", "#111111", "测线"),
        ("star", "#FFFFFF", "环境监测站"),
        ("cross", "#FFFFFF", "流量监测站"),
    ]
    for i, (kind, col, label) in enumerate(leg_items):
        yy = 0.212 - i * 0.056
        if kind == "patch":
            ax.add_patch(mpatches.Rectangle((0.032, yy - 0.014), 0.044, 0.028,
                                            transform=ax.transAxes, facecolor="#B9CDE6",
                                            edgecolor="#111111", linewidth=1.0, zorder=10))
        elif kind == "line":
            ax.plot([0.032, 0.076], [yy, yy], transform=ax.transAxes,
                    color=col, linewidth=2.2, zorder=10)
        elif kind == "star":
            ax.scatter([0.054], [yy], marker="*", s=95, transform=ax.transAxes,
                       facecolor=col, edgecolor="#6A737B", linewidth=0.4, zorder=10)
        elif kind == "cross":
            ax.scatter([0.054], [yy], marker="X", s=42, transform=ax.transAxes,
                       facecolor=col, edgecolor="#6A737B", linewidth=0.4, zorder=10)
        ax.text(0.095, yy, label, transform=ax.transAxes, fontsize=8.4,
                color="#1A2229", va="center", ha="left", zorder=10)

    # Ticks and axis labels
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_xticks([569100, 569200, 569300, 569400])
    ax.set_xticklabels(["569,100", "569,200", "569,300", "569,400"], fontsize=8.5)
    ax.set_yticks([4842200, 4842300, 4842400, 4842500])
    ax.set_yticklabels(["4,842,200", "4,842,300", "4,842,400", "4,842,500"], fontsize=8.5)
    ax.set_xlabel("东向坐标 (m)", fontsize=10.5, fontweight="bold", labelpad=4)
    ax.set_ylabel("北向坐标 (m)", fontsize=10.5, fontweight="bold", labelpad=5)
    for sp in ax.spines.values():
        sp.set_edgecolor("#1A1A1A")
        sp.set_linewidth(1.0)
    ax.tick_params(direction="out", length=3.5, width=0.9)

    # Horizontal colorbar below Panel A
    cax_a = fig.add_axes([0.092, 0.448, 0.324, 0.020])
    sm_a = ScalarMappable(norm=norm, cmap=elev_cmap)
    cb_a = fig.colorbar(sm_a, cax=cax_a, orientation="horizontal")
    cb_a.set_ticks([1580, 1600, 1620, 1640, 1660])
    cb_a.ax.tick_params(labelsize=8.8, length=3.0, pad=2.5)
    cb_a.set_label("高程 (m)", fontsize=9.8, fontweight="bold", labelpad=3)
    cb_a.outline.set_linewidth(0.8)


# ---------------------------------------------------------------------------
# Panel B: 3D cutaway watershed block diagram (custom orthographic projection)
# ---------------------------------------------------------------------------
def _build_panel_b(fig, elev_cmap, colors):
    ax = fig.add_axes([0.505, 0.422, 0.482, 0.548])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rng = np.random.default_rng(7)

    # Grid on watershed top surface: u in [0,1] (left-right), v in [0,1] (front-back)
    nu, nv = 46, 52
    u = np.linspace(0, 1, nu)
    v = np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v)

    # Organic curved perimeter mask width adjustment (wider in middle-back, tapered near front)
    w_scale = 0.78 + 0.24 * np.sin(np.pi * np.clip(V * 0.92 + 0.06, 0, 1))
    x_shift = 0.04 * np.sin(np.pi * V)
    u_phys = (U - 0.5) * w_scale + x_shift

    # Valley trough winding slightly from upper-center to lower-center
    cx = 0.03 * np.sin(2.4 * V - 0.4) - 0.02 * (1 - V)
    dist = np.abs(u_phys - cx)

    # Elevation Z in [1590, 1650]
    Z = (
        1592.0
        + 44.0 * V
        + 18.0 * (dist ** 1.15) * (0.6 + 0.7 * V)
        + 4.5 * np.sin(3.2 * np.pi * u_phys) * 0.35
        + 3.5 * gaussian_filter(rng.normal(0, 1.0, (nv, nu)), sigma=3.5)
    )
    # Carve a sharp valley floor slightly for stream
    Z -= 4.2 * np.exp(-((u_phys - cx) / 0.085) ** 2) * (1.0 - 0.35 * V)
    Z = np.clip(Z, 1590.0, 1650.0)

    # Project 3D (x, y, z) -> 2D screen (sx, sy) with oblique aerial view
    def proj(up, vp, zp):
        zn = (zp - 1590.0) / 60.0
        sx = 0.37 + 0.50 * up + 0.32 * vp
        sy = 0.23 + 0.22 * (-up) + 0.35 * vp + 0.18 * zn
        return sx, sy

    # Base elevation for cutaway block bottom
    z_base_l = 1563.0 - 4.0 * np.sin(np.pi * u)
    z_base_r = 1561.0 + 34.0 * v

    # Draw subtle faint shadow underneath block
    sh_pts = []
    for i in range(nu):
        sh_pts.append(proj(u_phys[0, i], 0.0, z_base_l[i] - 3.5))
    for j in range(nv):
        sh_pts.append(proj(u_phys[j, -1], v[j], z_base_r[j] - 3.5))
    ax.add_patch(Polygon(sh_pts, closed=True, facecolor="#E8EAEB", edgecolor="none",
                         alpha=0.55, zorder=0))

    # --- Cutaway Front-Left Face (v = 0) ---
    xs_fl, ys_fl_top = proj(u_phys[0, :], np.zeros(nu), Z[0, :])
    _, ys_fl_reg = proj(u_phys[0, :], np.zeros(nu), Z[0, :] - 4.2)
    _, ys_fl_frac = proj(u_phys[0, :], np.zeros(nu), Z[0, :] - 11.5)
    _, ys_fl_bot = proj(u_phys[0, :], np.zeros(nu), z_base_l)

    # Regolith thin band
    poly_reg = np.vstack([
        np.column_stack([xs_fl, ys_fl_top]),
        np.column_stack([xs_fl[::-1], ys_fl_reg[::-1]]),
    ])
    ax.add_patch(Polygon(poly_reg, closed=True, facecolor="#4C3E26", edgecolor="#2E2618", lw=0.4, zorder=4))

    # Fractured middle band
    poly_frac = np.vstack([
        np.column_stack([xs_fl, ys_fl_reg]),
        np.column_stack([xs_fl[::-1], ys_fl_frac[::-1]]),
    ])
    ax.add_patch(Polygon(poly_frac, closed=True, facecolor="#9DA2A4", edgecolor="none", zorder=3))

    # Fresh bedrock bottom band
    poly_bed = np.vstack([
        np.column_stack([xs_fl, ys_fl_frac]),
        np.column_stack([xs_fl[::-1], ys_fl_bot[::-1]]),
    ])
    ax.add_patch(Polygon(poly_bed, closed=True, facecolor="#62696D", edgecolor="#3A3F42", lw=0.5, zorder=2))

    # Procedural shading & rock fracture cracks on Front-Left face
    for k in range(nu - 1):
        # Vertical tonal strip variations
        shade_v = 0.85 + 0.25 * rng.random()
        ax.add_patch(Polygon([
            [xs_fl[k], ys_fl_reg[k]], [xs_fl[k + 1], ys_fl_reg[k + 1]],
            [xs_fl[k + 1], ys_fl_frac[k + 1]], [xs_fl[k], ys_fl_frac[k]],
        ], closed=True, facecolor=str(np.clip(0.55 * shade_v, 0.35, 0.80)),
           edgecolor="none", alpha=0.45, zorder=3.5))
        shade_b = 0.65 + 0.35 * rng.random()
        ax.add_patch(Polygon([
            [xs_fl[k], ys_fl_frac[k]], [xs_fl[k + 1], ys_fl_frac[k + 1]],
            [xs_fl[k + 1], ys_fl_bot[k + 1]], [xs_fl[k], ys_fl_bot[k]],
        ], closed=True, facecolor=str(np.clip(0.32 * shade_b, 0.18, 0.55)),
           edgecolor="none", alpha=0.45, zorder=2.5))

    # Dark fracture lines along front-left wall
    for idx in [5, 11, 16, 23, 29, 35, 41]:
        ax.plot([xs_fl[idx], xs_fl[idx] + rng.uniform(-0.015, 0.015)],
                [ys_fl_reg[idx], ys_fl_bot[idx] + rng.uniform(0.005, 0.03)],
                color="#26292C", linewidth=rng.uniform(0.5, 1.1), alpha=0.72, zorder=4.2)
    ax.plot(xs_fl, ys_fl_reg, color="#2D271E", linewidth=0.9, zorder=4.3)
    ax.plot(xs_fl, ys_fl_frac, color="#313538", linewidth=1.1, alpha=0.85, zorder=4.3)

    # --- Cutaway Front-Right Face (u = 1) ---
    xs_fr, ys_fr_top = proj(u_phys[:, -1], v, Z[:, -1])
    _, ys_fr_reg = proj(u_phys[:, -1], v, Z[:, -1] - 4.8)
    _, ys_fr_frac = proj(u_phys[:, -1], v, Z[:, -1] - 13.0)
    _, ys_fr_bot = proj(u_phys[:, -1], v, z_base_r)

    poly_r_reg = np.vstack([
        np.column_stack([xs_fr, ys_fr_top]),
        np.column_stack([xs_fr[::-1], ys_fr_reg[::-1]]),
    ])
    ax.add_patch(Polygon(poly_r_reg, closed=True, facecolor="#3A2616", edgecolor="#20150B", lw=0.4, zorder=4))

    poly_r_frac = np.vstack([
        np.column_stack([xs_fr, ys_fr_reg]),
        np.column_stack([xs_fr[::-1], ys_fr_frac[::-1]]),
    ])
    ax.add_patch(Polygon(poly_r_frac, closed=True, facecolor="#787B7D", edgecolor="none", zorder=3))

    poly_r_bed = np.vstack([
        np.column_stack([xs_fr, ys_fr_frac]),
        np.column_stack([xs_fr[::-1], ys_fr_bot[::-1]]),
    ])
    ax.add_patch(Polygon(poly_r_bed, closed=True, facecolor="#505456", edgecolor="#2E3234", lw=0.5, zorder=2))

    # Diagonal fracture cracks on Front-Right face
    for idx in [4, 9, 15, 21, 27, 33, 38, 44]:
        ax.plot([xs_fr[idx], xs_fr[idx] + rng.uniform(-0.02, 0.025)],
                [ys_fr_reg[idx], ys_fr_bot[idx] + rng.uniform(0.01, 0.04)],
                color="#1E2124", linewidth=rng.uniform(0.5, 1.2), alpha=0.68, zorder=4.2)
    # Jagged horizontal bedding cracks
    ax.plot(xs_fr, ys_fr_frac + rng.normal(0, 0.002, nv), color="#2A2D30", lw=1.0, alpha=0.8, zorder=4.3)
    ax.plot(xs_fr, 0.5 * (ys_fr_frac + ys_fr_bot) + rng.normal(0, 0.003, nv),
            color="#26292C", lw=0.75, alpha=0.55, zorder=4.3)

    # --- Top Surface Facets (Painter's algorithm from back to front) ---
    SX, SY = proj(u_phys, V, Z)
    norm_b = Normalize(vmin=1590.0, vmax=1650.0)
    hs_b = _hillshade(Z, dx=1.0, dy=1.0, azimuth=295, altitude=38)

    for j in range(nv - 2, -1, -1):
        for i in range(nu - 1):
            zm = 0.25 * (Z[j, i] + Z[j, i + 1] + Z[j + 1, i + 1] + Z[j + 1, i])
            hsm = 0.25 * (hs_b[j, i] + hs_b[j, i + 1] + hs_b[j + 1, i + 1] + hs_b[j + 1, i])
            col = np.array(elev_cmap(norm_b(zm))[:3])
            # Directional shading + subtle facet jitter to mimic DEM mesh texture
            mult = np.clip(0.76 + 0.34 * hsm + rng.normal(0, 0.018), 0.58, 1.12)
            col = np.clip(col * mult, 0.0, 1.0)
            quad = [
                (SX[j, i], SY[j, i]),
                (SX[j, i + 1], SY[j, i + 1]),
                (SX[j + 1, i + 1], SY[j + 1, i + 1]),
                (SX[j + 1, i], SY[j + 1, i]),
            ]
            ax.add_patch(Polygon(quad, closed=True, facecolor=col, edgecolor=col, lw=0.25, zorder=5))

    # Streamflow branching network on top surface
    def draw_stream(uv_pts, lw=1.4, col=None):
        if col is None:
            col = colors["stream"]
        pts_s = []
        for uu, vv in uv_pts:
            # Interpolate Z at (uu, vv)
            iu = int(np.clip(round(uu * (nu - 1)), 0, nu - 1))
            iv = int(np.clip(round(vv * (nv - 1)), 0, nv - 1))
            pts_s.append(proj(u_phys[iv, iu], v[iv], Z[iv, iu] + 0.5))
        pts_s = np.asarray(pts_s)
        ax.plot(pts_s[:, 0], pts_s[:, 1], color=col, linewidth=lw,
                solid_capstyle="round", zorder=7)

    # Main stem from front edge up into middle valley
    main_stem = [(0.50, 0.01), (0.49, 0.14), (0.50, 0.28), (0.52, 0.44), (0.53, 0.60), (0.52, 0.74)]
    draw_stream(main_stem, lw=2.3)
    draw_stream([(0.50, 0.28), (0.42, 0.36), (0.37, 0.45)], lw=1.0)
    draw_stream([(0.52, 0.44), (0.61, 0.50), (0.68, 0.58)], lw=1.15)
    draw_stream([(0.53, 0.58), (0.47, 0.66), (0.44, 0.73)], lw=0.95)
    draw_stream([(0.52, 0.68), (0.59, 0.74), (0.64, 0.80)], lw=0.85)
    draw_stream([(0.49, 0.18), (0.44, 0.24)], lw=0.8)
    draw_stream([(0.51, 0.36), (0.57, 0.40)], lw=0.85)

    # Geophone line across middle slope (small pin markers)
    geo_us = np.linspace(0.18, 0.82, 13)
    geo_vs = 0.43 + 0.05 * np.sin(np.pi * (geo_us - 0.18) / 0.64)
    gpts = []
    for uu, vv in zip(geo_us, geo_vs):
        iu = int(np.clip(round(uu * (nu - 1)), 0, nu - 1))
        iv = int(np.clip(round(vv * (nv - 1)), 0, nv - 1))
        gx, gy = proj(u_phys[iv, iu], v[iv], Z[iv, iu] + 0.6)
        gpts.append((gx, gy))
        # Tiny vertical pin + square head
        ax.plot([gx, gx], [gy, gy + 0.017], color="#1A3380", linewidth=1.1, zorder=8)
        ax.scatter([gx], [gy + 0.018], s=14, marker="s", facecolor=colors["geophone"],
                   edgecolor="#FFFFFF", linewidth=0.3, zorder=9)
    gpts = np.asarray(gpts)
    ax.plot(gpts[:, 0], gpts[:, 1], color="#1E2C45", linewidth=0.85, linestyle=(0, (2.2, 1.8)), zorder=7.5)

    # Precipitation icons (vector raindrop + snowflake — no emoji!)
    ax.text(0.865, 0.945, "降水", fontsize=12.5, fontweight="bold", color="#111111", ha="center", va="center")
    # Vector raindrop
    drop_t = np.linspace(0, 2 * np.pi, 40)
    dx_d = 0.835 + 0.017 * np.sin(drop_t) * (1 - 0.35 * np.cos(drop_t))
    dy_d = 0.870 - 0.023 * np.cos(drop_t)
    ax.add_patch(Polygon(np.column_stack([dx_d, dy_d]), closed=True,
                         facecolor=colors["precip"], edgecolor="#2A6EA6", lw=0.7, zorder=10))
    # Subtle highlight inside raindrop
    ax.scatter([0.829], [0.865], s=10, facecolor="#D6EEFF", edgecolor="none", zorder=11)
    # Vector snowflake
    sx0, sy0, sr = 0.892, 0.872, 0.020
    for ang in np.linspace(0, np.pi, 3, endpoint=False):
        dx_s, dy_s = sr * np.cos(ang), sr * np.sin(ang) * 1.1
        ax.plot([sx0 - dx_s, sx0 + dx_s], [sy0 - dy_s, sy0 + dy_s], color="#5BA4DB", lw=1.4, zorder=10)
        for sgn in (-1, 1):
            bx = sx0 + sgn * 0.62 * dx_s
            by = sy0 + sgn * 0.62 * dy_s
            for off_a in (-0.65, 0.65):
                ax.plot([bx, bx + sgn * 0.32 * sr * np.cos(ang + off_a)],
                        [by, by + sgn * 0.32 * sr * np.sin(ang + off_a) * 1.1],
                        color="#5BA4DB", lw=0.9, zorder=10)

    # Three thick curved precipitation/flow arrows entering from top-right
    _draw_glossy_curved_arrow(
        ax, [(0.910, 0.835), (0.915, 0.725), (0.885, 0.630), (0.785, 0.585)],
        width_start=0.026, width_end=0.014, head_len=0.046, head_width=0.046,
        facecolor=colors["arrow_quick"], edgecolor="#FFFFFF", lw=0.8, zorder=12, shadow=True,
    )
    _draw_glossy_curved_arrow(
        ax, [(0.918, 0.765), (0.928, 0.630), (0.885, 0.525), (0.775, 0.495)],
        width_start=0.021, width_end=0.013, head_len=0.044, head_width=0.042,
        facecolor=colors["arrow_quick"], edgecolor="#FFFFFF", lw=0.8, zorder=11.5, shadow=True,
    )
    _draw_glossy_curved_arrow(
        ax, [(0.922, 0.690), (0.938, 0.540), (0.895, 0.430), (0.790, 0.388)],
        width_start=0.019, width_end=0.013, head_len=0.044, head_width=0.040,
        facecolor=colors["arrow_sub"], edgecolor="#FFFFFF", lw=0.8, zorder=11, shadow=True,
    )

    # Labels on Panel B with halos for crisp readability
    halo_dark = [pe.withStroke(linewidth=2.4, foreground="#1A1A1A", alpha=0.85)]
    halo_light = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF", alpha=0.85)]

    ax.text(0.525, 0.765, "河道径流", fontsize=11.5, fontweight="bold", color="#9BD2FA",
            ha="center", va="center", path_effects=halo_dark, zorder=15)
    ax.text(0.305, 0.468, "检波器", fontsize=11.0, fontweight="bold", color="#111111",
            ha="center", va="center", path_effects=halo_light, zorder=15)
    ax.text(0.715, 0.665, "快速流", fontsize=11.4, fontweight="bold", color=colors["label_quick"],
            rotation=28, ha="center", va="center", path_effects=halo_dark, zorder=15)
    ax.text(0.680, 0.465, "地下径流", fontsize=11.2, fontweight="bold", color=colors["label_sub"],
            rotation=28, ha="center", va="center", path_effects=halo_dark, zorder=15)

    # Vertical mini colorbar at top-left of Panel B
    cax_b = fig.add_axes([0.545, 0.805, 0.019, 0.118])
    sm_b = ScalarMappable(norm=norm_b, cmap=elev_cmap)
    cb_b = fig.colorbar(sm_b, cax=cax_b, orientation="vertical")
    cb_b.set_ticks([1590, 1650])
    cb_b.set_ticklabels(["1590 m", "1650 m"])
    cb_b.ax.tick_params(labelsize=9.5, length=0, pad=5)
    cb_b.outline.set_linewidth(0.6)
    cax_b.set_title("高程", fontsize=10.8, fontweight="bold", pad=8, loc="left")

    # Scale bar at bottom-right of Panel B
    sb_y = 0.032
    sb_x0 = 0.655
    sb_w = 0.245
    h_sb = 0.014
    ax.add_patch(mpatches.Rectangle((sb_x0, sb_y), sb_w * 0.25, h_sb,
                                    facecolor="#111111", edgecolor="#111111", lw=0.8))
    ax.add_patch(mpatches.Rectangle((sb_x0 + sb_w * 0.25, sb_y), sb_w * 0.25, h_sb,
                                    facecolor="#FFFFFF", edgecolor="#111111", lw=0.8))
    ax.add_patch(mpatches.Rectangle((sb_x0 + sb_w * 0.50, sb_y), sb_w * 0.50, h_sb,
                                    facecolor="#111111", edgecolor="#111111", lw=0.8))
    for frac, lab in [(0.0, "0"), (0.25, "0.05"), (0.50, "0.1"), (1.0, "0.2")]:
        ax.text(sb_x0 + frac * sb_w, sb_y + 0.022, lab, fontsize=8.8, ha="center", va="bottom", color="#111111")
    ax.text(sb_x0 + sb_w + 0.012, sb_y + 0.006, "英里", fontsize=9.0, ha="left", va="center", color="#111111")


# ---------------------------------------------------------------------------
# Panel C: Depth / P-wave velocity vertical gradient + 3 material cards
# ---------------------------------------------------------------------------
def _make_regolith_tex(h=160, w=160):
    rng = np.random.default_rng(101)
    img = np.zeros((h, w, 3), dtype=float)
    base = np.array([0.62, 0.53, 0.43])
    noise = gaussian_filter(rng.normal(0, 0.09, (h, w)), sigma=2.2)
    img[..., :] = np.clip(base[None, None, :] + noise[..., None], 0.25, 0.85)
    # Add pebbles / grains
    yy, xx = np.ogrid[:h, :w]
    for _ in range(180):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        rx = rng.uniform(1.5, 6.2)
        ry = rx * rng.uniform(0.6, 1.3)
        ang = rng.uniform(0, np.pi)
        dx = (xx - cx) * np.cos(ang) + (yy - cy) * np.sin(ang)
        dy = -(xx - cx) * np.sin(ang) + (yy - cy) * np.cos(ang)
        mask = (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0
        tone = rng.choice([0.36, 0.48, 0.72, 0.82])
        tint = np.array([tone + 0.06, tone, tone - 0.06])
        img[mask] = np.clip(tint, 0.18, 0.90)
        # Tiny shadow edge on large pebbles
        if rx > 4.0:
            sh = (((dx - 1.2) / rx) ** 2 + ((dy + 1.2) / ry) ** 2 <= 1.0) & (~mask)
            img[sh] *= 0.72
    return np.clip(img, 0, 1)


def _make_fractured_tex(h=160, w=160):
    rng = np.random.default_rng(202)
    img = np.full((h, w, 3), 0.63, dtype=float)
    noise = gaussian_filter(rng.normal(0, 0.04, (h, w)), sigma=4.0)
    img = np.clip(img + noise[..., None], 0.45, 0.78)
    # Use Voronoi cell ridges to produce crisp authentic rock fracture network
    pts = rng.uniform(0.08, 0.92, (24, 2))
    # Tile around borders for clean coverage
    extra = np.array([[-0.2, 0.2], [-0.2, 0.6], [1.2, 0.3], [1.2, 0.8],
                      [0.3, -0.2], [0.7, -0.2], [0.2, 1.2], [0.8, 1.2]])
    pts_all = np.vstack([pts, extra])
    vor = Voronoi(pts_all)
    # Rasterize ridges onto image mask
    yy, xx = np.mgrid[0:h, 0:w]
    px = xx / float(w)
    py = yy / float(h)
    crack_mask = np.zeros((h, w), dtype=bool)
    for ridge in vor.ridge_vertices:
        if -1 in ridge:
            continue
        p0, p1 = vor.vertices[ridge[0]], vor.vertices[ridge[1]]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        seg_len2 = dx * dx + dy * dy
        if seg_len2 < 1e-6:
            continue
        t = np.clip(((px - p0[0]) * dx + (py - p0[1]) * dy) / seg_len2, 0.0, 1.0)
        dist = np.hypot(px - (p0[0] + t * dx), py - (p0[1] + t * dy))
        crack_mask |= (dist < rng.uniform(0.0045, 0.009))
    img[crack_mask] = np.array([0.14, 0.16, 0.18])
    return np.clip(img, 0, 1)


def _make_fresh_tex(h=160, w=160):
    rng = np.random.default_rng(303)
    img = np.full((h, w, 3), 0.56, dtype=float)
    noise = gaussian_filter(rng.normal(0, 0.025, (h, w)), sigma=6.0)
    fine = gaussian_filter(rng.normal(0, 0.012, (h, w)), sigma=1.2)
    img = np.clip(img + noise[..., None] + fine[..., None], 0.44, 0.68)
    # Two very subtle hairline seams
    yy, xx = np.mgrid[0:h, 0:w]
    for y0, slope, x_start, x_end in [(0.42, 0.12, 0.15, 0.52), (0.68, -0.08, 0.58, 0.90)]:
        dist = np.abs((yy / h) - (y0 + slope * ((xx / w) - 0.5)))
        m = (dist < 0.004) & (xx / w > x_start) & (xx / w < x_end)
        img[m] *= 0.80
    return np.clip(img, 0, 1)


def _build_panel_c(fig, vel_cmap, colors):
    ax = fig.add_axes([0.015, 0.015, 0.475, 0.375])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Left vertical diverging gradient arrow (top = crimson/low Vp/shallow, bottom = blue/high Vp/deep)
    ax_cx = 0.215
    bar_w = 0.056
    y_top = 0.935
    y_neck = 0.135
    y_tip = 0.032
    head_half = 0.068

    arrow_verts = [
        (ax_cx - bar_w / 2, y_top),
        (ax_cx + bar_w / 2, y_top),
        (ax_cx + bar_w / 2, y_neck),
        (ax_cx + head_half, y_neck),
        (ax_cx, y_tip),
        (ax_cx - head_half, y_neck),
        (ax_cx - bar_w / 2, y_neck),
        (ax_cx - bar_w / 2, y_top),
    ]
    arrow_path = MplPath(arrow_verts, closed=True)
    clip_patch = PathPatch(arrow_path, facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(clip_patch)

    grad = np.linspace(0.0, 1.0, 256)[:, None]
    im = ax.imshow(grad, extent=[ax_cx - head_half, ax_cx + head_half, y_tip, y_top],
                   cmap=vel_cmap, origin="upper", aspect="auto", zorder=2)
    im.set_clip_path(clip_patch)

    # Labels around gradient arrow
    ax.text(0.065, 0.875, "浅", fontsize=11.0, ha="center", va="center", color="#111111")
    ax.text(0.065, 0.515, "深度", fontsize=11.5, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(0.065, 0.155, "深", fontsize=11.0, ha="center", va="center", color="#111111")

    ax.text(0.355, 0.875, "低", fontsize=11.0, ha="center", va="center", color="#111111")
    ax.text(0.355, 0.515, "纵波\n速度", fontsize=11.5, fontweight="bold", ha="center", va="center",
            color="#111111", linespacing=1.25)
    ax.text(0.355, 0.155, "高", fontsize=11.0, ha="center", va="center", color="#111111")

    # Three material swatch cards + properties
    cards = [
        ("1", _make_regolith_tex(), "风化层", "低 $V_p$", r"$K_1 = 1.3 \times 10^{-2}\ \mathrm{m\ h^{-1}}$", 0.675),
        ("2", _make_fractured_tex(), "裂隙基岩", "中等 $V_p$", r"$K_2 = 2.9 \times 10^{-4}\ \mathrm{m\ h^{-1}}$", 0.358),
        ("3", _make_fresh_tex(), "新鲜基岩", "高 $V_p$", r"$K_3 = 3.3 \times 10^{-5}\ \mathrm{m\ h^{-1}}$", 0.042),
    ]
    card_x = 0.455
    card_w = 0.185
    card_h = 0.275
    text_x = 0.672

    for num, tex, title, vp_txt, k_txt, cy in cards:
        # Soft drop shadow
        sh = FancyBboxPatch((card_x + 0.008, cy - 0.010), card_w, card_h,
                            boxstyle="round,pad=0.0,rounding_size=0.025",
                            facecolor="#A5ACB5", edgecolor="none", alpha=0.45, zorder=1)
        ax.add_patch(sh)
        # Rounded clip frame
        box = FancyBboxPatch((card_x, cy), card_w, card_h,
                             boxstyle="round,pad=0.0,rounding_size=0.025",
                             facecolor="none", edgecolor=colors["card_border"],
                             linewidth=2.0, zorder=4)
        ax.add_patch(box)
        ti = ax.imshow(tex, extent=[card_x, card_x + card_w, cy, cy + card_h],
                       aspect="auto", zorder=3)
        ti.set_clip_path(box)

        # Number badge inside top-left corner of swatch (aspect-compensated circle)
        bx, by = card_x + 0.032, cy + card_h - 0.052
        ax.add_patch(Ellipse((bx, by), width=0.031, height=0.050, facecolor="#F7F8FA",
                             edgecolor="#4A5058", linewidth=0.9, alpha=0.92, zorder=5))
        ax.text(bx, by - 0.001, num, fontsize=8.5, fontweight="bold",
                color="#1F2429", ha="center", va="center", zorder=6)

        # Descriptor text on right
        ax.text(text_x, cy + card_h * 0.78, title, fontsize=11.8, fontweight="bold",
                color="#111111", ha="left", va="center")
        ax.text(text_x, cy + card_h * 0.45, f"• {vp_txt}", fontsize=10.5,
                color="#1A1A1A", ha="left", va="center")
        ax.text(text_x, cy + card_h * 0.16, f"• {k_txt}", fontsize=10.3,
                color="#1A1A1A", ha="left", va="center")


# ---------------------------------------------------------------------------
# Panel D: 2D P-wave velocity cross-section tomogram + flow arrows
# ---------------------------------------------------------------------------
def _build_panel_d(fig, vel_cmap, colors):
    ax = fig.add_axes([0.520, 0.095, 0.435, 0.252])

    rng = np.random.default_rng(55)
    nx, ny = 360, 180
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    X, Y = np.meshgrid(x, y)

    # Surface V-shaped valley profile
    def surf_fn(xx):
        left = 0.78 + 0.055 * np.exp(-((xx - 0.12) / 0.12) ** 2) - 0.56 * np.clip((xx - 0.10) / 0.44, 0, 1) ** 1.25
        right = 0.22 + 0.51 * np.clip((xx - 0.54) / 0.40, 0, 1) ** 0.85
        s = np.where(xx <= 0.54, left, right)
        return np.clip(s, 0.22, 0.86)

    y_surf = surf_fn(x)
    Y_surf = surf_fn(X)

    # Interface 1: bottom of regolith (thicker on left & right shoulders, very thin in trough)
    thick_reg = (
        0.04
        + 0.155 * np.exp(-((x - 0.16) / 0.25) ** 2)
        + 0.13 * np.exp(-((x - 0.85) / 0.22) ** 2)
        + 0.025 * np.sin(3.5 * np.pi * x)
    )
    thick_reg = np.clip(thick_reg, 0.032, 0.22)
    y_int1 = np.maximum(y_surf - thick_reg, 0.20)
    Y_int1 = np.interp(X, x, y_int1)

    # Interface 2: smooth fresh bedrock dome rising under the valley center
    y_int2 = 0.36 * np.exp(-((x - 0.57) / 0.145) ** 2) - 0.04
    Y_int2 = np.interp(X, x, y_int2)

    # Velocity model (400 to 4000 m/s)
    d_surf = Y_surf - Y
    d_int2 = Y_int2 - Y

    vel = np.full_like(X, 2180.0)
    # Regolith: ~550 to ~1800 m/s
    vel += -1520.0 * np.exp(-np.maximum(d_surf, 0.0) / 0.165)
    # Extra dark red shallow left & right edges
    vel -= 340.0 * np.clip(1.0 - np.maximum(d_surf, 0.0) / 0.12, 0, 1)
    # Fractured zone gentle deepening blue transition (2200 to 2900)
    vel += 620.0 * np.exp(-((X - 0.56) / 0.38) ** 2) * np.clip(1.0 - Y / 0.52, 0, 1)
    vel += 280.0 * np.clip((0.36 - Y) / 0.36, 0, 1)
    # Fresh bedrock dome boost (3250 to 4000 m/s)
    dome_blend = 1.0 / (1.0 + np.exp(-d_int2 / 0.036))
    vel = vel * (1.0 - dome_blend) + (3560.0 + 440.0 * np.clip(d_int2 / 0.24, 0, 1)) * dome_blend

    # Subtle mesh-like tomographic texture
    tex_noise = gaussian_filter(rng.normal(0, 1.0, (ny, nx)), sigma=3.5)
    vel = vel + 75.0 * tex_noise
    vel = np.clip(vel, 400.0, 4000.0)

    # Mask above surface with white
    vel_masked = np.ma.masked_where(Y > Y_surf, vel)

    norm_d = Normalize(vmin=400.0, vmax=4000.0)
    ax.set_facecolor("#FFFFFF")
    ax.imshow(vel_masked, origin="lower", extent=[0, 1, 0, 1], cmap=vel_cmap,
              norm=norm_d, aspect="auto", zorder=1)

    # Subtle fine triangulation / cellular mesh look inside fresh bedrock dome
    for _ in range(95):
        cx = rng.uniform(0.38, 0.76)
        cy = rng.uniform(0.01, 0.27)
        if cy < np.interp(cx, x, y_int2) - 0.01:
            ang = rng.uniform(0, 2 * np.pi)
            r = rng.uniform(0.018, 0.038)
            tri = np.array([
                [cx + r * np.cos(ang), cy + r * np.sin(ang)],
                [cx + r * np.cos(ang + 2.1), cy + r * np.sin(ang + 2.1)],
                [cx + r * np.cos(ang + 4.2), cy + r * np.sin(ang + 4.2)],
            ])
            ax.add_patch(Polygon(tri, closed=True, facecolor="none",
                                 edgecolor="#FFFFFF", alpha=0.07, lw=0.45, zorder=2))

    # Stream water pool in valley trough
    pool_y = 0.295
    pool_pts = np.array([
        [0.495, pool_y], [0.585, pool_y], [0.540, 0.218],
    ])
    ax.add_patch(Polygon(pool_pts, closed=True, facecolor=colors["stream"],
                         edgecolor="#5BA4DB", linewidth=0.5, alpha=0.88, zorder=3))

    # Surface line & receiver black dots
    ax.plot(x, y_surf, color="#141414", linewidth=1.25, zorder=5)
    dot_xs = np.linspace(0.03, 0.97, 29)
    dot_ys = surf_fn(dot_xs)
    ax.scatter(dot_xs, dot_ys, s=11, facecolor="#111111", edgecolor="#111111", zorder=6)

    # Interface contours
    ax.plot(x, y_int1, color="#111111", linewidth=1.15, zorder=5)
    m2 = y_int2 >= 0.0
    ax.plot(x[m2], y_int2[m2], color="#111111", linewidth=1.15, zorder=5)

    # Thick curved flow arrows converging into valley stream
    _draw_glossy_curved_arrow(
        ax, [(0.145, 0.655), (0.310, 0.540), (0.450, 0.395), (0.535, 0.305)],
        width_start=0.042, width_end=0.025, head_len=0.068, head_width=0.088,
        facecolor=colors["arrow_regolith"], edgecolor="#FFFFFF", lw=0.6, zorder=7,
    )
    _draw_glossy_curved_arrow(
        ax, [(0.185, 0.335), (0.320, 0.300), (0.455, 0.290), (0.555, 0.292)],
        width_start=0.034, width_end=0.022, head_len=0.058, head_width=0.072,
        facecolor=colors["arrow_fractured"], edgecolor="#FFFFFF", lw=0.55, zorder=7.5,
    )
    _draw_glossy_curved_arrow(
        ax, [(0.235, 0.145), (0.360, 0.175), (0.480, 0.240), (0.555, 0.290)],
        width_start=0.028, width_end=0.020, head_len=0.055, head_width=0.068,
        facecolor=colors["arrow_fractured"], edgecolor="#FFFFFF", lw=0.55, zorder=7.2,
    )

    # Number badges 1 and 2 on left side (aspect-compensated circles)
    for num, bx, by in [("1", 0.048, 0.775), ("2", 0.048, 0.145)]:
        ax.add_patch(Ellipse((bx, by), width=0.029, height=0.064, facecolor="#111111",
                             edgecolor="#111111", zorder=9))
        ax.text(bx, by - 0.002, num, fontsize=7.8, fontweight="bold",
                color="#FFFFFF", ha="center", va="center", zorder=10)

    # Labels inside Panel D
    halo_w = [pe.withStroke(linewidth=2.2, foreground="#FFFFFF", alpha=0.8)]
    halo_b = [pe.withStroke(linewidth=2.2, foreground="#0A1E9C", alpha=0.55)]
    ax.text(0.185, 0.665, "风化层", fontsize=11.0, fontweight="bold", color="#111111",
            ha="center", va="center", path_effects=halo_w, zorder=10)
    ax.text(0.175, 0.245, "裂隙\n基岩", fontsize=10.8, fontweight="bold", color="#111111",
            ha="center", va="center", linespacing=1.18, path_effects=halo_w, zorder=10)
    ax.text(0.560, 0.115, "新鲜\n基岩", fontsize=10.8, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", linespacing=1.15, path_effects=halo_b, zorder=10)
    ax.text(0.550, 0.445, "河道径流", fontsize=10.8, fontweight="bold", color="#3A96DE",
            ha="center", va="center", path_effects=halo_w, zorder=10)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#1A1A1A")
        sp.set_linewidth(1.0)

    # Horizontal colorbar below Panel D
    cax_d = fig.add_axes([0.520, 0.048, 0.435, 0.019])
    sm_d = ScalarMappable(norm=norm_d, cmap=vel_cmap)
    cb_d = fig.colorbar(sm_d, cax=cax_d, orientation="horizontal")
    cb_d.set_ticks([400, 1300, 2200, 3100, 4000])
    cb_d.set_ticklabels(["400", "1300", "2200", "3100", "4000"])
    cb_d.ax.tick_params(labelsize=9.0, length=3.0, pad=2.5)
    cb_d.set_label(r"速度 ($\mathrm{m\ s^{-1}}$)", fontsize=10.2, fontweight="bold", labelpad=3)
    cb_d.outline.set_linewidth(0.8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    elev_a_cmap, elev_b_cmap, vel_cmap, colors = _make_themes()

    # Exact aspect ratio 1600 / 1246 = 1.2841
    fig = plt.figure(figsize=(12.84, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor frame to lock tight bbox aspect ratio to exact 1.284
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], color="#FEFEFE", linewidth=0.2)

    # Build 4 panels
    _build_panel_a(fig, elev_a_cmap, colors)
    _build_panel_b(fig, elev_b_cmap, colors)
    _build_panel_c(fig, vel_cmap, colors)
    _build_panel_d(fig, vel_cmap, colors)

    # Bold panel labels A, B, C, D
    fig.text(0.012, 0.972, "A", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.502, 0.972, "B", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.012, 0.392, "C", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.502, 0.392, "D", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
