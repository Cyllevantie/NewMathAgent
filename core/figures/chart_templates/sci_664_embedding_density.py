# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.markers import MarkerStyle
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env overrides are set."""
    recolor_env = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    defaults = {
        "C28": "#B89BC9",
        "C1": "#6DC938",
        "C15": "#A949CE",
        "C9": "#EDE64F",
        "C40": "#5AD3E8",
        "C34": "#95B3C9",
        "C37": "#546CA1",
        "C38": "#8B97A6",
        "C21": "#8C9BC1",
        "C26": "#95B09B",
        "C24": "#5A7235",
        "C29": "#41A645",
        "C27": "#629457",
        "C31": "#BC8437",
        "C33": "#C4C64A",
        "BRIDGE": "#B8C0C3",
        "BRIDGE_WARM": "#E5A05A",
        "C8": "#61BE96",
        "C5": "#BC3D49",
        "C18": "#E95AA6",
        "C25": "#61982D",
        "C36": "#8CC952",
        "C11": "#DD6B1A",
        "C11_TAIL": "#C7C74B",
        "C41": "#6B61C7",
        "C17": "#FF8812",
        "OTHER": "#555555",
    }

    if not recolor_env and not cmap_env:
        return defaults

    if recolor_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = list(plt.get_cmap("viridis")(np.linspace(0.08, 0.92, 12)))
    else:
        cmap = plt.get_cmap(cmap_env)
        pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.94, 14)]

    keys = list(defaults.keys())
    remapped = {}
    for i, k in enumerate(keys):
        remapped[k] = pal[i % len(pal)]
    remapped["C17"] = pal[0]
    remapped["C41"] = pal[min(2, len(pal) - 1)] if len(pal) > 2 else pal[-1]
    remapped["OTHER"] = pal[min(4, len(pal) - 1)] if len(pal) > 4 else "#666666"
    remapped["BRIDGE"] = pal[min(3, len(pal) - 1)] if len(pal) > 3 else "#999999"
    return remapped


def _sample_polyline_cloud(rng, ctrl_pts, n, sigma_perp=0.015, sigma_para=0.008,
                           halo_frac=0.03, halo_scale=1.55, t_bias=(1.0, 1.0),
                           width_profile=None):
    """Sample dense organic UMAP-like filaments along a smooth piecewise polyline."""
    pts = np.asarray(ctrl_pts, dtype=float)
    if len(pts) == 1:
        core = pts[0] + rng.normal(0.0, sigma_perp, size=(n, 2))
        return core[:, 0], core[:, 1]

    # Densify control curve via smooth quadratic/catmull-like interpolation using numpy
    diffs = np.diff(pts, axis=0)
    seglens = np.hypot(diffs[:, 0], diffs[:, 1])
    cumlen = np.concatenate([[0.0], np.cumsum(seglens)])
    total = cumlen[-1] if cumlen[-1] > 0 else 1.0
    u_ctrl = cumlen / total

    # Evaluate positions and tangents at sampled parameter t
    t = rng.beta(t_bias[0], t_bias[1], size=n)
    base_x = np.interp(t, u_ctrl, pts[:, 0])
    base_y = np.interp(t, u_ctrl, pts[:, 1])

    # Local tangent angle
    dt = 0.015
    tx = np.interp(np.clip(t + dt, 0, 1), u_ctrl, pts[:, 0]) - np.interp(np.clip(t - dt, 0, 1), u_ctrl, pts[:, 0])
    ty = np.interp(np.clip(t + dt, 0, 1), u_ctrl, pts[:, 1]) - np.interp(np.clip(t - dt, 0, 1), u_ctrl, pts[:, 1])
    norm = np.hypot(tx, ty)
    norm = np.where(norm < 1e-8, 1.0, norm)
    tx /= norm
    ty /= norm
    nx, ny = -ty, tx

    # Optional variable width along the filament
    if width_profile is None:
        w = np.ones(n)
    elif len(width_profile) == 2:
        w = width_profile[0] + (width_profile[1] - width_profile[0]) * t
    else:
        wp = np.asarray(width_profile, dtype=float)
        w = np.interp(t, np.linspace(0, 1, len(wp)), wp)

    # Organic wiggle modulation
    wiggle = 0.008 * np.sin(t * np.pi * 3.0) * (1.0 - 0.3 * np.abs(2 * t - 1))
    # Core vs halo scatter
    is_halo = rng.random(n) < halo_frac
    mult = np.where(is_halo, halo_scale, 1.0)
    # Use a mix of narrow and wide gaussian for dense ridge + airy margin
    sharp = np.where(rng.random(n) < 0.45, 0.55, 1.18)

    d_perp = rng.normal(0.0, 1.0, size=n) * sigma_perp * w * mult * sharp + wiggle
    d_para = rng.normal(0.0, 1.0, size=n) * sigma_para * mult

    x = base_x + d_perp * nx + d_para * tx
    y = base_y + d_perp * ny + d_para * ty
    return x, y


def _sample_blob(rng, cx, cy, n, sx, sy, angle_deg=0.0, halo_frac=0.035, halo_scale=1.55):
    """Sample a tilted organic density lobe with core concentration and soft halo."""
    is_halo = rng.random(n) < halo_frac
    mult = np.where(is_halo, halo_scale, 1.0)
    sharp = np.where(rng.random(n) < 0.5, 0.58, 1.12)
    u = rng.normal(0.0, sx, size=n) * mult * sharp
    v = rng.normal(0.0, sy, size=n) * mult * sharp
    rad = np.deg2rad(angle_deg)
    ca, sa = np.cos(rad), np.sin(rad)
    return cx + u * ca - v * sa, cy + u * sa + v * ca


def _draw_umap_panel(ax, colors, rng):
    """Construct dense multi-cluster UMAP-style manifold matching reference panel a."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    def plot_cloud(x, y, col, s=0.75, alpha=0.35, z=2):
        ax.scatter(x, y, c=col, s=s, alpha=alpha, linewidths=0, edgecolors="none",
                   rasterized=True, zorder=z)

    # 1. Soft neutral bridge wisps connecting the main manifold
    for ctrl, n_pts, sp, col, al in [
        ([(0.29, 0.63), (0.37, 0.56), (0.43, 0.48), (0.46, 0.36)], 4000, 0.026, colors["BRIDGE"], 0.14),
        ([(0.34, 0.72), (0.44, 0.62), (0.52, 0.52), (0.61, 0.45)], 3600, 0.022, colors["BRIDGE"], 0.13),
        ([(0.44, 0.42), (0.54, 0.43), (0.63, 0.41), (0.71, 0.38)], 3200, 0.020, colors["BRIDGE"], 0.15),
        ([(0.36, 0.31), (0.41, 0.39), (0.47, 0.48)], 2600, 0.022, colors["BRIDGE"], 0.15),
        ([(0.46, 0.68), (0.51, 0.63), (0.55, 0.60)], 2000, 0.014, colors["BRIDGE_WARM"], 0.22),
        ([(0.42, 0.71), (0.47, 0.68), (0.51, 0.66)], 1800, 0.013, "#E7A56B", 0.18),
        ([(0.60, 0.48), (0.66, 0.43), (0.72, 0.38)], 1800, 0.013, colors["BRIDGE"], 0.17),
        ([(0.24, 0.56), (0.30, 0.52), (0.35, 0.49)], 1400, 0.015, colors["BRIDGE"], 0.15),
    ]:
        x, y = _sample_polyline_cloud(rng, ctrl, n_pts, sigma_perp=sp, sigma_para=0.011, halo_frac=0.06)
        plot_cloud(x, y, col, s=0.60, alpha=al, z=1)

    # 2. C28 (top-left lavender cloud)
    x, y = _sample_polyline_cloud(rng, [(0.115, 0.845), (0.145, 0.89), (0.175, 0.845)], 4200,
                                  sigma_perp=0.016, width_profile=[0.7, 1.2, 0.85])
    plot_cloud(x, y, colors["C28"], s=0.72, alpha=0.30, z=2)
    x2, y2 = _sample_blob(rng, 0.132, 0.868, 1800, 0.013, 0.020, angle_deg=-25)
    plot_cloud(x2, y2, "#9F7CB8" if colors["C28"] == "#B89BC9" else colors["C28"], s=0.68, alpha=0.25, z=2)

    # 3. C1 (large top green billowing cluster)
    x, y = _sample_polyline_cloud(rng, [(0.425, 0.72), (0.415, 0.83), (0.405, 0.925), (0.388, 0.96)],
                                  12000, sigma_perp=0.023, width_profile=[0.75, 1.25, 1.1, 0.6], halo_frac=0.04)
    plot_cloud(x, y, colors["C1"], s=0.78, alpha=0.28, z=3)
    x2, y2 = _sample_blob(rng, 0.405, 0.885, 5800, 0.024, 0.042, angle_deg=18)
    plot_cloud(x2, y2, "#5EBC2B" if colors["C1"] == "#6DC938" else colors["C1"], s=0.72, alpha=0.24, z=3)
    x3, y3 = _sample_polyline_cloud(rng, [(0.36, 0.80), (0.39, 0.76), (0.425, 0.71)], 3000, sigma_perp=0.016)
    plot_cloud(x3, y3, "#8ED96A" if colors["C1"] == "#6DC938" else colors["C1"], s=0.65, alpha=0.24, z=2)

    # 4. C15 (vivid purple slanted lobe right of C1)
    x, y = _sample_polyline_cloud(rng, [(0.46, 0.72), (0.495, 0.77), (0.525, 0.815), (0.535, 0.84)],
                                  8000, sigma_perp=0.019, width_profile=[0.85, 1.2, 1.05, 0.6], halo_frac=0.035)
    plot_cloud(x, y, colors["C15"], s=0.78, alpha=0.28, z=4)
    x2, y2 = _sample_blob(rng, 0.505, 0.78, 3200, 0.017, 0.031, angle_deg=-22)
    plot_cloud(x2, y2, "#9A42C0" if colors["C15"] == "#A949CE" else colors["C15"], s=0.68, alpha=0.25, z=4)

    # 5. C9 (bright yellow curving lobe upper-left)
    x, y = _sample_polyline_cloud(rng, [(0.245, 0.76), (0.28, 0.815), (0.33, 0.805)],
                                  6400, sigma_perp=0.020, width_profile=[0.8, 1.2, 0.9], halo_frac=0.04)
    plot_cloud(x, y, colors["C9"], s=0.78, alpha=0.33, z=2)

    # 6. C40 (cyan/aqua small cluster left of C9)
    x, y = _sample_polyline_cloud(rng, [(0.195, 0.695), (0.228, 0.725), (0.255, 0.73)],
                                  3000, sigma_perp=0.017, width_profile=[0.7, 1.1, 0.8])
    plot_cloud(x, y, colors["C40"], s=0.78, alpha=0.34, z=3)

    # 7. C34 (soft pale blue-gray diagonal wing)
    x, y = _sample_polyline_cloud(rng, [(0.11, 0.715), (0.15, 0.68), (0.19, 0.66)],
                                  2400, sigma_perp=0.016, width_profile=[0.6, 1.15, 0.9])
    plot_cloud(x, y, colors["C34"], s=0.72, alpha=0.33, z=2)

    # 8. C37 (slate-blue curving arc below C34)
    x, y = _sample_polyline_cloud(rng, [(0.20, 0.65), (0.245, 0.64), (0.275, 0.61)],
                                  3000, sigma_perp=0.015, width_profile=[0.75, 1.2, 0.8])
    plot_cloud(x, y, colors["C37"], s=0.78, alpha=0.38, z=3)

    # 9. C38 (slate-gray diffuse patch below C9)
    x, y = _sample_blob(rng, 0.315, 0.665, 3600, 0.025, 0.032, angle_deg=35)
    plot_cloud(x, y, colors["C38"], s=0.72, alpha=0.28, z=2)
    x2, y2 = _sample_polyline_cloud(rng, [(0.30, 0.65), (0.35, 0.685), (0.38, 0.66)], 2400, sigma_perp=0.018)
    plot_cloud(x2, y2, "#5D697A" if colors["C38"] == "#8B97A6" else colors["C38"], s=0.72, alpha=0.28, z=3)

    # 10. C21 (periwinkle/indigo center cluster)
    x, y = _sample_polyline_cloud(rng, [(0.34, 0.625), (0.385, 0.62), (0.425, 0.595), (0.445, 0.62)],
                                  4800, sigma_perp=0.020, width_profile=[0.8, 1.2, 1.0, 0.7])
    plot_cloud(x, y, colors["C21"], s=0.75, alpha=0.33, z=3)
    x2, y2 = _sample_blob(rng, 0.415, 0.695, 1800, 0.020, 0.018, angle_deg=15)
    plot_cloud(x2, y2, "#62729C" if colors["C21"] == "#8C9BC1" else colors["C21"], s=0.72, alpha=0.30, z=3)

    # 11. C26 (muted sage-grey cluster left-center)
    x, y = _sample_polyline_cloud(rng, [(0.265, 0.565), (0.305, 0.55), (0.345, 0.545)],
                                  3600, sigma_perp=0.022, width_profile=[0.85, 1.15, 0.95])
    plot_cloud(x, y, colors["C26"], s=0.72, alpha=0.33, z=2)

    # 12. C24 (dark olive-moss distinct elongated cluster)
    x, y = _sample_polyline_cloud(rng, [(0.175, 0.555), (0.202, 0.528), (0.245, 0.525)],
                                  3600, sigma_perp=0.013, width_profile=[0.8, 1.15, 0.85])
    plot_cloud(x, y, colors["C24"], s=0.78, alpha=0.40, z=4)
    x2, y2 = _sample_polyline_cloud(rng, [(0.185, 0.59), (0.215, 0.55), (0.235, 0.51)], 1800, sigma_perp=0.012)
    plot_cloud(x2, y2, "#768B46" if colors["C24"] == "#5A7235" else colors["C24"], s=0.68, alpha=0.32, z=3)

    # 13. C29 (emerald vertical core) & C27 (olive lower-left shoulder)
    x, y = _sample_polyline_cloud(rng, [(0.485, 0.595), (0.495, 0.525), (0.505, 0.46)],
                                  5800, sigma_perp=0.020, width_profile=[0.6, 1.25, 1.0])
    plot_cloud(x, y, colors["C29"], s=0.80, alpha=0.36, z=4)
    x2, y2 = _sample_polyline_cloud(rng, [(0.43, 0.52), (0.46, 0.50), (0.495, 0.47)],
                                    3200, sigma_perp=0.018)
    plot_cloud(x2, y2, colors["C27"], s=0.75, alpha=0.36, z=3)
    # Trailing green wisps sweeping down toward C18
    x3, y3 = _sample_polyline_cloud(rng, [(0.505, 0.46), (0.56, 0.425), (0.63, 0.415)], 2600, sigma_perp=0.013)
    plot_cloud(x3, y3, "#49AE52" if colors["C29"] == "#41A645" else colors["C29"], s=0.68, alpha=0.30, z=2)

    # 14. C31 (warm ochre ring-like wisps)
    ring_theta = rng.uniform(0, 2 * np.pi, 3600)
    ring_r = 0.032 + rng.normal(0.0, 0.009, 3600)
    rx = 0.605 + ring_r * np.cos(ring_theta) * 1.18 + 0.015 * np.sin(2 * ring_theta)
    ry = 0.658 + ring_r * np.sin(ring_theta) * 0.72
    plot_cloud(rx, ry, colors["C31"], s=0.82, alpha=0.34, z=3)
    x2, y2 = _sample_polyline_cloud(rng, [(0.58, 0.695), (0.63, 0.705), (0.665, 0.675)], 1800, sigma_perp=0.010)
    plot_cloud(x2, y2, "#9F6A25" if colors["C31"] == "#BC8437" else colors["C31"], s=0.78, alpha=0.36, z=4)

    # 15. C33 (chartreuse vertical-curving tendril)
    x, y = _sample_polyline_cloud(rng, [(0.565, 0.575), (0.585, 0.525), (0.618, 0.47)],
                                  2600, sigma_perp=0.011, width_profile=[0.7, 1.15, 0.8])
    plot_cloud(x, y, colors["C33"], s=0.78, alpha=0.36, z=3)

    # 16. C8 (seafoam/teal left wing of lower-center pair)
    x, y = _sample_polyline_cloud(rng, [(0.405, 0.25), (0.412, 0.31), (0.44, 0.36)],
                                  7200, sigma_perp=0.021, width_profile=[1.0, 1.25, 0.9], halo_frac=0.035)
    plot_cloud(x, y, colors["C8"], s=0.78, alpha=0.32, z=3)

    # 17. C5 (crimson/berry red right lobe of lower-center pair)
    x, y = _sample_polyline_cloud(rng, [(0.448, 0.23), (0.475, 0.285), (0.505, 0.345)],
                                  9600, sigma_perp=0.021, width_profile=[0.9, 1.25, 0.95], halo_frac=0.035)
    plot_cloud(x, y, colors["C5"], s=0.78, alpha=0.29, z=4)
    x2, y2 = _sample_blob(rng, 0.485, 0.285, 3800, 0.019, 0.030, angle_deg=-15)
    plot_cloud(x2, y2, "#A82A38" if colors["C5"] == "#BC3D49" else colors["C5"], s=0.70, alpha=0.26, z=4)

    # 18. C18 (bright magenta-pink fan with slender upper neck)
    x, y = _sample_polyline_cloud(rng, [(0.68, 0.44), (0.715, 0.385), (0.71, 0.32), (0.685, 0.28)],
                                  10200, sigma_perp=0.020, width_profile=[0.45, 0.95, 1.35, 0.9], halo_frac=0.035)
    plot_cloud(x, y, colors["C18"], s=0.78, alpha=0.32, z=4)
    x2, y2 = _sample_blob(rng, 0.71, 0.34, 4200, 0.023, 0.029, angle_deg=20)
    plot_cloud(x2, y2, "#D83C91" if colors["C18"] == "#E95AA6" else colors["C18"], s=0.72, alpha=0.28, z=4)

    # 19. C25 (olive-lime sweeping cluster lower-right of C18)
    x, y = _sample_polyline_cloud(rng, [(0.74, 0.335), (0.775, 0.28), (0.815, 0.22)],
                                  7800, sigma_perp=0.017, width_profile=[0.8, 1.15, 0.8], halo_frac=0.035)
    plot_cloud(x, y, colors["C25"], s=0.78, alpha=0.34, z=4)

    # 20. C36 (soft yellow-green teardrop bottom-center-right)
    x, y = _sample_polyline_cloud(rng, [(0.645, 0.175), (0.66, 0.225), (0.678, 0.258)],
                                  4800, sigma_perp=0.016, width_profile=[0.85, 1.1, 0.65], halo_frac=0.035)
    plot_cloud(x, y, colors["C36"], s=0.78, alpha=0.34, z=3)

    # 21. C11 (isolated vivid burnt-orange island bottom-left + golden tail)
    x, y = _sample_blob(rng, 0.095, 0.135, 10500, 0.022, 0.030, angle_deg=-25, halo_frac=0.025, halo_scale=1.45)
    plot_cloud(x, y, colors["C11"], s=0.80, alpha=0.34, z=4)
    x2, y2 = _sample_polyline_cloud(rng, [(0.068, 0.105), (0.102, 0.14), (0.135, 0.195)],
                                    3600, sigma_perp=0.010, width_profile=[1.0, 1.1, 0.5], halo_frac=0.02)
    plot_cloud(x2, y2, "#CC540E" if colors["C11"] == "#DD6B1A" else colors["C11"], s=0.76, alpha=0.32, z=4)
    x3, y3 = _sample_polyline_cloud(rng, [(0.118, 0.178), (0.148, 0.225), (0.18, 0.268)],
                                    2000, sigma_perp=0.0065, width_profile=[0.8, 0.6, 0.3], halo_frac=0.02)
    plot_cloud(x3, y3, colors["C11_TAIL"], s=0.72, alpha=0.36, z=3)

    # 22. Highlighted Dashed Box containing C41 (purple apex) & C17 (orange sweeping arc)
    box_x0, box_y0, box_w, box_h = 0.688, 0.515, 0.295, 0.240
    rect = mpatches.Rectangle(
        (box_x0, box_y0), box_w, box_h,
        fill=False, edgecolor="#4D4D4D", linewidth=1.7,
        linestyle=(0, (3.2, 2.2)), zorder=8
    )
    ax.add_patch(rect)

    # C17 airy sweeping crescent from bottom-left up toward top-right crest (matching reference flame shape)
    x, y = _sample_polyline_cloud(
        rng, [(0.708, 0.525), (0.760, 0.562), (0.818, 0.618), (0.862, 0.662), (0.885, 0.688)],
        6400, sigma_perp=0.0075, sigma_para=0.005, width_profile=[0.6, 1.05, 1.25, 1.0, 0.55],
        halo_frac=0.06, halo_scale=1.9
    )
    plot_cloud(x, y, colors["C17"], s=0.72, alpha=0.28, z=5)

    # C17 airy orange diagonal wing & bright wisps reaching right-lower edge
    x2, y2 = _sample_polyline_cloud(
        rng, [(0.878, 0.672), (0.892, 0.618), (0.918, 0.572), (0.960, 0.542)],
        3200, sigma_perp=0.0052, sigma_para=0.004, width_profile=[0.75, 0.85, 0.70, 0.35],
        halo_frac=0.05, halo_scale=1.7
    )
    plot_cloud(x2, y2, colors["C17"], s=0.70, alpha=0.28, z=5)

    # C17 compact glowing mid-lobe
    x3, y3 = _sample_polyline_cloud(
        rng, [(0.835, 0.615), (0.852, 0.648), (0.872, 0.668)],
        1800, sigma_perp=0.008, width_profile=[0.75, 1.0, 0.65], halo_frac=0.04
    )
    plot_cloud(x3, y3, "#FF7A0D" if colors["C17"] == "#FF8812" else colors["C17"], s=0.72, alpha=0.30, z=5)

    # C41 tight sharp purple crest curving at top-right apex inside box
    x4, y4 = _sample_polyline_cloud(
        rng, [(0.872, 0.684), (0.892, 0.696), (0.916, 0.686), (0.928, 0.666)],
        3200, sigma_perp=0.0052, sigma_para=0.0035, width_profile=[0.5, 1.1, 0.85, 0.4],
        halo_frac=0.03, halo_scale=1.5
    )
    plot_cloud(x4, y4, colors["C41"], s=0.78, alpha=0.38, z=6)
    x5, y5 = _sample_polyline_cloud(rng, [(0.895, 0.686), (0.904, 0.656), (0.910, 0.632)],
                                    850, sigma_perp=0.0040, halo_frac=0.03)
    plot_cloud(x5, y5, "#5A52C0" if colors["C41"] == "#6B61C7" else colors["C41"], s=0.70, alpha=0.30, z=5)

    # Subtle stray C41 wisps near bottom-right corner of box
    x6, y6 = _sample_blob(rng, 0.955, 0.562, 180, 0.006, 0.005, angle_deg=-25)
    plot_cloud(x6, y6, colors["C41"], s=0.68, alpha=0.34, z=5)

    # 23. Clean non-overlapping Chinese desensitized labels
    labels = [
        (0.145, 0.900, "C28 离散态簇", "center", 7.6),
        (0.398, 0.840, "C1 主干流簇", "center", 7.6),
        (0.300, 0.785, "C9 表层域簇", "center", 7.4),
        (0.498, 0.778, "C15 高密带簇", "center", 7.5),
        (0.205, 0.742, "C40 调节节点", "center", 7.2),
        (0.105, 0.682, "C34 低幅信号簇\n(因子A1, 因子A2)", "center", 7.0),
        (0.345, 0.688, "C38 响应型表层域", "center", 7.2),
        (0.252, 0.642, "C37 浅层过渡簇", "center", 7.1),
        (0.452, 0.618, "C21 低幅信号簇\n(因子B1, 因子B2)", "center", 7.0),
        (0.608, 0.662, "C31 锚点环簇", "center", 7.4),
        (0.332, 0.568, "C26 储能基质簇", "center", 7.1),
        (0.238, 0.530, "C24 边界表层簇", "center", 7.1),
        (0.448, 0.525, "C29 枢纽核心簇", "center", 7.1),
        (0.415, 0.488, "C27 起始态簇 (因子C1)", "center", 6.9),
        (0.612, 0.468, "C33 偏心锚点簇", "center", 7.3),
        (0.505, 0.325, "C8 高幅信号簇\n(因子D1, 因子D2)", "center", 7.0),
        (0.388, 0.268, "C5 高幅信号簇\n(因子E1, E2, E3)", "center", 7.0),
        (0.692, 0.346, "C18 快速响应簇", "center", 7.3),
        (0.818, 0.312, "C25 协同汇聚簇", "center", 7.3),
        (0.665, 0.218, "C36 末梢分支簇", "center", 7.3),
        (0.098, 0.130, "C11 多域复合簇", "center", 7.6),
        # Box internal labels (clear above/below dense points)
        (0.835, 0.728, "C41 持续低幅区间", "center", 7.5),
        (0.838, 0.562, "C17 波动低幅区间", "center", 7.5),
    ]
    for lx, ly, txt, ha, fs in labels:
        ax.text(
            lx, ly, txt, ha=ha, va="center", fontsize=fs, color="#111111",
            linespacing=1.08, zorder=10
        )


