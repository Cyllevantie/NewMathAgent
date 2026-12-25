from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.path as mpath
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette, get_colormap

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> tuple[float, float, float]:
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _tint(hx: str, amt: float = 0.85) -> tuple[float, float, float]:
    r, g, b = _hex_to_rgb(hx)
    return (r + (1 - r) * amt, g + (1 - g) * amt, b + (1 - b) * amt)


def _shade(hx: str, factor: float = 0.72) -> tuple[float, float, float]:
    r, g, b = _hex_to_rgb(hx)
    return (max(0.0, r * factor), max(0.0, g * factor), max(0.0, b * factor))


def _resolve_theme():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.append(pal[len(pal) % max(1, len(pal))])
        pt_primary, pt_secondary, pt_calib = pal[0], pal[1], pal[2]
        river_col = pal[1]
        c_b, c_c, c_d, c_e = pal[0], pal[1], pal[2], pal[3]
        cmap_b = LinearSegmentedColormap.from_list("dyn_b", ["#FAF9FC", _tint(c_b, 0.55), c_b, _shade(c_b, 0.60)])
        cmap_c = LinearSegmentedColormap.from_list("dyn_c", ["#FCF9FA", _tint(c_c, 0.55), c_c, _shade(c_c, 0.60)])
        cmap_d = LinearSegmentedColormap.from_list("dyn_d", ["#FDFDFB", _tint(c_d, 0.55), c_d, _shade(c_d, 0.58)])
        cmap_e = LinearSegmentedColormap.from_list("dyn_e", ["#FDFCFB", _tint(c_e, 0.55), c_e, _shade(c_e, 0.56)])
    else:
        # Exact original Nature Fig 1 color harmony
        pt_primary = "#DF7882"
        pt_secondary = "#5B87B3"
        pt_calib = "#DCDAA7"
        river_col = "#6DA8EB"
        cmap_b = LinearSegmentedColormap.from_list(
            "orig_purple",
            ["#FAF9FD", "#E6DFFA", "#C3B2F1", "#9378E0", "#5F46B0"],
        )
        cmap_c = LinearSegmentedColormap.from_list(
            "orig_rose",
            ["#FDFBFC", "#F3DDE3", "#DF9EAE", "#B85F76", "#7D2C43"],
        )
        cmap_d = LinearSegmentedColormap.from_list(
            "orig_olive",
            ["#FDFDFC", "#EAEEC9", "#BFCA6A", "#7C8F26", "#485910"],
        )
        cmap_e = LinearSegmentedColormap.from_list(
            "orig_umber",
            ["#FDFCFC", "#ECE4CF", "#C7BA8A", "#8D7F45", "#514820"],
        )

    if env_cmap:
        try:
            base = plt.get_cmap(env_cmap)
        except Exception:
            base = get_colormap(env_cmap)
        cmap_b = ListedColormap(base(np.linspace(0.08, 0.96, 256)))
        cmap_c = ListedColormap(base(np.linspace(0.02, 0.88, 256)))
        cmap_d = ListedColormap(base(np.linspace(0.16, 1.00, 256)))
        cmap_e = ListedColormap(base(np.linspace(0.00, 0.82, 256)))

    return {
        "pt_primary": pt_primary,
        "pt_secondary": pt_secondary,
        "pt_calib": pt_calib,
        "river": river_col,
        "cmap_b": cmap_b,
        "cmap_c": cmap_c,
        "cmap_d": cmap_d,
        "cmap_e": cmap_e,
        "land_out": "#EAE8EA",
        "basin_bg": "#F4F2F4",
        "unpop": "#A5A5A5",
        "urban": "#2A2A2A",
        "region_line": "#9A989A",
        "border": "#3A3A3A",
        "continent": "#BDBDBD",
    }


# ---------------------------------------------------------------------------
# Refined high-vertex Amazon-like basin polygon matching exact silhouette
# ---------------------------------------------------------------------------
BASIN_POLY = np.array([
    (-79.1, -5.1), (-78.8, -3.9), (-78.1, -2.5), (-77.4, -1.0), (-77.6, 0.3),
    (-76.9, 1.5), (-75.6, 2.5), (-74.4, 3.2), (-73.2, 3.9), (-71.9, 4.1),
    (-70.8, 3.5), (-69.6, 4.1), (-68.3, 4.8), (-67.5, 6.2), (-66.5, 7.2),
    (-65.3, 7.6), (-64.1, 8.2), (-62.8, 8.8), (-61.6, 9.5), (-60.5, 9.3),
    (-59.5, 8.7), (-58.6, 7.6), (-57.6, 6.4), (-56.4, 5.9), (-55.0, 5.8),
    (-53.6, 5.4), (-52.3, 4.6), (-51.4, 3.6), (-50.7, 2.1), (-50.1, 0.8),
    (-49.2, 0.0), (-48.1, -0.4), (-46.7, -0.8), (-45.3, -1.6), (-44.3, -2.7),
    (-44.1, -4.1), (-44.9, -5.3), (-46.2, -5.9), (-47.5, -6.4), (-48.6, -7.2),
    (-49.5, -8.3), (-50.4, -9.5), (-51.5, -10.5), (-52.8, -11.3), (-54.2, -12.0),
    (-55.6, -12.8), (-56.9, -13.1), (-58.2, -13.3), (-59.3, -13.9), (-60.0, -15.0),
    (-60.6, -15.9), (-61.4, -16.8), (-62.4, -17.5), (-63.6, -17.9), (-64.9, -17.5),
    (-66.1, -16.9), (-67.1, -16.1), (-68.1, -15.1), (-68.9, -14.2), (-70.0, -13.4),
    (-71.2, -12.9), (-72.4, -12.4), (-73.5, -11.8), (-74.4, -11.1), (-75.2, -10.3),
    (-76.0, -9.2), (-76.8, -7.9), (-77.6, -6.8), (-78.4, -5.9), (-79.1, -5.1),
], dtype=float)

