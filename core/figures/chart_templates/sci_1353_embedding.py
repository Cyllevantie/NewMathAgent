# -*- coding: utf-8 -*-
"""Replication of d08896: Annotated UMAP clustering plot (Chinese-localized & domain-desensitized)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np
from scipy.interpolate import splprep, splev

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


def _resolve_colors(default_map):
    """Return cluster color mapping respecting NMA_FIG_* theme environment overrides."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    keys = list(default_map.keys())
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.08, 0.92, len(keys))
        return {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(keys, vals)}
    if pal_name or custom:
        pal = get_palette("auto")
        if pal:
            return {k: pal[i % len(pal)] for i, k in enumerate(keys)}
    return dict(default_map)


def _blob(rng, cx, cy, sx, sy, n, angle_deg=0.0, skew_x=0.0, skew_y=0.0):
    """Generate an oriented elliptical scatter cluster with mild radial taper."""
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    # Slightly clip far outliers so clusters keep crisp UMAP-like edges
    r = np.hypot(u, v)
    scale = np.where(r > 2.2, 2.2 + 0.35 * (r - 2.2), r) / np.maximum(r, 1e-8)
    u = u * scale
    v = v * scale
    x = u * sx + skew_x * (v ** 2 - 0.5)
    y = v * sy + skew_y * (u ** 2 - 0.5)
    th = np.deg2rad(angle_deg)
    xr = x * np.cos(th) - y * np.sin(th) + cx
    yr = x * np.sin(th) + y * np.cos(th) + cy
    return xr, yr


