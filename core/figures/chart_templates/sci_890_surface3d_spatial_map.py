# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator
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


def _resolve_colors():
    """Resolve theme-aware colors while keeping exact original palette by default."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_mode = bool(cmap_env or pal_env or custom_env)

    if cmap_env:
        flow_cmap = plt.get_cmap(cmap_env)
    elif pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#2B3A67", "#496A81", "#66999B", "#B3AF8F", "#FFC482"]
        flow_cmap = LinearSegmentedColormap.from_list("nma_flow_pal", pal, N=256)
    else:
        flow_cmap = plt.get_cmap("viridis")

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        arrow_color = pal[0] if len(pal) > 0 else "#FF00DF"
        water_color = pal[1] if len(pal) > 1 else "#0044EE"
        divider_color = "#6E6E6E"
    else:
        arrow_color = "#EE00DE"
        water_color = "#0044F0"
        divider_color = "#7E7E7E"

    return flow_cmap, arrow_color, water_color, divider_color, recolor_mode


def _fbm(X, Y, octaves=6, base_freq=2.5, persistence=0.52, seed=42, ridged=False):
    """Smooth procedural multi-octave value noise (pure numpy)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros_like(X, dtype=np.float64)
    amp = 1.0
    norm = 0.0
    for k in range(octaves):
        freq = base_freq * (2.0 ** k)
        gx = int(np.ceil(freq)) + 3
        gy = int(np.ceil(freq)) + 3
        grid = rng.uniform(-1.0, 1.0, size=(gy, gx))
        px = np.clip((X + 0.05) * freq, 0.0, gx - 1.001)
        py = np.clip((Y + 0.05) * freq, 0.0, gy - 1.001)
        ix = px.astype(np.int32)
        iy = py.astype(np.int32)
        fx = px - ix
        fy = py - iy
        sx = fx * fx * (3.0 - 2.0 * fx)
        sy = fy * fy * (3.0 - 2.0 * fy)
        v00 = grid[iy, ix]
        v10 = grid[iy, ix + 1]
        v01 = grid[iy + 1, ix]
        v11 = grid[iy + 1, ix + 1]
        val = (v00 * (1 - sx) + v10 * sx) * (1 - sy) + (v01 * (1 - sx) + v11 * sx) * sy
        if ridged:
            val = 1.0 - np.abs(val)
            val = val * val
        acc += val * amp
        norm += amp
        amp *= persistence
    return acc / norm


def _build_basin_mask(U, V):
    """Build organic catchment polygon matching the reference watershed & eastern tail."""
    pts = np.array([
        [0.025, 0.240],
        [0.018, 0.135],
        [0.052, 0.068],
        [0.120, 0.032],
        [0.205, 0.048],
        [0.268, 0.088],
        [0.325, 0.095],
        [0.375, 0.062],
        [0.425, 0.060],
        [0.482, 0.088],
        [0.542, 0.135],
        [0.592, 0.215],
        [0.638, 0.320],
        [0.658, 0.435],
        [0.680, 0.525],
        [0.722, 0.595],
        [0.775, 0.648],
        [0.835, 0.688],
        [0.888, 0.712],
        [0.882, 0.732],
        [0.818, 0.746],
        [0.745, 0.754],
        [0.682, 0.774],
        [0.625, 0.815],
        [0.568, 0.855],
        [0.502, 0.885],
        [0.425, 0.918],
        [0.352, 0.948],
        [0.285, 0.968],
        [0.238, 0.912],
        [0.192, 0.805],
        [0.152, 0.675],
        [0.112, 0.525],
        [0.070, 0.382],
    ], dtype=np.float64)

    from matplotlib.path import Path as MplPath
    path = MplPath(pts)
    coords = np.column_stack([U.ravel(), V.ravel()])
    mask = path.contains_points(coords).reshape(U.shape)

    mask_f = gaussian_filter(mask.astype(np.float64), sigma=1.6)
    edge_noise = _fbm(U, V, octaves=4, base_freq=7.5, seed=101)
    organic = (mask_f + 0.16 * edge_noise) > 0.49
    tail_guard = (U > 0.70) & (U < 0.888) & (np.abs(V - (0.615 + 0.14 * (U - 0.68) / 0.20)) < (0.048 * (1.0 - 0.68 * (U - 0.68) / 0.22)))
    organic = organic | tail_guard
    organic &= (U > 0.015) & (U < 0.90) & (V > 0.025) & (V < 0.98)
    return organic, mask_f


