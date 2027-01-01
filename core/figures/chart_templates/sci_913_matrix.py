# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion, gaussian_filter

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


# Exact reference palette matching C1..C12 swatches
DEFAULT_COLORS = [
    "#1438B8",  # C1  - royal blue
    "#6B7345",  # C2  - olive green-grey
    "#C90D3E",  # C3  - crimson red
    "#7CCB54",  # C4  - bright lime green
    "#856BD2",  # C5  - lavender purple
    "#64BF90",  # C6  - mint green
    "#F6945C",  # C7  - peach orange
    "#944872",  # C8  - muted plum / mauve
    "#A2523D",  # C9  - terracotta brown
    "#060606",  # C10 - black
    "#78C8F7",  # C11 - sky blue
    "#C2B90A",  # C12 - mustard yellow
]


def _resolve_colors(n: int = 12) -> list[str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        base = list(get_palette("auto"))
        if len(base) >= n:
            return base[:n]
        # Interpolate/extend deterministically from supplied discrete colors
        from matplotlib.colors import LinearSegmentedColormap, to_hex
        if len(base) == 1:
            base = [base[0], "#222222", "#DDDDDD"]
        cmap = LinearSegmentedColormap.from_list("custom_ext", base, N=256)
        out = list(base)
        idx_extra = np.linspace(0.08, 0.92, max(1, n - len(base)))
        for t in idx_extra:
            out.append(to_hex(cmap(float(t))))
        return out[:n]

    if cmap_env:
        from matplotlib.colors import to_hex
        cmap = plt.get_cmap(cmap_env)
        # Shuffle order slightly so adjacent dominant classes (C1, C3, C8, C11, C12) stay high-contrast
        ts = np.linspace(0.06, 0.94, n)
        order = [0, 5, 10, 2, 7, 11, 3, 8, 1, 6, 4, 9]
        return [to_hex(cmap(float(ts[order[i]]))) for i in range(n)]

    return DEFAULT_COLORS[:n]


def _fbm(rng: np.random.Generator, h: int, w: int, sigmas: list[float], weights: list[float]) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    for s, wt in zip(sigmas, weights):
        field = gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), sigma=s)
        std = float(np.std(field))
        if std > 1e-6:
            field /= std
        acc += wt * field
    std = float(np.std(acc))
    if std > 1e-6:
        acc /= std
    return acc


def _ellipse_mask(xx: np.ndarray, yy: np.ndarray, cx: float, cy: float, rx: float, ry: float, angle: float = 0.0) -> np.ndarray:
    ca, sa = np.cos(angle), np.sin(angle)
    dx = xx - cx
    dy = yy - cy
    xr = ca * dx + sa * dy
    yr = -sa * dx + ca * dy
    return (xr / rx) ** 2 + (yr / ry) ** 2


def _polyline_dist(xx: np.ndarray, yy: np.ndarray, pts: list[tuple[float, float]]) -> np.ndarray:
    d2 = np.full(xx.shape, 1e9, dtype=np.float32)
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        vx, vy = x1 - x0, y1 - y0
        vv = vx * vx + vy * vy + 1e-12
        t = ((xx - x0) * vx + (yy - y0) * vy) / vv
        t = np.clip(t, 0.0, 1.0)
        px = x0 + t * vx
        py = y0 + t * vy
        cur = (xx - px) ** 2 + (yy - py) ** 2
        d2 = np.minimum(d2, cur)
    return np.sqrt(d2)