def _curve_ribbon(rng, ctrl_pts, n, sigma_x=0.003, sigma_y=0.003):
    """Sample scatter points smoothly along a polyline curve."""
    pts = np.asarray(ctrl_pts, dtype=float)
    segs = np.diff(pts, axis=0)
    lens = np.hypot(segs[:, 0], segs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    t_grid = cum / max(cum[-1], 1e-8)
    ts = rng.uniform(0.0, 1.0, n)
    xs = np.interp(ts, t_grid, pts[:, 0]) + rng.normal(0.0, sigma_x, n)
    ys = np.interp(ts, t_grid, pts[:, 1]) + rng.normal(0.0, sigma_y, n)
    return xs, ys


def _build_clusters(rng):
    """Construct synthetic UMAP coordinates keyed by cluster color role."""
    groups = {}

    def add(key, xs, ys, size=4.2, alpha=0.92, zorder=2):
        groups.setdefault(key, []).append((np.asarray(xs), np.asarray(ys), size, alpha, zorder))

    # --- Top mini-branch (x: 0.365..0.452, y: 0.692..0.812) ---
    x, y = _curve_ribbon(
        rng, [(0.368, 0.809), (0.378, 0.800), (0.388, 0.790), (0.398, 0.783)],
        42, sigma_x=0.0014, sigma_y=0.0013,
    )
    add("olive_leaf", x, y, size=4.0, alpha=0.95, zorder=3)

    x, y = _curve_ribbon(
        rng, [(0.392, 0.783), (0.405, 0.781), (0.417, 0.779)],
        60, sigma_x=0.0028, sigma_y=0.0022,
    )
    add("olive_leaf", x, y, size=4.5, alpha=0.92, zorder=3)
    x, y = _blob(rng, 0.410, 0.780, 0.008, 0.003, 28, angle_deg=-5)
    add("plum_mid", x, y, size=4.0, alpha=0.88, zorder=3)

    # Tiny bridge dots connecting to royal blue stem
    x, y = _curve_ribbon(
        rng, [(0.418, 0.779), (0.427, 0.775), (0.436, 0.772)],
        22, sigma_x=0.0016, sigma_y=0.0015,
    )
    add("indigo_bridge", x, y, size=4.2, alpha=0.95, zorder=3)

    # Megakaryocytes (royal blue vertical branch)
    x, y = _curve_ribbon(
        rng, [(0.449, 0.788), (0.442, 0.774), (0.438, 0.755), (0.440, 0.735), (0.436, 0.713)],
        135, sigma_x=0.0022, sigma_y=0.0024,
    )
    add("royal_blue", x, y, size=4.8, alpha=0.94, zorder=3)
    x, y = _blob(rng, 0.445, 0.781, 0.0045, 0.0045, 32, angle_deg=35)
    add("royal_blue", x, y, size=5.0, alpha=0.95, zorder=3)

    # Platelets (light sky blue tip)
    x, y = _curve_ribbon(
        rng, [(0.436, 0.714), (0.435, 0.701), (0.434, 0.692)],
        42, sigma_x=0.0017, sigma_y=0.0018,
    )
    add("sky_cyan", x, y, size=4.5, alpha=0.95, zorder=3)

    # --- Left dashed-enclosed island (x: 0.214..0.380, y: 0.306..0.482) ---
    # CD56-bright NK cells (lime green)
    x, y = _curve_ribbon(
        rng, [(0.218, 0.320), (0.226, 0.312), (0.231, 0.324), (0.231, 0.339)],
        85, sigma_x=0.0022, sigma_y=0.0024,
    )
    add("lime_bright", x, y, size=4.5, alpha=0.95, zorder=3)

    # ILC precursors (teal)
    x, y = _curve_ribbon(
        rng, [(0.230, 0.340), (0.235, 0.358), (0.240, 0.376), (0.246, 0.394)],
        80, sigma_x=0.0017, sigma_y=0.0017,
    )
    add("teal_deep", x, y, size=4.8, alpha=0.95, zorder=3)

    # B lineage tiny scattered cluster inside top-right end of dashed loop
    x, y = _blob(rng, 0.364, 0.471, 0.0030, 0.0030, 20)
    add("royal_blue", x, y, size=4.5, alpha=0.95, zorder=3)
    x, y = _blob(rng, 0.368, 0.466, 0.0025, 0.0025, 10)
    add("sky_cyan", x, y, size=4.2, alpha=0.95, zorder=3)
    x, y = _blob(rng, 0.376, 0.458, 0.0020, 0.0018, 8)
    add("bright_yellow", x, y, size=4.2, alpha=0.95, zorder=3)

    # --- Upper central stalk (x: 0.515..0.578, y: 0.420..0.654) ---
    # Promyelocytes (emerald green curved ribbon)
    x, y = _curve_ribbon(
        rng, [(0.528, 0.652), (0.531, 0.630), (0.536, 0.608), (0.542, 0.584)],
        160, sigma_x=0.0034, sigma_y=0.0035,
    )
    add("emerald_green", x, y, size=4.5, alpha=0.94, zorder=3)

    # Macrophage-innate immunity (upper-right magenta horn)
    x, y = _curve_ribbon(
        rng, [(0.562, 0.588), (0.569, 0.603), (0.575, 0.615)],
        42, sigma_x=0.0020, sigma_y=0.0022,
    )
    add("magenta_plum", x, y, size=4.2, alpha=0.94, zorder=3)

    # Metamyelocytes (magenta wedge)
    x, y = _blob(rng, 0.556, 0.556, 0.0075, 0.0185, 220, angle_deg=-8)
    add("magenta_plum", x, y, size=4.5, alpha=0.93, zorder=3)
    x, y = _curve_ribbon(
        rng, [(0.549, 0.538), (0.551, 0.518), (0.554, 0.502)],
        75, sigma_x=0.0032, sigma_y=0.0030,
    )
    add("magenta_plum", x, y, size=4.3, alpha=0.92, zorder=3)

    # Tiny green dots flanking the neck
    x, y = _blob(rng, 0.541, 0.558, 0.0025, 0.012, 22)
    add("emerald_green", x, y, size=3.8, alpha=0.85, zorder=2)

    # S100A12-high monocytes (crimson red narrow bridge)
    x, y = _curve_ribbon(
        rng, [(0.552, 0.512), (0.551, 0.495), (0.549, 0.478)],
        48, sigma_x=0.0022, sigma_y=0.0024,
    )
    add("crimson_red", x, y, size=4.6, alpha=0.95, zorder=4)

    # Dendritic cells (mint green vertical teardrop)
    x, y = _blob(rng, 0.535, 0.453, 0.0072, 0.0205, 240, angle_deg=-22)
    add("mint_aqua", x, y, size=4.4, alpha=0.93, zorder=3)
    x, y = _blob(rng, 0.546, 0.482, 0.0035, 0.009, 45, angle_deg=-10)
    add("mint_aqua", x, y, size=4.0, alpha=0.90, zorder=3)

    # --- Main central dense body (x: 0.390..0.625, y: 0.105..0.460) ---
    # Deep burnt orange upper-left macrophage lobe
    x, y = _blob(rng, 0.458, 0.376, 0.026, 0.036, 780, angle_deg=-16)
    add("burnt_orange", x, y, size=5.2, alpha=0.92, zorder=2)
    x, y = _blob(rng, 0.437, 0.364, 0.017, 0.026, 420, angle_deg=18)
    add("burnt_orange", x, y, size=5.0, alpha=0.90, zorder=2)

    # Salmon / peach upper bridge & top center cap
    x, y = _blob(rng, 0.506, 0.408, 0.020, 0.025, 580, angle_deg=-12)
    add("soft_peach", x, y, size=5.0, alpha=0.88, zorder=2)
    x, y = _blob(rng, 0.492, 0.372, 0.024, 0.022, 460, angle_deg=8)
    add("soft_peach", x, y, size=4.8, alpha=0.85, zorder=2)
    x, y = _blob(rng, 0.512, 0.348, 0.022, 0.018, 280, angle_deg=-10)
    add("cream_peach", x, y, size=4.6, alpha=0.78, zorder=2)

    # Main bright orange Macrophages body (large dense central-lower oval)
    x, y = _blob(rng, 0.483, 0.252, 0.028, 0.042, 1480, angle_deg=-6)
    add("main_orange", x, y, size=5.4, alpha=0.93, zorder=2)
    x, y = _blob(rng, 0.461, 0.244, 0.018, 0.029, 580, angle_deg=12)
    add("main_orange", x, y, size=5.0, alpha=0.90, zorder=2)
    x, y = _blob(rng, 0.503, 0.278, 0.019, 0.026, 400, angle_deg=-25)
    add("main_orange", x, y, size=4.6, alpha=0.85, zorder=2)
    # Sparse orange mist drifting slightly rightward (keeping clean gap left of tan lobe)
    x, y = _blob(rng, 0.522, 0.268, 0.016, 0.024, 150, angle_deg=-15)
    add("main_orange", x, y, size=4.0, alpha=0.68, zorder=2)

    # Bright yellow Monocytes core + lower-left yellow streak
    x, y = _blob(rng, 0.532, 0.388, 0.013, 0.025, 420, angle_deg=8)
    add("bright_yellow", x, y, size=4.5, alpha=0.90, zorder=3)
    x, y = _blob(rng, 0.521, 0.354, 0.014, 0.019, 300, angle_deg=-12)
    add("bright_yellow", x, y, size=4.4, alpha=0.86, zorder=3)
    x, y = _blob(rng, 0.503, 0.312, 0.016, 0.014, 175, angle_deg=10)
    add("pale_yellow", x, y, size=4.2, alpha=0.78, zorder=3)
    x, y = _blob(rng, 0.538, 0.316, 0.012, 0.022, 130, angle_deg=20)
    add("amber_gold", x, y, size=4.2, alpha=0.82, zorder=2)
    # Lower-left yellow bridge connecting main orange mass to ChP tail
    x, y = _curve_ribbon(
        rng, [(0.454, 0.205), (0.440, 0.194), (0.428, 0.188), (0.415, 0.190)],
        130, sigma_x=0.0052, sigma_y=0.0050,
    )
    add("bright_yellow", x, y, size=4.2, alpha=0.88, zorder=3)
    x, y = _blob(rng, 0.446, 0.214, 0.010, 0.015, 85, angle_deg=28)
    add("pale_yellow", x, y, size=4.0, alpha=0.78, zorder=3)

    # Warm apricot/amber right dome (Macrophage monocyte-like)
    x, y = _blob(rng, 0.594, 0.285, 0.017, 0.030, 680, angle_deg=12)
    add("apricot_orange", x, y, size=5.0, alpha=0.90, zorder=2)
    x, y = _blob(rng, 0.583, 0.308, 0.015, 0.022, 390, angle_deg=28)
    add("apricot_orange", x, y, size=4.8, alpha=0.88, zorder=2)
    # Subtle coral accents inside monocyte-like dome
    x, y = _blob(rng, 0.579, 0.296, 0.012, 0.020, 140, angle_deg=15)
    add("coral_accent", x, y, size=4.2, alpha=0.82, zorder=3)

    # Muted tan/sand lower-right lobe (Macrophage-iron metabolism) with clean vertical gap
    x, y = _blob(rng, 0.583, 0.196, 0.014, 0.049, 1180, angle_deg=-10)
    add("tan_sand", x, y, size=5.2, alpha=0.94, zorder=3)
    x, y = _blob(rng, 0.573, 0.148, 0.012, 0.028, 520, angle_deg=-18)
    add("tan_sand", x, y, size=5.0, alpha=0.93, zorder=3)
    x, y = _blob(rng, 0.590, 0.242, 0.013, 0.022, 320, angle_deg=8)
    add("tan_sand", x, y, size=4.8, alpha=0.88, zorder=3)
    # A few peach/apricot specks mixed near the top of the tan lobe
    x, y = _blob(rng, 0.591, 0.258, 0.014, 0.016, 100)
    add("cream_peach", x, y, size=4.1, alpha=0.70, zorder=3)

    # ChP macrophages (small burnt orange oval at bottom-left)
    x, y = _blob(rng, 0.418, 0.248, 0.012, 0.020, 260, angle_deg=22)
    add("burnt_orange", x, y, size=4.8, alpha=0.94, zorder=3)
    x, y = _blob(rng, 0.413, 0.236, 0.009, 0.012, 95, angle_deg=-10)
    add("main_orange", x, y, size=4.4, alpha=0.90, zorder=3)

    # ChP microglia (vibrant purple cluster bottom-left)
    x, y = _blob(rng, 0.398, 0.184, 0.011, 0.020, 290, angle_deg=26)
    add("violet_purple", x, y, size=4.8, alpha=0.94, zorder=3)
    x, y = _blob(rng, 0.388, 0.194, 0.007, 0.011, 95, angle_deg=15)
    add("violet_purple", x, y, size=4.5, alpha=0.92, zorder=3)
    x, y = _blob(rng, 0.410, 0.165, 0.009, 0.010, 85, angle_deg=-12)
    add("violet_purple", x, y, size=4.4, alpha=0.90, zorder=3)

    # Microglia (hot pink bottom curve + mint green bottom-left fringe)
    x, y = _curve_ribbon(
        rng, [(0.398, 0.118), (0.410, 0.116), (0.422, 0.132), (0.432, 0.151), (0.423, 0.163)],
        240, sigma_x=0.0046, sigma_y=0.0046,
    )
    add("hot_pink", x, y, size=4.8, alpha=0.94, zorder=3)
    x, y = _blob(rng, 0.405, 0.120, 0.008, 0.009, 105, angle_deg=-20)
    add("hot_pink", x, y, size=4.6, alpha=0.92, zorder=3)

    x, y = _curve_ribbon(
        rng, [(0.384, 0.152), (0.386, 0.134), (0.392, 0.124), (0.399, 0.128)],
        95, sigma_x=0.0034, sigma_y=0.0034,
    )
    add("mint_aqua", x, y, size=4.5, alpha=0.92, zorder=3)

    # Scattered subtle specks matching original UMAP density halo (restrained to preserve twin-lobe gap)
    x, y = _blob(rng, 0.490, 0.305, 0.034, 0.058, 150, angle_deg=-5)
    add("cream_peach", x, y, size=3.2, alpha=0.52, zorder=1)
    x, y = _blob(rng, 0.460, 0.250, 0.022, 0.028, 140, angle_deg=10)
    add("amber_gold", x, y, size=3.6, alpha=0.70, zorder=3)
    x, y = _blob(rng, 0.506, 0.230, 0.017, 0.021, 90, angle_deg=-10)
    add("burnt_orange", x, y, size=3.6, alpha=0.68, zorder=3)

    # --- Panel b tiny edge cluster (x: 0.918..0.948, y: 0.307..0.395) ---
    bx, by = _curve_ribbon(
        rng, [(0.928, 0.312), (0.923, 0.330), (0.931, 0.352), (0.941, 0.378), (0.946, 0.392)],
        38, sigma_x=0.0028, sigma_y=0.0028,
    )
    add("main_orange", bx, by, size=3.8, alpha=0.90, zorder=3)
    bx, by = _curve_ribbon(
        rng, [(0.922, 0.328), (0.929, 0.348), (0.937, 0.370)],
        24, sigma_x=0.0025, sigma_y=0.0026,
    )
    add("tan_sand", bx, by, size=3.6, alpha=0.88, zorder=3)
    bx, by = _blob(rng, 0.925, 0.334, 0.004, 0.006, 18, angle_deg=18)
    add("bright_yellow", bx, by, size=3.5, alpha=0.88, zorder=3)
    bx, by = _blob(rng, 0.932, 0.355, 0.003, 0.008, 16, angle_deg=25)
    add("royal_blue", bx, by, size=3.4, alpha=0.85, zorder=3)
    bx, by = _blob(rng, 0.940, 0.380, 0.003, 0.007, 14, angle_deg=35)
    add("coral_accent", bx, by, size=3.5, alpha=0.88, zorder=3)
    bx, by = _blob(rng, 0.921, 0.332, 0.003, 0.004, 12)
    add("sky_cyan", bx, by, size=3.3, alpha=0.85, zorder=3)

    return groups


def _draw_dashed_loop(ax):
    """Draw the smooth dashed capsule enclosing the left isolated sub-clusters."""
    ctrl = np.array([
        [0.205, 0.332],
        [0.214, 0.296],
        [0.244, 0.294],
        [0.264, 0.338],
        [0.285, 0.382],
        [0.326, 0.415],
        [0.374, 0.428],
        [0.394, 0.460],
        [0.380, 0.495],
        [0.334, 0.496],
        [0.284, 0.456],
        [0.242, 0.414],
        [0.214, 0.376],
    ])
    tck, _ = splprep([ctrl[:, 0], ctrl[:, 1]], s=0.00018, per=True)
    u_fine = np.linspace(0.0, 1.0, 320)
    xs, ys = splev(u_fine, tck)
    ax.plot(
        xs, ys,
        color="#222222",
        linewidth=1.05,
        linestyle=(0, (6.0, 4.5)),
        solid_capstyle="round",
        zorder=4,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d08896.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    default_colors = {
        "main_orange": "#FE7E0E",
        "burnt_orange": "#E06202",
        "tan_sand": "#DFB59C",
        "soft_peach": "#F8BB9D",
        "apricot_orange": "#FDAD5D",
        "bright_yellow": "#EFE30C",
        "cream_peach": "#FEEABB",
        "pale_yellow": "#F9F2AA",
        "mint_aqua": "#71EAAA",
        "magenta_plum": "#B12484",
        "violet_purple": "#B936CE",
        "hot_pink": "#F53DAD",
        "emerald_green": "#2ACC49",
        "royal_blue": "#2A60FE",
        "sky_cyan": "#56D4FC",
        "olive_leaf": "#71AD47",
        "crimson_red": "#E6252B",
        "teal_deep": "#289E8E",
        "lime_bright": "#ABF250",
        "coral_accent": "#F26E46",
        "amber_gold": "#FED561",
        "plum_mid": "#8A5E9E",
        "indigo_bridge": "#4651D8",
    }
    colors = _resolve_colors(default_colors)

    fig = plt.figure(figsize=(10.81, 6.25), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible full-canvas anchor preserves exact 1.73 aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, fill=False, edgecolor="none", linewidth=0.0))

    rng = np.random.default_rng(20261226)
    groups = _build_clusters(rng)

    for key, chunks in groups.items():
        c = colors[key]
        for xs, ys, size, alpha, zorder in chunks:
            ax.scatter(
                xs, ys,
                s=size,
                c=c,
                alpha=alpha,
                edgecolors="none",
                linewidths=0.0,
                rasterized=False,
                zorder=zorder,
            )

    _draw_dashed_loop(ax)

    # Soft translucent horizontal backdrop behind the central label
    ax.add_patch(
        FancyBboxPatch(
            (0.415, 0.285), 0.148, 0.064,
            boxstyle="round,pad=0.002,rounding_size=0.006",
            facecolor="#FFFFFF", edgecolor="none", alpha=0.70, zorder=4,
        )
    )

    # Panel letters & main title
    ax.text(0.054, 0.897, "a", fontsize=24, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", ha="center", va="center")
    ax.text(0.947, 0.903, "b", fontsize=24, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", ha="center", va="center")
    ax.text(0.440, 0.894, "簇群类别", fontsize=17.0, color="#111111", ha="center", va="center")

    # Helper for crisp leader lines and labels
    def label_with_line(tx, ty, text, targets, ha="left", va="center", fontsize=13.8, line_color="#1A1A1A", lw=1.50, pad_x=0.007, pad_y=0.0):
        ax.text(
            tx, ty, text,
            fontsize=fontsize,
            color="#111111",
            ha=ha,
            va=va,
            linespacing=1.18,
            zorder=6,
        )
        # Anchor start of line just beside text
        if ha == "right":
            sx = tx + pad_x
        elif ha == "left":
            sx = tx - pad_x
        else:
            sx = tx
        sy = ty + pad_y
        for (px, py) in targets:
            ax.plot([sx, px], [sy, py], color=line_color, linewidth=lw, solid_capstyle="round", zorder=5)

    # Top mini-branch annotations
    label_with_line(0.350, 0.808, "末梢簇 A", [(0.365, 0.808)], ha="right", pad_x=0.007)
    label_with_line(0.360, 0.724, "过渡簇 AB", [(0.401, 0.769)], ha="right", pad_x=0.006, pad_y=0.008)
    label_with_line(0.486, 0.806, "核心簇 B", [(0.453, 0.782)], ha="left", pad_x=0.007)
    label_with_line(0.435, 0.622, "离散簇 B1", [(0.435, 0.684)], ha="center", pad_x=0.0, pad_y=0.030)

    # Left dashed island annotations
    label_with_line(0.312, 0.526, "分支簇 C", [(0.358, 0.486)], ha="right", pad_x=0.007, pad_y=-0.006)
    label_with_line(0.204, 0.430, "前驱簇 D1", [(0.232, 0.390)], ha="right", pad_x=0.006, pad_y=-0.004)
    label_with_line(0.182, 0.320, "高亮簇 D2", [(0.212, 0.320)], ha="right", pad_x=0.007)

    # Upper central stalk annotations
    label_with_line(0.525, 0.720, "早期簇 E1", [(0.529, 0.656)], ha="center", pad_x=0.0, pad_y=-0.030)
    label_with_line(0.602, 0.656, "响应簇 E2\n稳态型", [(0.578, 0.622)], ha="left", pad_x=0.008, pad_y=-0.002)
    label_with_line(0.622, 0.562, "中期簇 E3", [(0.572, 0.556)], ha="left", pad_x=0.007)
    label_with_line(0.622, 0.478, "高敏簇 F1", [(0.559, 0.492)], ha="left", pad_x=0.007)
    label_with_line(0.480, 0.500, "节点簇\nG1", [(0.525, 0.458)], ha="right", pad_x=0.007, pad_y=-0.004)
    label_with_line(0.622, 0.396, "过渡簇 F2", [(0.538, 0.382)], ha="left", pad_x=0.007)

    # Central label (with translucent backdrop patch already placed)
    ax.text(
        0.488, 0.315, "主体簇 H",
        fontsize=15.0, color="#111111",
        ha="center", va="center", zorder=6,
    )

    # Right side annotations with dual converging leader lines for the transition subtype
    ax.text(
        0.678, 0.278, "主体簇 H\n过渡亚型",
        fontsize=13.8, color="#111111",
        ha="left", va="center", linespacing=1.20, zorder=6,
    )
    ax.plot([0.670, 0.544], [0.278, 0.340], color="#262626", linewidth=1.50, solid_capstyle="round", zorder=5)
    ax.plot([0.670, 0.498], [0.278, 0.272], color="#262626", linewidth=1.45, alpha=0.88, solid_capstyle="round", zorder=5)

    label_with_line(0.654, 0.145, "主体簇 H\n高负荷型", [(0.588, 0.175)], ha="left", pad_x=0.008, pad_y=0.003)

    # Bottom-left tail annotations
    label_with_line(0.360, 0.268, "区域簇 H1", [(0.405, 0.246)], ha="right", pad_x=0.007, pad_y=-0.003)
    label_with_line(0.350, 0.156, "区域簇 I1", [(0.388, 0.178)], ha="right", pad_x=0.007, pad_y=0.003)
    label_with_line(0.450, 0.072, "基底簇 I2", [(0.415, 0.114)], ha="left", pad_x=0.007, pad_y=0.004)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
