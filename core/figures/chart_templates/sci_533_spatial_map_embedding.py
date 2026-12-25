import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hex_str: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hex_str), dtype=float)


def _resolve_colors() -> dict:
    """Return cluster color dict matching reference image by default,
    or recolored decisively when NMA_FIG_PALETTE / NMA_FIG_CMAP / NMA_FIG_CUSTOM_COLORS are set."""
    default_colors = {
        "large_in": "#6E1D1B",        # dark burgundy leftmost tip
        "core_in": "#E43832",         # vivid red core
        "branch_in": "#EC6C67",       # coral salmon bridge
        "micro_in": "#B673BA",        # red-violet transition
        "micro_out": "#867BD8",       # slate lavender-indigo upper cloud
        "bypass_top": "#4A52DC",      # royal blue-violet top-right horn
        "plexus": "#A162D6",          # rich orchid purple central trunk
        "front_core": "#369958",      # emerald green bottom tip
        "front_in": "#7C76DE",        # periwinkle indigo right lobe
        "energy_conv": "#F2BC3C",     # warm amber-gold lower-right pocket
        "energy_edge": "#975C41",     # ochre-brown boundary
        "bypass_bot": "#5C91F0",      # sky cornflower blue bottom-right tip
        "scatter_pink": "#EE7F87",    # sparse coral specks near lower trunk
    }

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not (pal_env or custom_env or cmap_env):
        return default_colors

    keys = list(default_colors.keys())
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        if cmap_env:
            # Blend palette and requested colormap so both discrete & continuous theme shifts shine
            cm = plt.get_cmap(cmap_env)
            out = {}
            for i, k in enumerate(keys):
                if i % 2 == 0:
                    out[k] = mcolors.to_hex(pal[i % len(pal)])
                else:
                    out[k] = mcolors.to_hex(cm(0.10 + 0.80 * (i / max(1, len(keys) - 1))))
            return out
        return {k: mcolors.to_hex(pal[i % len(pal)]) for i, k in enumerate(keys)}

    cm = plt.get_cmap(cmap_env)
    return {k: mcolors.to_hex(cm(0.08 + 0.84 * (i / max(1, len(keys) - 1)))) for i, k in enumerate(keys)}


def _sample_blob(rng, cx, cy, sx, sy, n, angle_deg=0.0, curve_y=0.0, r2_max=3.4):
    """Sample an organic slightly curved elliptical Gaussian point cloud with crisp UMAP boundary."""
    u = rng.normal(0.0, 0.82, n)
    v = rng.normal(0.0, 0.82, n)
    r2 = u * u + v * v
    mask = r2 > r2_max
    while np.any(mask):
        m = int(mask.sum())
        u[mask] = rng.normal(0.0, 0.82, m)
        v[mask] = rng.normal(0.0, 0.82, m)
        r2 = u * u + v * v
        mask = r2 > r2_max
    x = u * sx
    y = v * sy + curve_y * (u * u)
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    xr = cx + x * ct - y * st
    yr = cy + x * st + y * ct
    return xr, yr


def _sample_ribbon(rng, pts, widths, n):
    """Sample points smoothly along a polyline centerline with variable half-widths."""
    pts = np.asarray(pts, dtype=float)
    widths = np.asarray(widths, dtype=float)
    diffs = np.diff(pts, axis=0)
    seg_lens = np.linalg.norm(diffs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total = cum[-1]
    s = rng.uniform(0.0, total, n)
    idx = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg_lens) - 1)
    t = (s - cum[idx]) / np.maximum(seg_lens[idx], 1e-8)

    base = pts[idx] * (1.0 - t[:, None]) + pts[idx + 1] * t[:, None]
    w = widths[idx] * (1.0 - t) + widths[idx + 1] * t
    tang = diffs[idx] / np.maximum(seg_lens[idx, None], 1e-8)
    norm = np.stack([-tang[:, 1], tang[:, 0]], axis=1)
    off = np.clip(rng.normal(0.0, 0.48, n), -1.05, 1.05) * w
    pos = base + norm * off[:, None]
    return pos[:, 0], pos[:, 1]