def _draw_density_panel(ax, colors, rng):
    """Draw panel b: overlaid KDE curves matching C41 peak, C17 broad skew, and other classes."""
    xs = np.linspace(-8.2, 5.5, 600)

    # C41: sharp tall peak around -6.15 with small right shoulder
    s_c41 = np.concatenate([
        rng.normal(-6.18, 0.24, 3800),
        rng.normal(-5.85, 0.42, 950),
    ])
    kde_c41 = gaussian_kde(s_c41, bw_method=0.35)(xs)
    # Scale slightly to hit ~1.25 exact peak height
    kde_c41 = kde_c41 * (1.26 / kde_c41.max())

    # C17: wide flat-ish skewed distribution spanning [-6.3, 2.8]
    s_c17 = np.concatenate([
        rng.normal(-5.2, 0.65, 1100),
        rng.normal(-3.4, 1.15, 2200),
        rng.normal(-1.8, 1.10, 1700),
        rng.normal(0.3, 1.05, 800),
    ])
    kde_c17 = gaussian_kde(s_c17, bw_method=0.42)(xs)
    kde_c17 = kde_c17 * (0.185 / kde_c17.max())

    # Other classes: broad left tail rising to peak around +1.85
    s_oth = np.concatenate([
        rng.normal(1.92, 0.85, 4200),
        rng.normal(0.55, 0.92, 1700),
        rng.normal(-0.85, 0.70, 320),
    ])
    kde_oth = gaussian_kde(s_oth, bw_method=0.36)(xs)
    kde_oth = kde_oth * (0.375 / kde_oth.max())

    ax.fill_between(xs, 0, kde_oth, color=colors["OTHER"], alpha=0.80, linewidth=0, zorder=2)
    ax.fill_between(xs, 0, kde_c17, color=colors["C17"], alpha=0.62, linewidth=0, zorder=3)
    ax.fill_between(xs, 0, kde_c41, color=colors["C41"], alpha=0.72, linewidth=0, zorder=4)

    # Top p-value bar
    ax.plot([-5.55, -3.15], [1.31, 1.31], color="#1A1A1A", linewidth=0.95, zorder=5)
    ax.text(-4.35, 1.345, r"$P < 2.2 \times 10^{-16}$", ha="center", va="bottom",
            fontsize=8.2, color="#111111")

    ax.set_xlim(-8.0, 5.5)
    ax.set_ylim(-0.04, 1.46)
    ax.set_xticks([-7.5, -5.0, -2.5, 0, 2.5, 5.0])
    ax.set_xticklabels(["-7.5", "-5.0", "-2.5", "0", "2.5", "5.0"], fontsize=7.6)
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=7.6)
    ax.set_xlabel(r"特征幅值（对数比 $\log_2$）", fontsize=8.4, labelpad=4)
    ax.set_ylabel("密度", fontsize=8.4, labelpad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", length=3.5, width=0.75, color="#222222")

    handles = [
        mpatches.Patch(facecolor=colors["C17"], alpha=0.72, edgecolor="none", label="C17 波动低幅区间"),
        mpatches.Patch(facecolor=colors["C41"], alpha=0.78, edgecolor="none", label="C41 持续低幅区间"),
        mpatches.Patch(facecolor=colors["OTHER"], alpha=0.82, edgecolor="none", label="其他特征类别"),
    ]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.99, 0.96),
              frameon=False, fontsize=7.3, handlelength=1.1, handleheight=1.1,
              labelspacing=0.45, borderaxespad=0.2)


