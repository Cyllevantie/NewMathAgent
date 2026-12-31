# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _smooth_curve(pts, n=120):
    """Interpolate a smooth open polyline through control points via Catmull-Rom."""
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 3:
        return pts[:, 0], pts[:, 1]
    t = np.linspace(0, 1, len(pts))
    # Pad endpoints for natural Catmull-Rom tangents
    p_ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    segs = len(pts) - 1
    per_seg = max(4, n // segs)
    for i in range(segs):
        p0, p1, p2, p3 = p_ext[i], p_ext[i + 1], p_ext[i + 2], p_ext[i + 3]
        u = np.linspace(0, 1, per_seg, endpoint=(i == segs - 1))[:, None]
        u2 = u * u
        u3 = u2 * u
        c = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * u
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
        )
        out.append(c)
    arr = np.vstack(out)
    return arr[:, 0], arr[:, 1]


def _closed_blob(pts, n=160):
    """Interpolate a smooth closed curve via periodic Catmull-Rom."""
    pts = np.asarray(pts, dtype=float)
    m = len(pts)
    per_seg = max(4, n // m)
    out = []
    for i in range(m):
        p0 = pts[(i - 1) % m]
        p1 = pts[i]
        p2 = pts[(i + 1) % m]
        p3 = pts[(i + 2) % m]
        u = np.linspace(0, 1, per_seg, endpoint=False)[:, None]
        u2 = u * u
        u3 = u2 * u
        c = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * u
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
        )
        out.append(c)
    arr = np.vstack(out)
    return np.vstack([arr, arr[0]])


def _poly_mask(X, Y, poly):
    path = MplPath(poly)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    return path.contains_points(pts).reshape(X.shape)


def _fbm_noise(shape, rng, sigmas=(42.0, 20.0, 9.0, 4.0, 1.8, 0.8), weights=(0.38, 0.25, 0.16, 0.10, 0.07, 0.04)):
    """Multi-scale Gaussian-filtered fractional Brownian motion."""
    field = np.zeros(shape, dtype=float)
    for s, w in zip(sigmas, weights):
        n = rng.standard_normal(shape)
        n = gaussian_filter(n, sigma=s, mode="reflect")
        std = n.std()
        if std > 1e-8:
            n = n / std
        field += w * n
    return field


def _dist_to_polyline(X, Y, px, py):
    """Minimum Euclidean distance from grid points to a polyline."""
    d2 = np.full(X.shape, np.inf, dtype=float)
    # Subsample slightly for speed
    step = max(1, len(px) // 36)
    xs = px[::step]
    ys = py[::step]
    if xs[-1] != px[-1] or ys[-1] != py[-1]:
        xs = np.append(xs, px[-1])
        ys = np.append(ys, py[-1])
    for i in range(len(xs) - 1):
        ax, ay = xs[i], ys[i]
        bx, by = xs[i + 1], ys[i + 1]
        dx, dy = bx - ax, by - ay
        len2 = dx * dx + dy * dy + 1e-12
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / len2, 0.0, 1.0)
        cx = ax + t * dx
        cy = ay + t * dy
        seg_d2 = (X - cx) ** 2 + (Y - cy) ** 2
        d2 = np.minimum(d2, seg_d2)
    return np.sqrt(d2)