def _build_manifold(seed=20250533):
    """Generate the exact tight UMAP-like manifold geometry matching lib1_11416_p02.png."""
    rng = np.random.default_rng(seed)
    xs, ys, cs, szs, alphas = [], [], [], [], []

    def add(x, y, cname, size_lo=10, size_hi=30, alpha=0.46):
        xs.append(x)
        ys.append(y)
        cs.extend([cname] * len(x))
        szs.append(rng.uniform(size_lo, size_hi, len(x)))
        alphas.append(np.full(len(x), alpha))

    # 1. Leftmost dark tip (Large arteries / 主干输入端)
    x, y = _sample_ribbon(rng, [[0.118, 0.488], [0.155, 0.496], [0.188, 0.485]], [0.009, 0.013, 0.015], 220)
    add(x, y, "large_in", 10, 26, 0.62)

    # 2. Vivid red left main lobe (Arteries / 核心输运簇) — crisp compact contour
    x, y = _sample_blob(rng, 0.214, 0.390, 0.038, 0.068, 1150, angle_deg=-22, curve_y=0.005, r2_max=2.8)
    add(x, y, "core_in", 9, 28, 0.56)
    x, y = _sample_blob(rng, 0.236, 0.320, 0.032, 0.034, 520, angle_deg=12, r2_max=2.6)
    add(x, y, "core_in", 9, 28, 0.58)
    x, y = _sample_blob(rng, 0.184, 0.432, 0.022, 0.034, 300, angle_deg=-10, r2_max=2.6)
    add(x, y, "core_in", 9, 26, 0.54)

    # 3. Diagonal bridge (Arterioles / 细分支输运簇)
    x, y = _sample_ribbon(
        rng,
        [[0.240, 0.365], [0.294, 0.428], [0.340, 0.505], [0.382, 0.578]],
        [0.032, 0.034, 0.034, 0.034],
        1050,
    )
    add(x, y, "branch_in", 9, 28, 0.48)
    x, y = _sample_ribbon(
        rng,
        [[0.262, 0.378], [0.316, 0.452], [0.356, 0.530]],
        [0.024, 0.022, 0.020],
        380,
    )
    add(x, y, "core_in", 8, 22, 0.38)

    # 4. Upper-middle transition slope (Arterial capillaries / 输入微通道簇)
    x, y = _sample_ribbon(
        rng,
        [[0.365, 0.548], [0.402, 0.625], [0.436, 0.718], [0.464, 0.785]],
        [0.036, 0.038, 0.034, 0.026],
        960,
    )
    add(x, y, "micro_in", 9, 28, 0.44)
    x, y = _sample_blob(rng, 0.392, 0.592, 0.024, 0.044, 290, angle_deg=-25, r2_max=2.8)
    add(x, y, "branch_in", 9, 26, 0.32)

    # 5. Upper-center & right purple-indigo mass (Venous capillaries / 末梢汇流簇)
    x, y = _sample_blob(rng, 0.462, 0.712, 0.036, 0.056, 980, angle_deg=-15, r2_max=2.8)
    add(x, y, "micro_out", 9, 28, 0.46)
    x, y = _sample_blob(rng, 0.528, 0.660, 0.040, 0.048, 1020, angle_deg=18, r2_max=2.8)
    add(x, y, "micro_out", 9, 28, 0.46)
    x, y = _sample_blob(rng, 0.494, 0.618, 0.034, 0.038, 560, angle_deg=-5, r2_max=2.8)
    add(x, y, "micro_out", 9, 26, 0.40)
    # Upper bridge wash preserving clean top bay indentation at ~(0.515, 0.80)
    x, y = _sample_blob(rng, 0.436, 0.742, 0.024, 0.042, 460, angle_deg=-22, r2_max=2.6)
    add(x, y, "micro_out", 9, 26, 0.48)

    # 6. Top-right royal-blue curved horn (Venous lymphatic-like / 远端类旁路簇)
    x, y = _sample_ribbon(
        rng,
        [[0.542, 0.735], [0.584, 0.785], [0.610, 0.808], [0.568, 0.848]],
        [0.026, 0.030, 0.024, 0.019],
        780,
    )
    add(x, y, "bypass_top", 9, 28, 0.50)
    x, y = _sample_blob(rng, 0.588, 0.762, 0.022, 0.026, 260, angle_deg=-25, r2_max=2.5)
    add(x, y, "micro_out", 9, 26, 0.36)

    # 7. Central vertical violet trunk (Primary vascular plexus / 初级连通网)
    x, y = _sample_ribbon(
        rng,
        [[0.448, 0.530], [0.456, 0.435], [0.460, 0.335], [0.450, 0.252]],
        [0.036, 0.038, 0.036, 0.029],
        1420,
    )
    add(x, y, "plexus", 9, 28, 0.48)
    x, y = _sample_ribbon(
        rng,
        [[0.446, 0.325], [0.422, 0.285], [0.400, 0.242]],
        [0.020, 0.015, 0.011],
        240,
    )
    add(x, y, "plexus", 8, 24, 0.46)
    x, y = _sample_blob(rng, 0.398, 0.215, 0.014, 0.018, 70, angle_deg=20, r2_max=2.6)
    add(x, y, "scatter_pink", 10, 24, 0.48)
    x, y = _sample_blob(rng, 0.424, 0.505, 0.024, 0.036, 220, angle_deg=-15, r2_max=2.6)
    add(x, y, "micro_in", 8, 22, 0.34)

    # 8. Bottom emerald-green tip (Tip cells / 前沿节点簇)
    x, y = _sample_ribbon(
        rng,
        [[0.468, 0.236], [0.471, 0.175], [0.464, 0.118]],
        [0.022, 0.020, 0.014],
        540,
    )
    add(x, y, "front_core", 9, 26, 0.58)
    x, y = _sample_blob(rng, 0.444, 0.182, 0.012, 0.024, 110, angle_deg=10, r2_max=2.5)
    add(x, y, "front_core", 8, 22, 0.42)

    # 9. Large right periwinkle lobe (Tip cells - arterial / 输入侧前沿簇)
    x, y = _sample_blob(rng, 0.568, 0.462, 0.039, 0.062, 1380, angle_deg=-10, r2_max=2.8)
    add(x, y, "front_in", 9, 28, 0.48)
    x, y = _sample_blob(rng, 0.584, 0.376, 0.031, 0.040, 580, angle_deg=18, r2_max=2.6)
    add(x, y, "front_in", 9, 26, 0.44)
    x, y = _sample_blob(rng, 0.532, 0.532, 0.025, 0.032, 300, angle_deg=-20, r2_max=2.6)
    add(x, y, "micro_out", 9, 24, 0.32)

    # 10. Ochre-brown edge pocket between plexus and golden cluster
    x, y = _sample_blob(rng, 0.514, 0.268, 0.021, 0.032, 290, angle_deg=-12, r2_max=2.5)
    add(x, y, "energy_edge", 9, 26, 0.52)

    # 11. Golden-amber lower-right cluster (Fatty acid metabolic / 高能转换簇)
    x, y = _sample_blob(rng, 0.558, 0.214, 0.028, 0.036, 520, angle_deg=22, r2_max=2.6)
    add(x, y, "energy_conv", 9, 28, 0.56)
    x, y = _sample_blob(rng, 0.585, 0.278, 0.019, 0.025, 220, angle_deg=-18, r2_max=2.5)
    add(x, y, "energy_conv", 9, 24, 0.52)

    # 12. Sky-blue bottom-right tip (Venous lymphatic-like non-leptomeningeal / 远端类旁路簇)
    x, y = _sample_ribbon(
        rng,
        [[0.552, 0.148], [0.586, 0.168], [0.610, 0.226], [0.606, 0.270]],
        [0.016, 0.018, 0.015, 0.011],
        380,
    )
    add(x, y, "bypass_bot", 9, 26, 0.54)

    X = np.concatenate(xs)
    Y = np.concatenate(ys)
    S = np.concatenate(szs)
    A = np.concatenate(alphas)
    return X, Y, cs, S, A