# Realistic surrounding continental landmass inside the map frame
LAND_FRAME_POLY = np.array([
    (-80.2, -19.2), (-79.8, -8.0), (-80.2, 1.5), (-77.5, 8.2), (-72.5, 11.2),
    (-63.0, 11.2), (-60.8, 9.6), (-59.4, 8.4), (-58.0, 6.7), (-56.5, 6.0),
    (-54.6, 5.8), (-52.8, 5.0), (-51.2, 3.8), (-50.3, 2.0), (-49.3, 0.2),
    (-47.8, -0.5), (-45.8, -1.2), (-43.8, -2.5), (-41.5, -3.5), (-41.5, -19.2),
    (-80.2, -19.2),
], dtype=float)

PACIFIC_CUT = np.array([
    (-80.2, -19.2), (-71.2, -19.2), (-73.4, -16.6), (-75.6, -14.2),
    (-77.6, -11.4), (-79.2, -8.4), (-80.2, -5.6), (-80.2, -19.2),
], dtype=float)

# Accurate South America minimalist inset silhouette
SA_INSET_POLY = np.array([
    (-77.8, 9.8), (-74.5, 11.4), (-69.8, 11.8), (-64.8, 10.6), (-60.4, 8.8),
    (-55.8, 5.8), (-51.2, 3.8), (-48.2, -0.6), (-42.0, -2.8), (-35.2, -5.6),
    (-34.8, -9.4), (-38.2, -13.8), (-39.4, -18.8), (-41.4, -23.0), (-46.5, -24.6),
    (-49.2, -28.2), (-53.6, -33.6), (-58.0, -36.0), (-62.4, -39.6), (-65.2, -43.2),
    (-66.8, -47.6), (-68.2, -52.8), (-66.6, -55.2), (-71.6, -54.8), (-74.6, -50.2),
    (-74.0, -44.2), (-72.6, -38.0), (-71.8, -32.0), (-70.6, -24.0), (-70.8, -18.0),
    (-75.2, -14.5), (-78.6, -9.5), (-81.2, -4.5), (-80.0, 1.2), (-77.8, 6.2), (-77.8, 9.8),
], dtype=float)

REGION_DIVIDERS = [
    np.array([(-65.8, 6.7), (-63.8, 4.9), (-61.6, 2.8), (-59.4, 1.3), (-57.2, 0.7), (-54.4, 0.9), (-51.8, 1.8), (-50.5, 2.1)]),
    np.array([(-67.6, 4.5), (-67.0, 1.2), (-67.5, -2.1), (-68.3, -5.1), (-69.3, -8.0)]),
    np.array([(-68.3, -4.9), (-65.4, -4.2), (-62.4, -3.7), (-59.4, -3.4), (-56.4, -2.7), (-53.4, -2.1), (-50.6, -1.6)]),
    np.array([(-70.2, -13.3), (-68.8, -10.6), (-67.2, -7.8), (-64.8, -5.8), (-62.4, -4.2), (-60.3, -3.9)]),
    np.array([(-54.6, 0.9), (-53.1, -1.8), (-51.8, -4.7), (-50.3, -7.5), (-49.2, -9.0)]),
    np.array([(-74.8, -10.4), (-72.0, -9.2), (-69.3, -8.0)]),
]

ADMIN_BORDERS = [
    np.array([(-75.5, 1.2), (-72.8, 0.7), (-70.0, -0.5), (-69.6, -2.8), (-69.9, -4.4)]),
    np.array([(-69.9, -4.4), (-71.2, -6.5), (-72.8, -8.4), (-73.6, -10.0), (-70.6, -10.8), (-69.5, -11.2)]),
    np.array([(-69.5, -11.2), (-68.2, -10.9), (-66.6, -10.1), (-65.2, -10.8), (-63.5, -12.0), (-61.2, -13.3), (-59.5, -14.2)]),
    np.array([(-70.0, 3.8), (-68.2, 2.2), (-67.1, 1.4), (-64.8, 1.8), (-62.8, 3.2), (-60.8, 4.8)]),
    np.array([(-60.8, 4.8), (-59.2, 3.8), (-58.0, 2.2), (-56.4, 2.4), (-54.2, 2.8), (-52.2, 3.2), (-51.4, 3.6)]),
    np.array([(-56.8, 5.9), (-56.5, 3.8), (-56.4, 2.4)]),
    np.array([(-54.2, 5.6), (-54.0, 3.8), (-54.2, 2.8)]),
]