def _draw_lollipop_panel(ax, items, colors, split_bicolor=False, xlim=(-0.8, 25.5), xticks=(0, 5, 10, 15, 20)):
    """Draw a horizontal lollipop enrichment chart with dashed FDR=0.05 threshold line."""
    # Reverse so highest value sits at the top
    labels = [it[0] for it in items][::-1]
    vals = [it[1] for it in items][::-1]
    y_pos = np.arange(len(vals), dtype=float)

    ax.axvline(1.301, color="#4D4D4D", linestyle=(0, (4.5, 3.5)), linewidth=0.95, zorder=1)
    for y, v in zip(y_pos, vals):
        ax.plot([0, v], [y, y], color="#C8C8C8", linewidth=1.65, solid_capstyle="round", zorder=2)

    if not split_bicolor:
        ax.scatter(vals, y_pos, s=94, color=colors["C17"], edgecolors="none", zorder=4)
    else:
        left_m = MarkerStyle("o", fillstyle="left")
        right_m = MarkerStyle("o", fillstyle="right")
        ax.scatter(vals, y_pos, s=98, marker=left_m, color=colors["C41"], edgecolors="none", zorder=4)
        ax.scatter(vals, y_pos, s=98, marker=right_m, color=colors["C17"], edgecolors="none", zorder=4)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=7.0, color="#181818", linespacing=1.05)
    ax.set_ylim(-0.65, len(vals) - 0.35)
    ax.set_xlim(*xlim)
    ax.set_xticks(list(xticks))
    ax.set_xticklabels([str(t) for t in xticks], fontsize=7.6)
    ax.set_xlabel(r"$-\log_{10}(\mathrm{FDR})$", fontsize=8.4, labelpad=3)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", length=3.2, width=0.75, color="#222222")
    ax.tick_params(axis="y", pad=4)