def _velocity_field(x, y):
    """Smooth RBF-like vector field reproducing every flow direction of lib1_11416_p02.png:
    - Leftmost tip flows right into red core
    - Red core sweeps up-right across the bridge
    - Bridge drives strongly up-right into upper-center peak
    - Top-right horn curves right then loops slightly up-left on the outer top lip
    - Upper-mid venous pocket curves right & gently back left near its center
    - Central trunk waterfalls smoothly straight down/down-right into bottom green tip
    - Right periwinkle lobe sweeps down-right along upper edge, down-left through core, swirling into lower pocket
    - Bottom-right golden/blue pocket flows smoothly down-right/left in a crisp arc
    """
    anchors = np.array([
        # (x, y, vx, vy, sigma)
        # Leftmost tip -> right
        [0.125, 0.488,  1.00,  0.10, 0.050],
        [0.170, 0.485,  0.90, -0.18, 0.055],
        # Red core -> up-right
        [0.182, 0.425,  0.55,  0.72, 0.060],
        [0.215, 0.390,  0.72,  0.68, 0.065],
        [0.212, 0.315,  0.80,  0.56, 0.065],
        [0.258, 0.340,  0.78,  0.68, 0.065],
        # Bridge -> strongly up-right
        [0.295, 0.435,  0.62,  0.78, 0.068],
        [0.340, 0.505,  0.48,  0.88, 0.068],
        [0.382, 0.575,  0.34,  0.92, 0.068],
        # Upper-left ridge -> up-right / slightly curling right
        [0.420, 0.675,  0.32,  0.90, 0.068],
        [0.452, 0.768,  0.72,  0.52, 0.062],
        # Upper-center hub
        [0.488, 0.715,  0.82,  0.55, 0.065],
        # Top-right horn curving counter-clockwise along top lip
        [0.545, 0.745,  0.92,  0.38, 0.058],
        [0.592, 0.778,  0.55,  0.78, 0.052],
        [0.572, 0.835, -0.82,  0.32, 0.052],
        # Upper-mid venous capillaries curving left-down gently
        [0.542, 0.665, -0.78, -0.45, 0.062],
        [0.505, 0.620, -0.58, -0.72, 0.062],
        # Central trunk waterfall downward
        [0.438, 0.535,  0.22, -0.96, 0.065],
        [0.458, 0.465,  0.26, -0.95, 0.065],
        [0.456, 0.365,  0.24, -0.96, 0.065],
        [0.452, 0.265,  0.20, -0.96, 0.062],
        [0.465, 0.175,  0.14, -0.94, 0.058],
        [0.415, 0.265,  0.36, -0.88, 0.058],
        # Right periwinkle lobe sweeping down-right on upper rim then curling inward down-left like a crest
        [0.522, 0.535,  0.52, -0.82, 0.060],
        [0.576, 0.518,  0.65, -0.74, 0.058],
        [0.610, 0.438,  0.22, -0.96, 0.058],
        [0.558, 0.422, -0.18, -0.96, 0.058],
        [0.536, 0.345,  0.48, -0.86, 0.056],
        # Lower-right energy/bypass whorl flowing sharply down-right & left along bottom rim
        [0.592, 0.305,  0.44, -0.88, 0.052],
        [0.562, 0.225, -0.82, -0.45, 0.054],
        [0.515, 0.245, -0.38, -0.88, 0.054],
        [0.558, 0.155,  0.90, -0.22, 0.048],
        [0.605, 0.195,  0.40,  0.78, 0.050],
    ])
    ax_, ay_, vx_, vy_, sig_ = anchors.T
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    scalar = x_arr.ndim == 0
    if scalar:
        dx = x_arr - ax_
        dy = y_arr - ay_
        w = np.exp(-0.5 * (dx * dx + dy * dy) / (sig_ * sig_))
        ws = w.sum() + 1e-12
        u = float((w * vx_).sum() / ws)
        v = float((w * vy_).sum() / ws)
        norm = np.hypot(u, v) + 1e-12
        return u / norm, v / norm
    dx = x_arr[..., None] - ax_
    dy = y_arr[..., None] - ay_
    w = np.exp(-0.5 * (dx * dx + dy * dy) / (sig_ * sig_))
    ws = w.sum(axis=-1) + 1e-12
    u = (w * vx_).sum(axis=-1) / ws
    v = (w * vy_).sum(axis=-1) / ws
    norm = np.hypot(u, v) + 1e-12
    return u / norm, v / norm