RIVERS = [
    (np.array([(-77.5, -4.4), (-75.2, -4.2), (-73.3, -3.7), (-71.4, -3.5), (-69.8, -4.2),
               (-67.5, -3.3), (-64.7, -3.4), (-62.2, -3.3), (-59.8, -3.1), (-57.6, -2.5),
               (-54.8, -2.3), (-52.5, -1.6), (-50.5, -0.4), (-49.2, 0.0)]), 1.45),
    (np.array([(-67.0, 1.5), (-65.8, 0.4), (-63.8, -0.4), (-61.8, -1.5), (-59.8, -3.1)]), 0.92),
    (np.array([(-61.2, 3.2), (-61.8, 1.2), (-62.0, -0.8)]), 0.65),
    (np.array([(-75.8, 0.9), (-73.8, 0.4), (-71.5, -0.2), (-69.2, -1.6), (-67.5, -3.3)]), 0.72),
    (np.array([(-76.5, 0.0), (-74.0, -0.8), (-71.2, -2.0), (-69.2, -2.8), (-67.9, -3.1)]), 0.68),
    (np.array([(-64.5, 7.6), (-63.8, 5.8), (-65.2, 4.2), (-67.0, 3.2)]), 0.60),
    (np.array([(-76.2, -9.8), (-75.2, -7.8), (-74.3, -6.0), (-73.3, -3.7)]), 0.88),
    (np.array([(-78.0, -5.8), (-76.2, -5.0), (-74.5, -4.4)]), 0.68),
    (np.array([(-72.8, -9.8), (-70.6, -8.2), (-68.2, -6.4), (-66.2, -4.8), (-65.0, -3.5)]), 0.78),
    (np.array([(-70.8, -10.5), (-68.6, -9.0), (-66.2, -7.2), (-63.5, -5.5), (-61.4, -4.0)]), 0.78),
    (np.array([(-70.2, -12.6), (-67.8, -11.4), (-65.5, -10.2), (-63.9, -8.8), (-61.6, -6.5), (-59.5, -3.9), (-58.6, -3.1)]), 1.05),
    (np.array([(-66.8, -15.4), (-65.5, -13.2), (-65.2, -10.8)]), 0.68),
    (np.array([(-62.5, -16.8), (-63.8, -14.8), (-64.8, -12.2), (-65.2, -10.8)]), 0.65),
    (np.array([(-60.2, -13.2), (-62.2, -12.8), (-64.4, -12.0)]), 0.58),
    (np.array([(-57.6, -11.8), (-57.2, -9.4), (-56.8, -7.2), (-55.8, -4.6), (-54.8, -2.3)]), 0.92),
    (np.array([(-53.2, -10.8), (-52.8, -8.0), (-52.4, -5.6), (-52.2, -3.5), (-51.8, -1.7)]), 0.85),
    (np.array([(-49.2, -8.2), (-49.6, -5.8), (-49.8, -3.4), (-49.5, -1.2)]), 0.72),
]


def _make_blob_clusters(seed: int, specs: list[tuple[float, float, float, float, int]], scale: float = 1.0):
    rng = np.random.default_rng(seed)
    patches = []
    for cx, cy, rx, ry, count in specs:
        for _ in range(count):
            ox = cx + rng.normal(0, rx * 0.62)
            oy = cy + rng.normal(0, ry * 0.62)
            n = 16
            ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
            rad = (0.38 + 0.58 * rng.random(n))
            srx = rx * rng.uniform(0.28, 0.58) * scale
            sry = ry * rng.uniform(0.28, 0.58) * scale
            pts = np.column_stack([ox + np.cos(ang) * rad * srx, oy + np.sin(ang) * rad * sry])
            patches.append(pts)
    return patches


# Richer unpopulated forest patches (heaviest in Guiana Shield & north-central)
UNPOP_BLOBS = _make_blob_clusters(14301, [
    (-61.8, 5.2, 1.5, 1.1, 8), (-58.2, 4.0, 1.8, 1.3, 10), (-54.5, 3.8, 1.7, 1.2, 9),
    (-65.5, 5.0, 1.4, 1.0, 6), (-68.2, 2.0, 1.3, 1.0, 6), (-63.2, 0.6, 1.3, 0.9, 6),
    (-72.0, -1.6, 1.5, 1.0, 7), (-65.0, -6.2, 1.2, 1.0, 5), (-58.0, -7.2, 1.3, 1.0, 6),
    (-55.2, -9.8, 1.4, 1.0, 6), (-52.2, -9.4, 1.1, 0.9, 5), (-64.2, -13.0, 1.2, 0.9, 6),
    (-71.0, -6.0, 1.2, 0.9, 5), (-69.0, -13.5, 1.0, 0.8, 4), (-57.2, -3.8, 1.1, 0.8, 5),
], scale=1.18)

# Larger contiguous dark charcoal urban blotches matching original East/South/West rims
URBAN_BLOBS = _make_blob_clusters(14302, [
    (-48.4, -1.8, 1.2, 1.0, 12), (-46.8, -2.5, 1.5, 1.2, 14), (-45.8, -4.1, 1.5, 1.2, 14),
    (-47.8, -5.4, 1.5, 1.1, 12), (-49.6, -5.8, 1.2, 0.9, 9), (-51.4, -4.8, 1.1, 0.8, 8),
    (-50.4, -2.8, 1.0, 0.8, 7), (-53.8, -11.0, 1.2, 0.9, 9), (-56.4, -11.6, 1.4, 1.1, 11),
    (-58.8, -13.4, 1.1, 0.8, 7), (-61.2, -11.8, 1.2, 1.0, 9), (-63.4, -10.8, 1.1, 0.9, 8),
    (-65.4, -16.8, 1.4, 0.8, 9), (-63.0, -17.3, 1.1, 0.7, 7), (-67.8, -15.6, 1.0, 0.7, 6),
    (-69.5, -10.4, 1.0, 0.7, 7), (-74.8, -9.2, 1.0, 1.0, 8), (-76.4, -7.2, 1.0, 0.9, 7),
    (-77.6, -4.6, 0.9, 0.8, 6), (-76.4, 0.2, 1.0, 0.8, 7), (-74.5, 1.9, 0.9, 0.6, 5),
    (-60.2, -3.1, 0.8, 0.6, 5), (-60.8, 2.8, 0.8, 0.6, 5), (-55.0, -2.6, 0.8, 0.6, 5),
], scale=1.22)


