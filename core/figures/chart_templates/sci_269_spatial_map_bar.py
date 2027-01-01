"""1:1 replication of Nat Ecol Evol Fig. 3 (d00269):
Landscape fragmentation maps + loss-distance scatter (with inset) + perimeter/size scatters + size-class bars + dual-axis edge area bars.
Terminology localized to Chinese and desensitized to generic spatial core-zone/corridor metrics.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np
from scipy.ndimage import binary_erosion, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact original palette unless theme recoloring env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env or cmap_env:
        pal = get_palette("auto") if (pal_env or custom_env) else None
        cmap = plt.get_cmap(cmap_env) if cmap_env else None
        if pal is not None and len(pal) >= 3:
            c_road = pal[0]
            c_core = pal[1]
            c_loss = pal[2] if len(pal) < 6 else pal[5]
            c_y2000 = pal[0]
            c_y2010 = pal[1]
            c_y2023 = pal[2]
            c_red = pal[3] if len(pal) >= 4 else pal[0]
            c_scat = pal[4] if len(pal) >= 5 else pal[1]
            # Soften c_loss visually while keeping huge recolor diff
            rgb = matplotlib.colors.to_rgb(c_loss)
            c_loss = matplotlib.colors.to_hex([0.45 + 0.55 * v for v in rgb])
        elif cmap is not None:
            c_road = matplotlib.colors.to_hex(cmap(0.15))
            c_core = matplotlib.colors.to_hex(cmap(0.55))
            c_loss = matplotlib.colors.to_hex(cmap(0.85))
            c_y2000 = matplotlib.colors.to_hex(cmap(0.20))
            c_y2010 = matplotlib.colors.to_hex(cmap(0.52))
            c_y2023 = matplotlib.colors.to_hex(cmap(0.82))
            c_red = matplotlib.colors.to_hex(cmap(0.95))
            c_scat = matplotlib.colors.to_hex(cmap(0.40))
        else:
            c_road = "#0470FD"
            c_core = "#38A800"
            c_loss = "#CCCCCC"
            c_y2000 = "#385723"
            c_y2010 = "#548235"
            c_y2023 = "#A9D18E"
            c_red = "#C00000"
            c_scat = "#777777"
        return {
            "road": c_road,
            "core": c_core,
            "loss": c_loss,
            "y2000": c_y2000,
            "y2010": c_y2010,
            "y2023": c_y2023,
            "red": c_red,
            "scatter": c_scat,
        }

    return {
        "road": "#0470FD",
        "core": "#38A800",
        "loss": "#CCCCCC",
        "y2000": "#385723",
        "y2010": "#548235",
        "y2023": "#A9D18E",
        "red": "#C00000",
        "scatter": "#777777",
    }


def _fbm(h, w, rng, octaves=(28, 12, 5, 2), weights=(0.50, 0.28, 0.14, 0.08)):
    """Multi-octave Gaussian-smoothed noise normalized to [0, 1]."""
    out = np.zeros((h, w), dtype=np.float32)
    for sigma, wt in zip(octaves, weights):
        n = rng.standard_normal((h, w)).astype(np.float32)
        s = gaussian_filter(n, sigma=sigma, mode="reflect")
        s = (s - s.mean()) / (s.std() + 1e-8)
        out += wt * s
    out = (out - out.min()) / (out.max() - out.min() + 1e-8)
    return out


def _blob(xx, yy, cx, cy, rx, ry, amp=1.0, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    dx, dy = xx - cx, yy - cy
    u = (dx * ca + dy * sa) / rx
    v = (-dx * sa + dy * ca) / ry
    return amp * np.exp(-(u * u + v * v))


def _clip_segment_to_non_core(x0, y0, x1, y1, core_mask, step=1.5):
    """Subdivide segment and return sub-segments lying outside core_mask."""
    h, w = core_mask.shape
    dist = np.hypot(x1 - x0, y1 - y0)
    n = max(2, int(dist / step) + 1)
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    ix = np.clip(np.round(xs).astype(int), 0, w - 1)
    iy = np.clip(np.round(ys).astype(int), 0, h - 1)
    ok = ~core_mask[iy, ix]
    segs = []
    start = None
    for i, flag in enumerate(ok):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            if i - start >= 2:
                segs.append(np.column_stack([xs[start:i], ys[start:i]]))
            start = None
    if start is not None and n - start >= 2:
        segs.append(np.column_stack([xs[start:n], ys[start:n]]))
    return segs


def _draw_branching_walk(segs, core_mask, rng, x, y, angle, length, depth,
                         step=3.0, wobble=0.35, branch_prob=0.14, min_len=8.0,
                         allow_core=False):
    h, w = core_mask.shape
    pts = [(x, y)]
    steps = max(2, int(length / step))
    cx, cy, ang = x, y, angle
    for _ in range(steps):
        ang += rng.normal(0.0, wobble)
        nx = cx + step * np.cos(ang)
        ny = cy + step * np.sin(ang)
        if not (0 <= nx < w and 0 <= ny < h):
            break
        if (not allow_core) and core_mask[int(ny), int(nx)]:
            break
        pts.append((nx, ny))
        cx, cy = nx, ny
        if depth > 0 and rng.random() < branch_prob:
            side = rng.choice([-1.0, 1.0])
            b_ang = ang + side * rng.uniform(0.45, 1.25)
            b_len = max(min_len, length * rng.uniform(0.35, 0.72))
            _draw_branching_walk(
                segs, core_mask, rng, cx, cy, b_ang, b_len, depth - 1,
                step=step, wobble=wobble * 1.1, branch_prob=branch_prob * 0.75,
                min_len=min_len, allow_core=allow_core,
            )
    if len(pts) >= 2:
        segs.append(np.array(pts))


def _build_map_a1(seed=101):
    """Top-left wide landscape map: 102° 56' E 59° 10' N."""
    rng = np.random.default_rng(seed)
    h, w = 380, 820
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h  # ny=0 bottom, ny=1 top (with origin='lower')

    n_loss = _fbm(h, w, rng, octaves=(32, 14, 6, 2.5), weights=(0.48, 0.28, 0.15, 0.09))
    n_core = _fbm(h, w, rng, octaves=(26, 11, 5, 2.0), weights=(0.46, 0.28, 0.16, 0.10))

    # Loss bias: fills left 58% and large patches on right 42%, with white clearings
    loss_bias = (
        0.52 * (nx < 0.62).astype(np.float32)
        + 0.28 * _blob(nx, ny, 0.30, 0.45, 0.34, 0.50, 1.0)
        + 0.32 * _blob(nx, ny, 0.18, 0.22, 0.22, 0.30, 1.0)
        + 0.30 * _blob(nx, ny, 0.74, 0.80, 0.20, 0.24, 1.0)
        + 0.26 * _blob(nx, ny, 0.76, 0.44, 0.16, 0.22, 1.0)
        + 0.28 * _blob(nx, ny, 0.90, 0.60, 0.14, 0.26, 1.0)
        + 0.24 * _blob(nx, ny, 0.92, 0.20, 0.14, 0.22, 1.0)
        - 0.36 * _blob(nx, ny, 0.82, 0.58, 0.075, 0.11, 1.0)
        - 0.38 * _blob(nx, ny, 0.72, 0.22, 0.085, 0.13, 1.0)
        - 0.32 * _blob(nx, ny, 0.52, 0.12, 0.06, 0.14, 1.0)
        - 0.34 * _blob(nx, ny, 0.92, 0.92, 0.065, 0.10, 1.0)
        - 0.30 * _blob(nx, ny, 0.13, 0.08, 0.05, 0.09, 1.0)
        - 0.28 * _blob(nx, ny, 0.03, 0.24, 0.045, 0.11, 1.0)
        - 0.30 * _blob(nx, ny, 0.66, 0.55, 0.045, 0.14, 1.0)
        - 0.28 * _blob(nx, ny, 0.08, 0.44, 0.05, 0.07, 1.0)
    )
    loss_mask = (n_loss + loss_bias) > 0.76

    # Winding vertical white river gap cutting near nx ~ 0.60..0.66
    river_x = 0.605 + 0.045 * ny + 0.015 * np.sin(ny * 10.0)
    river_w = 0.0085 + 0.004 * np.sin(ny * 6.0)
    loss_mask &= np.abs(nx - river_x) > river_w

    # Green intact core blobs matching reference composition
    core_bias = (
        0.54 * _blob(nx, ny, 0.095, 0.69, 0.11, 0.16, 1.0, angle=0.25)
        + 0.46 * _blob(nx, ny, 0.055, 0.92, 0.075, 0.10, 1.0)
        + 0.42 * _blob(nx, ny, 0.165, 0.95, 0.075, 0.06, 1.0)
        + 0.62 * _blob(nx, ny, 0.465, 0.75, 0.11, 0.18, 1.0, angle=-0.35)
        + 0.48 * _blob(nx, ny, 0.545, 0.91, 0.08, 0.11, 1.0)
        + 0.38 * _blob(nx, ny, 0.285, 0.99, 0.05, 0.04, 1.0)
        + 0.36 * _blob(nx, ny, 0.73, 0.99, 0.04, 0.035, 1.0)
        + 0.46 * _blob(nx, ny, 0.17, 0.06, 0.04, 0.075, 1.0, angle=0.35)
        + 0.34 * _blob(nx, ny, 0.99, 0.87, 0.025, 0.06, 1.0)
        - 0.42 * _blob(nx, ny, 0.015, 0.74, 0.04, 0.06, 1.0)
        - 0.34 * _blob(nx, ny, 0.145, 0.75, 0.035, 0.04, 1.0)
    )
    core_mask = (n_core + core_bias) > 0.94
    # Crisp up white cutout inside left green blob
    core_mask &= ~((nx < 0.048) & (ny > 0.54) & (ny < 0.72) & (n_core < 0.58))

    grid = np.zeros((h, w), dtype=np.uint8)
    grid[loss_mask] = 1
    grid[core_mask] = 2

    # Slightly eroded core mask keeps roads cleanly outside green
    core_guard = binary_erosion(core_mask, iterations=1)
    segs = []

    # 1) Segmented rectilinear forestry/access network in left half (x: 0.02..0.58)
    trunk_ys = [0.16, 0.28, 0.39, 0.50, 0.62, 0.74, 0.85, 0.93]
    for ty in trunk_ys:
        y0 = ty * h + rng.uniform(-7, 7)
        x_start = rng.uniform(0.02, 0.14) * w
        x_end = rng.uniform(0.38, 0.58) * w
        # Draw broken trunk segments rather than continuous rulers
        cur_x = x_start
        cur_y = y0
        while cur_x < x_end:
            seg_len = rng.uniform(22, 62)
            nx_end = min(x_end, cur_x + seg_len)
            ny_end = cur_y + rng.normal(0, 1.5)
            if rng.random() < 0.78:
                segs.extend(_clip_segment_to_non_core(cur_x, cur_y, nx_end, ny_end, core_guard))
            # Orthogonal spurs
            if rng.random() < 0.75:
                sx = rng.uniform(cur_x, nx_end)
                sy = 0.5 * (cur_y + ny_end)
                direction = rng.choice([-1.0, 1.0])
                slen = rng.uniform(10, 36)
                segs.extend(_clip_segment_to_non_core(sx, sy, sx + rng.uniform(-2, 2), sy + direction * slen, core_guard))
                if rng.random() < 0.48:
                    by = sy + direction * slen * rng.uniform(0.55, 1.0)
                    bx_len = rng.uniform(7, 24) * rng.choice([-1.0, 1.0])
                    segs.extend(_clip_segment_to_non_core(sx, by, sx + bx_len, by, core_guard))
            cur_x = nx_end + rng.uniform(0, 14)
            cur_y = ny_end

    trunk_xs = [0.07, 0.14, 0.22, 0.30, 0.39, 0.48, 0.56]
    for tx in trunk_xs:
        x0 = tx * w + rng.uniform(-6, 6)
        y_start = rng.uniform(0.0, 0.12) * h
        y_end = rng.uniform(0.52, 0.96) * h
        cur_y = y_start
        cur_x = x0
        while cur_y < y_end:
            seg_len = rng.uniform(18, 52)
            ny_end = min(y_end, cur_y + seg_len)
            nx_end = cur_x + rng.normal(0, 2.0)
            if rng.random() < 0.68:
                segs.extend(_clip_segment_to_non_core(cur_x, cur_y, nx_end, ny_end, core_guard))
            if rng.random() < 0.65:
                sy = rng.uniform(cur_y, ny_end)
                sx = 0.5 * (cur_x + nx_end)
                direction = rng.choice([-1.0, 1.0])
                slen = rng.uniform(8, 28)
                segs.extend(_clip_segment_to_non_core(sx, sy, sx + direction * slen, sy + rng.uniform(-2, 2), core_guard))
            cur_y = ny_end + rng.uniform(2, 16)
            cur_x = nx_end

    # Key winding arterial corridors (fewer straight rulers)
    main_diags = [
        [(0.06, 0.02), (0.14, 0.18), (0.20, 0.41), (0.30, 0.61), (0.36, 0.96)],
        [(0.20, 0.32), (0.35, 0.43), (0.49, 0.48), (0.63, 0.60), (0.78, 0.72), (0.98, 0.87)],
        [(0.78, 0.99), (0.76, 0.75), (0.83, 0.52), (0.95, 0.32)],
    ]
    for path in main_diags:
        for (ax0, ay0), (ax1, ay1) in zip(path[:-1], path[1:]):
            segs.extend(_clip_segment_to_non_core(ax0 * w, ay0 * h, ax1 * w, ay1 * h, core_guard))

    # 2) Airier dendritic organic network on right half + lower-left
    seeds_right = [
        (0.70, 0.90, -0.8, 105), (0.83, 0.95, -1.6, 110), (0.89, 0.77, -2.4, 95),
        (0.95, 0.62, 2.8, 80), (0.79, 0.52, -0.5, 95), (0.68, 0.34, -0.3, 85),
        (0.84, 0.28, -2.1, 88), (0.76, 0.11, 0.9, 80), (0.96, 0.19, 2.5, 72),
        (0.28, 0.16, 1.4, 72), (0.10, 0.12, 0.7, 65), (0.46, 0.24, -1.2, 80),
        (0.62, 0.74, 0.3, 75),
    ]
    for sx, sy, ang, ln in seeds_right:
        _draw_branching_walk(segs, core_guard, rng, sx * w, sy * h, ang, ln, depth=1,
                             step=3.8, wobble=0.38, branch_prob=0.16, min_len=10.0)

    # Fine short orthogonal/twig spurs scattered on grey loss area
    grey_ys, grey_xs = np.where(loss_mask & (~core_mask))
    if len(grey_xs) > 0:
        idx = rng.choice(len(grey_xs), size=min(125, len(grey_xs)), replace=False)
        for ii in idx:
            gx, gy = float(grey_xs[ii]), float(grey_ys[ii])
            if gx < 0.60 * w:
                ang = rng.choice([0.0, np.pi / 2, np.pi, -np.pi / 2]) + rng.uniform(-0.08, 0.08)
            else:
                ang = rng.uniform(0, 2 * np.pi)
            ln = rng.uniform(8, 22)
            segs.extend(_clip_segment_to_non_core(gx, gy, gx + ln * np.cos(ang), gy + ln * np.sin(ang), core_guard))

    return grid, segs


def _build_map_a2(seed=202):
    """Top-right tall landscape map: 138° 19' E 51° 34' N."""
    rng = np.random.default_rng(seed)
    h, w = 380, 315
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    n_loss = _fbm(h, w, rng, octaves=(24, 10, 4.5, 2.0))
    n_core = _fbm(h, w, rng, octaves=(20, 9, 4.0, 1.8))

    loss_bias = (
        0.48 * _blob(nx, ny, 0.45, 0.56, 0.42, 0.36, 1.0, angle=0.4)
        + 0.42 * _blob(nx, ny, 0.78, 0.42, 0.32, 0.30, 1.0)
        + 0.36 * _blob(nx, ny, 0.28, 0.80, 0.28, 0.22, 1.0)
        + 0.34 * _blob(nx, ny, 0.82, 0.14, 0.25, 0.22, 1.0)
        - 0.48 * _blob(nx, ny, 0.08, 0.90, 0.22, 0.20, 1.0)
        - 0.50 * _blob(nx, ny, 0.72, 0.86, 0.26, 0.20, 1.0)
        - 0.46 * _blob(nx, ny, 0.96, 0.56, 0.14, 0.22, 1.0)
        - 0.38 * _blob(nx, ny, 0.45, 0.22, 0.16, 0.12, 1.0)
    )
    loss_mask = (n_loss + loss_bias) > 0.68

    core_bias = (
        0.65 * _blob(nx, ny, 0.32, 0.16, 0.36, 0.24, 1.0, angle=0.35)
        + 0.44 * _blob(nx, ny, 0.70, 0.22, 0.20, 0.16, 1.0, angle=-0.2)
        + 0.58 * _blob(nx, ny, 0.08, 0.58, 0.19, 0.18, 1.0, angle=0.2)
        + 0.36 * _blob(nx, ny, 0.03, 0.82, 0.10, 0.12, 1.0)
        + 0.38 * _blob(nx, ny, 0.98, 0.12, 0.09, 0.14, 1.0)
    )
    core_mask = (n_core + core_bias) > 0.90
    grid = np.zeros((h, w), dtype=np.uint8)
    grid[loss_mask] = 1
    grid[core_mask] = 2

    core_guard = binary_erosion(core_mask, iterations=1)
    segs = []
    # Main winding river-valley corridor + airy branching twigs
    valley_roots = [
        (0.02, 0.12, 0.95, 145), (0.28, 0.52, 0.65, 130), (0.30, 0.54, 1.65, 115),
        (0.32, 0.52, -0.35, 135), (0.52, 0.62, 0.35, 120), (0.64, 0.42, -0.95, 115),
        (0.22, 0.36, 2.1, 90), (0.48, 0.78, 0.15, 95), (0.76, 0.50, -0.25, 85),
        (0.04, 0.42, 0.45, 78), (0.58, 0.88, -1.8, 72),
    ]
    for sx, sy, ang, ln in valley_roots:
        _draw_branching_walk(segs, core_guard, rng, sx * w, sy * h, ang, ln, depth=1,
                             step=3.2, wobble=0.45, branch_prob=0.18, min_len=9.0)

    # Light secondary twigs in mid-left/center basin
    for _ in range(28):
        gx = rng.uniform(0.08, 0.92) * w
        gy = rng.uniform(0.22, 0.88) * h
        if core_guard[int(gy), int(gx)]:
            continue
        if rng.random() < 0.70 and not loss_mask[int(gy), int(gx)]:
            continue
        _draw_branching_walk(segs, core_guard, rng, gx, gy, rng.uniform(0, 2 * np.pi),
                             rng.uniform(14, 34), depth=1, step=3.0, wobble=0.52, branch_prob=0.18)
    return grid, segs


def _build_map_a3(seed=303):
    """Bottom-1 map: 111° 44' E 59° 18' N."""
    rng = np.random.default_rng(seed)
    h, w = 280, 310
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    n_loss = _fbm(h, w, rng, octaves=(20, 9, 4, 2))
    n_core = _fbm(h, w, rng, octaves=(18, 8, 3.5, 1.8))

    loss_bias = (
        0.52 * _blob(nx, ny, 0.22, 0.44, 0.24, 0.48, 1.0)
        + 0.44 * _blob(nx, ny, 0.80, 0.62, 0.26, 0.34, 1.0)
        + 0.40 * _blob(nx, ny, 0.82, 0.24, 0.22, 0.24, 1.0)
        + 0.38 * _blob(nx, ny, 0.56, 0.50, 0.16, 0.28, 1.0)
        - 0.46 * _blob(nx, ny, 0.08, 0.90, 0.16, 0.16, 1.0)
        - 0.48 * _blob(nx, ny, 0.50, 0.88, 0.18, 0.16, 1.0)
        - 0.48 * _blob(nx, ny, 0.44, 0.10, 0.24, 0.16, 1.0)
        - 0.38 * _blob(nx, ny, 0.92, 0.92, 0.14, 0.12, 1.0)
    )
    loss_mask = (n_loss + loss_bias) > 0.66

    core_bias = (
        0.65 * _blob(nx, ny, 0.52, 0.10, 0.18, 0.16, 1.0, angle=0.4)
        + 0.38 * _blob(nx, ny, 0.04, 0.42, 0.06, 0.12, 1.0)
        + 0.35 * _blob(nx, ny, 0.68, 0.22, 0.08, 0.10, 1.0)
    )
    core_mask = (n_core + core_bias) > 0.95
    grid = np.zeros((h, w), dtype=np.uint8)
    grid[loss_mask] = 1
    grid[core_mask] = 2

    core_guard = binary_erosion(core_mask, iterations=1)
    segs = []
    # Hub near upper-left-center (0.28, 0.86) with radiating straight & curved corridors
    hx, hy = 0.28 * w, 0.86 * h
    spokes = [
        (0.02, 0.56), (0.04, 0.32), (0.08, 0.02), (0.19, 0.01),
        (0.30, 0.04), (0.48, 0.46), (0.64, 0.34), (0.86, 0.02),
        (0.95, 0.60), (0.98, 0.82), (0.72, 0.96), (0.38, 0.99),
        (0.18, 0.99), (0.02, 0.72),
    ]
    for ex, ey in spokes:
        ex_, ey_ = ex * w, ey * h
        mx = 0.5 * (hx + ex_) + rng.uniform(-22, 22)
        my = 0.5 * (hy + ey_) + rng.uniform(-22, 22)
        segs.extend(_clip_segment_to_non_core(hx, hy, mx, my, core_guard))
        segs.extend(_clip_segment_to_non_core(mx, my, ex_, ey_, core_guard))

    # Secondary cross-lines & hub mesh
    for _ in range(14):
        x0 = rng.uniform(0.06, 0.48) * w
        y0 = rng.uniform(0.62, 0.96) * h
        ang = rng.uniform(0, 2 * np.pi)
        ln = rng.uniform(22, 72)
        segs.extend(_clip_segment_to_non_core(x0, y0, x0 + ln * np.cos(ang), y0 + ln * np.sin(ang), core_guard))

    # Southern meandering arterial loops
    for sx, sy, ang, ln in [
        (0.20, 0.55, -1.6, 130), (0.42, 0.62, -1.1, 140), (0.68, 0.88, -1.35, 160),
        (0.76, 0.52, -0.9, 135), (0.16, 0.32, 0.35, 95), (0.62, 0.42, 0.45, 110),
    ]:
        _draw_branching_walk(segs, core_guard, rng, sx * w, sy * h, ang, ln, depth=1,
                             step=3.2, wobble=0.22, branch_prob=0.14)
    return grid, segs


def _build_map_a4(seed=404):
    """Bottom-2 map: 123° 40' E 59° 16' N (mostly intact green with diagonal braided corridor)."""
    rng = np.random.default_rng(seed)
    h, w = 280, 310
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    # Solid green core except curved diagonal corridor
    cx = 0.02 + 0.86 * (1.0 - ny) + 0.065 * np.sin(ny * 7.5 + 0.3) + 0.025 * np.sin(ny * 16.0)
    dist = np.abs(nx - cx)
    # Tiny organic jitter along river bank
    jitter = (_fbm(h, w, rng, octaves=(12, 4, 1.5), weights=(0.5, 0.3, 0.2)) - 0.5) * 0.025
    bank_d = dist + jitter
    grid = np.full((h, w), 2, dtype=np.uint8)
    grid[bank_d < 0.068] = 1  # narrow grey buffer
    grid[bank_d < 0.044] = 0  # narrow white channel

    # 5 parallel sinuous blue corridor lines inside the channel
    segs = []
    ys = np.linspace(0, h - 1, 220)
    nys = ys / h
    base_cx = 0.02 + 0.86 * (1.0 - nys) + 0.065 * np.sin(nys * 7.5 + 0.3) + 0.025 * np.sin(nys * 16.0)
    offsets = [-0.032, -0.017, -0.002, 0.014, 0.029]
    for off in offsets:
        wob = 0.006 * np.sin(nys * 21.0 + off * 130.0)
        xs = (base_cx + off + wob) * w
        segs.append(np.column_stack([xs, ys]))
    # A few cross-ties connecting parallel corridors
    for i in range(12, len(ys) - 12, 24):
        x_l = (base_cx[i] + offsets[0]) * w
        x_r = (base_cx[i] + offsets[-1]) * w
        segs.append(np.array([[x_l, ys[i]], [x_r, ys[i] + rng.uniform(-3, 3)]]))
    return grid, segs


def _build_map_a5(seed=505):
    """Bottom-3 map: 103° 13' E 59° 55' N (mostly white with scattered grey loss blobs & sparse roads)."""
    rng = np.random.default_rng(seed)
    h, w = 280, 310
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    n_loss = _fbm(h, w, rng, octaves=(22, 10, 4.5, 2.0))
    loss_bias = (
        0.46 * _blob(nx, ny, 0.16, 0.42, 0.19, 0.36, 1.0)
        + 0.42 * _blob(nx, ny, 0.56, 0.62, 0.20, 0.26, 1.0)
        + 0.40 * _blob(nx, ny, 0.52, 0.88, 0.26, 0.16, 1.0)
        + 0.36 * _blob(nx, ny, 0.18, 0.16, 0.16, 0.18, 1.0)
        + 0.36 * _blob(nx, ny, 0.86, 0.72, 0.16, 0.18, 1.0)
        - 0.36 * _blob(nx, ny, 0.76, 0.28, 0.24, 0.24, 1.0)
    )
    loss_mask = (n_loss + loss_bias) > 0.66
    core_mask = (nx > 0.945) & (ny > 0.26) & (ny < 0.48) & (n_loss > 0.44)
    grid = np.zeros((h, w), dtype=np.uint8)
    grid[loss_mask] = 1
    grid[core_mask] = 2

    core_guard = binary_erosion(core_mask, iterations=1)
    segs = []
    # Sparse branching diagonal trunks & compact twigs
    trunks = [
        (0.56, 0.01, 0.38, 0.78),
        (0.06, 0.40, 0.68, 0.64),
        (0.42, 0.56, 0.68, 0.90),
    ]
    for x0, y0, x1, y1 in trunks:
        segs.extend(_clip_segment_to_non_core(x0 * w, y0 * h, x1 * w, y1 * h, core_guard))

    roots = [
        (0.48, 0.56, 0.55, 85), (0.46, 0.58, 2.15, 72), (0.44, 0.62, -2.5, 68),
        (0.56, 0.72, 0.15, 65), (0.34, 0.42, -2.7, 58), (0.62, 0.82, -0.8, 52),
    ]
    for sx, sy, ang, ln in roots:
        _draw_branching_walk(segs, core_guard, rng, sx * w, sy * h, ang, ln, depth=1,
                             step=3.5, wobble=0.32, branch_prob=0.18, min_len=9.0)
    return grid, segs


def _render_map_panel(ax, grid, segs, coord_label, colors, road_lw=0.72, label_xy=(0.5, 0.03), label_ha="center"):
    cmap = ListedColormap(["#FFFFFF", colors["loss"], colors["core"]])
    h, w = grid.shape
    ax.imshow(grid, origin="lower", cmap=cmap, vmin=0, vmax=2, interpolation="nearest",
              extent=[0, w, 0, h], aspect="auto", zorder=1)
    if segs:
        lc = LineCollection(segs, colors=colors["road"], linewidths=road_lw,
                            capstyle="round", joinstyle="round", zorder=2)
        ax.add_collection(lc)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.85)
    # Crisp white coordinate box
    ax.text(label_xy[0], label_xy[1], coord_label, transform=ax.transAxes,
            ha=label_ha, va="bottom", fontsize=7.6, color="#1A1A1A",
            bbox=dict(boxstyle="square,pad=0.24", facecolor="#FFFFFF", edgecolor="none", alpha=1.0),
            zorder=5)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(8.6, 10.0), facecolor="#FFFFFF")

    # ── Panel a: 5 landscape fragmentation maps + legend ──────────────────────
    ax_a1 = fig.add_axes([0.016, 0.718, 0.708, 0.279])
    ax_a2 = fig.add_axes([0.731, 0.718, 0.268, 0.279])
    ax_a3 = fig.add_axes([0.016, 0.535, 0.231, 0.179])
    ax_a4 = fig.add_axes([0.254, 0.535, 0.231, 0.179])
    ax_a5 = fig.add_axes([0.493, 0.535, 0.231, 0.179])
    ax_leg = fig.add_axes([0.731, 0.535, 0.268, 0.179])

    g1, s1 = _build_map_a1()
    g2, s2 = _build_map_a2()
    g3, s3 = _build_map_a3()
    g4, s4 = _build_map_a4()
    g5, s5 = _build_map_a5()

    _render_map_panel(ax_a1, g1, s1, "102° 56′ E 59° 10′ N", colors, road_lw=0.86,
                      label_xy=(0.985, 0.025), label_ha="right")
    _render_map_panel(ax_a2, g2, s2, "138° 19′ E 51° 34′ N", colors, road_lw=0.78,
                      label_xy=(0.50, 0.025), label_ha="center")
    _render_map_panel(ax_a3, g3, s3, "111° 44′ E 59° 18′ N", colors, road_lw=0.88,
                      label_xy=(0.50, 0.03), label_ha="center")
    _render_map_panel(ax_a4, g4, s4, "123° 40′ E 59° 16′ N", colors, road_lw=0.82,
                      label_xy=(0.50, 0.03), label_ha="center")
    _render_map_panel(ax_a5, g5, s5, "103° 13′ E 59° 55′ N", colors, road_lw=0.88,
                      label_xy=(0.50, 0.03), label_ha="center")

    # Legend in bottom-right of Panel a
    ax_leg.axis("off")
    leg_handles = [
        Patch(facecolor=colors["road"], edgecolor="none", label="2023年通道网络"),
        Patch(facecolor=colors["core"], edgecolor="none", label="2020年完整核心区"),
        Patch(facecolor=colors["loss"], edgecolor="none", label="2000–2020年退化区"),
    ]
    ax_leg.legend(handles=leg_handles, loc="center left", bbox_to_anchor=(0.08, 0.52),
                  frameon=False, fontsize=7.9, handlelength=1.15, handleheight=1.15,
                  labelspacing=0.95, handletextpad=0.65)

    # ── Panel b: Scatter with inset zoom ──────────────────────────────────────
    ax_b = fig.add_axes([0.058, 0.299, 0.262, 0.203])
    dist_km = np.array([0.032, 0.062, 0.092, 0.30, 1.00])
    loss_area = np.array([1.2, 2.3, 3.2, 12.2, 30.3])
    ax_b.scatter(dist_km, loss_area, s=56, color=colors["scatter"], edgecolors="none", zorder=3)
    ax_b.set_xlim(0, 1.2)
    ax_b.set_ylim(0, 35)
    ax_b.set_xticks([0, 0.4, 0.8, 1.2])
    ax_b.set_xticklabels(["0", "0.4", "0.8", "1.2"])
    ax_b.set_yticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax_b.set_xlabel("至通道距离 (km)", fontsize=8.0, labelpad=4)
    ax_b.set_ylabel("核心区退化面积 ($\\times 10^3$ km$^2$)", fontsize=8.0, labelpad=3)
    ax_b.tick_params(axis="both", labelsize=7.2, direction="out", length=3.0, width=0.7)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    # Inset zoom axes
    ax_in = ax_b.inset_axes([0.535, 0.11, 0.405, 0.35])
    ax_in.scatter(dist_km[:3], loss_area[:3], s=36, color=colors["scatter"], edgecolors="none", zorder=3)
    ax_in.set_xlim(0, 0.1)
    ax_in.set_ylim(0, 4)
    ax_in.set_xticks([0, 0.05, 0.1])
    ax_in.set_xticklabels(["0", "0.05", "0.1"])
    ax_in.set_yticks([0, 2, 4])
    ax_in.tick_params(axis="both", labelsize=6.5, direction="out", length=2.4, width=0.6, pad=2)
    for sp in ax_in.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")

    # ── Panel c: Total perimeter vs fragment numbers ──────────────────────────
    ax_c = fig.add_axes([0.416, 0.299, 0.248, 0.203])
    frag_nums = np.array([385, 625, 1630])
    perim = np.array([258.0, 267.8, 299.8])
    yrs = ["2000", "2010", "2023"]
    yr_cols = [colors["y2000"], colors["y2010"], colors["y2023"]]

    for x, y, yr, col in zip(frag_nums, perim, yrs, yr_cols):
        ax_c.scatter([x], [y], s=115, color=col, edgecolors="none", zorder=3)
        ax_c.annotate(yr, (x, y), xytext=(0, -9.5), textcoords="offset points",
                      ha="center", va="top", fontsize=7.0, color="#1A1A1A")

    ax_c.set_xlim(300, 1800)
    ax_c.set_ylim(250, 310)
    ax_c.set_xticks([300, 800, 1300, 1800])
    ax_c.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_c.set_yticks([250, 265, 280, 295, 310])
    ax_c.set_xlabel("斑块数量", fontsize=8.0, labelpad=4)
    ax_c.set_ylabel("斑块总周长 ($\\times 10^3$ km)", fontsize=8.0, labelpad=3)
    ax_c.tick_params(axis="both", labelsize=7.2, direction="out", length=3.0, width=0.7)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    # ── Panel d: Mean fragment size vs fragment numbers ───────────────────────
    ax_d = fig.add_axes([0.744, 0.299, 0.230, 0.203])
    mean_sz = np.array([4440, 2720, 1020])
    for x, y, yr, col in zip(frag_nums, mean_sz, yrs, yr_cols):
        ax_d.scatter([x], [y], s=115, color=col, edgecolors="none", zorder=3)
        ax_d.annotate(yr, (x, y), xytext=(0, -9.5), textcoords="offset points",
                      ha="center", va="top", fontsize=7.0, color="#1A1A1A")

    ax_d.set_xlim(300, 1800)
    ax_d.set_ylim(500, 5000)
    ax_d.set_xticks([300, 800, 1300, 1800])
    ax_d.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_d.set_yticks([500, 2000, 3500, 5000])
    ax_d.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_d.set_xlabel("斑块数量", fontsize=8.0, labelpad=4)
    ax_d.set_ylabel("平均斑块面积 (km$^2$)", fontsize=8.0, labelpad=3)
    ax_d.tick_params(axis="both", labelsize=7.2, direction="out", length=3.0, width=0.7)
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    # ── Panel e: Grouped bar chart (fragment size classes) ────────────────────
    ax_e = fig.add_axes([0.083, 0.035, 0.366, 0.203])
    cats = ["<1", "1–10", "10–100", "100–200", ">200"]
    v2000 = np.array([2, 1, 1, 0, 360])
    v2010 = np.array([158, 38, 36, 8, 376])
    v2023 = np.array([742, 266, 189, 36, 406])
    x_e = np.arange(len(cats))
    bw = 0.23
    gap_e = 0.05

    ax_e.bar(x_e - (bw + gap_e), v2000, width=bw, color=colors["y2000"],
             edgecolor="#222222", linewidth=0.5, label="2000", zorder=3)
    ax_e.bar(x_e, v2010, width=bw, color=colors["y2010"],
             edgecolor="#222222", linewidth=0.5, label="2010", zorder=3)
    ax_e.bar(x_e + (bw + gap_e), v2023, width=bw, color=colors["y2023"],
             edgecolor="#222222", linewidth=0.5, label="2023", zorder=3)

    ax_e.set_xlim(-0.5, len(cats) - 0.5)
    ax_e.set_ylim(0, 800)
    ax_e.set_xticks(x_e)
    ax_e.set_xticklabels(cats)
    ax_e.set_yticks([0, 200, 400, 600, 800])
    ax_e.set_xlabel("斑块面积分级 (km$^2$)", fontsize=8.0, labelpad=4)
    ax_e.set_ylabel("斑块数量", fontsize=8.0, labelpad=4)
    ax_e.tick_params(axis="both", labelsize=7.2, direction="out", length=3.0, width=0.7)
    for sp in ax_e.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    leg_e = [
        Patch(facecolor=colors["y2000"], edgecolor="#222222", linewidth=0.5, label="2000"),
        Patch(facecolor=colors["y2010"], edgecolor="#222222", linewidth=0.5, label="2010"),
        Patch(facecolor=colors["y2023"], edgecolor="#222222", linewidth=0.5, label="2023"),
    ]
    ax_e.legend(handles=leg_e, loc="upper right", bbox_to_anchor=(0.95, 0.96),
                frameon=False, fontsize=7.6, handlelength=0.95, handleheight=0.95,
                labelspacing=0.45, handletextpad=0.55)

    # ── Panel f: Grouped bar chart + dual y-axis red percentage dots ──────────
    ax_f = fig.add_axes([0.561, 0.035, 0.338, 0.203])
    dists = ["30", "60", "100"]
    e2000 = np.array([7.6, 15.3, 25.4])
    e2010 = np.array([8.0, 15.9, 26.4])
    e2023 = np.array([9.0, 17.8, 29.6])
    pct_2000 = np.array([0.45, 0.90, 1.50])
    pct_2023 = np.array([0.64, 1.28, 2.13])

    x_f = np.arange(len(dists))
    bw_f = 0.22
    gap_f = 0.06
    x_l = x_f - (bw_f + gap_f)
    x_m = x_f
    x_r = x_f + (bw_f + gap_f)

    ax_f.bar(x_l, e2000, width=bw_f, color=colors["y2000"],
             edgecolor="#222222", linewidth=0.5, zorder=2)
    ax_f.bar(x_m, e2010, width=bw_f, color=colors["y2010"],
             edgecolor="#222222", linewidth=0.5, zorder=2)
    ax_f.bar(x_r, e2023, width=bw_f, color=colors["y2023"],
             edgecolor="#222222", linewidth=0.5, zorder=2)

    ax_f.set_xlim(-0.5, len(dists) - 0.5)
    ax_f.set_ylim(0, 35)
    ax_f.set_xticks(x_f)
    ax_f.set_xticklabels(dists)
    ax_f.set_yticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax_f.set_xlabel("距边界距离 (m)", fontsize=8.0, labelpad=4)
    ax_f.set_ylabel("核心区边缘面积 ($\\times 10^3$ km$^2$)", fontsize=8.0, labelpad=3)
    ax_f.tick_params(axis="both", labelsize=7.2, direction="out", length=3.0, width=0.7)
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    ax_f2 = ax_f.twinx()
    ax_f2.set_ylim(0, 2.50)
    ax_f2.set_yticks([0, 0.50, 1.00, 1.50, 2.00, 2.50])
    ax_f2.set_yticklabels(["0", "0.50", "1.00", "1.50", "2.00", "2.50"])
    ax_f2.set_ylabel("核心区边缘面积占比 (%)", fontsize=8.0, color=colors["red"], labelpad=4)
    ax_f2.tick_params(axis="y", labelsize=7.2, direction="out", length=3.0, width=0.7, colors="#222222")
    ax_f2.spines["top"].set_visible(False)
    ax_f2.spines["left"].set_visible(False)
    ax_f2.spines["bottom"].set_visible(False)
    ax_f2.spines["right"].set_linewidth(0.7)
    ax_f2.spines["right"].set_color("#222222")

    # Red circles at exact right-axis percentages
    ax_f2.scatter(x_l, pct_2000, s=46, color=colors["red"], edgecolors="none", zorder=5)
    ax_f2.scatter(x_r, pct_2023, s=46, color=colors["red"], edgecolors="none", zorder=5)

    # Percentage labels positioned cleanly above bars / red dots
    for i in range(len(dists)):
        ax_f.text(x_l[i], e2000[i] + 0.9, f"{pct_2000[i]:.2f}%",
                  ha="center", va="bottom", fontsize=6.6, color=colors["red"], zorder=6)
        top_r = max(e2023[i], pct_2023[i] * 14.0)
        ax_f.text(x_r[i], top_r + 1.55, f"{pct_2023[i]:.2f}%",
                  ha="center", va="bottom", fontsize=6.6, color=colors["red"], zorder=6)

    leg_f = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["red"],
               markeredgecolor="none", markersize=6.8, label="核心区边缘面积占比 (%)"),
        Patch(facecolor=colors["y2000"], edgecolor="#222222", linewidth=0.5, label="2000"),
        Patch(facecolor=colors["y2010"], edgecolor="#222222", linewidth=0.5, label="2010"),
        Patch(facecolor=colors["y2023"], edgecolor="#222222", linewidth=0.5, label="2023"),
    ]
    ax_f.legend(handles=leg_f, loc="upper left", bbox_to_anchor=(0.04, 0.98),
                frameon=False, fontsize=7.2, handlelength=1.0, handleheight=0.95,
                labelspacing=0.45, handletextpad=0.55)

    # ── Panel labels (bold lowercase a-f) ─────────────────────────────────────
    panel_labels = [
        (0.002, 0.999, "a"),
        (0.002, 0.521, "b"),
        (0.348, 0.521, "c"),
        (0.684, 0.521, "d"),
        (0.002, 0.256, "e"),
        (0.502, 0.256, "f"),
    ]
    for px, py, ch in panel_labels:
        fig.text(px, py, ch, fontsize=11.0, fontweight="bold", ha="left", va="top", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