def _rk4_step(x, y, dt, direction=1.0):
    k1x, k1y = _velocity_field(x, y)
    k2x, k2y = _velocity_field(x + 0.5 * dt * direction * k1x, y + 0.5 * dt * direction * k1y)
    k3x, k3y = _velocity_field(x + 0.5 * dt * direction * k2x, y + 0.5 * dt * direction * k2y)
    k4x, k4y = _velocity_field(x + dt * direction * k3x, y + dt * direction * k3y)
    nx = x + (dt * direction / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
    ny = y + (dt * direction / 6.0) * (k1y + 2 * k2y + 2 * k3y + k4y)
    return nx, ny


def _integrate_streamlines(X, Y, seed=42):
    """Create crisp, density-masked scVelo-style streamlines with balanced spacing."""
    kde = gaussian_kde(np.vstack([X, Y]), bw_method=0.115)
    gx = np.linspace(0.08, 0.67, 190)
    gy = np.linspace(0.07, 0.90, 190)
    GX, GY = np.meshgrid(gx, gy)
    Z = kde(np.vstack([GX.ravel(), GY.ravel()])).reshape(GX.shape)
    z_thresh = np.percentile(Z[Z > Z.max() * 0.02], 24)

    def in_mask(px, py):
        if px < 0.085 or px > 0.665 or py < 0.075 or py > 0.895:
            return False
        ix = int(np.clip((px - 0.08) / (0.67 - 0.08) * (len(gx) - 1), 0, len(gx) - 1))
        iy = int(np.clip((py - 0.07) / (0.90 - 0.07) * (len(gy) - 1), 0, len(gy) - 1))
        return Z[iy, ix] >= z_thresh

    # Occupancy grid to avoid overlapping clumped lines while keeping lush scVelo density
    occ_n = 115
    occ = np.zeros((occ_n, occ_n), dtype=bool)

    def to_occ(px, py):
        ix = int(np.clip((px - 0.08) / 0.59 * (occ_n - 1), 0, occ_n - 1))
        iy = int(np.clip((py - 0.07) / 0.83 * (occ_n - 1), 0, occ_n - 1))
        return ix, iy

    def mark_occ(px, py, pad=1):
        ix, iy = to_occ(px, py)
        occ[max(0, iy - pad):min(occ_n, iy + pad + 1), max(0, ix - pad):min(occ_n, ix + pad + 1)] = True

    rng = np.random.default_rng(seed)
    # Candidate seeds on a jittered dense grid spanning the manifold
    sx_vals = np.linspace(0.11, 0.635, 34)
    sy_vals = np.linspace(0.10, 0.86, 38)
    seeds = []
    for sx in sx_vals:
        for sy in sy_vals:
            px = sx + rng.uniform(-0.005, 0.005)
            py = sy + rng.uniform(-0.005, 0.005)
            if in_mask(px, py):
                seeds.append((px, py))
    # Prioritize seeds slightly further from boundary for long graceful curves
    rng.shuffle(seeds)

    dt = 0.0038
    max_steps = 46
    streams = []

    for sx, sy in seeds:
        ix, iy = to_occ(sx, sy)
        if occ[iy, ix]:
            continue

        def trace(direction):
            pts = [(sx, sy)]
            cx, cy = sx, sy
            local_visited = set()
            for st in range(max_steps):
                nx, ny = _rk4_step(cx, cy, dt, direction)
                if not in_mask(nx, ny):
                    break
                cell = to_occ(nx, ny)
                if st > 4 and occ[cell[1], cell[0]] and cell not in local_visited:
                    break
                if np.hypot(nx - cx, ny - cy) < 1e-5:
                    break
                pts.append((nx, ny))
                local_visited.add(cell)
                cx, cy = nx, ny
            return pts

        fwd = trace(1.0)
        bwd = trace(-1.0)
        line = bwd[::-1][:-1] + fwd
        if len(line) < 9:
            continue
        arr = np.array(line, dtype=float)
        # Ensure minimum arc length
        arc = np.sum(np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1])))
        if arc < 0.032:
            continue
        for px, py in arr[::2]:
            mark_occ(px, py, pad=1)
        streams.append(arr)

    return streams