def _build_channel_network():
    """Return list of major dendritic channel polylines inside the basin and plain."""
    def _curve(ctrl, n=120):
        ctrl = np.asarray(ctrl, dtype=np.float64)
        t_c = np.linspace(0.0, 1.0, len(ctrl))
        t = np.linspace(0.0, 1.0, n)
        xs = PchipInterpolator(t_c, ctrl[:, 0])(t)
        ys = PchipInterpolator(t_c, ctrl[:, 1])(t)
        return np.column_stack([xs, ys])

    basin_channels = [
        # Main axial river draining west-to-east tail
        _curve([[0.10, 0.14], [0.22, 0.20], [0.35, 0.30], [0.47, 0.43], [0.57, 0.58], [0.69, 0.67], [0.80, 0.71], [0.88, 0.715]]),
        # Major northern-central sweeping valley (carries long teal-yellow lines!)
        _curve([[0.285, 0.94], [0.315, 0.79], [0.365, 0.62], [0.410, 0.46], [0.435, 0.30], [0.415, 0.17], [0.388, 0.105]]),
        # Secondary central-north valley curving right
        _curve([[0.36, 0.89], [0.41, 0.74], [0.46, 0.59], [0.51, 0.49], [0.56, 0.44]]),
        # Eastern basin tributary
        _curve([[0.48, 0.84], [0.52, 0.71], [0.55, 0.60], [0.59, 0.54]]),
        _curve([[0.58, 0.78], [0.61, 0.69], [0.65, 0.65]]),
        # Southern loop valley
        _curve([[0.18, 0.46], [0.25, 0.34], [0.32, 0.21], [0.385, 0.11]]),
        _curve([[0.09, 0.28], [0.16, 0.22], [0.24, 0.14], [0.31, 0.12]]),
        _curve([[0.48, 0.22], [0.53, 0.31], [0.57, 0.44], [0.61, 0.52]]),
        _curve([[0.42, 0.16], [0.47, 0.26], [0.49, 0.40], [0.48, 0.50]]),
        # Western mountain tributaries
        _curve([[0.14, 0.58], [0.21, 0.47], [0.28, 0.38], [0.35, 0.30]]),
        _curve([[0.21, 0.80], [0.25, 0.67], [0.29, 0.55], [0.35, 0.44]]),
    ]

    # Subtle grey dendritic river network across the eastern/southern plain
    rng = np.random.default_rng(2026)
    plain_channels = []
    # Main branching streams running SE across lower-right plain
    starts = [
        (0.45, 0.12, 0.51, 0.01),
        (0.51, 0.15, 0.60, 0.01),
        (0.58, 0.21, 0.69, 0.01),
        (0.64, 0.30, 0.78, 0.01),
        (0.68, 0.44, 0.86, 0.02),
        (0.73, 0.55, 0.93, 0.05),
        (0.78, 0.61, 0.98, 0.18),
        (0.84, 0.65, 0.99, 0.36),
        (0.89, 0.69, 0.99, 0.52),
        (0.74, 0.76, 0.97, 0.84),
        (0.68, 0.79, 0.91, 0.96),
        (0.80, 0.76, 0.98, 0.71),
        (0.59, 0.85, 0.78, 0.98),
        (0.50, 0.88, 0.66, 0.99),
        (0.39, 0.93, 0.50, 0.99),
        (0.64, 0.27, 0.69, 0.09),
        (0.71, 0.41, 0.80, 0.13),
        (0.76, 0.51, 0.88, 0.21),
        (0.82, 0.56, 0.95, 0.30),
        (0.87, 0.63, 0.98, 0.42),
    ]
    for x0, y0, x1, y1 in starts:
        n = 48
        t = np.linspace(0.0, 1.0, n)
        dx, dy = x1 - x0, y1 - y0
        perp_x, perp_y = -dy, dx
        plen = np.hypot(perp_x, perp_y) + 1e-8
        perp_x /= plen
        perp_y /= plen
        wiggle = (
            rng.uniform(-0.014, 0.014) * np.sin(2 * np.pi * t * rng.uniform(1.5, 3.0) + rng.uniform(0, 6))
            + rng.uniform(-0.008, 0.008) * np.sin(2 * np.pi * t * rng.uniform(4.0, 7.0) + rng.uniform(0, 6))
        ) * np.sin(np.pi * t)
        xs = x0 + dx * t + perp_x * wiggle
        ys = y0 + dy * t + perp_y * wiggle
        # Add jagged fine jitter like DEM drainage pixels
        xs += rng.normal(0.0, 0.0018, size=n)
        ys += rng.normal(0.0, 0.0018, size=n)
        plain_channels.append(np.column_stack([xs, ys]))

        # Small tributary twigs
        for _ in range(rng.integers(2, 4)):
            idx = int(rng.integers(8, 36))
            bx, by = xs[idx], ys[idx]
            ang = np.arctan2(dy, dx) + rng.choice([-1, 1]) * rng.uniform(0.45, 0.95)
            blen = rng.uniform(0.045, 0.115)
            bt = np.linspace(0.0, 1.0, 20)
            tx = bx - np.cos(ang) * blen * bt + rng.normal(0.0, 0.0018, size=20)
            ty = by - np.sin(ang) * blen * bt + rng.normal(0.0, 0.0018, size=20)
            plain_channels.append(np.column_stack([tx, ty]))

    return basin_channels, plain_channels


def _project(u, v, z):
    """Perspective projection from normalized terrain coords (u,v,z) to figure coords (x,y)."""
    # Trapezoid mapping tuned precisely to the reference 3D view:
    # Front edge (v=0): u in [0,1] -> x in [0.008, 0.992], y ~ 0.015 (with left slope elevated)
    # Back edge  (v=1): u in [0,1] -> x in [0.145, 0.835], y ~ 0.495
    persp = 0.0 + v
    # Slight non-linear foreshortening for authentic 3D perspective depth
    vp = (v ** 0.92)
    x_left = 0.006 + 0.148 * vp
    x_right = 0.994 - 0.160 * vp
    x = x_left + u * (x_right - x_left)
    # Slight tilt so front-left rim sits slightly higher where the mountain front ends
    y_base = 0.012 + 0.482 * vp
    # Vertical exaggeration diminishes subtly with distance
    z_scale = 0.245 * (1.0 - 0.28 * vp)
    y = y_base + z * z_scale
    return x, y