def _build_spatial_fields(lon_grid: np.ndarray, lat_grid: np.ndarray, basin_mask: np.ndarray):
    rng = np.random.default_rng(20250143)
    h, w = lon_grid.shape

    def fbm(scales_weights):
        acc = np.zeros((h, w), dtype=float)
        for sig, wt in scales_weights:
            n = gaussian_filter(rng.standard_normal((h, w)), sigma=sig)
            n = (n - n.mean()) / (n.std() + 1e-8)
            acc += wt * n
        return acc

    def gauss(cx, cy, sx, sy, amp):
        return amp * np.exp(-0.5 * (((lon_grid - cx) / sx) ** 2 + ((lat_grid - cy) / sy) ** 2))

    # Crisp river proximity veins
    dist_river = np.full((h, w), 99.0)
    for pts, _ in RIVERS:
        for i in range(len(pts)):
            d = np.hypot((lon_grid - pts[i, 0]) * 1.1, lat_grid - pts[i, 1])
            dist_river = np.minimum(dist_river, d)
    river_fine = np.exp(-(dist_river ** 2) / 0.36)
    river_broad = np.exp(-(dist_river ** 2) / 1.55)

    # Multi-scale crisp remote-sensing texture (fine granular ridges + patchy gaps)
    tex_b = fbm([(12.0, 0.30), (5.0, 0.28), (2.2, 0.24), (0.95, 0.18)])
    tex_c = fbm([(10.0, 0.28), (4.2, 0.30), (1.8, 0.24), (0.85, 0.18)])
    tex_d = fbm([(8.0, 0.28), (3.4, 0.30), (1.5, 0.24), (0.75, 0.18)])
    tex_e = fbm([(7.5, 0.26), (3.2, 0.30), (1.4, 0.25), (0.75, 0.19)])

    # Panel b: rich lavender base + deep violet patchy clusters (very similar to original)
    b_raw = (
        0.36
        + gauss(-70.2, -10.6, 2.7, 2.8, 0.50)
        + gauss(-65.5, -13.8, 2.8, 2.6, 0.44)
        + gauss(-75.2, -1.8, 2.7, 3.4, 0.42)
        + gauss(-59.5, 4.8, 3.3, 2.3, 0.38)
        + gauss(-55.2, 3.2, 2.6, 2.2, 0.36)
        + gauss(-54.2, -5.8, 2.7, 3.1, 0.42)
        + gauss(-50.8, -0.8, 2.2, 2.2, 0.30)
        + gauss(-63.2, -3.8, 3.1, 2.0, 0.22)
        + 0.22 * tex_b
        + 0.12 * river_broad
        + 0.08 * river_fine
    )
    b_norm = np.clip((b_raw - 0.12) / 0.96, 0.0, 1.0) ** 1.08
    b_field = np.where(basin_mask, b_norm, np.nan)

    # Panel c: pale blush interior + sharp fine dusty-rose/wine ridges
    c_raw = (
        0.18
        + gauss(-69.8, -10.4, 1.9, 2.2, 0.52)
        + gauss(-64.5, -14.8, 2.1, 1.9, 0.44)
        + gauss(-52.2, -6.8, 1.9, 2.5, 0.50)
        + gauss(-50.0, -1.2, 1.6, 1.5, 0.46)
        + gauss(-61.8, 7.2, 1.8, 1.4, 0.42)
        + gauss(-55.8, 4.8, 2.1, 1.5, 0.30)
        + gauss(-74.8, -2.5, 2.1, 2.4, 0.30)
        + gauss(-59.5, 1.2, 2.3, 1.5, 0.25)
        + 0.20 * tex_c
        + 0.15 * river_fine
    )
    c_norm = np.clip((c_raw - 0.08) / 0.88, 0.0, 1.0) ** 1.15
    c_field = np.where(basin_mask, c_norm, np.nan)

    # Panel d: crisp stark white center + intense granular olive-green perimeter belts
    d_band = (
        gauss(-77.2, -6.5, 1.4, 3.8, 0.78)
        + gauss(-74.8, -10.8, 1.5, 2.8, 0.72)
        + gauss(-69.0, -14.8, 2.0, 1.6, 0.68)
        + gauss(-65.0, -16.8, 2.2, 1.2, 0.78)
        + gauss(-61.5, 8.2, 2.2, 1.2, 0.74)
        + gauss(-57.0, 5.8, 1.8, 1.1, 0.40)
        + gauss(-50.0, -3.5, 2.3, 2.9, 0.80)
        + gauss(-47.8, -5.2, 1.9, 2.1, 0.74)
        + gauss(-76.0, 0.2, 1.4, 2.0, 0.56)
        + gauss(-71.2, -3.8, 1.6, 1.1, 0.28)
        + gauss(-55.2, -2.5, 1.4, 1.2, 0.32)
    )
    d_raw = d_band * (0.68 + 0.42 * tex_d) + 0.12 * np.maximum(tex_d - 0.4, 0.0)
    d_norm = np.clip((d_raw - 0.22) / 0.78, 0.0, 1.0) ** 1.12
    d_field = np.where(basin_mask, d_norm, np.nan)

    # Panel e: crisp stark white center + warm khaki-umber edge corridors
    e_band = (
        gauss(-49.2, -2.8, 2.2, 3.0, 0.82)
        + gauss(-47.2, -5.2, 1.9, 2.2, 0.78)
        + gauss(-65.4, -16.6, 2.1, 1.3, 0.74)
        + gauss(-75.2, -10.5, 1.5, 2.8, 0.66)
        + gauss(-77.5, -5.5, 1.3, 3.0, 0.56)
        + gauss(-61.2, 8.0, 2.0, 1.2, 0.48)
        + gauss(-73.8, -3.2, 1.4, 1.1, 0.34)
        + gauss(-54.8, -2.4, 1.5, 1.2, 0.38)
    )
    e_raw = e_band * (0.66 + 0.44 * tex_e) + 0.11 * np.maximum(tex_e - 0.45, 0.0)
    e_norm = np.clip((e_raw - 0.24) / 0.76, 0.0, 1.0) ** 1.12
    e_field = np.where(basin_mask, e_norm, np.nan)

    return b_field, c_field, d_field, e_field