def _generate_mosaic_points(seed: int = 2026):
    rng = np.random.default_rng(seed)
    res = 420
    xs = np.linspace(-1.05, 1.05, res, dtype=np.float32)
    ys = np.linspace(-1.05, 1.05, res, dtype=np.float32)
    xx, yy = np.meshgrid(xs, ys)

    # Slightly organic rounded disc silhouette mimicking the reference shape
    theta = np.arctan2(yy, xx)
    r_base = (
        0.92
        + 0.032 * np.cos(2.0 * theta - 0.5)
        + 0.025 * np.sin(3.0 * theta + 0.35)
        - 0.028 * np.exp(-((theta - 0.25) / 0.45) ** 2)   # gentle right indent
        - 0.025 * np.exp(-((theta - 2.35) / 0.40) ** 2)   # gentle upper-left indent
        + 0.030 * np.exp(-((theta + 2.85) / 0.38) ** 2)   # mid-left bulge
    )
    # Slight vertical elongation to match frame
    rr = np.sqrt((xx / 0.99) ** 2 + (yy / 1.02) ** 2)
    edge_noise = 0.032 * _fbm(rng, res, res, [14.0, 6.0, 2.5], [0.55, 0.30, 0.15])
    # Extra scallop indentation on upper-right edge around theta ~ 0.1..0.5
    ur_notch = 0.105 * np.exp(-((xx - 0.78) / 0.18) ** 2 - ((yy - 0.18) / 0.22) ** 2)
    in_disc = rr + edge_noise + ur_notch < r_base

    # Slightly carve lower-left corner outside arch
    ll_trim = _ellipse_mask(xx, yy, -0.78, -0.78, 0.34, 0.28, 0.6) < 1.0
    in_disc &= ~ll_trim

    # Multi-scale organic noise fields
    n_coarse = _fbm(rng, res, res, [16.0, 8.0], [0.65, 0.35])
    n_med = _fbm(rng, res, res, [7.5, 3.2], [0.60, 0.40])
    n_fine = _fbm(rng, res, res, [2.6, 1.2], [0.60, 0.40])
    n_micro = _fbm(rng, res, res, [1.4, 0.65], [0.55, 0.45])
    n_c8_hole = _fbm(rng, res, res, [5.5, 2.4, 1.0], [0.50, 0.32, 0.18])
    n_islands = _fbm(rng, res, res, [8.5, 4.0, 1.8], [0.50, 0.32, 0.18])

    # Cluster grid: -1 = empty white background, 0..11 = C1..C12
    grid = np.full((res, res), -1, dtype=np.int16)

    # 1. Dominant C8 (index 7, mauve/plum) covering upper & middle tissue matrix with porous voids
    c8_region = in_disc & (yy > -0.36 + 0.16 * n_coarse)
    # Also subtle lower rim hugging under the bottom blue arch
    c8_bottom_rim = in_disc & (
        (_polyline_dist(xx, yy, [(-0.08, -0.90), (0.14, -0.85), (0.36, -0.80), (0.50, -0.70)]) < 0.085 + 0.025 * n_fine)
        | (_ellipse_mask(xx, yy, 0.20, -0.83, 0.28, 0.11, 0.15) < 1.0 + 0.25 * n_med)
    )
    c8_solid = (c8_region | c8_bottom_rim) & (n_c8_hole > -0.62)
    # Add slightly denser upper cap & mid bands with small white lumens
    c8_pores = (n_fine > 1.15) | ((n_med < -1.18) & (n_c8_hole < 0.10))
    c8_solid &= ~c8_pores
    grid[c8_solid] = 7

    # 2. Dramatic lower & central branching C1 (index 0, royal blue) sinuous ribbon architecture
    w_jit = 0.022 * n_fine + 0.015 * n_med
    spine_pts = [
        (-0.01, 0.30), (0.04, 0.22), (0.01, 0.11), (-0.06, -0.01),
        (-0.02, -0.13), (0.07, -0.24), (0.02, -0.38), (-0.05, -0.50),
    ]
    left_arch_pts = [
        (-0.36, -0.36), (-0.49, -0.45), (-0.54, -0.61), (-0.45, -0.76),
        (-0.33, -0.82), (-0.24, -0.72), (-0.27, -0.56), (-0.12, -0.48),
    ]
    left_inner_pts = [
        (-0.46, -0.52), (-0.30, -0.50), (-0.18, -0.42), (-0.03, -0.40),
        (0.08, -0.52), (-0.06, -0.62), (-0.22, -0.62),
    ]
    right_lobe_pts = [
        (0.10, -0.32), (0.26, -0.31), (0.37, -0.43), (0.48, -0.55),
        (0.45, -0.68), (0.29, -0.62), (0.17, -0.48), (0.10, -0.34),
    ]
    right_arm_pts = [
        (0.28, -0.36), (0.46, -0.38), (0.58, -0.48), (0.56, -0.60),
    ]
    bottom_crest_pts = [
        (-0.15, -0.88), (-0.04, -0.76), (0.10, -0.71), (0.27, -0.68),
        (0.41, -0.72), (0.49, -0.66),
    ]
    mid_bridge_pts = [
        (-0.19, -0.66), (-0.09, -0.69), (0.04, -0.62), (0.16, -0.60),
        (0.26, -0.53), (0.34, -0.50),
    ]

    d_spine = _polyline_dist(xx, yy, spine_pts)
    d_la = _polyline_dist(xx, yy, left_arch_pts)
    d_li = _polyline_dist(xx, yy, left_inner_pts)
    d_rl = _polyline_dist(xx, yy, right_lobe_pts)
    d_ra = _polyline_dist(xx, yy, right_arm_pts)
    d_bc = _polyline_dist(xx, yy, bottom_crest_pts)
    d_mb = _polyline_dist(xx, yy, mid_bridge_pts)

    c1_mask = in_disc & (
        (d_spine < 0.048 + w_jit)
        | (d_la < 0.044 + w_jit)
        | (d_li < 0.036 + 0.018 * n_fine)
        | (d_rl < 0.056 + w_jit)
        | (d_ra < 0.034 + 0.018 * n_fine)
        | (d_bc < 0.042 + w_jit)
        | (d_mb < 0.032 + 0.016 * n_fine)
    )
    # Dense fill pocket in lower-right blue basin
    c1_basin = in_disc & (_ellipse_mask(xx, yy, 0.25, -0.50, 0.22, 0.16, -0.35) < 1.0 + 0.30 * n_med)
    c1_mask |= c1_basin

    # Carve dramatic sinuous white sinusoids / cavities inside and around lower C1 folds
    white_cavities = (
        (_ellipse_mask(xx, yy, -0.58, -0.38, 0.14, 0.11, 0.4) < 1.0 + 0.28 * n_fine)
        | (_ellipse_mask(xx, yy, -0.38, -0.66, 0.095, 0.060, -0.25) < 1.0 + 0.25 * n_fine)
        | (_ellipse_mask(xx, yy, -0.24, -0.82, 0.105, 0.065, 0.20) < 1.0 + 0.25 * n_fine)
        | (_ellipse_mask(xx, yy, 0.03, -0.78, 0.135, 0.065, 0.10) < 1.0 + 0.25 * n_fine)
        | (_ellipse_mask(xx, yy, 0.22, -0.74, 0.110, 0.045, 0.18) < 1.0 + 0.25 * n_fine)
        | (_ellipse_mask(xx, yy, -0.02, -0.56, 0.115, 0.065, -0.15) < 1.0 + 0.28 * n_fine)
        | (_ellipse_mask(xx, yy, 0.13, -0.50, 0.085, 0.055, 0.30) < 1.0 + 0.25 * n_fine)
        | (_ellipse_mask(xx, yy, 0.36, -0.60, 0.085, 0.045, -0.35) < 1.0 + 0.22 * n_fine)
        | (_ellipse_mask(xx, yy, -0.66, -0.18, 0.14, 0.09, -0.35) < 1.0 + 0.30 * n_fine)
        | (_ellipse_mask(xx, yy, -0.16, 0.24, 0.10, 0.07, 0.20) < 1.0 + 0.30 * n_fine)
        | (_ellipse_mask(xx, yy, 0.42, 0.05, 0.11, 0.07, -0.30) < 1.0 + 0.30 * n_fine)
    )
    # Clear lower area beneath C8 boundary before stamping C1 & cavities
    lower_void = in_disc & (yy < -0.30 + 0.12 * n_coarse) & (~c8_bottom_rim)
    grid[lower_void] = -1
    grid[c1_mask] = 0
    grid[white_cavities & (yy < -0.25)] = -1
    # Punch crisp micro-voids inside thick lower blue mass
    blue_voids = (grid == 0) & (n_micro < -1.10) & (n_med < 0.0)
    grid[blue_voids] = -1

    # 3. C3 (index 2, crimson red) characteristic domains
    # (a) Central-left stippled crimson fan between left arch & central blue spine
    c3_center_prob = np.exp(-((xx + 0.22) / 0.15) ** 2 - ((yy + 0.23) / 0.14) ** 2)
    c3_center = in_disc & (c3_center_prob + 0.18 * n_fine > 0.48) & (grid != 0)
    # (b) Far-left airy crimson rim
    c3_left_prob = np.exp(-((xx + 0.84) / 0.16) ** 2 - ((yy - 0.02) / 0.34) ** 2)
    c3_left = in_disc & (c3_left_prob + 0.22 * n_fine > 0.44) & (rr > 0.62)
    # (c) Mid-right crimson lobe
    c3_right_prob = np.exp(-((xx - 0.70) / 0.16) ** 2 - ((yy + 0.06) / 0.14) ** 2)
    c3_right = in_disc & (c3_right_prob + 0.20 * n_fine > 0.46)
    # (d) Minor scattered crimson patches in upper-mid & lower folds
    c3_minor = (
        (_ellipse_mask(xx, yy, 0.36, -0.18, 0.09, 0.07, 0.4) < 1.0 + 0.4 * n_fine)
        | (_ellipse_mask(xx, yy, -0.37, -0.44, 0.07, 0.05, 0.1) < 1.0 + 0.35 * n_fine)
        | (_ellipse_mask(xx, yy, -0.60, 0.35, 0.07, 0.05, -0.3) < 1.0 + 0.35 * n_fine)
    ) & in_disc

    grid[c3_center | c3_left | c3_right | c3_minor] = 2

    # 4. C11 (index 10, sky blue) islands: prominent top cap of central spine + lower spine + periphery
    c11_spots = [
        (-0.04, 0.19, 0.105, 0.068, 0.15),   # iconic top cap on spine
        (0.05, -0.02, 0.055, 0.075, -0.25),  # mid-spine sky-blue patch
        (-0.03, -0.28, 0.052, 0.060, 0.20),  # lower spine pocket
        (-0.27, -0.04, 0.072, 0.052, 0.30),  # mid-left island
        (-0.56, -0.60, 0.078, 0.088, -0.20), # bottom-left island
        (-0.14, 0.78, 0.062, 0.045, 0.10),   # top edge island
        (0.24, 0.46, 0.052, 0.060, 0.40),    # upper-right island
        (0.32, 0.62, 0.042, 0.040, -0.20),
        (0.46, -0.10, 0.042, 0.045, 0.10),
        (-0.48, 0.28, 0.045, 0.038, -0.35),
        (-0.76, -0.36, 0.040, 0.050, 0.20),
        (0.16, 0.32, 0.038, 0.032, 0.00),
        (-0.34, 0.48, 0.035, 0.032, 0.20),
        (0.56, 0.32, 0.034, 0.032, -0.20),
    ]
    c11_mask = np.zeros((res, res), dtype=bool)
    for cx, cy, rx, ry, ang in c11_spots:
        c11_mask |= _ellipse_mask(xx, yy, cx, cy, rx, ry, ang) < 1.0 + 0.32 * n_fine
    grid[in_disc & c11_mask] = 10

    # 5. C12 (index 11, mustard yellow) scattered patches in upper-left, lower-left, lower-right & C8 matrix
    c12_spots = [
        (-0.54, 0.62, 0.095, 0.060, 0.40),
        (-0.62, 0.50, 0.065, 0.052, -0.30),
        (-0.32, 0.54, 0.055, 0.042, 0.20),
        (-0.14, 0.46, 0.048, 0.048, -0.10),
        (0.06, 0.48, 0.045, 0.042, 0.25),
        (0.32, 0.52, 0.046, 0.042, -0.20),
        (0.50, 0.46, 0.048, 0.040, 0.30),
        (-0.38, 0.14, 0.045, 0.042, -0.15),
        (-0.58, 0.02, 0.052, 0.040, 0.25),
        (-0.74, -0.02, 0.048, 0.044, 0.10),
        (-0.64, -0.38, 0.062, 0.052, -0.30),
        (-0.46, -0.78, 0.058, 0.042, 0.35),
        (-0.26, -0.12, 0.045, 0.036, 0.10),
        (0.34, 0.12, 0.042, 0.042, 0.25),
        (0.68, -0.44, 0.072, 0.060, -0.20),
        (0.56, -0.58, 0.055, 0.050, 0.30),
        (0.76, -0.34, 0.052, 0.044, 0.15),
        (-0.08, 0.64, 0.045, 0.038, 0.15),
        (0.18, 0.72, 0.040, 0.036, -0.20),
        (0.58, 0.62, 0.038, 0.034, 0.10),
    ]
    c12_mask = np.zeros((res, res), dtype=bool)
    for cx, cy, rx, ry, ang in c12_spots:
        c12_mask |= _ellipse_mask(xx, yy, cx, cy, rx, ry, ang) < 1.0 + 0.34 * n_fine
    grid[in_disc & c12_mask & (grid != 0)] = 11

    # 6. C9 (index 8, terracotta brown) distinctive ring/annulus left of center + several clusters
    d_ring = _ellipse_mask(xx, yy, -0.18, -0.07, 0.078, 0.088, 0.12)
    c9_ring = (d_ring < 1.0 + 0.22 * n_fine) & (d_ring > 0.22 + 0.10 * n_fine)
    c9_spots = [
        (-0.34, 0.60, 0.065, 0.048, -0.20),
        (0.18, -0.02, 0.058, 0.065, 0.30),
        (0.12, -0.18, 0.050, 0.048, -0.15),
        (0.42, -0.16, 0.042, 0.040, 0.10),
        (-0.28, -0.34, 0.045, 0.038, 0.20),
        (-0.78, 0.22, 0.048, 0.038, -0.30),
        (0.06, 0.34, 0.040, 0.035, 0.20),
        (0.52, -0.26, 0.044, 0.036, -0.10),
        (-0.14, -0.24, 0.038, 0.035, 0.00),
    ]
    c9_mask = c9_ring.copy()
    for cx, cy, rx, ry, ang in c9_spots:
        c9_mask |= _ellipse_mask(xx, yy, cx, cy, rx, ry, ang) < 1.0 + 0.35 * n_fine
    grid[in_disc & c9_mask] = 8

    # 7. C4 (index 3, lime green), C2 (index 1, olive), C7 (index 6, peach), C5 (index 4, lavender),
    #    C6 (index 5, mint), C10 (index 9, black) - smaller authentic pockets
    small_specs = [
        # (class_idx, cx, cy, rx, ry, angle)
        (3, -0.30, -0.44, 0.040, 0.030, 0.3),
        (3, -0.14, -0.42, 0.035, 0.030, -0.2),
        (3, 0.42, -0.48, 0.042, 0.032, 0.2),
        (3, 0.56, -0.36, 0.040, 0.034, -0.3),
        (3, 0.72, -0.40, 0.038, 0.032, 0.1),
        (3, 0.26, -0.26, 0.034, 0.030, 0.4),
        (3, -0.60, -0.46, 0.032, 0.028, 0.0),
        (3, -0.46, -0.66, 0.032, 0.028, 0.2),
        (3, 0.06, -0.62, 0.032, 0.028, -0.2),
        (3, 0.32, 0.38, 0.030, 0.026, 0.3),
        (1, 0.24, -0.10, 0.040, 0.032, -0.2),
        (1, -0.10, -0.14, 0.034, 0.028, 0.2),
        (1, 0.48, -0.28, 0.036, 0.028, -0.3),
        (1, -0.48, 0.12, 0.032, 0.028, 0.1),
        (1, 0.34, 0.68, 0.028, 0.026, 0.0),
        (1, -0.24, 0.36, 0.030, 0.025, 0.2),
        (1, 0.12, -0.44, 0.032, 0.026, -0.1),
        (1, -0.70, 0.12, 0.030, 0.026, 0.3),
        (6, -0.09, -0.16, 0.030, 0.028, 0.0),
        (6, -0.16, -0.30, 0.028, 0.026, 0.2),
        (6, 0.16, -0.26, 0.032, 0.026, -0.2),
        (6, -0.38, -0.24, 0.028, 0.024, 0.1),
        (6, 0.04, 0.06, 0.026, 0.024, 0.3),
        (6, 0.32, 0.02, 0.026, 0.024, -0.1),
        (6, -0.66, 0.24, 0.026, 0.024, 0.2),
        (6, -0.26, -0.58, 0.028, 0.022, -0.2),
        (6, 0.56, -0.46, 0.026, 0.022, 0.0),
        (6, 0.22, -0.72, 0.026, 0.020, 0.2),
        (4, -0.10, 0.04, 0.026, 0.024, 0.0),
        (4, 0.20, -0.36, 0.025, 0.024, 0.2),
        (4, -0.42, -0.12, 0.026, 0.022, -0.2),
        (4, 0.44, 0.24, 0.024, 0.022, 0.1),
        (4, -0.18, 0.62, 0.024, 0.022, 0.3),
        (4, 0.06, -0.74, 0.022, 0.020, 0.0),
        (5, -0.20, -0.46, 0.026, 0.024, 0.1),
        (5, 0.34, -0.52, 0.025, 0.022, -0.2),
        (5, -0.52, -0.28, 0.024, 0.022, 0.3),
        (5, 0.02, 0.26, 0.024, 0.022, 0.0),
        (5, 0.40, -0.02, 0.022, 0.022, 0.2),
        (5, -0.34, 0.30, 0.022, 0.020, -0.1),
        # Rare crisp C10 black specks
        (9, -0.36, -0.46, 0.028, 0.024, 0.2),
        (9, 0.64, -0.31, 0.026, 0.020, -0.2),
        (9, 0.20, -0.46, 0.018, 0.018, 0.0),
        (9, -0.58, -0.50, 0.018, 0.016, 0.3),
    ]
    for cls_idx, cx, cy, rx, ry, ang in small_specs:
        m = in_disc & (_ellipse_mask(xx, yy, cx, cy, rx, ry, ang) < 1.0 + 0.38 * n_fine)
        grid[m] = cls_idx

    # Add subtle speckled noise along boundaries & sparse scatter of micro-islands
    extra_c8_holes = (grid == 7) & (n_islands < -1.05) & (n_fine < 0.15)
    grid[extra_c8_holes] = -1

    # Add natural organic stipple erosion on the outer C8 & C3 zones so dots look authentic
    rand_u = rng.random((res, res), dtype=np.float32)
    # Keep spine/blue ridges fairly solid, but stipple outer crimson and matrix fringes
    erode_c3_left = (grid == 2) & (xx < -0.62) & (rand_u < 0.56)
    erode_c3_center = (grid == 2) & (xx > -0.42) & (xx < -0.05) & (yy > -0.42) & (yy < -0.06) & (rand_u < 0.42)
    erode_c3_right = (grid == 2) & (xx > 0.54) & (rand_u < 0.26)
    grid[erode_c3_left | erode_c3_center | erode_c3_right] = -1

    # Create thin white border fissures around some embedded islands (characteristic tissue mosaic gaps)
    # Gently erode edge pixels of grid != -1 probabilistically
    occupied = grid >= 0
    edge = occupied & ~binary_erosion(occupied)
    grid[edge & (rand_u < 0.32)] = -1

    # Sample crisp discrete point cloud from the grid so it renders with authentic granular scatter texture
    occ_y, occ_x = np.nonzero(grid >= 0)
    n_avail = len(occ_y)
    # Use ~90% of occupied pixels + jitter for dense, crisp stippled mosaic look
    keep_prob = np.where(grid[occ_y, occ_x] == 7, 0.88, 0.94)
    keep = rng.random(n_avail) < keep_prob
    occ_y = occ_y[keep]
    occ_x = occ_x[keep]
    cls_vals = grid[occ_y, occ_x]

    px = xs[occ_x] + rng.uniform(-0.0028, 0.0028, size=len(occ_x)).astype(np.float32)
    py = ys[occ_y] + rng.uniform(-0.0028, 0.0028, size=len(occ_y)).astype(np.float32)

    # Lightly sprinkle tiny stray edge dots just inside the frame on left/top-right
    n_stray = 260
    ang_s = rng.uniform(0, 2 * np.pi, n_stray)
    rad_s = rng.uniform(0.86, 0.97, n_stray)
    sx = (rad_s * np.cos(ang_s)).astype(np.float32)
    sy = (rad_s * np.sin(ang_s)).astype(np.float32)
    s_cls = rng.choice([7, 2, 11, 10], size=n_stray, p=[0.62, 0.22, 0.10, 0.06]).astype(np.int16)

    px = np.concatenate([px, sx])
    py = np.concatenate([py, sy])
    cls_vals = np.concatenate([cls_vals, s_cls])

    # Shuffle draw order slightly within minor classes while keeping rare accents visible
    order = rng.permutation(len(px))
    return px[order], py[order], cls_vals[order]