def build_synthetic_terrain(nx=620, ny=682, seed=42):
    """Generate synthetic volcanic caldera bathymetry DEM and crisp hillshade."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 100.0, nx)
    y = np.linspace(0.0, 110.0, ny)
    X, Y = np.meshgrid(x, y)

    # Caldera center & elliptical polar coords
    cx, cy = 51.0, 56.5
    rx = (X - cx) / 25.0
    ry = (Y - cy) / 26.0
    r_ell = np.sqrt(rx * rx + ry * ry)
    ang = np.arctan2(Y - cy, X - cx)

    # Azimuthal modulation for natural caldera wall shape
    rim_mod = (
        1.0
        + 0.07 * np.cos(2 * ang - 1.2)
        + 0.05 * np.sin(3 * ang + 0.5)
        - 0.05 * np.exp(-((ang - 2.45) / 0.55) ** 2)
    )
    rn = r_ell / rim_mod

    # Base radial bathymetry profile: deep flat floor, moderately steep rugged inner wall, gentle outer edifice
    wall_rise = 0.5 * (1.0 + np.tanh((rn - 0.72) / 0.135))
    outer_decay = np.exp(-((np.maximum(rn - 1.02, 0.0)) / 0.95) ** 1.45)
    rim_crest = np.exp(-((rn - 1.02) / 0.16) ** 2) * 0.28
    dem = -1.25 + 1.35 * wall_rise * outer_decay + rim_crest

    # Flatten inner floor strongly
    floor_mask = 0.5 * (1.0 - np.tanh((rn - 0.61) / 0.07))
    dem = dem * (1.0 - floor_mask) + (-1.15) * floor_mask

    # Multi-scale terrain roughness (gentle macro structure + subtle fine grit, never noisy black)
    macro_fbm = _fbm_noise((ny, nx), rng, sigmas=(44.0, 22.0, 10.0), weights=(0.52, 0.30, 0.18))
    mid_fbm = _fbm_noise((ny, nx), rng, sigmas=(6.5, 3.2), weights=(0.60, 0.40))
    micro_fbm = _fbm_noise((ny, nx), rng, sigmas=(2.2, 1.0), weights=(0.55, 0.45))
    ridged = 1.0 - np.abs(_fbm_noise((ny, nx), rng, sigmas=(14.0, 6.5, 3.2), weights=(0.45, 0.35, 0.20)))
    sonar_grit = gaussian_filter(rng.standard_normal((ny, nx)), sigma=0.75)

    # Radial smooth gullies on outer flanks
    gully_wave = np.sin(20.0 * ang + 1.5 * macro_fbm) * np.exp(-((rn - 1.48) / 0.85) ** 2)
    dem += 0.032 * gully_wave

    # Apply roughness: crisp on caldera wall, very gentle & smooth on outer flanks and central floor
    wall_band = np.exp(-((rn - 0.80) / 0.21) ** 2)
    flank_band = np.clip((rn - 0.98) / 0.45, 0.0, 1.0)
    dem += (0.012 + 0.11 * wall_band + 0.032 * flank_band) * macro_fbm
    dem += (0.006 + 0.075 * wall_band + 0.012 * flank_band) * mid_fbm
    dem += (0.002 + 0.024 * wall_band + 0.003 * flank_band) * micro_fbm
    dem += (0.004 + 0.045 * wall_band + 0.010 * flank_band) * (ridged - 0.5)

    # Step-like terrace benches inside the caldera wall
    terrace_step = 0.055 * np.sin((rn - 0.62) * 32.0 + 0.65 * macro_fbm) * wall_band
    dem += terrace_step

    # Carve NW twin submarine channel
    nw_cx = 39.5 - 0.46 * (Y - 78.0) - 0.012 * np.maximum(Y - 82.0, 0.0) ** 2
    nw_hw = 4.5 + 0.06 * np.maximum(Y - 78.0, 0.0)
    nw_in = (Y > 75.0) * np.exp(-((X - nw_cx) / nw_hw) ** 2) * (1.0 - np.exp(-(np.maximum(Y - 75.0, 0.0) / 4.5) ** 2))
    dem -= 0.22 * nw_in

    # Carve NE submarine channel
    ne_cy = 65.5 + 0.52 * (X - 73.0)
    ne_hw = 4.8 + 0.07 * np.maximum(X - 73.0, 0.0)
    ne_in = (X > 71.0) * np.exp(-((Y - ne_cy) / ne_hw) ** 2) * (1.0 - np.exp(-(np.maximum(X - 71.0, 0.0) / 4.5) ** 2))
    dem -= 0.21 * ne_in

    # Carve western flank slump embayments / amphitheaters
    west_scars = [
        (22.5, 70.5, 3.8, 0.19),
        (19.0, 62.5, 4.2, 0.17),
        (14.5, 57.5, 4.8, 0.18),
        (14.0, 51.5, 4.2, 0.16),
        (13.0, 46.5, 3.8, 0.15),
        (16.0, 41.5, 4.0, 0.15),
    ]
    for sx, sy, sr, sd in west_scars:
        d2 = (X - sx) ** 2 + (Y - sy) ** 2
        scar_pit = np.exp(-d2 / (sr * sr))
        scar_rim = np.exp(-((np.sqrt(d2) - sr * 1.12) / (sr * 0.28)) ** 2) * (X < sx + 1.5)
        dem -= sd * scar_pit
        dem += sd * 0.42 * scar_rim

    # Carve southern twin slump embayments
    south_scars = [
        (46.2, 33.0, 5.2, 0.24),
        (60.5, 33.5, 4.0, 0.21),
    ]
    for sx, sy, sr, sd in south_scars:
        d2 = (X - sx) ** 2 + (Y - sy) ** 2
        scar_pit = np.exp(-d2 / (sr * sr))
        scar_rim = np.exp(-((np.sqrt(d2) - sr * 1.05) / (sr * 0.24)) ** 2) * (Y < sy + 2.0)
        dem -= sd * scar_pit
        dem += sd * 0.46 * scar_rim

    # Subtle branching canyon lines in bottom-right / south flank
    canyon_pts_1 = [(57.0, 21.0), (58.5, 16.0), (61.5, 12.0), (62.8, 6.0), (61.5, 1.5)]
    cx1, cy1 = _smooth_curve(canyon_pts_1, 80)
    dc1 = _dist_to_polyline(X, Y, cx1, cy1)
    dem -= 0.11 * np.exp(-(dc1 / 1.25) ** 2)

    canyon_pts_2 = [(61.5, 12.0), (65.0, 10.0), (67.5, 6.5)]
    cx2, cy2 = _smooth_curve(canyon_pts_2, 40)
    dc2 = _dist_to_polyline(X, Y, cx2, cy2)
    dem -= 0.09 * np.exp(-(dc2 / 1.1) ** 2)

    # Extra rocky outcrop ridge on NW outer rim flank
    nw_ridge = np.exp(-((X - 33.5) / 5.2) ** 2 - ((Y - 88.5) / 4.5) ** 2)
    dem += 0.24 * nw_ridge + 0.06 * nw_ridge * mid_fbm

    # Extra rugged outcrops on NW west edge near slump headwalls
    w_crag = np.exp(-((X - 20.5) / 4.4) ** 2 - ((Y - 76.0) / 5.6) ** 2)
    dem += 0.18 * w_crag * (0.6 + 0.65 * ridged)

    # Compute crisp NW-illuminated hillshade + soft Nature Geoscience slope darkening
    dem_smooth = gaussian_filter(dem, sigma=0.55)
    dx = x[1] - x[0]
    dy = y[1] - y[0]
    ls = LightSource(azdeg=315, altdeg=44)
    shade = ls.hillshade(dem_smooth, vert_exag=20.0, dx=dx, dy=dy)

    gy, gx = np.gradient(dem_smooth, dy, dx)
    slope = np.sqrt(gx * gx + gy * gy)
    slope_norm = np.clip((slope - 0.012) / 0.165, 0.0, 1.0)

    # High-key airy Nature Geoscience multibeam greyscale (bright #EBEBEB flanks, medium-light #8E9290 walls, crisp #3F4342 scarps)
    gray = 0.965 - 0.115 * (1.0 - shade) - 0.26 * (slope_norm ** 1.25)
    # Crisp dark hairline accents along the very steepest cliff edges only
    steep_edge = np.clip((slope - 0.085) / 0.11, 0.0, 1.0)
    gray -= 0.12 * steep_edge * (0.35 + 0.65 * (1.0 - shade))
    # Gentle medium-silver-grey tone specifically inside the craggy inner caldera wall ring
    gray -= 0.11 * wall_band * np.clip(0.28 + 0.45 * mid_fbm * 0.35 + 0.55 * slope_norm, 0.0, 1.0)
    # Subtle micro-relief grain on flanks & wall (keeps natural sonar feel without turning dark)
    gray += (0.016 * wall_band + 0.008 * flank_band + 0.004 * floor_mask) * sonar_grit
    # Subtle smooth outer background brightening matching reference corners
    outer_corner = np.clip((rn - 1.55) / 0.85, 0.0, 1.0)
    gray = gray + 0.032 * outer_corner
    gray = np.clip(gray, 0.26, 0.995)

    # Pure white flat-topped highlands (emergent islands)
    west_island = _closed_blob([
        (29.0, 56.5), (27.8, 60.5), (26.2, 63.5), (27.0, 67.2),
        (29.5, 69.8), (32.8, 70.6), (34.2, 68.5), (33.5, 65.0),
        (33.2, 61.5), (32.2, 57.5), (30.5, 56.0),
    ], 120)
    north_island = _closed_blob([
        (48.8, 79.2), (51.5, 81.2), (55.5, 82.0), (59.5, 81.2),
        (61.5, 79.5), (58.0, 78.4), (53.5, 78.0), (50.0, 78.3),
    ], 90)
    m_west = _poly_mask(X, Y, west_island)
    m_north = _poly_mask(X, Y, north_island)
    m_white = gaussian_filter((m_west | m_north).astype(float), sigma=0.7)
    gray = gray * (1.0 - m_white) + 1.0 * m_white

    # Smooth bright rim apron along south caldera rim & bright inner floor center
    s_apron = np.exp(-((X - 51.0) / 16.5) ** 2 - ((Y - 28.0) / 3.8) ** 2) * (1.0 - steep_edge)
    gray = np.clip(gray + 0.11 * s_apron, 0.18, 1.0)
    c_floor = np.exp(-((X - 51.5) / 13.5) ** 2 - ((Y - 56.0) / 12.5) ** 2) * floor_mask
    gray = np.clip(gray * (1.0 - 0.65 * c_floor) + 0.965 * (0.65 * c_floor), 0.18, 1.0)

    # Return elevation-tinted field (for recolor mode) and grayscale hillshade
    elev_norm = np.clip((dem - np.percentile(dem, 2)) / (np.percentile(dem, 98) - np.percentile(dem, 2) + 1e-8), 0.0, 1.0)
    return x, y, gray, elev_norm, shade, m_white


def build_feature_geometries():
    """Return all digitized vector features in map coordinates (x in [0,100], y in [0,110])."""
    # 1. Caldera rim (closed dotted grey loop)
    caldera_rim = _closed_blob([
        (36.0, 76.5), (41.0, 79.8), (47.5, 81.8), (55.0, 81.2), (62.5, 78.8),
        (68.8, 75.5), (72.5, 71.0), (75.0, 65.5), (76.8, 59.5), (78.8, 53.0),
        (78.0, 45.5), (76.0, 39.0), (74.5, 34.0), (71.5, 30.0), (66.0, 28.0),
        (59.0, 26.5), (50.0, 26.0), (41.5, 27.0), (35.5, 29.5), (32.0, 33.5),
        (28.0, 37.5), (25.0, 43.0), (22.5, 48.0), (22.0, 53.5), (23.5, 58.0),
        (24.5, 62.5), (25.5, 67.5), (28.0, 71.0), (31.5, 73.8),
    ], 260)

    # 2. Headwall scarps (red dotted arcs)
    headwall_scarps = [
        # West flank scalloped scarps
        [(18.5, 75.8), (19.6, 73.5), (18.8, 71.2), (17.5, 68.8), (19.8, 67.2), (22.5, 68.0), (24.0, 70.5), (22.5, 73.5), (20.8, 76.2)],
        [(9.5, 68.0), (14.0, 67.0), (17.5, 65.2), (18.8, 63.0), (16.5, 61.5), (12.8, 62.5), (9.0, 64.0)],
        [(5.0, 62.0), (9.5, 61.0), (13.8, 60.0), (17.0, 58.5), (17.2, 56.5), (14.2, 55.2), (10.0, 56.0), (5.8, 56.8)],
        [(5.0, 54.0), (9.2, 53.8), (13.8, 53.2), (17.5, 52.0), (17.8, 49.8), (15.0, 48.4), (10.2, 48.8), (5.5, 49.8)],
        [(11.0, 47.0), (15.5, 46.8), (18.8, 45.2), (18.5, 43.0), (15.2, 41.5), (10.5, 41.2)],
        [(13.0, 39.2), (16.8, 40.2), (20.2, 39.8), (22.0, 38.0), (20.2, 35.8), (16.5, 34.8), (13.8, 35.2)],
        [(17.0, 34.0), (20.5, 35.8), (23.2, 36.2), (24.8, 34.8), (23.2, 32.5), (20.0, 31.2), (17.2, 31.5)],
        # SW inner edge arcs
        [(26.0, 52.2), (23.5, 50.8), (22.8, 48.0), (24.2, 45.8), (26.5, 44.8)],
        [(30.2, 49.5), (28.0, 48.5), (27.2, 46.5), (28.5, 44.8), (31.0, 44.5)],
        [(34.5, 48.0), (31.8, 46.5), (31.2, 44.2), (32.8, 42.6), (35.5, 42.5)],
        # South rim large twin scalloped scarps
        [(43.0, 38.2), (40.5, 35.5), (39.8, 32.0), (41.2, 29.0), (44.8, 27.5), (48.8, 27.8), (51.5, 30.0), (51.2, 33.8), (49.2, 37.0)],
        [(41.8, 36.2), (43.5, 34.0), (46.8, 33.5), (49.5, 35.0)],
        [(43.0, 33.2), (44.2, 31.2), (46.8, 30.8), (49.2, 32.0)],
        [(56.5, 37.8), (54.8, 35.2), (55.0, 32.2), (57.5, 30.2), (61.5, 30.0), (64.2, 31.8), (64.5, 34.8), (62.5, 37.5)],
        [(57.5, 36.8), (58.8, 34.2), (61.2, 34.0), (62.2, 36.5)],
        # East rim scarps
        [(69.8, 69.2), (72.2, 68.5), (74.2, 66.5), (75.8, 63.5), (76.2, 60.5), (75.2, 58.2)],
        [(70.2, 56.5), (73.0, 56.8), (75.5, 55.8), (76.2, 53.5), (74.8, 51.2), (72.2, 50.8)],
        [(71.5, 48.5), (73.5, 47.0), (73.0, 44.5), (70.5, 43.2), (68.0, 44.2)],
        [(66.8, 42.5), (69.0, 41.2), (68.5, 39.2), (66.5, 38.5)],
    ]

    # 3. Landslide deposits (white dotted lobate outlines on inner caldera floor)
    landslide_deposits = [
        [(36.5, 43.8), (39.5, 46.8), (42.5, 48.8), (44.8, 47.2), (45.2, 43.8), (43.5, 40.5)],
        [(46.2, 39.2), (48.0, 42.5), (50.8, 45.2), (53.2, 45.0), (54.8, 42.5), (53.5, 39.2)],
        [(55.2, 40.5), (56.5, 43.8), (58.8, 46.2), (61.2, 45.2), (62.0, 42.2), (60.2, 39.8)],
        [(48.0, 45.8), (50.5, 47.8), (52.5, 46.8), (51.5, 44.2)],
    ]

    # 4. Terraces (solid deep teal curved ribbons inside caldera wall)
    terraces = [
        # NW & W inner wall
        [(38.8, 69.5), (37.2, 66.2), (36.8, 62.5), (34.8, 60.2), (34.0, 56.8), (35.5, 53.5), (34.2, 50.2), (32.5, 48.2)],
        [(36.8, 57.2), (38.0, 54.5), (37.2, 51.8), (35.2, 50.5)],
        [(39.8, 67.2), (38.5, 64.0), (38.8, 60.8)],
        # North inner wall
        [(39.5, 70.8), (43.0, 72.5), (46.8, 74.5), (50.8, 75.5), (55.0, 75.2), (59.2, 74.5), (62.5, 72.8)],
        [(47.8, 76.2), (51.2, 77.2), (55.5, 76.8)],
        [(41.8, 70.0), (45.2, 71.5), (48.5, 72.8)],
        [(51.5, 73.2), (54.8, 73.0), (58.0, 71.8)],
        # NE & E inner wall
        [(62.8, 71.8), (65.2, 69.8), (67.2, 66.8), (68.5, 63.2), (69.8, 59.2), (71.5, 55.8)],
        [(64.2, 67.5), (66.0, 64.8), (67.2, 61.5)],
        [(67.5, 53.5), (69.2, 51.2), (71.0, 49.5), (71.8, 46.8)],
        [(65.5, 46.5), (66.8, 44.2), (65.8, 42.0), (63.8, 40.5)],
        [(67.8, 47.8), (69.2, 45.8)],
        # SW & S inner wall
        [(31.5, 44.2), (33.5, 41.8), (35.8, 39.8), (37.5, 37.8), (39.5, 36.2)],
        [(34.2, 43.8), (36.2, 41.5), (38.8, 39.2)],
        [(44.8, 38.0), (47.5, 39.2), (50.8, 40.2), (53.8, 39.2), (56.5, 38.2)],
        [(48.2, 37.5), (51.5, 38.0), (54.5, 37.0)],
        [(58.0, 39.5), (60.8, 40.2), (63.5, 40.0)],
        [(41.8, 49.5), (40.5, 52.2), (41.2, 54.8)],
        [(33.0, 46.5), (34.8, 45.2), (37.0, 45.5)],
    ]

    # 5. Ridge (yellow dotted rim segments)
    ridges = [
        [(35.8, 76.2), (38.2, 78.2), (41.2, 79.8), (44.0, 80.6)],
        [(70.2, 73.2), (72.0, 70.5), (73.5, 67.5), (75.2, 64.2)],
    ]

    # 6. Channel (brown dotted channel banks)
    channels = [
        # NW channel
        [(26.8, 102.0), (30.5, 96.5), (33.8, 90.0), (35.8, 84.5), (36.8, 79.5)],
        [(36.5, 102.5), (38.5, 96.5), (41.0, 90.0), (43.2, 84.8), (44.8, 80.8)],
        # NE channel
        [(72.8, 70.5), (78.5, 73.5), (84.5, 77.2), (91.0, 80.8), (97.5, 83.8)],
        [(76.8, 65.5), (82.5, 68.0), (88.8, 70.5), (94.8, 72.5), (100.0, 74.2)],
    ]

    # 7. Polygon zones (translucent patches)
    rock_debris = [
        _closed_blob([
            (37.5, 67.8), (41.2, 71.5), (46.8, 74.2), (52.5, 74.8), (56.5, 73.5),
            (55.2, 70.0), (49.5, 69.2), (44.5, 67.5), (41.8, 63.0), (40.0, 57.5),
            (36.2, 57.0), (35.0, 61.5),
        ], 120),
        _closed_blob([
            (57.2, 66.8), (60.5, 70.2), (65.2, 69.8), (67.2, 66.0),
            (66.5, 62.0), (63.2, 59.8), (59.0, 61.5),
        ], 90),
    ]

    deposition = [
        _closed_blob([
            (38.5, 25.5), (42.8, 25.8), (47.5, 24.5), (51.5, 22.8),
            (53.2, 19.5), (49.2, 18.2), (44.2, 19.5), (39.5, 21.8),
        ], 90),
        _closed_blob([
            (72.5, 38.5), (75.2, 41.2), (77.8, 39.2), (78.2, 34.0),
            (76.2, 29.0), (73.5, 27.8), (71.5, 31.8),
        ], 80),
    ]

    erosion = [
        _closed_blob([
            (37.2, 18.2), (40.2, 21.2), (44.8, 20.5), (49.2, 18.8),
            (52.2, 15.8), (50.2, 12.2), (45.2, 12.5), (40.8, 13.8), (37.5, 15.5),
        ], 100),
        _closed_blob([
            (59.2, 17.8), (62.2, 18.2), (63.8, 14.5), (62.5, 10.5), (59.8, 11.2),
        ], 70),
        _closed_blob([
            (65.8, 18.0), (68.5, 22.8), (72.5, 24.2), (75.8, 22.0),
            (76.2, 16.5), (73.5, 11.8), (69.0, 11.2), (66.2, 14.0),
        ], 90),
        _closed_blob([
            (79.5, 37.5), (82.8, 38.5), (85.2, 35.0), (84.2, 29.8),
            (81.5, 27.8), (79.5, 31.5),
        ], 80),
    ]

    return {
        "caldera_rim": caldera_rim,
        "headwall_scarps": headwall_scarps,
        "landslide_deposits": landslide_deposits,
        "terraces": terraces,
        "ridges": ridges,
        "channels": channels,
        "rock_debris": rock_debris,
        "deposition": deposition,
        "erosion": erosion,
    }


def draw_north_arrow(ax, cx=3.8, cy=97.0, height=7.6, width=3.4):
    """Draw classic Nature Geoscience black/white split north arrow."""
    apex = (cx, cy + height)
    left = (cx - width / 2, cy)
    right = (cx + width / 2, cy)
    notch = (cx, cy + height * 0.24)
    # Left half filled black
    ax.add_patch(mpatches.Polygon([apex, left, notch], closed=True, facecolor="#111111", edgecolor="#111111", lw=0.8, zorder=15))
    # Right half filled white
    ax.add_patch(mpatches.Polygon([apex, right, notch], closed=True, facecolor="#FFFFFF", edgecolor="#111111", lw=0.8, zorder=15))
    ax.text(cx, cy + height + 0.9, "北", ha="center", va="bottom", fontsize=10.2, fontweight="bold", color="#111111", zorder=16)


def draw_profile_line(ax, p1, p2, label1, label2, offset1=(-1.8, 1.5), offset2=(1.6, -1.8), tick_len=1.6):
    """Draw dashed cross-section profile line with perpendicular end ticks and labels."""
    p1 = np.asarray(p1, dtype=float)
    p2 = np.asarray(p2, dtype=float)
    vec = p2 - p1
    norm = np.linalg.norm(vec)
    perp = np.array([-vec[1], vec[0]]) / (norm + 1e-12)

    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], linestyle=(0, (3.2, 2.8)), color="#111111", lw=1.35, zorder=13)
    for p in (p1, p2):
        ta = p - perp * tick_len * 0.55
        tb = p + perp * tick_len * 0.55
        ax.plot([ta[0], tb[0]], [ta[1], tb[1]], color="#111111", lw=1.45, zorder=14)

    ax.text(p1[0] + offset1[0], p1[1] + offset1[1], label1, fontsize=11.0, ha="center", va="center", color="#111111", zorder=15)
    ax.text(p2[0] + offset2[0], p2[1] + offset2[1], label2, fontsize=11.0, ha="center", va="center", color="#111111", zorder=15)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Check recolor mode env vars
    env_palette = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(env_palette or env_custom)
    recolor_continuous = bool(env_cmap)

    # Default exact Nature Geoscience reference colors
    colors = {
        "caldera_rim": "#6E6E6E",
        "headwall": "#E02626",
        "landslide": "#FFFFFF",
        "terrace": "#007B9C",
        "ridge": "#F2C92E",
        "channel": "#8D6038",
        "rock_debris": "#73BE81",
        "deposition": "#C8A77E",
        "erosion": "#7ABDC3",
    }

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = (list(pal) * 3)[:8]
        colors["headwall"] = pal[0]
        colors["terrace"] = pal[1]
        colors["ridge"] = pal[2]
        colors["channel"] = pal[3]
        colors["rock_debris"] = pal[4]
        colors["deposition"] = pal[5]
        colors["erosion"] = pal[6]
        colors["caldera_rim"] = pal[7]

    # Build synthetic DEM & hillshade
    x, y, gray, elev_norm, shade, m_white = build_synthetic_terrain()
    feats = build_feature_geometries()

    # Exact aspect ratio matching reference (1178 x 1345, AR = 0.876)
    fig_w, fig_h = 7.04, 8.04
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    # Invisible corner anchors to guarantee consistent bbox_inches="tight" aspect ratio
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    ax = fig.add_axes([0.088, 0.052, 0.856, 0.822])
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 110.0)
    ax.set_aspect("equal", adjustable="box")

    # Render bathymetry hillshade (apply active cmap / palette tint in recolor mode)
    if recolor_continuous:
        cmap = plt.get_cmap(env_cmap)
        base_rgb = cmap(np.clip(0.15 + 0.78 * elev_norm, 0.0, 1.0))[:, :, :3]
        rgb = np.clip(base_rgb * (0.62 + 0.50 * shade[:, :, None]), 0.0, 1.0)
        rgb = rgb * (1.0 - m_white[:, :, None]) + 1.0 * m_white[:, :, None]
        ax.imshow(rgb, origin="lower", extent=[0, 100, 0, 110], aspect="equal", interpolation="bilinear", zorder=0)
    elif recolor_discrete:
        pal = get_palette("auto")
        c_low = pal[1] if len(pal) > 1 else "#2B8F9E"
        c_mid = pal[4] if len(pal) > 4 else "#73BE81"
        cmap = LinearSegmentedColormap.from_list("recolor_dem", [c_low, "#E8EEF2", c_mid])
        base_rgb = cmap(np.clip(elev_norm, 0.0, 1.0))[:, :, :3]
        rgb = np.clip(base_rgb * (0.58 + 0.52 * shade[:, :, None]), 0.0, 1.0)
        rgb = rgb * (1.0 - m_white[:, :, None]) + 1.0 * m_white[:, :, None]
        ax.imshow(rgb, origin="lower", extent=[0, 100, 0, 110], aspect="equal", interpolation="bilinear", zorder=0)
    else:
        ax.imshow(gray, origin="lower", extent=[0, 100, 0, 110], cmap="gray", vmin=0.0, vmax=1.0,
                  aspect="equal", interpolation="bilinear", zorder=0)

    # 1. Translucent shaded zone polygons
    for poly in feats["rock_debris"]:
        ax.add_patch(mpatches.Polygon(poly, closed=True, facecolor=colors["rock_debris"], edgecolor="none", alpha=0.52, zorder=3))
    for poly in feats["deposition"]:
        ax.add_patch(mpatches.Polygon(poly, closed=True, facecolor=colors["deposition"], edgecolor="none", alpha=0.55, zorder=3))
    for poly in feats["erosion"]:
        ax.add_patch(mpatches.Polygon(poly, closed=True, facecolor=colors["erosion"], edgecolor="none", alpha=0.55, zorder=3))

    # 2. Caldera rim (dotted grey)
    rim = feats["caldera_rim"]
    ax.plot(rim[:, 0], rim[:, 1], color=colors["caldera_rim"], lw=1.55,
            linestyle=(0, (2.2, 1.9)), dash_capstyle="butt", zorder=5)

    # 3. Landslide deposits (dotted white)
    for pts in feats["landslide_deposits"]:
        px, py = _smooth_curve(pts, 100)
        ax.plot(px, py, color=colors["landslide"], lw=2.1,
                linestyle=(0, (1.4, 1.4)), dash_capstyle="butt", zorder=6)

    # 4. Terraces (solid deep teal curved ribbons inside caldera wall, with natural craggy wiggle)
    rng_t = np.random.default_rng(108)
    for pts in feats["terraces"]:
        px, py = _smooth_curve(pts, 110)
        s = np.linspace(0.0, 1.0, len(px))
        dx_t = np.gradient(px)
        dy_t = np.gradient(py)
        dl = np.hypot(dx_t, dy_t) + 1e-9
        nx_t, ny_t = -dy_t / dl, dx_t / dl
        phase = rng_t.uniform(0, 2 * np.pi)
        wiggle = (0.45 * np.sin(s * 14.0 + phase) + 0.25 * np.cos(s * 27.0 - phase)) * np.sin(s * np.pi)
        ax.plot(px + nx_t * wiggle, py + ny_t * wiggle, color=colors["terrace"], lw=2.3,
                solid_capstyle="round", solid_joinstyle="round", zorder=7)

    # 5. Channels (dotted brown)
    for pts in feats["channels"]:
        px, py = _smooth_curve(pts, 100)
        ax.plot(px, py, color=colors["channel"], lw=2.0,
                linestyle=(0, (1.3, 1.3)), dash_capstyle="butt", zorder=8)

    # 6. Ridges (dotted golden yellow)
    for pts in feats["ridges"]:
        px, py = _smooth_curve(pts, 80)
        ax.plot(px, py, color=colors["ridge"], lw=2.3,
                linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", zorder=9)

    # 7. Headwall scarps (dotted vivid red)
    for pts in feats["headwall_scarps"]:
        px, py = _smooth_curve(pts, 120)
        ax.plot(px, py, color=colors["headwall"], lw=2.1,
                linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", zorder=10)

    # 8. Cross-section profiles A-A' and B-B'
    draw_profile_line(ax, (40.5, 76.5), (75.5, 26.8), "A", "A′", offset1=(-2.5, 2.7), offset2=(1.8, -2.5), tick_len=1.8)
    draw_profile_line(ax, (31.8, 42.8), (76.2, 65.5), "B", "B′", offset1=(-2.6, -0.7), offset2=(2.8, 0.9), tick_len=1.8)

    # 9. North arrow & 2 km scale bar
    draw_north_arrow(ax, cx=3.8, cy=95.6, height=7.2, width=3.3)
    ax.plot([74.2, 96.8], [104.2, 104.2], color="#111111", lw=3.2, solid_capstyle="butt", zorder=15)
    ax.text(85.5, 105.4, "2 km", ha="center", va="bottom", fontsize=10.0, color="#111111", zorder=16)

    # 10. Desensitized highland callouts (matching original arrow placement)
    ax.annotate(
        "西侧\n高地",
        xy=(28.5, 69.5), xytext=(20.2, 85.0),
        ha="center", va="center", fontsize=10.0, color="#111111", linespacing=1.2,
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color="#111111", lw=1.6, shrinkA=4, shrinkB=2),
        zorder=16,
    )
    ax.annotate(
        "北侧\n高地",
        xy=(57.8, 81.2), xytext=(62.2, 92.2),
        ha="center", va="center", fontsize=10.0, color="#111111", linespacing=1.2,
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color="#111111", lw=1.6, shrinkA=4, shrinkB=2),
        zorder=16,
    )

    # 11. Bottom-left legend box: 地貌特征要素
    leg_left_handles = [
        Line2D([0], [0], color=colors["caldera_rim"], lw=2.3, linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", label="火山口缘"),
        Line2D([0], [0], color=colors["headwall"], lw=2.3, linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", label="后壁陡坎"),
        Line2D([0], [0], color=colors["landslide"], lw=2.3, linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", label="滑坡堆积体"),
        Line2D([0], [0], color=colors["terrace"], lw=2.6, solid_capstyle="butt", label="阶地台面"),
        Line2D([0], [0], color=colors["ridge"], lw=2.3, linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", label="脊线构造"),
        Line2D([0], [0], color=colors["channel"], lw=2.3, linestyle=(0, (1.4, 1.2)), dash_capstyle="butt", label="冲沟水道"),
    ]
    leg_left = ax.legend(
        handles=leg_left_handles,
        title="地貌特征要素",
        loc="lower left",
        bbox_to_anchor=(0.00, 0.00),
        frameon=True,
        facecolor="#DFDFDE",
        edgecolor="#222222",
        framealpha=0.96,
        fancybox=False,
        borderpad=0.65,
        labelspacing=0.60,
        handlelength=2.8,
        handletextpad=0.72,
        fontsize=9.4,
        title_fontsize=10.4,
    )
    leg_left.get_frame().set_linewidth(0.85)
    leg_left._legend_box.align = "left"
    leg_left.get_title().set_ha("left")
    leg_left.get_title().set_multialignment("left")
    leg_left.set_zorder(20)
    ax.add_artist(leg_left)

    # 12. Bottom-right legend box: 区域堆积/侵蚀分区
    leg_right_handles = [
        mpatches.Patch(facecolor=colors["rock_debris"], edgecolor="none", alpha=0.68, label="岩屑堆积区"),
        mpatches.Patch(facecolor=colors["deposition"], edgecolor="none", alpha=0.68, label="沉积区"),
        mpatches.Patch(facecolor=colors["erosion"], edgecolor="none", alpha=0.68, label="侵蚀区"),
    ]
    leg_right = ax.legend(
        handles=leg_right_handles,
        loc="lower right",
        bbox_to_anchor=(0.99, 0.055),
        frameon=True,
        facecolor="#DDDDDC",
        edgecolor="#222222",
        framealpha=0.96,
        fancybox=False,
        borderpad=0.65,
        labelspacing=0.68,
        handlelength=1.45,
        handleheight=1.0,
        handletextpad=0.65,
        fontsize=9.5,
    )
    leg_right.get_frame().set_linewidth(0.85)
    leg_right.set_zorder(20)

    # 13. Desensitized geographic-style coordinate ticks (top labeled, bottom tick-only, left rotated)
    x_ticks = [4.0, 34.5, 65.0, 95.5]
    x_labels = ["0° 00′ 30″ E", "0° 02′ 00″ E", "0° 03′ 30″ E", "0° 05′ 00″ E"]
    y_ticks = [31.0, 62.5, 94.0]
    y_labels = ["0° 04′ 30″ S", "0° 03′ S", "0° 01′ 30″ S"]

    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_labels, fontsize=9.8, color="#111111")
    ax.set_yticks(y_ticks)
    ax.set_yticklabels(y_labels, fontsize=9.8, color="#111111", rotation=90, va="center")
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=True, labelbottom=False,
                   direction="out", length=5.0, width=0.85, pad=4.5, colors="#222222")
    ax.tick_params(axis="y", left=True, labelleft=True, right=False, labelright=False,
                   direction="out", length=5.0, width=0.85, pad=4.5, colors="#222222")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.85)

    # Panel label 'c'
    fig.text(0.050, 0.946, "c", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