def _draw_scalebar(ax, x0=-78.3, y0=-17.3):
    seg = 2.35
    bh = 0.34
    ax.add_patch(mpatches.Rectangle((x0, y0), seg, bh, facecolor="#1F1F1F", edgecolor="#1F1F1F", lw=0.6, zorder=15))
    ax.add_patch(mpatches.Rectangle((x0 + seg, y0), seg, bh, facecolor="#FFFFFF", edgecolor="#1F1F1F", lw=0.6, zorder=15))
    ax.text(x0, y0 + 0.62, "0", fontsize=5.8, ha="center", va="bottom", color="#222222", zorder=16)
    ax.text(x0 + seg, y0 + 0.62, "250", fontsize=5.8, ha="center", va="bottom", color="#222222", zorder=16)
    ax.text(x0 + 2 * seg, y0 + 0.62, "500 km", fontsize=5.8, ha="center", va="bottom", color="#222222", zorder=16)


def _draw_mini_colorbar(ax, cmap, title: str, vmax_lbl: str, vmin_lbl: str):
    cax = ax.inset_axes([0.815, 0.052, 0.042, 0.135])
    grad = np.linspace(0, 1, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    ax.text(0.836, 0.212, title, transform=ax.transAxes, fontsize=5.9, fontweight="bold",
            ha="center", va="bottom", color="#242424", linespacing=1.18, zorder=18)
    ax.text(0.870, 0.184, vmax_lbl, transform=ax.transAxes, fontsize=5.6,
            ha="left", va="top", color="#242424", zorder=18)
    ax.text(0.870, 0.055, vmin_lbl, transform=ax.transAxes, fontsize=5.6,
            ha="left", va="bottom", color="#242424", zorder=18)


def _draw_base_map(ax, theme, basin_path, show_mask_layers=True, show_rivers=True,
                   river_alpha=0.85, river_lw_scale=1.0, show_region_labels=True,
                   show_geo_labels=False):
    ax.set_facecolor("#FFFFFF")
    ax.add_patch(mpatches.Polygon(LAND_FRAME_POLY, closed=True, facecolor=theme["land_out"],
                                  edgecolor="none", zorder=1))
    ax.add_patch(mpatches.Polygon(PACIFIC_CUT, closed=True, facecolor="#FFFFFF",
                                  edgecolor="none", zorder=2))
    ax.add_patch(mpatches.Polygon(BASIN_POLY, closed=True, facecolor=theme["basin_bg"],
                                  edgecolor="none", zorder=3))

    if show_rivers:
        for pts, lw in RIVERS:
            ax.plot(pts[:, 0], pts[:, 1], color=theme["river"], lw=lw * river_lw_scale,
                    alpha=river_alpha, solid_capstyle="round", zorder=6)

    if show_mask_layers:
        clip_p = mpatches.PathPatch(basin_path, transform=ax.transData, visible=False)
        ax.add_patch(clip_p)
        for pts in UNPOP_BLOBS:
            p = mpatches.Polygon(pts, closed=True, facecolor=theme["unpop"], edgecolor="none",
                                 alpha=0.90, zorder=7)
            p.set_clip_path(clip_p)
            ax.add_patch(p)
        for pts in URBAN_BLOBS:
            p = mpatches.Polygon(pts, closed=True, facecolor=theme["urban"], edgecolor="none",
                                 alpha=0.90, zorder=8)
            p.set_clip_path(clip_p)
            ax.add_patch(p)

    for line in REGION_DIVIDERS:
        ax.plot(line[:, 0], line[:, 1], color=theme["region_line"], lw=1.25, alpha=0.86, zorder=9)

    for line in ADMIN_BORDERS:
        ax.plot(line[:, 0], line[:, 1], color=theme["border"], lw=0.52, alpha=0.68, zorder=9.5)

    ax.plot(BASIN_POLY[:, 0], BASIN_POLY[:, 1], color="#262626", lw=0.92, zorder=10)

    # Ocean label cleanly positioned in Atlantic
    ax.text(-46.4, 2.8, "外海海域", fontsize=6.6, color="#3A3A3A", ha="center", va="center", zorder=12)

    halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.92)]
    if show_region_labels:
        reg_lbls = [
            (-58.2, 4.4, "北高地"),
            (-62.5, -2.5, "中腹地"),
            (-48.2, -3.4, "东沿区"),
            (-55.2, -7.8, "南台地"),
            (-66.6, -12.6, "西南区"),
            (-73.8, -5.6, "西北区"),
        ]
        for rx, ry, txt in reg_lbls:
            ax.text(rx, ry, txt, fontsize=6.3, fontweight="bold", color="#242424",
                    ha="center", va="center", path_effects=halo, zorder=13)

    if show_geo_labels:
        halo_s = [pe.withStroke(linewidth=1.5, foreground="#FFFFFF", alpha=0.78)]
        node_lbls = [
            (-71.2, 5.4, "外域A"),
            (-64.2, 9.2, "外域B"),
            (-56.2, 7.2, "外域C"),
            (-74.0, -13.6, "外域D"),
            (-60.2, -3.1, "枢纽M"),
            (-55.0, -2.3, "节点S"),
            (-48.5, -0.9, "东港B"),
            (-63.9, -8.8, "南站P"),
            (-73.3, -3.7, "西站I"),
            (-67.9, -10.1, "西南R"),
            (-53.4, -10.5, "台地T"),
        ]
        for nx, ny, txt in node_lbls:
            ax.text(nx, ny, txt, fontsize=4.9, color="#333333", ha="center", va="center",
                    path_effects=halo_s, zorder=14)

    ax.set_xlim(-79.6, -42.4)
    ax.set_ylim(-18.4, 10.6)
    ax.set_aspect(1.0)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#2B2B2B")
        sp.set_linewidth(0.75)