def _build_terrain(nu=155, nv=120):
    """Construct realistic ridged mountain range + sloped basin + flat eastern plain."""
    u = np.linspace(0.0, 1.0, nu)
    v = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(u, v)

    # Steep jagged western mountains (u < 0.28)
    west_band = np.exp(-((np.maximum(0.0, U - 0.03) / 0.18) ** 2.2))
    # Secondary mountain spur running up to top-center peak (u~0.28, v~0.98)
    north_peak = 0.72 * np.exp(-(((U - 0.265) / 0.115) ** 2 + ((V - 0.97) / 0.22) ** 2))
    # Lower rocky rim along far-west front (u < 0.14, v < 0.5)
    sw_spur = 0.42 * np.exp(-(((U - 0.06) / 0.09) ** 2 + ((V - 0.26) / 0.28) ** 2))
    ridge_noise = _fbm(U, V, octaves=6, base_freq=5.2, persistence=0.55, seed=17, ridged=True)
    fine_noise = _fbm(U, V, octaves=5, base_freq=11.0, persistence=0.50, seed=53, ridged=True)
    macro_noise = _fbm(U, V, octaves=4, base_freq=2.8, persistence=0.50, seed=9)

    Z = (
        0.58 * west_band * (0.30 + 0.92 * ridge_noise + 0.30 * fine_noise)
        + 0.34 * north_peak * (0.35 + 0.85 * ridge_noise)
        + 0.22 * sw_spur * (0.4 + 0.7 * fine_noise)
        + 0.055 * np.exp(-((U / 0.48) ** 1.6)) * (0.5 + 0.5 * V)
        + 0.018 * macro_noise * (1.0 - 0.65 * np.clip((U - 0.5) / 0.5, 0, 1))
    )

    # Subtle dip at the front-left corner skirt to expose clean cliff edge
    front_dip = np.clip((0.28 - U) / 0.12, 0.0, 1.0) * np.clip((0.06 - V) / 0.06, 0.0, 1.0)
    Z -= 0.08 * front_dip

    # Keep far eastern plain almost completely flat with subtle micro relief
    plain_blend = np.clip((U - 0.62) / 0.16, 0.0, 1.0)
    Z = Z * (1.0 - 0.82 * plain_blend) + (0.012 + 0.008 * macro_noise) * (0.82 * plain_blend)

    # Ensure crisp peaks on western edge
    Z = np.clip(Z, -0.02, 0.78)
    # Taper very far left outer edge cleanly downward
    edge_l = np.clip(U / 0.025, 0.0, 1.0)
    Z *= (0.40 + 0.60 * edge_l)

    return U, V, Z


