# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch
import numpy as np
from scipy.interpolate import CubicSpline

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
# Color configuration (exact reference defaults + theme recolor support)
# ---------------------------------------------------------------------------
BASE_CLUSTER_COLORS = {
    1:  "#F16522",
    2:  "#343F98",
    3:  "#48A95A",
    4:  "#8E5EA8",
    41: "#B6AEC0",
    5:  "#E4C021",
    6:  "#A353A0",
    7:  "#DC463E",
    8:  "#B0A4B8",
    9:  "#00A44C",
    10: "#E4A8CD",
    11: "#27582B",
    12: "#829CD1",
    13: "#E7DF68",
    14: "#803E3A",
    15: "#F0A29A",
    16: "#B4CC8E",
    17: "#EC9447",
    18: "#06B2D3",
    19: "#EC3E87",
    20: "#17B7A6",
    21: "#E43835",
    22: "#6C4A94",
    23: "#94702C",
    24: "#296775",
    25: "#68353E",
    26: "#7D5836",
    27: "#F38A42",
    28: "#3B6C3E",
}

SPECTRAL_TIME_STOPS = [
    "#4B4C9E",
    "#3F78B6",
    "#50AAAF",
    "#81CAA3",
    "#BDDDA1",
    "#E8EDA0",
    "#FCF7BD",
    "#FDE493",
    "#FCBC6C",
    "#F5864F",
    "#E75A47",
    "#C42D4C",
]