def _configure_ticks(ax, left=False, right=False, top=False, bottom=False):
    xticks = [-75, -68, -60, -53, -45]
    xlabels = ["75°W", "68°W", "60°W", "53°W", "45°W"]
    yticks = [-16, -8, 0, 8]
    ylabels = ["16°S", "8°S", "0°", "8°N"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=6.4, color="#2B2B2B")
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=6.4, color="#2B2B2B")
    ax.tick_params(
        axis="x", which="both", direction="out", length=3.0, width=0.65, pad=2.0,
        top=top, bottom=bottom, labeltop=top, labelbottom=bottom,
    )
    ax.tick_params(
        axis="y", which="both", direction="out", length=3.0, width=0.65, pad=2.2,
        left=left, right=right, labelleft=left, labelright=right,
    )


def _sample_points_in_basin(basin_path, seed, centers, n_total, spread=1.25):
    rng = np.random.default_rng(seed)
    pts = []
    weights = np.array([c[2] for c in centers], dtype=float)
    weights /= weights.sum()
    while len(pts) < n_total:
        idx = rng.choice(len(centers), p=weights)
        cx, cy, _ = centers[idx]
        px = cx + rng.normal(0, spread)
        py = cy + rng.normal(0, spread * 0.80)
        if basin_path.contains_point((px, py)):
            pts.append((px, py))
    return np.array(pts)