def _generate_flowlines(U, V, Z, basin_mask, basin_channels, seed=77):
    """Generate ~2,600 sinuous topographic flowlines colored by travel length (km)."""
    rng = np.random.default_rng(seed)
    nv, nu = Z.shape

    # Compute smooth hydraulic head field guiding flow toward channels & basin exit
    Z_smooth = gaussian_filter(Z, sigma=2.8)
    dist_chan = np.full_like(Z, 10.0)
    # Fast rasterized channel distance approximation via blurred channel mask
    chan_grid = np.zeros_like(Z)
    for ch in basin_channels:
        iu = np.clip((ch[:, 0] * (nu - 1)).astype(np.int32), 0, nu - 1)
        iv = np.clip((ch[:, 1] * (nv - 1)).astype(np.int32), 0, nv - 1)
        chan_grid[iv, iu] = 1.0
    chan_pull = gaussian_filter(chan_grid, sigma=4.5)
    chan_pull_wide = gaussian_filter(chan_grid, sigma=11.0)
    chan_pull /= (chan_pull.max() + 1e-8)
    chan_pull_wide /= (chan_pull_wide.max() + 1e-8)

    # Build regional potential tilted toward main outlets (south-central & eastern tail)
    out_south = np.exp(-(((U - 0.39) / 0.22) ** 2 + ((V - 0.10) / 0.20) ** 2))
    out_east = np.exp(-(((U - 0.84) / 0.26) ** 2 + ((V - 0.71) / 0.16) ** 2))
    head = (
        0.58 * Z_smooth
        + 0.16 * (1.0 - U) * 0.45
        - 0.095 * chan_pull
        - 0.075 * chan_pull_wide
        - 0.085 * out_south
        - 0.060 * out_east
    )
    head = gaussian_filter(head, sigma=1.1)

    dH_dv, dH_du = np.gradient(head, 1.0 / (nv - 1), 1.0 / (nu - 1))
    # Smooth gradient slightly for graceful laminar groundwater streamlines
    gx = gaussian_filter(-dH_du, sigma=1.2)
    gy = gaussian_filter(-dH_dv, sigma=1.2)
    gmag = np.hypot(gx, gy) + 1e-6
    gx /= gmag
    gy /= gmag

    def _sample_field(field, px, py):
        fu = np.clip(px * (nu - 1), 0.0, nu - 1.001)
        fv = np.clip(py * (nv - 1), 0.0, nv - 1.001)
        iu = int(fu)
        iv = int(fv)
        tx = fu - iu
        ty = fv - iv
        return (
            field[iv, iu] * (1 - tx) * (1 - ty)
            + field[iv, iu + 1] * tx * (1 - ty)
            + field[iv + 1, iu] * (1 - tx) * ty
            + field[iv + 1, iu + 1] * tx * ty
        )

    def _trace(u0, v0, max_steps, ds, curl_amp=0.0, bias=(0.0, 0.0), stop_at_chan=True):
        pts = [(u0, v0)]
        px, py = u0, v0
        prev_dx, prev_dy = 0.0, 0.0
        phase = rng.uniform(0.0, 2 * np.pi)
        freq = rng.uniform(0.14, 0.32)
        for s in range(max_steps):
            vx = _sample_field(gx, px, py) + bias[0]
            vy = _sample_field(gy, px, py) + bias[1]
            # Subtle sinuous curvature
            if curl_amp > 0.0:
                w = curl_amp * np.sin(s * freq + phase)
                vx, vy = vx - w * vy, vy + w * vx
            # Momentum smoothing
            if s > 0:
                vx = 0.72 * vx + 0.28 * prev_dx
                vy = 0.72 * vy + 0.28 * prev_dy
            nrm = np.hypot(vx, vy)
            if nrm < 1e-4:
                break
            vx /= nrm
            vy /= nrm
            prev_dx, prev_dy = vx, vy
            nx = px + vx * ds
            ny = py + vy * ds
            if nx < 0.035 or nx > 0.892 or ny < 0.055 or ny > 0.962:
                break
            iu = int(np.clip(nx * (nu - 1), 0, nu - 1))
            iv = int(np.clip(ny * (nv - 1), 0, nv - 1))
            if not basin_mask[iv, iu]:
                break
            pts.append((nx, ny))
            px, py = nx, ny
            if stop_at_chan and s > 8 and chan_grid[iv, iu] > 0.5 and rng.random() < 0.16:
                break
        return np.asarray(pts, dtype=np.float64)

    lines_uv = []
    lengths_km = []
    widths = []

    def _add_path(arr, km_override=None, lw=0.62):
        if len(arr) < 4:
            return
        diffs = np.diff(arr, axis=0)
        arc = float(np.sum(np.hypot(diffs[:, 0], diffs[:, 1])))
        if arc < 0.012:
            return
        km = km_override if km_override is not None else np.clip(arc * 165.0, 4.0, 134.0)
        lines_uv.append(arr)
        lengths_km.append(km)
        widths.append(lw)

    # 1) Dense local & intermediate streamlines filling the entire basin (mostly deep purple!)
    valid_idx = np.argwhere(basin_mask)
    chosen = valid_idx[rng.choice(len(valid_idx), size=min(2800, len(valid_idx)), replace=False)]
    for iv, iu in chosen:
        u0 = iu / (nu - 1) + rng.uniform(-0.004, 0.004)
        v0 = iv / (nv - 1) + rng.uniform(-0.004, 0.004)
        if u0 > 0.64 and rng.random() < 0.70:
            continue
        is_west_slope = (u0 < 0.29) and (v0 > 0.14)
        if is_west_slope:
            max_st = int(rng.integers(20, 56))
            bias = (0.36, -0.26)
            curl = rng.uniform(0.08, 0.22)
            km_scale = rng.uniform(75.0, 140.0)
        else:
            max_st = int(rng.integers(12, 38))
            bias = (rng.uniform(-0.10, 0.16), rng.uniform(-0.16, 0.10))
            curl = rng.uniform(0.10, 0.34)
            km_scale = rng.uniform(55.0, 115.0)
        arr = _trace(u0, v0, max_steps=max_st, ds=0.0052, curl_amp=curl, bias=bias)
        if len(arr) >= 4:
            diffs = np.diff(arr, axis=0)
            arc = float(np.sum(np.hypot(diffs[:, 0], diffs[:, 1])))
            km = np.clip(arc * km_scale + rng.uniform(0, 6), 4.0, 92.0)
            # Reference palette ratio: ~72% deep purple/indigo, ~22% blue-teal, ~6% emerald/yellow
            if is_west_slope:
                if rng.random() < 0.62:
                    km = rng.uniform(6.0, 32.0)
                else:
                    km = rng.uniform(32.0, 68.0)
            elif u0 > 0.38:
                km = rng.uniform(4.0, 28.0) if rng.random() < 0.84 else rng.uniform(28.0, 58.0)
            else:
                km = rng.uniform(5.0, 30.0) if rng.random() < 0.72 else rng.uniform(30.0, 62.0)
            _add_path(arr, km_override=km, lw=rng.uniform(0.42, 0.72))

    # 2) Coherent sweeping bundles from western flank pouring SE (mostly indigo/purple with teal accents)
    for _ in range(360):
        u0 = rng.uniform(0.05, 0.25)
        v0 = rng.uniform(0.16, 0.86)
        if u0 > 0.19 and v0 > 0.78:
            continue
        arr = _trace(
            u0, v0, max_steps=int(rng.integers(26, 58)), ds=0.0050,
            curl_amp=rng.uniform(0.06, 0.16), bias=(0.42, -0.34), stop_at_chan=False
        )
        if len(arr) >= 6:
            km = rng.choice([rng.uniform(8.0, 28.0), rng.uniform(28.0, 54.0), rng.uniform(54.0, 78.0)], p=[0.54, 0.34, 0.12])
            _add_path(arr, km_override=km, lw=rng.uniform(0.48, 0.80))

    # 3) Organic sinuous northern-peak valley flow (teal -> emerald -> yellow accent near peak ONLY)
    for k in range(34):
        frac = (k / 33.0) - 0.5
        t = np.linspace(0.0, 1.0, 68)
        u0 = 0.285 + frac * 0.055
        v0 = 0.942 - abs(frac) * 0.032 + rng.uniform(-0.01, 0.01)
        u_mid = 0.355 + frac * 0.095
        v_mid = 0.73 + rng.uniform(-0.025, 0.025)
        u_end = 0.435 + frac * 0.130
        v_end = 0.50 + rng.uniform(-0.03, 0.03)
        uu = (1 - t) ** 2 * u0 + 2 * (1 - t) * t * u_mid + t ** 2 * u_end + 0.009 * np.sin(3.2 * np.pi * t + k * 0.5)
        vv = (1 - t) ** 2 * v0 + 2 * (1 - t) * t * v_mid + t ** 2 * v_end
        arr = np.column_stack([uu, vv])
        dist_core = abs(frac) * 2.0
        km = np.clip(98.0 - 44.0 * dist_core + rng.uniform(-10, 14), 38.0, 118.0)
        # Small yellow-green highlight tucked right near the northern peak core
        if dist_core < 0.28 and rng.random() < 0.65:
            sub = arr[:int(rng.integers(14, 28))]
            _add_path(sub, km_override=rng.uniform(112.0, 134.0), lw=rng.uniform(0.60, 0.85))
        _add_path(arr, km_override=km, lw=rng.uniform(0.55, 0.82))

    #    Organic sinuous southern-central valley converging toward bottom outlet (teal/green with bright tip at outlet)
    for k in range(36):
        frac = (k / 35.0) - 0.5
        t = np.linspace(0.0, 1.0, 72)
        u_end = 0.398 + frac * 0.042
        v_end = 0.072 + abs(frac) * 0.022
        u_mid = 0.432 + frac * 0.088
        v_mid = 0.29 + frac * 0.03
        u_top = 0.468 + frac * 0.115
        v_top = 0.52 + rng.uniform(-0.04, 0.04)
        uu = (1 - t) ** 2 * u_end + 2 * (1 - t) * t * u_mid + t ** 2 * u_top + 0.011 * np.sin(3.5 * np.pi * t + k * 0.4)
        vv = (1 - t) ** 2 * v_end + 2 * (1 - t) * t * v_mid + t ** 2 * v_top
        arr = np.column_stack([uu, vv])
        iu = np.clip((arr[:, 0] * (nu - 1)).astype(np.int32), 0, nu - 1)
        iv = np.clip((arr[:, 1] * (nv - 1)).astype(np.int32), 0, nv - 1)
        arr = arr[basin_mask[iv, iu]]
        dist_core = abs(frac) * 2.0
        km = np.clip(92.0 - 44.0 * dist_core + rng.uniform(-10, 12), 34.0, 114.0)
        if len(arr) > 16 and dist_core < 0.32 and rng.random() < 0.65:
            _add_path(arr[:int(rng.integers(10, 22))], km_override=rng.uniform(114.0, 134.0), lw=rng.uniform(0.62, 0.88))
        _add_path(arr, km_override=km, lw=rng.uniform(0.54, 0.80))

    #    Extra delicate curving purple/indigo filaments across mid-basin
    for _ in range(340):
        u0 = rng.uniform(0.24, 0.64)
        v0 = rng.uniform(0.14, 0.86)
        iu = int(np.clip(u0 * (nu - 1), 0, nu - 1))
        iv = int(np.clip(v0 * (nv - 1), 0, nv - 1))
        if not basin_mask[iv, iu]:
            continue
        arr = _trace(
            u0, v0, max_steps=int(rng.integers(24, 58)), ds=0.0052,
            curl_amp=rng.uniform(0.08, 0.24), bias=(0.06, -0.22), stop_at_chan=False
        )
        if len(arr) >= 6:
            km = rng.choice([rng.uniform(6, 26), rng.uniform(26, 48), rng.uniform(48, 74)], p=[0.74, 0.19, 0.07])
            _add_path(arr, km_override=km, lw=rng.uniform(0.42, 0.70))

    # 4) Main trunk lines in the eastern narrow tail (deep purple, matching reference)
    for ch_idx in [0, 3, 4]:
        ch = basin_channels[ch_idx]
        if ch_idx == 0:
            sub = ch[ch[:, 0] > 0.50]
            for off in np.linspace(-0.014, 0.014, 11):
                arr = sub.copy()
                taper = np.clip((0.88 - arr[:, 0]) / 0.30, 0.15, 1.0)
                arr[:, 1] += off * taper + rng.normal(0.0, 0.0012, size=len(arr))
                _add_path(arr, km_override=rng.uniform(8.0, 30.0), lw=0.65)
        else:
            for off in np.linspace(-0.012, 0.012, 6):
                arr = ch.copy()
                arr[:, 0] += off
                _add_path(arr, km_override=rng.uniform(8.0, 26.0), lw=0.58)

    # 5) Subtle tiny local twigs along eastern edge of tail
    for _ in range(95):
        u0 = rng.uniform(0.62, 0.82)
        v0 = 0.60 + 0.14 * (u0 - 0.62) / 0.22 + rng.uniform(-0.045, 0.045)
        iu = int(np.clip(u0 * (nu - 1), 0, nu - 1))
        iv = int(np.clip(v0 * (nv - 1), 0, nv - 1))
        if not basin_mask[iv, iu]:
            continue
        arr = _trace(u0, v0, max_steps=int(rng.integers(10, 22)), ds=0.0045, curl_amp=0.14, bias=(0.35, 0.12))
        _add_path(arr, km_override=rng.uniform(6.0, 24.0), lw=0.50)

    return lines_uv, np.asarray(lengths_km, dtype=np.float64), np.asarray(widths, dtype=np.float64)


