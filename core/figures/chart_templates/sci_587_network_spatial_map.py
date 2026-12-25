# -*- coding: utf-8 -*-
"""High-density dual-domain manifold embedding map (d00587)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.colors import hex2color, rgb_to_hsv, hsv_to_rgb
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.interpolate import splprep, splev
from scipy.ndimage import distance_transform_edt, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color system (exact reference palette by default, full hook recoloring)
# ---------------------------------------------------------------------------
DEFAULT_COLORS = {
    # Red family (甲簇)
    "A1": "#9E181B",
    "A2": "#CA2325",
    "A3": "#E83E2E",
    "A4": "#EC6B50",
    # Orange / peach family (丙簇 & 乙簇)
    "C1": "#F28C42",
    "C2": "#F5AE6F",
    "C3": "#F6CFA3",
    "B1": "#D84A24",
    "B2": "#EC6925",
    # Magenta / pink family (丁簇)
    "D1": "#AA1B7E",
    "D2": "#D83790",
    "D3": "#ED6A9E",
    # Green family (控A/B/C)
    "GA1": "#148E46",
    "GA2": "#118942",
    "GB": "#01582F",
    "GC1": "#76C276",
    "GC2": "#A2D39B",
    # Gold / amber family (界簇)
    "E1": "#C89622",
    "E2": "#F9BB24",
    "E3": "#E8B932",
    # Purple / lavender family (稳簇)
    "W1": "#6A519F",
    "W2": "#7F7CB8",
    "W3": "#9F99C7",
    "W4": "#BDBEDC",
    # Indigo family (巡检簇)
    "M": "#4E56A3",
    # Blue family (辅簇)
    "F1": "#2471B3",
    "F2": "#4192C5",
    "F3": "#6BADD5",
    "F4": "#9EC9DF",
    # Teal family (潜簇)
    "Q1": "#02779C",
    "Q2": "#1A84A8",
}

FAMILY_ORDER = [
    ("A", ["A1", "A3", "A2", "A4"]),
    ("C", ["C1", "C2", "C3"]),
    ("B", ["B1", "B2"]),
    ("D", ["D1", "D2", "D3"]),
    ("G", ["GB", "GA2", "GA1", "GC1", "GC2"]),
    ("E", ["E1", "E3", "E2"]),
    ("W", ["W1", "W2", "W3", "W4"]),
    ("M", ["M"]),
    ("F", ["F1", "F2", "F3", "F4"]),
    ("Q", ["Q1", "Q2"]),
]


def _shade_hex(base_hex, factor):
    """factor < 0 darkens toward rich shadow; factor > 0 tints toward white."""
    rgb = np.array(hex2color(base_hex), dtype=float)
    if factor >= 0:
        out = rgb * (1.0 - factor) + np.ones(3) * factor
    else:
        hsv = rgb_to_hsv(rgb.reshape(1, 1, 3))[0, 0]
        hsv[1] = min(1.0, hsv[1] * (1.0 - 0.15 * factor))
        hsv[2] = max(0.08, hsv[2] * (1.0 + factor))
        out = hsv_to_rgb(hsv.reshape(1, 1, 3))[0, 0]
    out = np.clip(out, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(out[0] * 255), int(out[1] * 255), int(out[2] * 255))


def resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not has_pal and not cmap_name:
        return dict(DEFAULT_COLORS)

    colors = {}
    if has_pal:
        raw_pal = get_palette("auto")
        if len(raw_pal) == 0:
            return dict(DEFAULT_COLORS)
        bases = [raw_pal[i % len(raw_pal)] for i in range(len(FAMILY_ORDER))]
    else:
        cmap = plt.get_cmap(cmap_name)
        stops = np.linspace(0.06, 0.94, len(FAMILY_ORDER))
        bases = [
            "#{:02X}{:02X}{:02X}".format(int(c[0] * 255), int(c[1] * 255), int(c[2] * 255))
            for c in cmap(stops)
        ]

    for (_, keys), base in zip(FAMILY_ORDER, bases):
        n = len(keys)
        if n == 1:
            colors[keys[0]] = base
        else:
            shades = np.linspace(-0.22, 0.42, n)
            for k, sh in zip(keys, shades):
                colors[k] = _shade_hex(base, float(sh))
    return colors


# ---------------------------------------------------------------------------
# Pure numpy + scipy manifold geometry synthesis
# ---------------------------------------------------------------------------
def _smooth_closed(pts, n_eval=240):
    pts = np.asarray(pts, dtype=float)
    x = np.r_[pts[:, 0], pts[0, 0]]
    y = np.r_[pts[:, 1], pts[0, 1]]
    tck, _ = splprep([x, y], s=0.0, per=True, k=min(3, len(pts) - 1))
    u = np.linspace(0.0, 1.0, n_eval, endpoint=False)
    xs, ys = splev(u, tck)
    return np.column_stack([xs, ys])


def _fbm_field(gx, gy, rng, n_waves=7, base_freq=18.0):
    field = np.zeros_like(gx, dtype=float)
    amp = 1.0
    freq = base_freq
    for _ in range(3):
        sub = np.zeros_like(gx, dtype=float)
        for _w in range(n_waves):
            ang = rng.uniform(0.0, 2.0 * np.pi)
            phase = rng.uniform(0.0, 2.0 * np.pi)
            sub += np.sin(freq * (np.cos(ang) * gx + np.sin(ang) * gy) + phase)
        field += amp * sub / np.sqrt(n_waves)
        freq *= 2.05
        amp *= 0.55
    field = (field - field.min()) / (field.max() - field.min() + 1e-12)
    return field


def sample_manifold(
    poly_pts,
    n_pts,
    rng,
    grid_res=150,
    rim_boost=0.45,
    interior_gamma=0.62,
    ridge_amp=0.42,
    ridge_angle=0.7,
    ridge_freq=42.0,
    edge_feather=0.008,
    halo_frac=0.06,
    halo_sigma=0.015,
    bias_dir=None,
    bias_strength=0.0,
    hole=None,
):
    """Sample high-density organic UMAP-like cloud inside a spline-smoothed polygon."""
    curve = _smooth_closed(poly_pts, 260)
    xmin, ymin = curve.min(axis=0)
    xmax, ymax = curve.max(axis=0)
    pad = max(xmax - xmin, ymax - ymin) * 0.14 + 0.008
    x0, x1 = xmin - pad, xmax + pad
    y0, y1 = ymin - pad, ymax + pad

    xs = np.linspace(x0, x1, grid_res)
    ys = np.linspace(y0, y1, grid_res)
    gx, gy = np.meshgrid(xs, ys)
    coords = np.column_stack([gx.ravel(), gy.ravel()])

    mask = MplPath(curve).contains_points(coords).reshape(grid_res, grid_res)
    if not mask.any():
        return np.empty((0, 2))

    # Slightly shrink halo/feather across all clouds for razor-crisp Nature print texture
    edge_feather *= 0.45
    halo_frac *= 0.42
    halo_sigma *= 0.72

    # Signed-like distance field
    dist_in = distance_transform_edt(mask)
    dist_out = distance_transform_edt(~mask)
    dmax = max(float(dist_in.max()), 1.0)
    dn = dist_in / dmax

    # Domain-warped organic density
    fbm = _fbm_field(gx, gy, rng, n_waves=6, base_freq=22.0)
    fbm2 = _fbm_field(gx, gy, rng, n_waves=5, base_freq=55.0)
    dx = (x1 - x0) / grid_res
    wx = gx + (fbm - 0.5) * 0.016
    wy = gy + (fbm2 - 0.5) * 0.016
    ridge = 0.5 + 0.5 * np.sin(ridge_freq * (np.cos(ridge_angle) * wx + np.sin(ridge_angle) * wy))

    # Core + rim sharpness reminiscent of real dense UMAP islands
    dens_core = (dn ** (interior_gamma * 0.85)) * (0.48 + 0.52 * fbm) * (1.0 - ridge_amp + ridge_amp * ridge)
    rim = np.exp(-((dn - 0.10) / 0.09) ** 2) * (rim_boost * 1.15) * (0.45 + 0.55 * fbm2)
    outer_soft = np.exp(-(dist_out * dx / max(edge_feather, 1e-4)) ** 1.9) * 0.08 * (0.4 + 0.6 * fbm)

    weights = np.where(mask, dens_core + rim, outer_soft)
    if bias_dir is not None and bias_strength != 0.0:
        bx, by = bias_dir
        proj = (gx - 0.5 * (x0 + x1)) * bx + (gy - 0.5 * (y0 + y1)) * by
        pnorm = (proj - proj.min()) / (proj.max() - proj.min() + 1e-12)
        weights *= np.clip(0.35 + (1.0 + bias_strength) * (pnorm if bias_strength > 0 else 1.0 - pnorm), 0.15, 2.2)

    if hole is not None:
        hx, hy, hr = hole
        hd = np.hypot((gx - hx) / hr[0], (gy - hy) / hr[1])
        weights *= np.clip((hd - 0.15) / 0.85, 0.25, 1.0) ** 1.15

    weights = gaussian_filter(np.maximum(weights, 0.0), sigma=0.7)
    w_flat = weights.ravel()
    w_sum = w_flat.sum()
    if w_sum <= 0:
        return np.empty((0, 2))
    probs = w_flat / w_sum

    n_main = int(n_pts * (1.0 - halo_frac))
    n_halo = n_pts - n_main

    idx = rng.choice(probs.size, size=n_main, replace=True, p=probs)
    dy = (y1 - y0) / grid_res
    px = coords[idx, 0] + rng.uniform(-0.55 * dx, 0.55 * dx, size=n_main)
    py = coords[idx, 1] + rng.uniform(-0.55 * dy, 0.55 * dy, size=n_main)

    # Subtle fluid swirl micro-displacement for wispy UMAP feel
    swirl_ang = rng.uniform(0.0, 2.0 * np.pi)
    swirl = np.sin(65.0 * (px * np.cos(swirl_ang) + py * np.sin(swirl_ang))) * 0.0014
    px += swirl
    py -= swirl * 0.7

    if n_halo > 0:
        h_idx = rng.choice(probs.size, size=n_halo, replace=True, p=probs)
        hx_p = coords[h_idx, 0] + rng.normal(0.0, halo_sigma, size=n_halo)
        hy_p = coords[h_idx, 1] + rng.normal(0.0, halo_sigma, size=n_halo)
        px = np.r_[px, hx_p]
        py = np.r_[py, hy_p]

    return np.column_stack([px, py])


def sample_fan_tendrils(origin, tips, n_pts, rng, width_base=0.006, width_tip=0.0025, curve_bow=0.008):
    """Draw radiating fan-like filament streaks (e.g., 甲簇-2 and 乙簇-1)."""
    ox, oy = origin
    pts = []
    n_tips = len(tips)
    per = max(1, n_pts // n_tips)
    for tx, ty in tips:
        t = rng.beta(1.15, 1.35, size=per)
        vx, vy = tx - ox, ty - oy
        L = max(np.hypot(vx, vy), 1e-6)
        nx, ny = -vy / L, vx / L
        bow = rng.uniform(-1.0, 1.0) * curve_bow * np.sin(np.pi * t)
        w = width_base * (1.0 - t) + width_tip * t
        jitter = rng.normal(0.0, w, size=per)
        px = ox + t * vx + (bow + jitter) * nx
        py = oy + t * vy + (bow + jitter) * ny
        pts.append(np.column_stack([px, py]))
    return np.vstack(pts)


def sample_ribbon(ctrl_pts, n_pts, rng, width_start=0.007, width_end=0.005):
    """Sample a curved bridge ribbon through control points."""
    ctrl_pts = np.asarray(ctrl_pts, dtype=float)
    tck, _ = splprep([ctrl_pts[:, 0], ctrl_pts[:, 1]], s=0.0, k=min(2, len(ctrl_pts) - 1))
    t = rng.uniform(0.0, 1.0, size=n_pts)
    xs, ys = splev(t, tck)
    dx, dy = splev(t, tck, der=1)
    norm = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / norm, dx / norm
    w = width_start * (1.0 - t) + width_end * t
    off = rng.normal(0.0, w, size=n_pts)
    return np.column_stack([xs + off * nx, ys + off * ny])


def build_clusters(rng):
    """Return ordered list of (color_key, points_Nx2, point_size, alpha) layers."""
    layers = []

    def add(key, pts, s=0.45, alpha=0.88):
        if len(pts) > 0:
            layers.append((key, pts, s, alpha))

    # --- Sparse background scatter dust in upper domain (authentic UMAP bleed) ---
    dust_A4 = sample_ribbon([(0.405, 0.72), (0.48, 0.63), (0.56, 0.56)], 360, rng, 0.040, 0.045)
    add("A4", dust_A4, s=0.35, alpha=0.65)
    dust_C1 = sample_ribbon([(0.51, 0.82), (0.53, 0.73), (0.57, 0.64)], 280, rng, 0.032, 0.038)
    add("C1", dust_C1, s=0.35, alpha=0.65)
    dust_D2 = sample_ribbon([(0.43, 0.68), (0.52, 0.62), (0.58, 0.55)], 310, rng, 0.035, 0.038)
    add("D2", dust_D2, s=0.35, alpha=0.62)
    dust_B1 = sample_ribbon([(0.60, 0.72), (0.56, 0.60), (0.53, 0.50)], 260, rng, 0.032, 0.038)
    add("B1", dust_B1, s=0.35, alpha=0.58)
    dust_W2 = sample_ribbon([(0.64, 0.56), (0.58, 0.54), (0.52, 0.52)], 260, rng, 0.025, 0.028)
    add("W2", dust_W2, s=0.35, alpha=0.62)
    dust_E3 = sample_ribbon([(0.49, 0.50), (0.53, 0.54), (0.57, 0.52)], 240, rng, 0.024, 0.025)
    add("E3", dust_E3, s=0.35, alpha=0.65)

    # --- 稳态簇域 (Glia -> lower-right domain) ---
    # 稳簇-3 (periwinkle upper half of large right cloud)
    oli3 = sample_manifold(
        [
            (0.628, 0.575), (0.655, 0.625), (0.710, 0.656), (0.775, 0.660),
            (0.835, 0.635), (0.858, 0.595), (0.832, 0.548), (0.768, 0.535),
            (0.692, 0.540), (0.642, 0.548),
        ],
        12500, rng, grid_res=160, rim_boost=0.45, ridge_amp=0.38, ridge_angle=0.15,
        ridge_freq=55.0, edge_feather=0.009, halo_frac=0.08, halo_sigma=0.016,
        bias_dir=(0.2, 1.0), bias_strength=0.25,
    )
    add("W3", oli3, s=0.42, alpha=0.88)

    # 稳簇-2 (slate lavender lower sweeping body with left neck)
    oli2 = sample_manifold(
        [
            (0.595, 0.550), (0.625, 0.525), (0.680, 0.482), (0.745, 0.465),
            (0.815, 0.468), (0.862, 0.488), (0.876, 0.535), (0.835, 0.578),
            (0.765, 0.585), (0.698, 0.562), (0.645, 0.545),
        ],
        15500, rng, grid_res=170, rim_boost=0.42, ridge_amp=0.42, ridge_angle=0.08,
        ridge_freq=52.0, edge_feather=0.009, halo_frac=0.08, halo_sigma=0.016,
        bias_dir=(0.6, -0.4), bias_strength=0.35,
    )
    oli2_beak = sample_ribbon([(0.665, 0.530), (0.618, 0.546), (0.582, 0.556)], 900, rng, 0.012, 0.005)
    add("W2", np.vstack([oli2, oli2_beak]), s=0.42, alpha=0.90)

    # 稳簇-1 (deep royal purple overlapping right lobe)
    oli1 = sample_manifold(
        [
            (0.808, 0.558), (0.830, 0.618), (0.868, 0.625), (0.912, 0.590),
            (0.946, 0.538), (0.922, 0.495), (0.865, 0.492), (0.822, 0.515),
        ],
        12500, rng, grid_res=155, rim_boost=0.48, ridge_amp=0.36, ridge_angle=-0.45,
        ridge_freq=58.0, edge_feather=0.007, halo_frac=0.06, halo_sigma=0.012,
        bias_dir=(1.0, -0.2), bias_strength=0.30,
    )
    add("W1", oli1, s=0.42, alpha=0.92)

    # 稳簇-4 (pale lavender small vertical wisp)
    oli4 = sample_manifold(
        [
            (0.718, 0.388), (0.742, 0.380), (0.744, 0.340), (0.722, 0.312),
            (0.706, 0.328), (0.710, 0.360),
        ],
        1250, rng, grid_res=90, rim_boost=0.35, edge_feather=0.006, halo_frac=0.14, halo_sigma=0.010,
    )
    add("W4", oli4, s=0.44, alpha=0.88)

    # 界簇-3 (mustard yellow central strip)
    e3 = sample_manifold(
        [
            (0.496, 0.520), (0.530, 0.535), (0.555, 0.505), (0.545, 0.445),
            (0.532, 0.398), (0.495, 0.398), (0.472, 0.425), (0.478, 0.475),
        ],
        3400, rng, grid_res=120, rim_boost=0.40, ridge_amp=0.45, ridge_angle=1.1,
        edge_feather=0.008, halo_frac=0.10, halo_sigma=0.013,
    )
    add("E3", e3, s=0.44, alpha=0.86)

    # 界簇-2 (bright amber right crescent)
    e2 = sample_manifold(
        [
            (0.538, 0.460), (0.568, 0.468), (0.576, 0.425), (0.592, 0.380),
            (0.580, 0.358), (0.545, 0.366), (0.526, 0.392), (0.532, 0.428),
        ],
        3600, rng, grid_res=120, rim_boost=0.52, ridge_amp=0.38, ridge_angle=0.8,
        edge_feather=0.007, halo_frac=0.09, halo_sigma=0.012,
    )
    add("E2", e2, s=0.44, alpha=0.88)

    # 界簇-1 (ochre gold left dense body)
    e1 = sample_manifold(
        [
            (0.376, 0.425), (0.392, 0.468), (0.425, 0.502), (0.468, 0.500),
            (0.492, 0.465), (0.478, 0.422), (0.435, 0.400), (0.390, 0.402),
        ],
        5200, rng, grid_res=135, rim_boost=0.52, ridge_amp=0.44, ridge_angle=0.55,
        edge_feather=0.007, halo_frac=0.07, halo_sigma=0.010,
    )
    add("E1", e1, s=0.44, alpha=0.90)

    # 辅簇-4 (pale frost blue thin bridge)
    f4 = sample_ribbon([(0.508, 0.285), (0.548, 0.278), (0.582, 0.258)], 720, rng, 0.008, 0.006)
    f4_tuft = sample_manifold(
        [(0.525, 0.295), (0.555, 0.292), (0.562, 0.268), (0.534, 0.266)],
        360, rng, grid_res=60, rim_boost=0.25, halo_frac=0.18, halo_sigma=0.010,
    )
    add("F4", np.vstack([f4, f4_tuft]), s=0.42, alpha=0.82)

    # 辅簇-3 (light powder blue far-left comma)
    f3 = sample_manifold(
        [
            (0.242, 0.280), (0.252, 0.318), (0.278, 0.348), (0.304, 0.338),
            (0.308, 0.302), (0.278, 0.272), (0.252, 0.265),
        ],
        3500, rng, grid_res=120, rim_boost=0.48, ridge_amp=0.35, ridge_angle=0.9,
        edge_feather=0.007, halo_frac=0.07, halo_sigma=0.011,
    )
    f3_tail = sample_ribbon([(0.295, 0.312), (0.328, 0.326), (0.356, 0.340)], 650, rng, 0.008, 0.005)
    add("F3", np.vstack([f3, f3_tail]), s=0.42, alpha=0.90)

    # 辅簇-2 (sky blue upper-left shoulder)
    f2 = sample_manifold(
        [
            (0.335, 0.315), (0.365, 0.362), (0.415, 0.378), (0.435, 0.352),
            (0.422, 0.305), (0.375, 0.275), (0.345, 0.282),
        ],
        5600, rng, grid_res=135, rim_boost=0.48, ridge_amp=0.40, ridge_angle=0.35,
        edge_feather=0.007, halo_frac=0.06, halo_sigma=0.010,
    )
    add("F2", f2, s=0.42, alpha=0.88)

    # 辅簇-1 (rich cerulean main body)
    f1 = sample_manifold(
        [
            (0.365, 0.285), (0.388, 0.345), (0.445, 0.378), (0.488, 0.360),
            (0.506, 0.305), (0.495, 0.248), (0.438, 0.232), (0.392, 0.242),
        ],
        10200, rng, grid_res=155, rim_boost=0.52, ridge_amp=0.42, ridge_angle=1.15,
        ridge_freq=55.0, edge_feather=0.006, halo_frac=0.06, halo_sigma=0.010,
        bias_dir=(0.7, -0.5), bias_strength=0.32,
    )
    add("F1", f1, s=0.42, alpha=0.92)

    # 巡检簇 (royal indigo compact shield with subtle diagonal fold, no ring hole)
    micro = sample_manifold(
        [
            (0.618, 0.212), (0.598, 0.256), (0.612, 0.320), (0.652, 0.334),
            (0.688, 0.305), (0.724, 0.285), (0.722, 0.240), (0.688, 0.202), (0.642, 0.192),
        ],
        10800, rng, grid_res=155, rim_boost=0.62, ridge_amp=0.52, ridge_angle=-0.85,
        ridge_freq=68.0, edge_feather=0.005, halo_frac=0.05, halo_sigma=0.009,
        bias_dir=(-0.5, -0.6), bias_strength=0.22,
    )
    add("M", micro, s=0.40, alpha=0.95)

    # 潜簇-2 (medium teal upper wispy tuft)
    q2 = sample_manifold(
        [
            (0.390, 0.180), (0.415, 0.188), (0.440, 0.165), (0.468, 0.160),
            (0.470, 0.132), (0.432, 0.128), (0.398, 0.145),
        ],
        2150, rng, grid_res=105, rim_boost=0.55, ridge_amp=0.50, ridge_angle=0.4,
        edge_feather=0.005, halo_frac=0.10, halo_sigma=0.009,
    )
    add("Q2", q2, s=0.42, alpha=0.92)

    # 潜簇-1 (deep ocean teal bottom mass with subtle vertical crease, no ring hole)
    q1 = sample_manifold(
        [
            (0.372, 0.088), (0.382, 0.148), (0.412, 0.158), (0.450, 0.124),
            (0.468, 0.072), (0.440, 0.048), (0.392, 0.052),
        ],
        9600, rng, grid_res=150, rim_boost=0.60, ridge_amp=0.52, ridge_angle=1.15,
        ridge_freq=66.0, edge_feather=0.005, halo_frac=0.05, halo_sigma=0.008,
        bias_dir=(0.45, -0.6), bias_strength=0.25,
    )
    add("Q1", q1, s=0.40, alpha=0.95)

    # --- 活跃簇域 (Neurons -> upper-left domain) ---
    # 控C-2 (pastel sage green upper vertical strip)
    gc2 = sample_manifold(
        [
            (0.148, 0.542), (0.155, 0.588), (0.184, 0.608), (0.205, 0.592),
            (0.202, 0.535), (0.175, 0.515), (0.152, 0.522),
        ],
        2800, rng, grid_res=115, rim_boost=0.42, ridge_amp=0.40, ridge_angle=1.35,
        edge_feather=0.007, halo_frac=0.09, halo_sigma=0.010,
        hole=(0.178, 0.558, (0.011, 0.015)),
    )
    add("GC2", gc2, s=0.43, alpha=0.88)

    # 控C-1 (fresh leaf green lower elongated body)
    gc1 = sample_manifold(
        [
            (0.140, 0.425), (0.138, 0.485), (0.155, 0.538), (0.195, 0.538),
            (0.218, 0.495), (0.228, 0.438), (0.198, 0.390), (0.158, 0.398),
        ],
        7200, rng, grid_res=145, rim_boost=0.50, ridge_amp=0.42, ridge_angle=1.2,
        edge_feather=0.006, halo_frac=0.06, halo_sigma=0.009,
    )
    add("GC1", gc1, s=0.42, alpha=0.92)

    # 控A-2 (emerald green upper-left shoulder)
    ga2 = sample_manifold(
        [
            (0.236, 0.582), (0.252, 0.625), (0.260, 0.652), (0.292, 0.648),
            (0.320, 0.618), (0.312, 0.578), (0.270, 0.572),
        ],
        4200, rng, grid_res=125, rim_boost=0.52, ridge_amp=0.38, ridge_angle=-0.4,
        edge_feather=0.006, halo_frac=0.07, halo_sigma=0.010,
    )
    add("GA2", ga2, s=0.42, alpha=0.92)

    # 控A-1 (emerald green right lobe connecting toward 控B)
    ga1 = sample_manifold(
        [
            (0.290, 0.620), (0.312, 0.635), (0.335, 0.595), (0.345, 0.562),
            (0.315, 0.558), (0.288, 0.585),
        ],
        2800, rng, grid_res=110, rim_boost=0.50, edge_feather=0.006, halo_frac=0.08, halo_sigma=0.010,
    )
    add("GA1", ga1, s=0.42, alpha=0.90)

    # 控B (deep pine green dense body)
    gb = sample_manifold(
        [
            (0.270, 0.528), (0.282, 0.578), (0.318, 0.586), (0.352, 0.555),
            (0.362, 0.515), (0.326, 0.480), (0.292, 0.482), (0.275, 0.502),
        ],
        6800, rng, grid_res=140, rim_boost=0.55, ridge_amp=0.40, ridge_angle=0.75,
        edge_feather=0.006, halo_frac=0.05, halo_sigma=0.009,
    )
    add("GB", gb, s=0.42, alpha=0.94)

    # 丙簇-3 (pale cream-peach small wisp)
    c3 = sample_manifold(
        [(0.340, 0.692), (0.352, 0.708), (0.370, 0.704), (0.366, 0.680), (0.346, 0.682)],
        520, rng, grid_res=70, rim_boost=0.35, halo_frac=0.14, halo_sigma=0.008,
    )
    add("C3", c3, s=0.44, alpha=0.90)

    # 乙簇-2 (vivid orange small flame)
    b2 = sample_manifold(
        [(0.352, 0.665), (0.366, 0.678), (0.382, 0.645), (0.385, 0.620), (0.365, 0.626), (0.355, 0.645)],
        1050, rng, grid_res=85, rim_boost=0.55, halo_frac=0.08, halo_sigma=0.007,
    )
    add("B2", b2, s=0.44, alpha=0.92)

    # 乙簇-1 (burnt rust-orange fanning crown upper-right, slightly more compact left edge)
    b1_base = sample_manifold(
        [
            (0.620, 0.720), (0.648, 0.764), (0.664, 0.818), (0.692, 0.812),
            (0.724, 0.802), (0.722, 0.768), (0.690, 0.742), (0.646, 0.716),
        ],
        3800, rng, grid_res=125, rim_boost=0.58, ridge_amp=0.48, ridge_angle=-0.9,
        edge_feather=0.005, halo_frac=0.05, halo_sigma=0.008,
    )
    b1_fan = sample_fan_tendrils(
        (0.612, 0.706),
        [(0.660, 0.822), (0.678, 0.808), (0.698, 0.800), (0.720, 0.785), (0.695, 0.752)],
        1350, rng, width_base=0.0038, width_tip=0.0028, curve_bow=0.005,
    )
    add("B1", np.vstack([b1_base, b1_fan]), s=0.40, alpha=0.94)

    # 丁簇-3 (soft pink upper-left lobe)
    d3 = sample_manifold(
        [
            (0.342, 0.728), (0.352, 0.760), (0.378, 0.766), (0.402, 0.735),
            (0.395, 0.712), (0.362, 0.712),
        ],
        2200, rng, grid_res=110, rim_boost=0.48, edge_feather=0.006, halo_frac=0.07, halo_sigma=0.008,
    )
    add("D3", d3, s=0.43, alpha=0.90)

    # 丁簇-2 (vivid magenta winged boomerang)
    d2 = sample_manifold(
        [
            (0.382, 0.705), (0.415, 0.720), (0.448, 0.752), (0.466, 0.748),
            (0.478, 0.715), (0.515, 0.702), (0.525, 0.675), (0.475, 0.665),
            (0.422, 0.668), (0.388, 0.682),
        ],
        7200, rng, grid_res=145, rim_boost=0.52, ridge_amp=0.44, ridge_angle=0.25,
        edge_feather=0.006, halo_frac=0.06, halo_sigma=0.010,
    )
    add("D2", d2, s=0.42, alpha=0.92)

    # 丁簇-1 (deep plum-magenta vertical-tilted body)
    d1 = sample_manifold(
        [
            (0.525, 0.738), (0.538, 0.798), (0.568, 0.808), (0.602, 0.778),
            (0.610, 0.732), (0.578, 0.688), (0.548, 0.668), (0.528, 0.695),
        ],
        7800, rng, grid_res=145, rim_boost=0.55, ridge_amp=0.40, ridge_angle=-0.5,
        edge_feather=0.006, halo_frac=0.05, halo_sigma=0.009,
    )
    d1_stem = sample_ribbon([(0.548, 0.700), (0.546, 0.660), (0.552, 0.625)], 650, rng, 0.006, 0.003)
    add("D1", np.vstack([d1, d1_stem]), s=0.42, alpha=0.93)

    # 丙簇-1 (warm orange cluster)
    c1 = sample_manifold(
        [
            (0.502, 0.842), (0.515, 0.878), (0.552, 0.885), (0.578, 0.858),
            (0.568, 0.822), (0.532, 0.818), (0.508, 0.825),
        ],
        3400, rng, grid_res=120, rim_boost=0.48, ridge_amp=0.38, edge_feather=0.006, halo_frac=0.09, halo_sigma=0.011,
    )
    add("C1", c1, s=0.42, alpha=0.90)

    # 丙簇-2 (soft peach top tuft)
    c2 = sample_manifold(
        [(0.550, 0.882), (0.565, 0.916), (0.592, 0.912), (0.598, 0.878), (0.572, 0.865)],
        1300, rng, grid_res=95, rim_boost=0.42, halo_frac=0.10, halo_sigma=0.010,
    )
    add("C2", c2, s=0.43, alpha=0.88)

    # 甲簇-4 (coral salmon tail below red oval)
    a4 = sample_manifold(
        [(0.382, 0.785), (0.408, 0.798), (0.422, 0.755), (0.415, 0.715), (0.392, 0.728), (0.382, 0.755)],
        1850, rng, grid_res=105, rim_boost=0.45, halo_frac=0.12, halo_sigma=0.011,
    )
    add("A4", a4, s=0.43, alpha=0.86)

    # 甲簇-3 (vivid red large oval body left side)
    a3 = sample_manifold(
        [
            (0.308, 0.818), (0.322, 0.892), (0.358, 0.940), (0.408, 0.940),
            (0.428, 0.888), (0.418, 0.812), (0.382, 0.768), (0.342, 0.772),
        ],
        10800, rng, grid_res=160, rim_boost=0.55, ridge_amp=0.46, ridge_angle=1.35,
        ridge_freq=62.0, edge_feather=0.005, halo_frac=0.05, halo_sigma=0.008,
    )
    add("A3", a3, s=0.42, alpha=0.92)

    # 甲簇-1 (deep crimson dense core overlapping upper-right of 甲簇-3)
    a1 = sample_manifold(
        [
            (0.345, 0.835), (0.358, 0.905), (0.395, 0.942), (0.442, 0.935),
            (0.462, 0.882), (0.446, 0.822), (0.405, 0.785), (0.365, 0.790),
        ],
        11800, rng, grid_res=165, rim_boost=0.58, ridge_amp=0.50, ridge_angle=1.42,
        ridge_freq=65.0, edge_feather=0.005, halo_frac=0.04, halo_sigma=0.007,
        bias_dir=(0.45, 0.85), bias_strength=0.35,
    )
    add("A1", a1, s=0.42, alpha=0.91)

    # 甲簇-2 (crimson far-left winged fan with crisp radiating tendrils)
    a2_base = sample_manifold(
        [
            (0.048, 0.625), (0.068, 0.662), (0.118, 0.668), (0.132, 0.642),
            (0.112, 0.618), (0.070, 0.612),
        ],
        3800, rng, grid_res=125, rim_boost=0.58, ridge_amp=0.46, ridge_angle=0.55,
        edge_feather=0.006, halo_frac=0.05, halo_sigma=0.007,
    )
    a2_fan = sample_fan_tendrils(
        (0.060, 0.630),
        [
            (0.128, 0.728), (0.146, 0.735), (0.158, 0.715), (0.172, 0.708),
            (0.176, 0.688), (0.162, 0.665), (0.138, 0.648),
        ],
        2350, rng, width_base=0.0048, width_tip=0.0022, curve_bow=0.009,
    )
    add("A2", np.vstack([a2_base, a2_fan]), s=0.42, alpha=0.92)

    return layers


# ---------------------------------------------------------------------------
# Plot assembly
# ---------------------------------------------------------------------------
def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260587)
    colors = resolve_colors()

    # Reference AR = 1284 / 1235 = 1.0397
    fig = plt.figure(figsize=(7.28, 7.00), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Render high-density manifold clouds
    layers = build_clusters(rng)
    for key, pts, sz, al in layers:
        ax.scatter(
            pts[:, 0], pts[:, 1],
            s=sz, c=colors[key], marker="o",
            edgecolors="none", linewidths=0.0,
            alpha=al, rasterized=True, zorder=2,
        )

    # Curved black dividing boundary separating the two macro-domains
    div_ctrl = np.array([
        [0.153, 0.296],
        [0.215, 0.318],
        [0.285, 0.367],
        [0.355, 0.436],
        [0.435, 0.520],
        [0.520, 0.592],
        [0.618, 0.654],
        [0.725, 0.708],
        [0.835, 0.752],
        [0.955, 0.796],
    ])
    tck, _ = splprep([div_ctrl[:, 0], div_ctrl[:, 1]], s=0.00012, k=3)
    uu = np.linspace(0.0, 1.0, 300)
    dx, dy = splev(uu, tck)
    ax.plot(dx, dy, color="#111111", lw=1.75, solid_capstyle="round", zorder=5)

    # Panel index and macro-domain headers
    ax.text(0.042, 0.958, "b", fontsize=13.5, fontweight="bold", color="#111111",
            ha="left", va="top", zorder=8)
    ax.text(0.808, 0.870, "活跃簇域", fontsize=12.8, fontweight="normal", color="#111111",
            ha="center", va="center", zorder=8)
    ax.text(0.862, 0.724, "稳态簇域", fontsize=12.8, fontweight="normal", color="#111111",
            ha="center", va="center", zorder=8)

    # Cluster labels (exact color matching, crisp dark outline on gold labels)
    gold_stroke = [pe.withStroke(linewidth=1.15, foreground="#1E1E1E")]
    label_specs = [
        # Red family
        ("甲簇-1", 0.494, 0.926, colors["A1"], None),
        ("甲簇-3", 0.268, 0.822, colors["A3"], None),
        ("甲簇-4", 0.464, 0.786, colors["A4"], None),
        ("甲簇-2", 0.125, 0.758, colors["A2"], None),
        # Orange / peach family
        ("丙簇-2", 0.614, 0.934, _shade_hex(colors["C2"], -0.08), None),
        ("丙簇-1", 0.630, 0.844, _shade_hex(colors["C1"], -0.06), None),
        ("丙簇-3", 0.285, 0.700, _shade_hex(colors["C3"], -0.14), None),
        ("乙簇-2", 0.312, 0.658, colors["B2"], None),
        ("乙簇-1", 0.764, 0.758, colors["B1"], None),
        # Magenta / pink family
        ("丁簇-3", 0.296, 0.742, colors["D3"], None),
        ("丁簇-2", 0.486, 0.642, colors["D2"], None),
        ("丁簇-1", 0.612, 0.808, colors["D1"], None),
        # Green family
        ("控A-2", 0.212, 0.624, colors["GA2"], None),
        ("控A-1", 0.384, 0.592, colors["GA1"], None),
        ("控B", 0.268, 0.456, colors["GB"], None),
        ("控C-2", 0.098, 0.562, _shade_hex(colors["GC2"], -0.14), None),
        ("控C-1", 0.102, 0.402, _shade_hex(colors["GC1"], -0.06), None),
        # Gold / amber family (dark outline for high legibility on yellow)
        ("界簇-1", 0.466, 0.494, _shade_hex(colors["E1"], 0.12), gold_stroke),
        ("界簇-3", 0.548, 0.456, _shade_hex(colors["E3"], 0.10), gold_stroke),
        ("界簇-2", 0.636, 0.390, _shade_hex(colors["E2"], 0.08), gold_stroke),
        # Purple / lavender family
        ("稳簇-3", 0.778, 0.678, _shade_hex(colors["W3"], -0.10), None),
        ("稳簇-2", 0.666, 0.454, _shade_hex(colors["W2"], -0.06), None),
        ("稳簇-1", 0.942, 0.618, colors["W1"], None),
        ("稳簇-4", 0.785, 0.352, _shade_hex(colors["W4"], -0.16), None),
        # Indigo family
        ("巡检簇", 0.692, 0.168, colors["M"], None),
        # Blue family
        ("辅簇-2", 0.346, 0.384, colors["F2"], None),
        ("辅簇-1", 0.478, 0.212, colors["F1"], None),
        ("辅簇-3", 0.236, 0.244, _shade_hex(colors["F3"], -0.06), None),
        ("辅簇-4", 0.556, 0.304, _shade_hex(colors["F4"], -0.16), None),
        # Teal family
        ("潜簇-2", 0.356, 0.184, colors["Q2"], None),
        ("潜簇-1", 0.514, 0.080, colors["Q1"], None),
    ]

    for txt, lx, ly, col, eff in label_specs:
        t = ax.text(
            lx, ly, txt, fontsize=10.2, fontweight="normal", color=col,
            ha="center", va="center", zorder=10,
        )
        if eff is not None:
            t.set_path_effects(eff)

    # Bottom-left orthogonal embedding axis arrows
    ox, oy = 0.072, 0.076
    arr_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.05, mutation_scale=10)
    ax.annotate("", xy=(ox + 0.095, oy), xytext=(ox, oy), arrowprops=arr_kw, zorder=9)
    ax.annotate("", xy=(ox, oy + 0.095), xytext=(ox, oy), arrowprops=arr_kw, zorder=9)
    ax.text(ox + 0.047, oy - 0.025, "嵌入维1", fontsize=9.8, color="#111111", ha="center", va="center", zorder=9)
    ax.text(ox - 0.022, oy + 0.047, "嵌入维2", fontsize=9.8, color="#111111", ha="center", va="center",
            rotation=90, zorder=9)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    main()