def _mix_hex(c1, c2, t):
    a = np.array(to_rgb(c1))
    b = np.array(to_rgb(c2))
    return to_hex(np.clip((1.0 - t) * a + t * b, 0.0, 1.0))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        time_cmap = plt.get_cmap(cmap_name)
    elif has_palette:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            time_cmap = LinearSegmentedColormap.from_list("recolor_time", pal)
        else:
            time_cmap = plt.get_cmap("viridis")
    else:
        time_cmap = LinearSegmentedColormap.from_list("ref_time", SPECTRAL_TIME_STOPS)

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) == 0:
            pal = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
        keys = list(BASE_CLUSTER_COLORS.keys())
        out = {}
        for i, k in enumerate(keys):
            base = pal[i % len(pal)]
            # Subtle tint/shade variation for distinct sub-clusters while staying strongly in-palette
            cyc = (i // len(pal)) % 3
            if cyc == 0:
                out[k] = base
            elif cyc == 1:
                out[k] = _mix_hex(base, "#FFFFFF", 0.28)
            else:
                out[k] = _mix_hex(base, "#1E242B", 0.22)
        return out, time_cmap

    if cmap_name:
        keys = list(BASE_CLUSTER_COLORS.keys())
        out = {}
        for i, k in enumerate(keys):
            out[k] = to_hex(time_cmap((i + 0.5) / len(keys))[:3])
        return out, time_cmap

    return dict(BASE_CLUSTER_COLORS), time_cmap


# ---------------------------------------------------------------------------
# Procedural organic UMAP manifold generators (pure numpy/scipy)
# ---------------------------------------------------------------------------
AR = 537.0 / 442.0  # 1.21493


def _ribbon(pts, widths, n, rng, t_range=(0.2, 0.8), edge_sharp=0.65, jitter=0.0020,
            scatter_frac=0.05, scatter_scale=2.2, wobble_amp=0.0025):
    pts = np.asarray(pts, dtype=float)
    widths = np.asarray(widths, dtype=float)
    # Scale x to aspect-corrected space for isotropic normals
    p_iso = pts.copy()
    p_iso[:, 0] *= AR

    seg = np.hypot(np.diff(p_iso[:, 0]), np.diff(p_iso[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    s_norm = s / max(s[-1], 1e-8)

    if len(pts) >= 3:
        cs_x = CubicSpline(s_norm, p_iso[:, 0], bc_type="natural")
        cs_y = CubicSpline(s_norm, p_iso[:, 1], bc_type="natural")
        cs_w = CubicSpline(s_norm, widths, bc_type="natural")
    else:
        cs_x = lambda z: np.interp(z, s_norm, p_iso[:, 0])
        cs_y = lambda z: np.interp(z, s_norm, p_iso[:, 1])
        cs_w = lambda z: np.interp(z, s_norm, widths)

    u_param = rng.uniform(0.0, 1.0, size=n)
    cx = cs_x(u_param)
    cy = cs_y(u_param)
    w = np.clip(cs_w(u_param), 0.0008, 0.25)

    eps = 1e-3
    dx = cs_x(np.clip(u_param + eps, 0, 1)) - cs_x(np.clip(u_param - eps, 0, 1))
    dy = cs_y(np.clip(u_param + eps, 0, 1)) - cs_y(np.clip(u_param - eps, 0, 1))
    norm = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / norm, dx / norm

    # Smooth boundary modulation so edges feel organic, never sausage-like
    phase1 = rng.uniform(0, 2 * np.pi)
    phase2 = rng.uniform(0, 2 * np.pi)
    wob = wobble_amp * (0.6 * np.sin(9.0 * u_param + phase1) + 0.4 * np.cos(17.0 * u_param + phase2))

    # Crisp radial profile: dense inside, sharp organic border
    raw_r = rng.beta(1.0 + edge_sharp, 1.0 + edge_sharp, size=n) * 2.0 - 1.0
    is_scat = rng.random(n) < scatter_frac
    scale = np.where(is_scat, rng.uniform(0.9, scatter_scale, size=n), 1.0)
    off = raw_r * w * scale + wob * (raw_r >= 0) - wob * (raw_r < 0) * 0.4

    x = (cx + nx * off + rng.normal(0.0, jitter, size=n)) / AR
    y = cy + ny * off + rng.normal(0.0, jitter, size=n)

    t_val = t_range[0] + (t_range[1] - t_range[0]) * u_param + rng.normal(0.0, 0.045, size=n)
    t_val = np.clip(t_val, 0.01, 0.99)
    return x, y, t_val


def _blob(cx, cy, rx, ry, angle_deg, n, rng, t_range=(0.25, 0.75), t_dir=(1.0, 0.0),
          lobes=None, scatter_frac=0.05, scatter_scale=1.9, power=0.52):
    ang = rng.uniform(0.0, 2.0 * np.pi, size=n)
    r = rng.random(n) ** power
    if lobes:
        mod = np.ones(n)
        for k, amp, ph in lobes:
            mod += amp * np.cos(k * ang + ph)
        r = r * np.clip(mod, 0.35, 1.65)
    is_scat = rng.random(n) < scatter_frac
    r = np.where(is_scat, r * rng.uniform(1.0, scatter_scale, size=n), r)

    lx = r * np.cos(ang) * rx * AR
    ly = r * np.sin(ang) * ry

    th = np.deg2rad(angle_deg)
    ca, sa = np.cos(th), np.sin(th)
    x = (cx * AR + lx * ca - ly * sa) / AR
    y = cy + lx * sa + ly * ca

    td = np.array(t_dir, dtype=float)
    td /= (np.linalg.norm(td) + 1e-9)
    proj = (x - cx) * AR * td[0] + (y - cy) * td[1]
    span = max(np.ptp(proj), 1e-4)
    pnorm = np.clip((proj - proj.min()) / span, 0.0, 1.0)
    t_val = t_range[0] + (t_range[1] - t_range[0]) * pnorm + rng.normal(0.0, 0.05, size=n)
    t_val = np.clip(t_val, 0.01, 0.99)
    return x, y, t_val


def _build_manifold():
    rng = np.random.default_rng(20250409)
    xs, ys, ts, cids, orders = [], [], [], [], []

    def add(arr, cid, zorder=2):
        x, y, t = arr
        xs.append(x)
        ys.append(y)
        ts.append(t)
        cids.append(np.full(len(x), cid, dtype=int))
        orders.append(np.full(len(x), zorder, dtype=int))

    # --- Cluster 6 (huge central purple mass + lower wing + detached small island) ---
    add(_blob(0.540, 0.605, 0.072, 0.072, -18, 12500, rng,
              t_range=(0.20, 0.78), t_dir=(0.4, -1.0),
              lobes=[(2, 0.14, 0.5), (3, 0.12, 1.1), (5, 0.05, 0.3)],
              scatter_frac=0.05, scatter_scale=1.55, power=0.50), 6, 3)
    add(_ribbon([(0.470, 0.625), (0.505, 0.575), (0.560, 0.555), (0.618, 0.525), (0.662, 0.502)],
                [0.032, 0.048, 0.046, 0.032, 0.010], 8500, rng,
                t_range=(0.55, 0.85), edge_sharp=0.8, scatter_frac=0.06, scatter_scale=1.7), 6, 3)
    add(_ribbon([(0.580, 0.565), (0.622, 0.540), (0.670, 0.525)],
                [0.038, 0.028, 0.008], 3500, rng,
                t_range=(0.68, 0.88), edge_sharp=0.8, scatter_frac=0.06, scatter_scale=1.6), 6, 3)
    add(_ribbon([(0.550, 0.535), (0.585, 0.495), (0.622, 0.468)],
                [0.024, 0.020, 0.006], 2400, rng,
                t_range=(0.70, 0.90), edge_sharp=0.75, scatter_frac=0.07, scatter_scale=1.9), 6, 3)
    # Small purple detached speck near left edge of 6
    add(_blob(0.402, 0.505, 0.009, 0.005, 10, 220, rng, t_range=(0.75, 0.88), power=0.5), 6, 3)
    # Small purple island 6 at bottom (above 23)
    add(_ribbon([(0.659, 0.197), (0.675, 0.184), (0.686, 0.172)],
                [0.006, 0.011, 0.005], 700, rng, t_range=(0.78, 0.94), edge_sharp=0.7), 6, 3)

    # --- Cluster 9 (vivid emerald green cap merging into upper-right of 6) ---
    add(_ribbon([(0.560, 0.642), (0.592, 0.678), (0.606, 0.724)],
                [0.036, 0.034, 0.007], 4800, rng,
                t_range=(0.14, 0.45), edge_sharp=0.7, scatter_frac=0.08, scatter_scale=1.8), 9, 4)
    add(_blob(0.598, 0.648, 0.033, 0.036, 15, 3600, rng,
              t_range=(0.18, 0.42), t_dir=(-0.2, -1.0),
              lobes=[(3, 0.16, -0.5), (4, 0.06, 0.8)],
              scatter_frac=0.09, scatter_scale=1.85), 9, 4)
    # Tiny green scatter bridging into 6 (giving authentic mixed border)
    add(_blob(0.555, 0.610, 0.036, 0.042, -15, 520, rng, t_range=(0.18, 0.55), power=0.65,
              scatter_frac=0.22, scatter_scale=1.35), 9, 5)
    # Tiny green speck under 6 near 8
    add(_blob(0.543, 0.483, 0.004, 0.007, -20, 120, rng, t_range=(0.25, 0.40)), 9, 5)

    # --- Cluster 8 (soft grey-lavender lobe under left of 6) ---
    add(_ribbon([(0.495, 0.530), (0.500, 0.478), (0.494, 0.425)],
                [0.029, 0.032, 0.015], 4500, rng,
                t_range=(0.35, 0.76), edge_sharp=0.80, scatter_frac=0.04, scatter_scale=1.5), 8, 3)
    add(_ribbon([(0.474, 0.472), (0.508, 0.440), (0.536, 0.478)],
                [0.014, 0.024, 0.016], 1800, rng,
                t_range=(0.50, 0.80), edge_sharp=0.78, scatter_frac=0.04), 8, 3)
    # Soft grey-purple intermix speckles inside upper-left waist of 6 (seen clearly in reference!)
    add(_blob(0.540, 0.602, 0.028, 0.040, -10, 950, rng,
              t_range=(0.22, 0.58), scatter_frac=0.18, scatter_scale=1.35, power=0.6), 8, 5)

    # --- Cluster 13 (pale lemon-yellow tapering arm extending up-left from 6) ---
    add(_ribbon([(0.525, 0.678), (0.498, 0.708), (0.462, 0.750)],
                [0.022, 0.013, 0.004], 1800, rng,
                t_range=(0.52, 0.74), edge_sharp=0.75, scatter_frac=0.09, scatter_scale=1.7), 13, 4)

    # --- Cluster 1 (huge orange-vermilion manifold lower right) ---
    add(_blob(0.778, 0.382, 0.072, 0.075, -12, 13000, rng,
              t_range=(0.06, 0.78), t_dir=(-0.3, -1.0),
              lobes=[(2, 0.16, 0.7), (3, 0.10, -0.4), (4, 0.05, 1.2)],
              scatter_frac=0.03, scatter_scale=1.45, power=0.48), 1, 3)
    # Broad lower-right extension and twin sharp downward tails
    add(_ribbon([(0.755, 0.345), (0.782, 0.295), (0.788, 0.242)],
                [0.034, 0.020, 0.004], 3200, rng,
                t_range=(0.55, 0.88), edge_sharp=0.85, scatter_frac=0.02), 1, 3)
    add(_ribbon([(0.798, 0.345), (0.810, 0.292), (0.805, 0.238)],
                [0.022, 0.015, 0.004], 2200, rng,
                t_range=(0.62, 0.90), edge_sharp=0.85, scatter_frac=0.02), 1, 3)
    # Orange bridge stretching leftward into cluster 5
    add(_ribbon([(0.715, 0.390), (0.755, 0.425), (0.790, 0.460)],
                [0.032, 0.038, 0.028], 4200, rng,
                t_range=(0.08, 0.52), edge_sharp=0.80, scatter_frac=0.05, scatter_scale=1.5), 1, 3)
    # Extra sage-olive faint patch at upper-left edge of 1 (matches reference detail)
    add(_blob(0.716, 0.440, 0.018, 0.015, 10, 420, rng, t_range=(0.12, 0.30), scatter_frac=0.2), 16, 4)

    # --- Cluster 3 (rich green-mixed population overlaid inside upper/middle 1, matches reference!) ---
    add(_ribbon([(0.720, 0.382), (0.760, 0.388), (0.800, 0.386), (0.826, 0.390)],
                [0.013, 0.018, 0.015, 0.009], 1050, rng,
                t_range=(0.22, 0.62), edge_sharp=0.55, scatter_frac=0.38, scatter_scale=1.85), 3, 5)
    add(_blob(0.785, 0.415, 0.038, 0.032, 12, 480, rng,
              t_range=(0.14, 0.55), scatter_frac=0.45, scatter_scale=1.6, power=0.65), 3, 5)
    # Slight purple/grey intermix speckles in the saddle between 5, 1, and 3
    add(_blob(0.725, 0.388, 0.034, 0.032, 0, 320, rng,
              t_range=(0.35, 0.68), scatter_frac=0.42, scatter_scale=1.6, power=0.65), 8, 5)

    # --- Cluster 5 (huge golden-yellow sweeping manifold) ---
    add(_ribbon([(0.478, 0.252), (0.530, 0.242), (0.578, 0.282), (0.635, 0.348), (0.708, 0.388)],
                [0.030, 0.046, 0.058, 0.056, 0.040], 13000, rng,
                t_range=(0.76, 0.24), edge_sharp=0.82, scatter_frac=0.03, scatter_scale=1.45), 5, 3)
    add(_ribbon([(0.542, 0.245), (0.580, 0.232), (0.618, 0.258), (0.655, 0.322)],
                [0.029, 0.032, 0.036, 0.038], 4600, rng,
                t_range=(0.72, 0.45), edge_sharp=0.82, scatter_frac=0.03, scatter_scale=1.45), 5, 3)
    # Slight speckled yellow transition into 1/3
    add(_blob(0.715, 0.398, 0.042, 0.036, 15, 650, rng,
              t_range=(0.25, 0.58), scatter_frac=0.30, scatter_scale=1.5, power=0.65), 5, 4)

    # --- Cluster 2 (deep royal blue-indigo curved blob nestled right of 5) ---
    add(_blob(0.674, 0.278, 0.039, 0.046, -15, 6200, rng,
              t_range=(0.66, 0.88), t_dir=(0.4, -0.9),
              lobes=[(2, 0.14, 0.2), (3, 0.08, 1.5)],
              scatter_frac=0.025, scatter_scale=1.35, power=0.46), 2, 4)
    add(_ribbon([(0.625, 0.278), (0.642, 0.318), (0.675, 0.330), (0.718, 0.324)],
                [0.017, 0.022, 0.020, 0.013], 2800, rng,
                t_range=(0.55, 0.82), edge_sharp=0.85, scatter_frac=0.02), 2, 4)
    # Tiny indigo dots sprinkled into border with 5 & 1 (authentic UMAP transition)
    add(_blob(0.692, 0.355, 0.040, 0.040, 0, 380, rng,
              t_range=(0.35, 0.72), scatter_frac=0.45, scatter_scale=1.6, power=0.7), 2, 5)

    # --- Cluster 7 (coral-red upper arch + red oval below 6 + red teardrop right of 2) ---
    add(_ribbon([(0.670, 0.655), (0.655, 0.695), (0.678, 0.735), (0.718, 0.742), (0.748, 0.712)],
                [0.022, 0.025, 0.025, 0.022, 0.012], 5200, rng,
                t_range=(0.68, 0.86), edge_sharp=0.8, scatter_frac=0.04, scatter_scale=1.6), 7, 3)
    # Salmon small extension tail to the right of 7 arch
    add(_ribbon([(0.752, 0.722), (0.772, 0.726), (0.786, 0.725)],
                [0.006, 0.007, 0.003], 320, rng, t_range=(0.74, 0.86), edge_sharp=0.75), 15, 3)
    # Red oval blob below 6 / right of 8
    add(_blob(0.573, 0.452, 0.027, 0.032, 22, 3200, rng,
              t_range=(0.72, 0.88), t_dir=(0.3, -1.0),
              lobes=[(2, 0.12, -0.4)], scatter_frac=0.04, scatter_scale=1.45), 7, 3)
    # Red teardrop near 2/1 bottom
    add(_blob(0.742, 0.270, 0.016, 0.019, 30, 1400, rng,
              t_range=(0.74, 0.90), lobes=[(2, 0.15, 0.4)], scatter_frac=0.04), 7, 3)

    # --- Cluster 17 (warm peach-orange needle crossing left of 7 + tiny green slash) ---
    add(_ribbon([(0.628, 0.742), (0.656, 0.710), (0.686, 0.678), (0.712, 0.646)],
                [0.009, 0.009, 0.007, 0.003], 1300, rng,
                t_range=(0.64, 0.82), edge_sharp=0.88, scatter_frac=0.02), 17, 6)
    add(_ribbon([(0.596, 0.762), (0.614, 0.746)], [0.003, 0.0022], 180, rng, t_range=(0.30, 0.48)), 28, 6)

    # --- Cluster 10 (two pink islands: top crescent + mid-right blob) ---
    add(_ribbon([(0.626, 0.788), (0.656, 0.812), (0.692, 0.818), (0.728, 0.828)],
                [0.014, 0.020, 0.018, 0.008], 2800, rng,
                t_range=(0.62, 0.82), edge_sharp=0.85, scatter_frac=0.02), 10, 3)
    add(_blob(0.764, 0.658, 0.027, 0.022, -10, 2200, rng,
              t_range=(0.74, 0.88), lobes=[(3, 0.14, 0.4)], scatter_frac=0.06, scatter_scale=1.5), 10, 3)

    # --- Cluster 11 (deep forest green arch + upward spike) ---
    add(_ribbon([(0.745, 0.525), (0.778, 0.558), (0.826, 0.564), (0.874, 0.542)],
                [0.017, 0.021, 0.020, 0.014], 4200, rng,
                t_range=(0.86, 0.99), edge_sharp=0.86, scatter_frac=0.02), 11, 3)
    add(_ribbon([(0.812, 0.564), (0.814, 0.594), (0.808, 0.622)],
                [0.013, 0.009, 0.004], 1100, rng, t_range=(0.88, 0.98), edge_sharp=0.85), 11, 3)

    # --- Cluster 12 (three sky-blue islands: mid blade, left wedge, far-right bean) ---
    add(_ribbon([(0.706, 0.492), (0.726, 0.534), (0.745, 0.576), (0.754, 0.602)],
                [0.003, 0.008, 0.009, 0.003], 1150, rng, t_range=(0.76, 0.92), edge_sharp=0.82), 12, 3)
    add(_ribbon([(0.402, 0.422), (0.425, 0.394), (0.448, 0.375)],
                [0.005, 0.014, 0.013], 1250, rng, t_range=(0.18, 0.34), edge_sharp=0.8), 12, 3)
    add(_blob(0.436, 0.365, 0.016, 0.022, 18, 700, rng, t_range=(0.20, 0.36), lobes=[(3, 0.14, 1.0)]), 12, 3)
    add(_ribbon([(0.884, 0.296), (0.903, 0.308), (0.908, 0.338)],
                [0.008, 0.015, 0.010], 1200, rng, t_range=(0.68, 0.84), edge_sharp=0.82), 12, 3)

    # --- Cluster 14 (dark chestnut brown diagonal crescent bottom-right) ---
    add(_ribbon([(0.824, 0.172), (0.854, 0.194), (0.878, 0.228)],
                [0.004, 0.015, 0.009], 1500, rng, t_range=(0.86, 0.98), edge_sharp=0.82), 14, 3)

    # --- Cluster 15 (soft salmon-pink teardrop far left) ---
    add(_blob(0.340, 0.408, 0.013, 0.022, 12, 850, rng,
              t_range=(0.74, 0.88), lobes=[(2, 0.12, 0.4)], scatter_frac=0.03), 15, 3)

    # --- Cluster 16 (soft sage-green thin curved arc far right) ---
    add(_ribbon([(0.868, 0.396), (0.896, 0.408), (0.916, 0.428), (0.922, 0.448)],
                [0.003, 0.005, 0.005, 0.002], 620, rng, t_range=(0.25, 0.44), edge_sharp=0.85), 16, 3)

    # --- Cluster 18 (vivid cyan slanted blade lower-left) ---
    add(_ribbon([(0.365, 0.295), (0.382, 0.326), (0.400, 0.362)],
                [0.006, 0.013, 0.006], 1150, rng, t_range=(0.64, 0.82), edge_sharp=0.82), 18, 3)

    # --- Cluster 19 (vivid magenta hook upper-right) ---
    add(_ribbon([(0.858, 0.628), (0.874, 0.642), (0.880, 0.664), (0.876, 0.680)],
                [0.003, 0.004, 0.004, 0.002], 420, rng, t_range=(0.78, 0.94), edge_sharp=0.85), 19, 3)

    # --- Cluster 20 (bright teal small fan right of left-12) ---
    add(_ribbon([(0.456, 0.380), (0.474, 0.376), (0.492, 0.388)],
                [0.010, 0.011, 0.005], 850, rng, t_range=(0.30, 0.56), edge_sharp=0.8), 20, 3)

    # --- Cluster 21 (tiny vivid red slash right of 1) ---
    add(_ribbon([(0.826, 0.278), (0.831, 0.260), (0.836, 0.244)],
                [0.004, 0.004, 0.002], 320, rng, t_range=(0.76, 0.90), edge_sharp=0.85), 21, 3)

    # --- Cluster 22 (thin deep violet diagonal filament joining lower-left to 6) ---
    add(_ribbon([(0.336, 0.338), (0.375, 0.398), (0.415, 0.455), (0.455, 0.510)],
                [0.006, 0.004, 0.004, 0.005], 1100, rng, t_range=(0.14, 0.68), edge_sharp=0.85), 22, 4)
    # tiny purple speck bridging left edge
    add(_ribbon([(0.440, 0.495), (0.470, 0.525)], [0.006, 0.010], 450, rng, t_range=(0.55, 0.78)), 6, 3)

    # --- Cluster 23 (tiny olive-brown wedge bottom) ---
    add(_ribbon([(0.662, 0.125), (0.665, 0.142), (0.668, 0.156)],
                [0.003, 0.006, 0.004], 320, rng, t_range=(0.72, 0.88), edge_sharp=0.82), 23, 3)

    # --- Cluster 24 (tiny dark slate-teal slash bottom) ---
    add(_ribbon([(0.553, 0.128), (0.562, 0.118), (0.571, 0.106)],
                [0.004, 0.0035, 0.002], 240, rng, t_range=(0.14, 0.32), edge_sharp=0.85), 24, 3)

    # --- Cluster 25 (tiny dark maroon-brown & orange needles tucked between 18 and left-12) ---
    add(_ribbon([(0.421, 0.304), (0.431, 0.328), (0.442, 0.352)],
                [0.0025, 0.005, 0.004], 420, rng, t_range=(0.82, 0.96), edge_sharp=0.85), 25, 5)
    add(_ribbon([(0.443, 0.348), (0.448, 0.368), (0.451, 0.386)],
                [0.0025, 0.003, 0.002], 200, rng, t_range=(0.66, 0.80), edge_sharp=0.85), 27, 6)

    # --- Cluster 26 (tiny brown speck under 19) ---
    add(_blob(0.867, 0.616, 0.0035, 0.0045, 25, 90, rng, t_range=(0.76, 0.90)), 26, 3)

    # --- Cluster 4 (tiny lilac-purple speck + light lavender tiny arc bottom-right of 2) ---
    add(_blob(0.719, 0.194, 0.006, 0.008, -10, 240, rng, t_range=(0.72, 0.88), scatter_frac=0.22), 4, 3)
    add(_ribbon([(0.708, 0.224), (0.720, 0.222), (0.731, 0.214)],
                [0.003, 0.004, 0.003], 220, rng, t_range=(0.62, 0.78), edge_sharp=0.8), 41, 3)

    # Tiny orange dot at top-left edge of 9/6 matching reference detail
    add(_blob(0.517, 0.666, 0.009, 0.008, -15, 320, rng, t_range=(0.65, 0.80), scatter_frac=0.18), 1, 5)

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    t_all = np.concatenate(ts)
    c_all = np.concatenate(cids)
    z_all = np.concatenate(orders)

    # Sort primarily by z-order then shuffle inside each z-layer for realistic intermixing
    perm = rng.permutation(len(x_all))
    z_p = z_all[perm]
    stable = np.argsort(z_p, kind="mergesort")
    idx = perm[stable]
    return x_all[idx], y_all[idx], t_all[idx], c_all[idx]


def main():
    cluster_colors, time_cmap = _resolve_colors()
    x, y, t_val, cid = _build_manifold()

    # Exact reference aspect ratio (537 x 442)
    fig = plt.figure(figsize=(5.37, 4.42), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Subtle nearly-invisible corner anchor so bbox_inches="tight" locks exact canvas AR
    ax.add_patch(Rectangle((0.002, 0.002), 0.996, 0.996,
                           fill=False, edgecolor="#FEFEFE", linewidth=0.25, zorder=0))

    # -----------------------------------------------------------------------
    # 1. Main UMAP scatter (colored by discrete cluster ID 1..26)
    # -----------------------------------------------------------------------
    rgb_arr = np.array([to_rgb(cluster_colors[int(k)]) for k in cid])
    ax.scatter(x, y, c=rgb_arr, s=1.05, marker="o", linewidths=0, edgecolors="none",
               rasterized=True, zorder=2)

    # Crisp cluster ID labels with white halo (exact island placements, zero overlap)
    halo = [pe.withStroke(linewidth=2.5, foreground="#FFFFFF")]
    label_positions = [
        ("1",  0.770, 0.328),
        ("2",  0.674, 0.278),
        ("3",  0.802, 0.376),
        ("4",  0.733, 0.165),
        ("5",  0.588, 0.318),
        ("6",  0.584, 0.562),
        ("6",  0.644, 0.205),
        ("7",  0.676, 0.708),
        ("8",  0.506, 0.486),
        ("9",  0.605, 0.662),
        ("10", 0.664, 0.818),
        ("10", 0.766, 0.658),
        ("11", 0.812, 0.568),
        ("12", 0.722, 0.574),
        ("12", 0.433, 0.408),
        ("12", 0.880, 0.328),
        ("13", 0.464, 0.715),
        ("14", 0.870, 0.155),
        ("15", 0.336, 0.422),
        ("16", 0.892, 0.456),
        ("17", 0.635, 0.748),
        ("18", 0.386, 0.264),
        ("19", 0.855, 0.658),
        ("20", 0.496, 0.352),
        ("21", 0.853, 0.264),
        ("22", 0.322, 0.312),
        ("23", 0.697, 0.125),
        ("24", 0.586, 0.148),
        ("25", 0.448, 0.299),
        ("26", 0.888, 0.598),
    ]
    for txt, lx, ly in label_positions:
        ax.text(lx, ly, txt, fontsize=10.5, fontweight="normal", color="#111111",
                ha="center", va="center", path_effects=halo, zorder=8)

    # -----------------------------------------------------------------------
    # 2. Panel label "c" (top-left)
    # -----------------------------------------------------------------------
    ax.text(0.095, 0.895, "c", fontsize=17.5, fontweight="bold", color="#111111",
            ha="center", va="center", zorder=9)

    # -----------------------------------------------------------------------
    # 3. Circular dashed inset (same UMAP manifold colored by continuous stage)
    # -----------------------------------------------------------------------
    cx_in, cy_in = 0.216, 0.707
    r_iso = 0.180  # in normalized y-units (true circle on screen)
    rx_in = r_iso / AR
    ry_in = r_iso

    # Use axes-scaled Ellipse to guarantee a crisp true circle on screen
    from matplotlib.patches import Ellipse
    inset_circle = Ellipse((cx_in, cy_in), width=2.0 * rx_in, height=2.0 * ry_in,
                           facecolor="#FFFFFF", edgecolor="#1A1A1A",
                           linewidth=0.95, linestyle=(0, (5.5, 4.5)), zorder=4)
    ax.add_patch(inset_circle)

    # Map main UMAP coords into the circular inset
    x_min, x_max = 0.32, 0.93
    y_min, y_max = 0.11, 0.84
    xc_m = 0.5 * (x_min + x_max)
    yc_m = 0.5 * (y_min + y_max)
    scale_in = 0.375
    x_in = cx_in + (x - xc_m) * scale_in
    y_in = cy_in + (y - yc_m) * scale_in * 1.05

    # Subsample slightly for super crisp, non-muddy inset dots
    step = 2
    t_colors = time_cmap(t_val[::step])
    pts_in = ax.scatter(x_in[::step], y_in[::step], c=t_colors, s=0.45, marker="o",
                        linewidths=0, edgecolors="none", rasterized=True, zorder=5)
    pts_in.set_clip_path(inset_circle)

    # -----------------------------------------------------------------------
    # 4. Vertical colorbar legend (domain-desensitized Chinese stage labels)
    # -----------------------------------------------------------------------
    cb_x0, cb_x1 = 0.086, 0.116
    cb_y0, cb_y1 = 0.194, 0.484
    grad = np.linspace(1.0, 0.0, 256).reshape(256, 1)  # origin=lower -> top=0.0 (blue), bottom=1.0 (crimson)
    ax.imshow(time_cmap(grad), aspect="auto",
              extent=[cb_x0, cb_x1, cb_y0, cb_y1], origin="lower",
              interpolation="bilinear", zorder=6)

    # Subtle white dotted horizontal separators along the 8 stage ticks
    stage_labels = [
        "阶段0–1",
        "阶段2",
        "阶段3",
        "阶段4",
        "阶段5",
        "阶段6",
        "阶段7",
        "终态",
    ]
    n_st = len(stage_labels)
    tick_ys = np.linspace(cb_y1 - 0.017, cb_y0 + 0.017, n_st)
    for idx_t, ty in enumerate(tick_ys):
        if idx_t < n_st - 1:
            sep_y = 0.5 * (ty + tick_ys[idx_t + 1])
            ax.plot([cb_x0, cb_x1], [sep_y, sep_y], color="#FFFFFF",
                    linewidth=0.75, linestyle=(0, (1.5, 2.2)), zorder=7)
        ax.text(cb_x1 + 0.008, ty, stage_labels[idx_t], fontsize=8.8,
                color="#1A1A1A", ha="left", va="center", zorder=8)

    # -----------------------------------------------------------------------
    # 5. Bottom-left L-shaped coordinate arrows (UMAP 1 / UMAP 2)
    # -----------------------------------------------------------------------
    ax0, ay0 = 0.262, 0.115
    # Horizontal arrow
    arr_x = FancyArrowPatch((ax0 - 0.006, ay0), (ax0 + 0.068, ay0),
                            arrowstyle="-|>,head_length=4.5,head_width=2.6",
                            color="#111111", linewidth=1.15, zorder=8)
    # Vertical arrow
    arr_y = FancyArrowPatch((ax0, ay0 - 0.008), (ax0, ay0 + 0.095),
                            arrowstyle="-|>,head_length=4.5,head_width=2.6",
                            color="#111111", linewidth=1.15, zorder=8)
    ax.add_patch(arr_x)
    ax.add_patch(arr_y)

    ax.text(ax0 + 0.072, ay0, "UMAP 1", fontsize=10.5, color="#111111",
            ha="left", va="center", zorder=8)
    ax.text(ax0 + 0.036, ay0 + 0.112, "UMAP 2", fontsize=10.5, color="#111111",
            ha="center", va="bottom", zorder=8)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