def _render_3d_basin(ax, flow_cmap):
    """Render hillshaded 3D perspective terrain mesh + plain rivers + colored flowlines."""
    U, V, Z = _build_terrain(nu=185, nv=140)
    basin_mask, _ = _build_basin_mask(U, V)
    basin_channels, plain_channels = _build_channel_network()

    # Analytical hillshading (light coming from east-upper-right so west-facing slopes are dark)
    dz_dv, dz_du = np.gradient(Z, 1.0 / (Z.shape[0] - 1), 1.0 / (Z.shape[1] - 1))
    nx = -dz_du * 1.45
    ny = -dz_dv * 1.15
    nz = np.ones_like(Z)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen

    sun = np.array([0.62, -0.35, 0.70], dtype=np.float64)
    sun /= np.linalg.norm(sun)
    shade = np.clip(nx * sun[0] + ny * sun[1] + nz * sun[2], 0.0, 1.0)
    # Enhance mountain rock contrast strongly on western steep flanks
    slope = np.clip(np.hypot(dz_du, dz_dv) * 0.42, 0.0, 1.0)

    # Project all grid vertices
    Xp, Yp = _project(U, V, Z)

    # Build quad faces back-to-front (v from high to low)
    nv, nu = Z.shape
    verts = []
    colors = []

    # Precompute subtle grey pixel grid on plain for realistic DEM texture
    for j in range(nv - 2, -1, -1):
        for i in range(nu - 1):
            quad = (
                (Xp[j, i], Yp[j, i]),
                (Xp[j, i + 1], Yp[j, i + 1]),
                (Xp[j + 1, i + 1], Yp[j + 1, i + 1]),
                (Xp[j + 1, i], Yp[j + 1, i]),
            )
            verts.append(quad)
            sh = 0.25 * (shade[j, i] + shade[j, i + 1] + shade[j + 1, i] + shade[j + 1, i + 1])
            sl = 0.25 * (slope[j, i] + slope[j, i + 1] + slope[j + 1, i] + slope[j + 1, i + 1])
            in_b = basin_mask[j, i]
            if in_b:
                # Bright crisp white basin floor with ultra-subtle terrain whisper
                val = np.clip(0.955 + 0.045 * (sh - 0.55) - 0.025 * sl, 0.90, 0.995)
                colors.append((val, val, min(1.0, val + 0.003), 1.0))
            else:
                # Neutral light-mid grey plain with dramatic dark charcoal mountain facets
                if U[j, i] < 0.28:
                    val = np.clip(0.32 + 0.60 * sh - 0.14 * sl, 0.18, 0.88)
                else:
                    val = np.clip(0.68 + 0.16 * (sh - 0.60) - 0.06 * sl, 0.58, 0.82)
                colors.append((val, val, val, 1.0))

    poly = PolyCollection(verts, facecolors=colors, edgecolors="none", antialiaseds=False, zorder=2)
    ax.add_collection(poly)

    # Subtle grey river network channels incised on the non-basin grey plain & western valleys
    plain_segs = []
    plain_lws = []
    for ch in plain_channels:
        iu = np.clip((ch[:, 0] * (nu - 1)).astype(np.int32), 0, nu - 1)
        iv = np.clip((ch[:, 1] * (nv - 1)).astype(np.int32), 0, nv - 1)
        zz = Z[iv, iu] + 0.0025
        px, py = _project(ch[:, 0], ch[:, 1], zz)
        # Keep segments outside basin mask
        pts = np.column_stack([px, py])
        outside = ~basin_mask[iv, iu]
        # Split into contiguous outside runs
        start = None
        for idx, flag in enumerate(outside):
            if flag and start is None:
                start = idx
            elif (not flag or idx == len(outside) - 1) and start is not None:
                end = idx + 1 if flag else idx
                if end - start >= 3:
                    plain_segs.append(pts[start:end])
                    plain_lws.append(0.95)
                start = None

    # Also add subtle rocky crease lines on far-left grey mountain peaks
    rng_m = np.random.default_rng(19)
    for _ in range(18):
        u0 = rng_m.uniform(0.03, 0.16)
        v0 = rng_m.uniform(0.28, 0.92)
        t = np.linspace(0, 1, 22)
        uu = np.clip(u0 + rng_m.uniform(-0.04, 0.05) * t + 0.005 * np.sin(8 * t), 0.01, 0.20)
        vv = np.clip(v0 - rng_m.uniform(0.08, 0.24) * t, 0.04, 0.96)
        iu = np.clip((uu * (nu - 1)).astype(np.int32), 0, nu - 1)
        iv = np.clip((vv * (nv - 1)).astype(np.int32), 0, nv - 1)
        px, py = _project(uu, vv, Z[iv, iu] + 0.002)
        plain_segs.append(np.column_stack([px, py]))
        plain_lws.append(0.75)

    lc_plain = LineCollection(plain_segs, colors="#7F7F7F", linewidths=plain_lws, alpha=0.78, zorder=3)
    ax.add_collection(lc_plain)

    # Generate & render dense groundwater flowlines on the 3D basin
    lines_uv, lengths_km, widths = _generate_flowlines(U, V, Z, basin_mask, basin_channels)
    norm = Normalize(vmin=3.0, vmax=135.0)

    # Sort ascending by length so short purple densely carpets the base &
    # iconic teal/green/yellow regional ribbons shine cleanly on top
    order = np.argsort(lengths_km)
    flow_segs = []
    flow_colors = []
    flow_lws = []
    for idx in order:
        arr = lines_uv[idx]
        iu = np.clip((arr[:, 0] * (nu - 1)).astype(np.int32), 0, nu - 1)
        iv = np.clip((arr[:, 1] * (nv - 1)).astype(np.int32), 0, nv - 1)
        zz = Z[iv, iu] + 0.004
        px, py = _project(arr[:, 0], arr[:, 1], zz)
        flow_segs.append(np.column_stack([px, py]))
        c = list(flow_cmap(norm(lengths_km[idx])))
        c[3] = 0.90
        flow_colors.append(tuple(c))
        flow_lws.append(widths[idx])

    lc_flow = LineCollection(flow_segs, colors=flow_colors, linewidths=flow_lws, capstyle="round", joinstyle="round", zorder=4)
    ax.add_collection(lc_flow)

    # Subtle front slab bevel skirt (clean bottom-left/bottom edge grounding)
    skirt_u = np.linspace(0.0, 1.0, nu)
    sx, sy_top = _project(skirt_u, np.zeros_like(skirt_u), Z[0, :])
    sy_bot = np.full_like(sy_top, 0.008)
    # Build subtle light-grey skirt under left mountain front where Z > 0.02
    left_mask = (skirt_u < 0.30) & (sy_top > sy_bot + 0.008)
    if np.any(left_mask):
        idx_l = np.where(left_mask)[0]
        pts_sk = np.vstack([
            np.column_stack([sx[idx_l], sy_top[idx_l]]),
            np.column_stack([sx[idx_l[::-1]], sy_bot[idx_l[::-1]]]),
        ])
        ax.add_patch(Polygon(pts_sk, closed=True, facecolor="#C4C4C4", edgecolor="none", zorder=1.8))

    return norm