def build_figure(out_png: Path) -> None:
    colors = _resolve_colors(12)
    labels = [f"C{i + 1}" for i in range(12)]

    px, py, cls_vals = _generate_mosaic_points(seed=2026)

    # Match source aspect ratio 595x509 (AR = 1.169)
    fig = plt.figure(figsize=(5.95, 5.09), dpi=240, facecolor="#FFFFFF")

    # Invisible tiny corner markers to lock tight bbox exactly to 5.95:5.09
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Main framed panel box
    ax = fig.add_axes([0.070, 0.082, 0.632, 0.835], facecolor="#FFFFFF")
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-1.02, 1.02)
    ax.set_xticks([])
    ax.set_yticks([])

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(1.35)

    # Render crisp point-cloud mosaic rasterized inside pure Matplotlib axes
    point_colors = np.array(colors, dtype=object)[cls_vals]
    # Draw majority C8 first, then C1, C3, then smaller accent clusters for crystal-clear fidelity
    draw_groups = [7, 0, 2, 11, 10, 8, 3, 1, 6, 4, 5, 9]
    for g in draw_groups:
        m = cls_vals == g
        if not np.any(m):
            continue
        ax.scatter(
            px[m],
            py[m],
            s=1.05 if g not in (9, 6, 4, 5) else 1.25,
            c=colors[g],
            marker="s",
            edgecolors="none",
            linewidths=0.0,
            rasterized=True,
        )

    # Legend panel on the right matching exact proportions & vertical spacing
    ax_leg = fig.add_axes([0.768, 0.075, 0.210, 0.865], facecolor="none")
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.text(
        0.02,
        0.968,
        "分区",
        fontsize=15.0,
        fontweight="medium",
        color="#111111",
        ha="left",
        va="center",
    )

    n_items = 12
    top_y = 0.902
    bot_y = 0.012
    step = (top_y - bot_y) / n_items
    box_h = step * 0.91
    box_w = 0.265
    x_box = 0.030

    for i in range(n_items):
        y_center = top_y - (i + 0.5) * step
        y0 = y_center - box_h * 0.5
        rect = Rectangle(
            (x_box, y0),
            box_w,
            box_h,
            facecolor=colors[i],
            edgecolor="#1C1C1C",
            linewidth=0.95,
            joinstyle="miter",
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            x_box + box_w + 0.135,
            y_center,
            labels[i],
            fontsize=13.5,
            color="#111111",
            ha="left",
            va="center",
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