def _draw_arrowhead(ax, x, y, dx, dy, size=0.0115, width_ratio=0.72, color="#0B0B0B", zorder=6):
    """Draw a crisp solid black triangular scVelo-style arrowhead in data coords
    (adjusted for axes aspect ratio so triangles remain equilateral/sharp)."""
    norm = np.hypot(dx, dy)
    if norm < 1e-10:
        return
    ux, uy = dx / norm, dy / norm
    # Because figure AR is 9.5/6.02 = 1.578 while axes span [0,1]x[0,1], convert visually
    ar = 9.5 / 6.02
    # Work in isotropic display-like coordinates
    ux_d, uy_d = ux * ar, uy
    dnorm = np.hypot(ux_d, uy_d)
    ux_d /= dnorm
    uy_d /= dnorm
    px_d, py_d = -uy_d, ux_d

    tip_d = np.array([x * ar, y]) + 0.52 * size * np.array([ux_d, uy_d])
    base_d = np.array([x * ar, y]) - 0.48 * size * np.array([ux_d, uy_d])
    left_d = base_d + 0.50 * size * width_ratio * np.array([px_d, py_d])
    right_d = base_d - 0.50 * size * width_ratio * np.array([px_d, py_d])

    verts = np.array([
        [tip_d[0] / ar, tip_d[1]],
        [left_d[0] / ar, left_d[1]],
        [right_d[0] / ar, right_d[1]],
    ])
    ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor=color, linewidth=0.2, zorder=zorder))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    X, Y, C_keys, S, A = _build_manifold(seed=20250533)
    streams = _integrate_streamlines(X, Y, seed=77)

    # Exact aspect ratio matching 950x602 reference (AR = 1.578)
    fig = plt.figure(figsize=(9.5, 6.02), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    ax.set_facecolor("#FFFFFF")

    # Shuffle point plotting order for natural overlapping watercolor mixing across cluster boundaries
    rng = np.random.default_rng(1234)
    order = rng.permutation(len(X))
    rgba = np.zeros((len(X), 4), dtype=float)
    rgb_cache = {k: _hex_to_rgb(v) for k, v in colors.items()}
    for i, idx in enumerate(order):
        rgba[i, :3] = rgb_cache[C_keys[idx]]
        rgba[i, 3] = A[idx]

    ax.scatter(
        X[order],
        Y[order],
        s=S[order],
        c=rgba,
        edgecolors="none",
        rasterized=False,
        zorder=2,
    )

    # Slight extra vivid density core for red / green / amber highlights matching reference richness
    for cname, alpha_boost in [("large_in", 0.30), ("front_core", 0.24), ("energy_conv", 0.24), ("bypass_top", 0.20)]:
        mask = np.array([k == cname for k in C_keys])
        ax.scatter(
            X[mask],
            Y[mask],
            s=S[mask] * 0.55,
            color=colors[cname],
            alpha=alpha_boost,
            edgecolors="none",
            zorder=3,
        )

    # Draw smooth scVelo-style streamlines + prominent solid black triangular arrowheads
    ar_val = 9.5 / 6.02
    arrow_positions = []
    min_arrow_dist = 0.036

    for line in streams:
        ax.plot(line[:, 0], line[:, 1], color="#0E0E0E", linewidth=0.82, solid_capstyle="round", alpha=0.95, zorder=4)
        dx = np.diff(line[:, 0]) * ar_val
        dy = np.diff(line[:, 1])
        ds = np.hypot(dx, dy)
        cum = np.concatenate([[0.0], np.cumsum(ds)])
        total = cum[-1]
        if total < 0.044:
            continue
        n_arrows = max(1, min(4, int(total / 0.064) + 1))
        fracs = np.linspace(0.24, 0.80, n_arrows) if n_arrows > 1 else [0.52]
        for f in fracs:
            target = f * total
            idx = int(np.clip(np.searchsorted(cum, target), 1, len(line) - 2))
            px, py = line[idx, 0], line[idx, 1]
            too_close = False
            for ax0, ay0 in arrow_positions:
                if np.hypot((px - ax0) * ar_val, py - ay0) < min_arrow_dist:
                    too_close = True
                    break
            if too_close:
                continue
            tx = line[idx + 1, 0] - line[idx - 1, 0]
            ty = line[idx + 1, 1] - line[idx - 1, 1]
            _draw_arrowhead(ax, px, py, tx, ty, size=0.0235, width_ratio=0.88, color="#050505", zorder=6)
            arrow_positions.append((px, py))

    # Panel label 'b' and title (domain-desensitized Chinese)
    ax.text(0.032, 0.916, "b", fontsize=25, fontweight="bold", color="#0A0A0A", ha="left", va="center", zorder=8)
    ax.text(0.505, 0.935, "核心状态群落", fontsize=15.5, fontweight="normal", color="#111111", ha="center", va="center", zorder=8)

    # Annotations: (text, text_xy, target_xy, ha, va)
    annotations = [
        # Left column
        ("输入微通道簇", (0.305, 0.815), (0.402, 0.640), "right", "center"),
        ("细分支输运簇", (0.275, 0.702), (0.332, 0.542), "right", "center"),
        ("核心输运簇",   (0.185, 0.608), (0.214, 0.455), "right", "center"),
        ("主干输入端",   (0.088, 0.372), (0.132, 0.486), "center", "center"),
        ("初级连通网",   (0.300, 0.216), (0.432, 0.308), "right", "center"),
        ("前沿节点簇",   (0.398, 0.086), (0.456, 0.130), "right", "center"),
        # Right column
        ("远端类旁路簇",           (0.692, 0.818), (0.602, 0.785), "left", "center"),
        ("末梢汇流簇",             (0.695, 0.648), (0.580, 0.620), "left", "center"),
        ("输入侧前沿簇",           (0.695, 0.462), (0.602, 0.422), "left", "center"),
        ("高能转换簇\n（非表层域）", (0.695, 0.292), (0.586, 0.275), "left", "center"),
        ("远端类旁路簇\n（非表层域）", (0.695, 0.125), (0.592, 0.175), "left", "center"),
    ]

    for label, (tx, ty), (px, py), ha, va in annotations:
        # Slight gap before text so leader line never touches glyphs
        gap_x = 0.012 if ha == "right" else (-0.012 if ha == "left" else 0.0)
        gap_y = 0.036 if ha == "center" else 0.0
        lx = tx + gap_x
        ly = ty + gap_y
        ax.plot([lx, px], [ly, py], color="#1A1A1A", linewidth=0.92, solid_capstyle="round", zorder=7)
        ax.text(
            tx,
            ty,
            label,
            fontsize=13.5,
            color="#111111",
            ha=ha,
            va=va,
            linespacing=1.22,
            zorder=8,
        )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