def _draw_top_schematic(ax, arrow_color, water_color, divider_color):
    """Draw the conceptual cross-section above the 3D terrain."""
    # Vertical dashed zone dividers
    ax.plot([0.296, 0.296], [0.558, 0.985], linestyle=(0, (3.2, 2.2)), color=divider_color, linewidth=2.2, zorder=1)
    ax.plot([0.542, 0.542], [0.525, 0.985], linestyle=(0, (3.2, 2.2)), color=divider_color, linewidth=2.2, zorder=1)

    # Zone headers (two lines matching reference rhythm)
    hdr_kw = dict(fontsize=14.5, fontweight="normal", color="#111111", ha="center", va="center", linespacing=1.18, zorder=6)
    ax.text(0.145, 0.956, "地下水\n输出区", **hdr_kw)
    ax.text(0.419, 0.956, "输出与\n输入区", **hdr_kw)
    ax.text(0.735, 0.956, "地下水\n输入区", **hdr_kw)

    # Topographic surface (solid black curve)
    topo_ctrl = np.array([
        [0.048, 0.858],
        [0.082, 0.896],
        [0.114, 0.910],
        [0.165, 0.880],
        [0.228, 0.822],
        [0.296, 0.785],
        [0.355, 0.818],
        [0.421, 0.845],
        [0.482, 0.795],
        [0.542, 0.742],
        [0.605, 0.768],
        [0.664, 0.783],
        [0.735, 0.742],
        [0.818, 0.677],
        [0.878, 0.708],
        [0.930, 0.735],
    ])
    x_topo = np.linspace(topo_ctrl[0, 0], topo_ctrl[-1, 0], 420)
    y_topo = PchipInterpolator(topo_ctrl[:, 0], topo_ctrl[:, 1])(x_topo)
    ax.plot(x_topo, y_topo, color="#000000", linewidth=2.6, solid_capstyle="round", zorder=4)

    # Water table (dashed blue curve)
    wt_ctrl = np.array([
        [0.092, 0.872],
        [0.132, 0.872],
        [0.188, 0.858],
        [0.248, 0.818],
        [0.296, 0.796],
        [0.355, 0.806],
        [0.421, 0.804],
        [0.482, 0.784],
        [0.542, 0.754],
        [0.605, 0.763],
        [0.658, 0.765],
        [0.728, 0.736],
        [0.818, 0.692],
        [0.882, 0.708],
        [0.930, 0.716],
    ])
    x_wt = np.linspace(wt_ctrl[0, 0], wt_ctrl[-1, 0], 420)
    y_wt = PchipInterpolator(wt_ctrl[:, 0], wt_ctrl[:, 1])(x_wt)
    ax.plot(x_wt, y_wt, color=water_color, linewidth=2.2, linestyle=(0, (3.2, 1.8)), zorder=3.5)

    # Classic blue inverted triangle water-table symbol ▽ on the left slope
    wx = 0.160
    wy = float(PchipInterpolator(wt_ctrl[:, 0], wt_ctrl[:, 1])(wx))
    tri = Polygon(
        [(wx, wy), (wx - 0.0085, wy + 0.0145), (wx + 0.0085, wy + 0.0145)],
        closed=True, facecolor="none", edgecolor=water_color, linewidth=1.8, zorder=5
    )
    ax.add_patch(tri)

    # Curved magenta flow-path arrows (Local x2, Intermediate, Regional)
    def _curved_arrow(p0, p_ctrl, p1):
        t = np.linspace(0.0, 1.0, 120)
        xs = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p_ctrl[0] + t ** 2 * p1[0]
        ys = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p_ctrl[1] + t ** 2 * p1[1]
        ax.plot(xs[:-3], ys[:-3], color=arrow_color, linewidth=2.25, solid_capstyle="round", zorder=5)
        head = FancyArrowPatch(
            (xs[-7], ys[-7]), (xs[-1], ys[-1]),
            arrowstyle="-|>,head_length=5.8,head_width=3.2",
            color=arrow_color, linewidth=0.0, mutation_scale=1.25, zorder=5.2
        )
        ax.add_patch(head)

    # Local arrow 1 (left slope -> trough 1)
    _curved_arrow((0.140, 0.865), (0.172, 0.720), (0.285, 0.783))
    # Intermediate arrow (left -> trough 2)
    _curved_arrow((0.123, 0.866), (0.195, 0.618), (0.531, 0.740))
    # Local arrow 2 (right hill -> trough 3 slope)
    _curved_arrow((0.630, 0.764), (0.648, 0.635), (0.757, 0.706))
    # Regional arrow (far left -> trough 3 bottom)
    _curved_arrow((0.102, 0.858), (0.270, 0.430), (0.812, 0.665))

    # Flow labels placed cleanly with generous clearance directly under each curve
    ax.text(0.242, 0.742, "局部流", fontsize=11.5, color="#111111", rotation=-14, ha="center", va="center", zorder=6)
    ax.text(0.398, 0.668, "中间流", fontsize=11.5, color="#111111", rotation=-6, ha="center", va="center", zorder=6)
    ax.text(0.415, 0.562, "区域流", fontsize=11.8, color="#111111", ha="center", va="center", zorder=6)