def build_figure(out_png: Path):
    rng = np.random.default_rng(20250411)
    colors = _resolve_colors()

    # Exact aspect ratio 2161 / 1348 = 1.6031
    fig = plt.figure(figsize=(12.825, 8.0), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchor to lock aspect ratio under bbox_inches="tight"
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_lock.set_xlim(0, 1)
    ax_lock.set_ylim(0, 1)
    ax_lock.set_xticks([])
    ax_lock.set_yticks([])
    ax_lock.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=",",
                 markersize=0.5, color="#FEFEFE", zorder=-10)

    # Panel a (left ~60%)
    ax_a = fig.add_axes([0.004, 0.025, 0.598, 0.945])
    _draw_umap_panel(ax_a, colors, rng)

    # Panel b (top-right)
    ax_b = fig.add_axes([0.672, 0.708, 0.295, 0.258])
    _draw_density_panel(ax_b, colors, rng)

    # Panel c top lollipop (C17)
    c17_items = [
        ("通道信号传导 (ID:0007268)", 23.6),
        ("前向跨节点传输 (ID:0098916)", 17.2),
        ("界面连接与黏附调控 (ID:0098742)", 12.1),
        ("基质结构组织 (ID:0030198)", 10.8),
        ("短肽信号通路 (ID:0007218)", 10.1),
        ("依赖型界面黏附 (ID:0016339)", 9.1),
        ("外层包覆结构组装 (ID:0045229)", 9.0),
        ("外部框架结构组织 (ID:0043062)", 9.0),
        ("耦联受体信号转导 (ID:0007200)", 8.8),
        ("主干网络发育 (ID:0007399)", 8.7),
    ]
    ax_c1 = fig.add_axes([0.836, 0.376, 0.156, 0.238])
    _draw_lollipop_panel(ax_c1, c17_items, colors, split_bicolor=False,
                         xlim=(-0.8, 25.0), xticks=(0, 5, 10, 15, 20))

    # Panel c bottom lollipop (C41 shared bicolor)
    c41_items = [
        ("序列转译过程 (ID:0006412)", 24.3),
        ("结构损伤修复 (ID:0006281)", 22.0),
        ("核心代谢过程 (ID:0006259)", 21.6),
        ("中间载体加工 (ID:0006397)", 19.5),
        ("组装单元生成 (ID:0042254)", 19.4),
        ("序列剪接调控 (ID:0000398)", 19.1),
        ("降解标记分解过程 (ID:0006511)", 18.8),
        ("复合体介导降解过程 (ID:0043161)", 18.6),
        ("特征表达调控 (ID:0010467)", 18.5),
        ("转酯剪接反应 (ID:0000377)", 16.8),
    ]
    ax_c2 = fig.add_axes([0.836, 0.056, 0.156, 0.238])
    _draw_lollipop_panel(ax_c2, c41_items, colors, split_bicolor=True,
                         xlim=(-0.8, 25.5), xticks=(0, 5, 10, 15, 20, 25))

    # Bold panel letters a, b, c
    fig.text(0.008, 0.976, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.620, 0.976, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.620, 0.630, "c", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