def main():
    theme = _resolve_theme()
    basin_path = mpath.Path(BASIN_POLY)

    # Higher-resolution grid for crisp remote-sensing texture
    gx, gy = 420, 330
    lons = np.linspace(-79.6, -42.4, gx)
    lats = np.linspace(-18.4, 10.6, gy)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    flat_pts = np.column_stack([lon_grid.ravel(), lat_grid.ravel()])
    basin_mask = basin_path.contains_points(flat_pts).reshape(gy, gx)

    b_field, c_field, d_field, e_field = _build_spatial_fields(lon_grid, lat_grid, basin_mask)

    fig = plt.figure(figsize=(10.5, 12.35), facecolor="#FFFFFF")
    gs = GridSpec(
        3, 2, figure=fig,
        left=0.052, right=0.948, top=0.962, bottom=0.042,
        wspace=0.075, hspace=0.078,
    )

    # Panel a
    ax_a = fig.add_subplot(gs[0, 0])
    _draw_base_map(ax_a, theme, basin_path, show_mask_layers=True, show_rivers=True,
                   river_alpha=0.88, river_lw_scale=0.92, show_region_labels=True, show_geo_labels=True)
    _configure_ticks(ax_a, left=True, top=True, bottom=False)
    ax_a.tick_params(axis="x", which="both", bottom=True, labelbottom=False)
    ax_a.text(0.972, 0.962, "研究观测点位分布", transform=ax_a.transAxes,
              fontsize=7.6, fontweight="bold", ha="right", va="top", color="#1A1A1A", zorder=18)

    pts_cal = _sample_points_in_basin(basin_path, 301, [
        (-54.8, 3.8, 1.4), (-58.8, 4.6, 1.2), (-65.8, 4.2, 1.0), (-71.2, -9.8, 1.5),
        (-63.5, -14.8, 1.2), (-52.5, -2.5, 1.3), (-68.2, -2.5, 0.9), (-75.2, -4.2, 1.1),
        (-62.5, -8.2, 1.0), (-49.8, -1.8, 0.8),
    ], 115, spread=1.15)
    pts_sec = _sample_points_in_basin(basin_path, 302, [
        (-66.5, 3.8, 1.1), (-72.5, -4.5, 1.3), (-64.8, -3.5, 1.0), (-60.2, -2.9, 1.0),
        (-52.8, -4.8, 1.2), (-67.5, -10.8, 1.3), (-75.8, -7.8, 1.1), (-56.8, 2.2, 0.9),
        (-61.8, 6.2, 0.8), (-64.2, -16.2, 0.9),
    ], 130, spread=1.05)
    pts_pri = _sample_points_in_basin(basin_path, 303, [
        (-52.2, -2.2, 2.1), (-54.2, -3.2, 1.6), (-71.0, -9.2, 1.9), (-63.8, -9.5, 1.4),
        (-74.6, -5.8, 1.3), (-69.5, -3.5, 1.2), (-60.8, -3.0, 1.0), (-55.0, 3.8, 1.2),
        (-49.2, -2.2, 1.1), (-65.8, -14.2, 1.1),
    ], 185, spread=0.95)

    ax_a.scatter(pts_cal[:, 0], pts_cal[:, 1], s=26, facecolor=theme["pt_calib"],
                 edgecolor="#555555", lw=0.4, alpha=0.68, zorder=11)
    ax_a.scatter(pts_sec[:, 0], pts_sec[:, 1], s=14, facecolor=theme["pt_secondary"],
                 edgecolor="#2B3E52", lw=0.35, alpha=0.86, zorder=12)
    ax_a.scatter(pts_pri[:, 0], pts_pri[:, 1], s=13, facecolor=theme["pt_primary"],
                 edgecolor="#6B2B32", lw=0.35, alpha=0.88, zorder=13)

    cities = [(-60.0, -3.1), (-54.7, -2.4), (-48.5, -1.4), (-73.2, -3.7), (-63.9, -8.8), (-60.7, 2.8)]
    for cx, cy in cities:
        ax_a.scatter([cx], [cy], s=24, facecolor="#FFFFFF", edgecolor="#181818", lw=0.9, zorder=15)
        ax_a.scatter([cx], [cy], s=7.5, facecolor="#181818", edgecolor="none", zorder=16)

    _draw_scalebar(ax_a)
    ax_a.text(-0.072, 1.040, "a", transform=ax_a.transAxes, fontsize=13.5, fontweight="bold",
              ha="left", va="bottom", color="#111111")

    # Top-right Legend + North Arrow + Continent Inset
    ax_leg = fig.add_subplot(gs[0, 1])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    # Sleek classic black/white split North Arrow
    na_x, na_y, na_h, na_w = 0.86, 0.84, 0.135, 0.032
    ax_leg.add_patch(mpatches.Polygon(
        [(na_x, na_y + na_h), (na_x - na_w, na_y), (na_x, na_y + 0.028)],
        closed=True, facecolor="#181818", edgecolor="#181818", lw=0.65,
    ))
    ax_leg.add_patch(mpatches.Polygon(
        [(na_x, na_y + na_h), (na_x + na_w, na_y), (na_x, na_y + 0.028)],
        closed=True, facecolor="#FFFFFF", edgecolor="#181818", lw=0.65,
    ))

    legend_rows = [
        ("dot", theme["pt_primary"], 135, "一级核心观测点位"),
        ("dot", theme["pt_secondary"], 135, "二级辅助观测点位"),
        ("dot", theme["pt_calib"], 220, "综合校准基准点位"),
        ("hollow", theme["region_line"], 0, "流域一级功能分区"),
        ("hollow", "#3A3A3A", 0, "行政边界轮廓线"),
        ("solid", theme["unpop"], 0, "未开发空旷区域"),
        ("solid", theme["urban"], 0, "密集城镇建成区"),
        ("line", theme["river"], 0, "主要干流水系网络"),
        ("city", "#181818", 0, "核心枢纽节点城市"),
    ]
    y_start = 0.905
    y_step = 0.103
    x_sym = 0.075
    x_txt = 0.155
    for idx, (kind, col, sz, label) in enumerate(legend_rows):
        yy = y_start - idx * y_step
        if kind == "dot":
            ax_leg.scatter([x_sym], [yy], s=sz, facecolor=col, edgecolor="#333333", lw=0.7, zorder=5)
        elif kind == "hollow":
            ax_leg.add_patch(mpatches.Rectangle((x_sym - 0.026, yy - 0.024), 0.052, 0.048,
                                                facecolor="none", edgecolor=col, lw=2.0, zorder=5))
        elif kind == "solid":
            ax_leg.add_patch(mpatches.Rectangle((x_sym - 0.026, yy - 0.024), 0.052, 0.048,
                                                facecolor=col, edgecolor="none", zorder=5))
        elif kind == "line":
            ax_leg.plot([x_sym - 0.030, x_sym + 0.030], [yy, yy], color=col, lw=2.6,
                        solid_capstyle="round", zorder=5)
        elif kind == "city":
            ax_leg.scatter([x_sym], [yy], s=145, facecolor="#FFFFFF", edgecolor=col, lw=1.6, zorder=5)
            ax_leg.scatter([x_sym], [yy], s=36, facecolor=col, edgecolor="none", zorder=6)
        ax_leg.text(x_txt, yy, label, fontsize=8.0, color="#222222", ha="left", va="center")

    ax_in = ax_leg.inset_axes([0.50, 0.06, 0.45, 0.56])
    ax_in.set_facecolor("none")
    ax_in.add_patch(mpatches.Polygon(SA_INSET_POLY, closed=True, facecolor=theme["continent"],
                                     edgecolor="none", zorder=1))
    ax_in.plot(BASIN_POLY[:, 0], BASIN_POLY[:, 1], color="#1F1F1F", lw=1.1, zorder=2)
    ax_in.set_xlim(-84, -32)
    ax_in.set_ylim(-57, 14)
    ax_in.set_aspect(1.0)
    ax_in.axis("off")
    ax_leg.text(0.725, 0.052, "全局研究域", fontsize=7.6, color="#222222", ha="center", va="top")

    # Panel b
    ax_b = fig.add_subplot(gs[1, 0])
    _draw_base_map(ax_b, theme, basin_path, show_mask_layers=False, show_rivers=True,
                   river_alpha=0.52, river_lw_scale=0.60, show_region_labels=True)
    ax_b.imshow(b_field, origin="lower", extent=[-79.6, -42.4, -18.4, 10.6],
                cmap=theme["cmap_b"], vmin=0.0, vmax=1.0, interpolation="nearest", zorder=5)
    _configure_ticks(ax_b, left=True, top=True)
    ax_b.text(0.965, 0.962, "单站频次强度分布", transform=ax_b.transAxes,
              fontsize=7.6, fontweight="bold", ha="right", va="top", color="#1A1A1A", zorder=18)
    _draw_mini_colorbar(ax_b, theme["cmap_b"], "单节点日均\n频次强度", "0.12", "0.04")
    _draw_scalebar(ax_b)
    ax_b.text(-0.072, 1.040, "b", transform=ax_b.transAxes, fontsize=13.5, fontweight="bold",
              ha="left", va="bottom", color="#111111")

    # Panel c
    ax_c = fig.add_subplot(gs[1, 1])
    _draw_base_map(ax_c, theme, basin_path, show_mask_layers=False, show_rivers=True,
                   river_alpha=0.52, river_lw_scale=0.60, show_region_labels=True)
    ax_c.imshow(c_field, origin="lower", extent=[-79.6, -42.4, -18.4, 10.6],
                cmap=theme["cmap_c"], vmin=0.0, vmax=1.0, interpolation="nearest", zorder=5)
    _configure_ticks(ax_c, right=True, top=True)
    ax_c.text(0.965, 0.962, "单站负荷密度分布", transform=ax_c.transAxes,
              fontsize=7.6, fontweight="bold", ha="right", va="top", color="#1A1A1A", zorder=18)
    _draw_mini_colorbar(ax_c, theme["cmap_c"], "单节点日均\n负荷密度", "1.82", "0.45")
    _draw_scalebar(ax_c)
    ax_c.text(-0.055, 1.040, "c", transform=ax_c.transAxes, fontsize=13.5, fontweight="bold",
              ha="left", va="bottom", color="#111111")

    # Panel d
    ax_d = fig.add_subplot(gs[2, 0])
    _draw_base_map(ax_d, theme, basin_path, show_mask_layers=True, show_rivers=True,
                   river_alpha=0.62, river_lw_scale=0.64, show_region_labels=True)
    ax_d.imshow(d_field, origin="lower", extent=[-79.6, -42.4, -18.4, 10.6],
                cmap=theme["cmap_d"], vmin=0.0, vmax=1.0, interpolation="nearest", zorder=5)
    _configure_ticks(ax_d, left=True, bottom=True)
    ax_d.text(0.965, 0.962, "区域累计频次总量", transform=ax_d.transAxes,
              fontsize=7.6, fontweight="bold", ha="right", va="top", color="#1A1A1A", zorder=18)
    _draw_mini_colorbar(ax_d, theme["cmap_d"], "累计频次\n总量指标", "4,000", "0")
    _draw_scalebar(ax_d)
    ax_d.text(-0.072, 1.040, "d", transform=ax_d.transAxes, fontsize=13.5, fontweight="bold",
              ha="left", va="bottom", color="#111111")

    # Panel e
    ax_e = fig.add_subplot(gs[2, 1])
    _draw_base_map(ax_e, theme, basin_path, show_mask_layers=True, show_rivers=True,
                   river_alpha=0.62, river_lw_scale=0.64, show_region_labels=True)
    ax_e.imshow(e_field, origin="lower", extent=[-79.6, -42.4, -18.4, 10.6],
                cmap=theme["cmap_e"], vmin=0.0, vmax=1.0, interpolation="nearest", zorder=5)
    _configure_ticks(ax_e, right=True, bottom=True)
    ax_e.text(0.965, 0.962, "区域累计负荷总量", transform=ax_e.transAxes,
              fontsize=7.6, fontweight="bold", ha="right", va="top", color="#1A1A1A", zorder=18)
    _draw_mini_colorbar(ax_e, theme["cmap_e"], "累计负荷\n总量指标", "46,000", "0")
    _draw_scalebar(ax_e)
    ax_e.text(-0.055, 1.040, "e", transform=ax_e.transAxes, fontsize=13.5, fontweight="bold",
              ha="left", va="bottom", color="#111111")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00143.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