def _draw_colorbar(ax, flow_cmap, norm):
    """Draw vertical colorbar embedded cleanly over the lower-right grey plain."""
    x0, x1 = 0.782, 0.800
    y0, y1 = 0.042, 0.286
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    # Match norm range (3..135)
    ax.imshow(
        grad, aspect="auto", origin="lower", cmap=flow_cmap, vmin=0.0, vmax=1.0,
        extent=(x0, x1, y0, y1), zorder=8, interpolation="bicubic"
    )
    # Crisp thin border? Reference colorbar is borderless on the grey plain
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor="#FFFFFF", linewidth=0.35, alpha=0.55, zorder=8.2))

    for val in (10, 50, 100):
        fy = y0 + norm(val) * (y1 - y0)
        ax.plot([x0 - 0.0045, x0], [fy, fy], color="#FFFFFF", linewidth=1.2, zorder=8.5)
        ax.text(x0 - 0.009, fy, str(val), color="#FFFFFF", fontsize=11.8, ha="right", va="center", zorder=8.5)

    ax.text(
        x1 + 0.019, 0.5 * (y0 + y1), "运移距离 (km)",
        color="#FFFFFF", fontsize=12.6, rotation=-90, ha="center", va="center", zorder=8.5
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    flow_cmap, arrow_color, water_color, divider_color, _ = _resolve_colors()

    # Exact aspect ratio of reference (1058 x 802 => AR = 1.3192)
    fig = plt.figure(figsize=(8.80, 6.67), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    # Lock full canvas bounding box during tight save to preserve AR=1.319
    ax.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", zorder=0)

    norm = _render_3d_basin(ax, flow_cmap)
    _draw_top_schematic(ax, arrow_color, water_color, divider_color)
    _draw_colorbar(ax, flow_cmap, norm)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
