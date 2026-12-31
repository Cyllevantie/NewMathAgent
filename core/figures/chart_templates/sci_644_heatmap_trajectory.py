# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _expand_palette(colors: list[str], n: int) -> list[str]:
    if len(colors) >= n:
        return list(colors[:n])
    base_rgb = np.array([_hex_to_rgb(c) for c in colors], dtype=float)
    xs = np.linspace(0.0, 1.0, len(base_rgb))
    xt = np.linspace(0.0, 1.0, n)
    out = []
    for t in xt:
        r = float(np.clip(np.interp(t, xs, base_rgb[:, 0]), 0.0, 1.0))
        g = float(np.clip(np.interp(t, xs, base_rgb[:, 1]), 0.0, 1.0))
        b = float(np.clip(np.interp(t, xs, base_rgb[:, 2]), 0.0, 1.0))
        out.append("#{:02X}{:02X}{:02X}".format(int(round(r * 255)), int(round(g * 255)), int(round(b * 255))))
    return out


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_cluster_colors = [
        "#B9B520",  # 簇群 A (olive yellow)
        "#8D55A6",  # 簇群 B (purple)
        "#8C4A42",  # 簇群 C (brown)
        "#D56BA6",  # 簇群 D (pink)
        "#7D7F82",  # 过渡态 (gray)
        "#1E71B4",  # 初始簇 (blue)
        "#CB2422",  # 簇群 E (crimson)
        "#9163B5",  # 簇群 F (lavender purple)
        "#2B8C2B",  # 簇群 G (forest green)
    ]
    default_branch_colors = ["#EB8465", "#8E8F91", "#009DD9"]
    default_cmap = LinearSegmentedColormap.from_list(
        "ref_heatmap",
        [
            (0.00, "#2B328A"),
            (0.14, "#3A6CA9"),
            (0.28, "#42ADDD"),
            (0.42, "#7DC7C8"),
            (0.54, "#8CC895"),
            (0.68, "#C4D053"),
            (0.80, "#F6E238"),
            (0.90, "#E76729"),
            (1.00, "#B80D1B"),
        ],
    )

    recolor_pal = bool(env_pal or env_custom)
    if recolor_pal:
        pal = list(get_palette("auto"))
        cluster_colors = _expand_palette(pal, 9)
        branch_colors = [
            cluster_colors[0],
            "#8A8D91",
            cluster_colors[min(2, len(cluster_colors) - 1)],
        ]
    else:
        cluster_colors = default_cluster_colors
        branch_colors = default_branch_colors

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif recolor_pal:
        pal = list(get_palette("auto"))
        stops = pal[: min(len(pal), 5)]
        if len(stops) >= 3:
            cmap = LinearSegmentedColormap.from_list(
                "pal_heatmap",
                [stops[0], stops[1], "#F4F4EE", stops[-2], stops[-1]],
            )
        elif len(stops) == 2:
            cmap = LinearSegmentedColormap.from_list("pal_heatmap", [stops[0], "#F5F5F0", stops[1]])
        else:
            cmap = plt.get_cmap("viridis")
    else:
        cmap = default_cmap

    return cluster_colors, branch_colors, cmap


def _sample_branch_points(
    rng: np.random.Generator,
    ctrl_xy: np.ndarray,
    n_pts: int,
    t_range: tuple[float, float],
    probs: dict[int, float],
    perp_std: float,
    rib_count: int = 0,
    rib_spread: float = 0.015,
    along_bias: str = "uniform",
):
    ctrl_xy = np.asarray(ctrl_xy, dtype=float)
    s = np.linspace(0.0, 1.0, len(ctrl_xy))
    fx = PchipInterpolator(s, ctrl_xy[:, 0]) if np.all(np.diff(s) > 0) else None
    fy = PchipInterpolator(s, ctrl_xy[:, 1]) if fx is not None else None
    if fx is None:
        raise ValueError("Invalid control points")

    if along_bias == "tip_heavy":
        u = rng.beta(1.8, 0.9, size=n_pts)
    elif along_bias == "root_heavy":
        u = rng.beta(0.9, 1.7, size=n_pts)
    else:
        u = rng.uniform(0.0, 1.0, size=n_pts)

    if rib_count > 0:
        ribs = np.linspace(t_range[0], t_range[1], rib_count)
        idx = rng.integers(0, rib_count, size=n_pts)
        t = ribs[idx] + rng.normal(0.0, (t_range[1] - t_range[0]) / (rib_count * 4.5), size=n_pts)
        t = np.clip(t, t_range[0], t_range[1])
    else:
        t = t_range[0] + u * (t_range[1] - t_range[0])

    dt = 0.004
    t_p = np.clip(t + dt, 0.0, 1.0)
    t_m = np.clip(t - dt, 0.0, 1.0)
    dx = fx(t_p) - fx(t_m)
    dy = fy(t_p) - fy(t_m)
    norm = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / norm, dx / norm

    offset = rng.normal(0.0, perp_std, size=n_pts)
    if rib_count > 0:
        offset += rng.uniform(-rib_spread, rib_spread, size=n_pts)

    x = fx(t) + nx * offset
    y = fy(t) + ny * offset

    keys = np.array(list(probs.keys()), dtype=int)
    p = np.array(list(probs.values()), dtype=float)
    p = p / p.sum()
    c = rng.choice(keys, size=n_pts, p=p)
    return x, y, c


def _build_trajectory_data(rng: np.random.Generator):
    # Control points in scatter space roughly [0, 1] x [0, 1]
    node1 = np.array([0.415, 0.720])
    node2 = np.array([0.745, 0.560])

    # Backbone curves
    top_ctrl = np.array([[0.415, 0.720], [0.418, 0.785], [0.412, 0.855], [0.416, 0.905]])
    left_ctrl = np.array([[0.415, 0.720], [0.310, 0.655], [0.205, 0.585], [0.115, 0.505], [0.068, 0.435]])
    mid_ctrl = np.array([[0.415, 0.720], [0.515, 0.680], [0.630, 0.625], [0.745, 0.560]])
    ur_ctrl = np.array([[0.745, 0.560], [0.805, 0.610], [0.875, 0.675], [0.920, 0.745]])
    lr_ctrl = np.array([[0.745, 0.560], [0.778, 0.470], [0.805, 0.355], [0.818, 0.245], [0.790, 0.160]])

    xs, ys, cs, sz = [], [], [], []

    def add(x, y, c, s=5.0):
        xs.append(x)
        ys.append(y)
        cs.append(c)
        sz.append(np.full_like(x, s, dtype=float))

    # 1. Left branch (from node 1 down-left to brown/pink terminal tip)
    # Striated upper/mid shaft (red + brown + subtle pink/gray/olive)
    x, y, c = _sample_branch_points(
        rng, left_ctrl, 620, (0.04, 0.88),
        {2: 0.44, 6: 0.34, 3: 0.11, 4: 0.06, 0: 0.03, 7: 0.02},
        perp_std=0.020, rib_count=36, rib_spread=0.010,
    )
    add(x, y, c, 4.6)

    # Extra crisp red stripe near node 1 on left branch
    x, y, c = _sample_branch_points(
        rng, left_ctrl, 160, (0.05, 0.48),
        {6: 0.68, 2: 0.22, 0: 0.10},
        perp_std=0.013, rib_count=16, rib_spread=0.008,
    )
    add(x, y, c, 4.8)

    # Dense brown terminal cluster at bottom-left tip
    n_tip_l = 320
    bx = rng.normal(0.072, 0.024, size=n_tip_l)
    by = rng.normal(0.438, 0.028, size=n_tip_l)
    bc = rng.choice([2, 3, 6], size=n_tip_l, p=[0.84, 0.13, 0.03])
    add(bx, by, bc, 5.4)

    # Soft pink halo underneath bottom-left tip
    n_halo = 95
    hx = rng.normal(0.078, 0.026, size=n_halo)
    hy = rng.normal(0.392, 0.020, size=n_halo)
    hc = rng.choice([3, 2], size=n_halo, p=[0.82, 0.18])
    add(hx, hy, hc, 4.4)

    # 2. Top branch (from node 1 straight up to dense red tip)
    x, y, c = _sample_branch_points(
        rng, top_ctrl, 220, (0.02, 0.82),
        {0: 0.34, 6: 0.26, 2: 0.16, 3: 0.10, 7: 0.08, 4: 0.06},
        perp_std=0.015, rib_count=14, rib_spread=0.008,
    )
    add(x, y, c, 4.6)

    # Dense red top cap
    n_top = 340
    ang = rng.uniform(0, 2 * np.pi, size=n_top)
    rad = np.sqrt(rng.uniform(0, 1, size=n_top))
    tx = 0.415 + rad * 0.030 * np.cos(ang) + rng.normal(0, 0.006, size=n_top)
    ty = 0.908 + rad * 0.032 * np.sin(ang) + rng.normal(0, 0.006, size=n_top)
    tc = rng.choice([6, 2, 0], size=n_top, p=[0.88, 0.08, 0.04])
    add(tx, ty, tc, 5.2)

    # 3. Middle bridge (node 1 -> node 2)
    x, y, c = _sample_branch_points(
        rng, mid_ctrl, 540, (0.02, 0.96),
        {0: 0.48, 6: 0.14, 5: 0.12, 4: 0.10, 2: 0.06, 7: 0.06, 3: 0.04},
        perp_std=0.024, rib_count=26, rib_spread=0.012,
    )
    add(x, y, c, 4.6)

    # Blue/olive cluster transition right before node 2
    x, y, c = _sample_branch_points(
        rng, mid_ctrl, 160, (0.55, 0.97),
        {0: 0.45, 5: 0.34, 4: 0.13, 8: 0.08},
        perp_std=0.020, rib_count=12, rib_spread=0.010,
    )
    add(x, y, c, 4.8)

    # Hanging sparse purple/magenta scatter arc underneath the middle bridge
    n_arc = 55
    ta = rng.uniform(0.08, 0.92, size=n_arc)
    ax_p = 0.41 + ta * 0.30 + rng.normal(0.0, 0.015, size=n_arc)
    ay_p = 0.655 - 0.075 * np.sin(np.pi * ta) - rng.uniform(0.015, 0.065, size=n_arc)
    ac_p = rng.choice([7, 1, 3, 2, 4], size=n_arc, p=[0.42, 0.36, 0.10, 0.06, 0.06])
    add(ax_p, ay_p, ac_p, 4.3)

    # 4. Upper-right branch (node 2 -> top-right blue/green cluster)
    x, y, c = _sample_branch_points(
        rng, ur_ctrl, 360, (0.04, 0.98),
        {5: 0.44, 8: 0.22, 0: 0.12, 4: 0.10, 7: 0.07, 1: 0.05},
        perp_std=0.022, rib_count=18, rib_spread=0.010,
    )
    add(x, y, c, 4.6)

    # Dense blue/green/cyan-ish cap at upper-right tip
    n_ur = 190
    ux = rng.normal(0.905, 0.026, size=n_ur)
    uy = rng.normal(0.715, 0.036, size=n_ur)
    uc = rng.choice([5, 8, 4, 1], size=n_ur, p=[0.52, 0.32, 0.10, 0.06])
    add(ux, uy, uc, 5.0)

    # 5. Lower-right branch (node 2 -> bottom purple tail with green side band)
    x, y, c = _sample_branch_points(
        rng, lr_ctrl, 620, (0.03, 0.92),
        {5: 0.32, 8: 0.22, 4: 0.13, 7: 0.15, 1: 0.10, 3: 0.05, 2: 0.03},
        perp_std=0.017, rib_count=32, rib_spread=0.009,
    )
    add(x, y, c, 4.6)

    # Distinct green patch along right edge of lower-right shaft
    n_gr = 190
    tg = rng.uniform(0.32, 0.80, size=n_gr)
    f_lrx = PchipInterpolator(np.linspace(0, 1, len(lr_ctrl)), lr_ctrl[:, 0])
    f_lry = PchipInterpolator(np.linspace(0, 1, len(lr_ctrl)), lr_ctrl[:, 1])
    gx = f_lrx(tg) + rng.normal(0.020, 0.010, size=n_gr)
    gy = f_lry(tg) + rng.normal(0.0, 0.012, size=n_gr)
    gc = rng.choice([8, 5, 4], size=n_gr, p=[0.76, 0.16, 0.08])
    add(gx, gy, gc, 4.8)

    # Dense purple terminal club at bottom
    n_bot = 360
    px = rng.normal(0.778, 0.024, size=n_bot)
    py = rng.normal(0.165, 0.035, size=n_bot)
    pc = rng.choice([7, 1, 3, 4], size=n_bot, p=[0.46, 0.40, 0.08, 0.06])
    add(px, py, pc, 5.2)

    all_x = np.concatenate(xs)
    all_y = np.concatenate(ys)
    all_c = np.concatenate(cs)
    all_s = np.concatenate(sz)

    # Shuffle draw order slightly so colors blend naturally
    perm = rng.permutation(len(all_x))
    return (
        all_x[perm],
        all_y[perm],
        all_c[perm],
        all_s[perm],
        [top_ctrl, left_ctrl, mid_ctrl, ur_ctrl, lr_ctrl],
        node1,
        node2,
    )


def _smooth_row(
    rng: np.random.Generator,
    left_knots: list[tuple[float, float]],
    right_knots: list[tuple[float, float]],
    n_half: int = 52,
    noise: float = 0.045,
) -> tuple[np.ndarray, np.ndarray]:
    u = np.linspace(0.0, 1.0, n_half)
    lx, ly = zip(*left_knots)
    rx, ry = zip(*right_knots)
    left = PchipInterpolator(lx, ly)(u) + rng.normal(0.0, noise, size=n_half)
    right = PchipInterpolator(rx, ry)(u) + rng.normal(0.0, noise, size=n_half)
    return left, right


def _build_heatmap_blocks(rng: np.random.Generator, n_half: int = 52):
    # Top heatmap: 3 groups of 3 rows (range ~ [-1, 3])
    top_specs = [
        # Group A
        (
            "指标 A1",
            [(0.0, -0.15), (0.20, -0.52), (0.42, -0.35), (0.58, 0.45), (0.72, 1.85), (0.83, 2.65), (0.93, 1.95), (1.0, 1.45)],
            [(0.0, 1.65), (0.14, 2.15), (0.30, 1.45), (0.50, 0.15), (0.72, -0.45), (1.0, -0.50)],
        ),
        (
            "指标 A2",
            [(0.0, -0.05), (0.22, -0.50), (0.44, -0.28), (0.60, 0.55), (0.74, 2.15), (0.85, 2.45), (0.94, 1.80), (1.0, 1.35)],
            [(0.0, 1.50), (0.15, 2.10), (0.34, 1.25), (0.52, -0.05), (0.76, -0.52), (1.0, -0.54)],
        ),
        (
            "指标 A3",
            [(0.0, -0.05), (0.20, -0.52), (0.42, -0.30), (0.58, 0.40), (0.73, 1.95), (0.84, 2.55), (0.94, 1.90), (1.0, 1.55)],
            [(0.0, 1.70), (0.14, 2.20), (0.32, 1.35), (0.52, 0.00), (0.76, -0.55), (1.0, -0.58)],
        ),
        # Group B
        (
            "指标 B1",
            [(0.0, -0.90), (0.22, -0.60), (0.45, 0.30), (0.65, 0.72), (0.78, 0.10), (0.88, -0.30), (1.0, 0.28)],
            [(0.0, 0.28), (0.22, 0.90), (0.48, 1.12), (0.72, 1.35), (0.88, 2.05), (1.0, 1.72)],
        ),
        (
            "指标 B2",
            [(0.0, -0.45), (0.22, -0.18), (0.45, 0.55), (0.66, 0.80), (0.80, -0.10), (0.89, -0.25), (1.0, 0.22)],
            [(0.0, 0.22), (0.24, 0.85), (0.50, 1.10), (0.70, 1.40), (0.86, 2.98), (1.0, 2.65)],
        ),
        (
            "指标 B3",
            [(0.0, -0.52), (0.22, -0.22), (0.45, 0.48), (0.66, 0.75), (0.80, -0.28), (0.89, -0.45), (1.0, 0.12)],
            [(0.0, 0.15), (0.24, 0.80), (0.50, 1.10), (0.70, 1.55), (0.86, 3.02), (1.0, 2.55)],
        ),
        # Group C
        (
            "指标 C1",
            [(0.0, 2.95), (0.08, 2.50), (0.17, 1.05), (0.29, 0.15), (0.50, 0.22), (0.70, -0.32), (0.88, -0.52), (1.0, -0.58)],
            [(0.0, -0.68), (0.30, -0.78), (0.55, -0.52), (0.78, -0.05), (1.0, 0.48)],
        ),
        (
            "指标 C2",
            [(0.0, 3.05), (0.09, 2.45), (0.18, 0.92), (0.30, 0.10), (0.52, 0.18), (0.72, -0.28), (0.88, -0.40), (1.0, -0.42)],
            [(0.0, -0.45), (0.32, -0.32), (0.60, -0.05), (0.82, 0.18), (1.0, 0.25)],
        ),
        (
            "指标 C3",
            [(0.0, 3.00), (0.09, 2.55), (0.19, 1.02), (0.31, 0.22), (0.52, 0.18), (0.72, -0.22), (0.88, -0.38), (1.0, -0.45)],
            [(0.0, -0.52), (0.30, -0.42), (0.58, -0.10), (0.82, 0.12), (1.0, 0.22)],
        ),
    ]

    # Bottom heatmap: 3 groups of 3 rows (range ~ [-2, 3])
    bot_specs = [
        # Group D
        (
            "指标 D1",
            [(0.0, -1.52), (0.20, -1.40), (0.42, -0.42), (0.65, 0.60), (0.86, 1.02), (1.0, 0.62)],
            [(0.0, 0.62), (0.24, 1.12), (0.55, 1.25), (0.76, 0.32), (0.90, -0.92), (1.0, -1.48)],
        ),
        (
            "指标 D2",
            [(0.0, -1.42), (0.20, -1.28), (0.42, -0.22), (0.65, 0.72), (0.86, 1.15), (1.0, 0.85)],
            [(0.0, 0.85), (0.24, 1.38), (0.55, 1.36), (0.76, 0.42), (0.88, -0.72), (1.0, -1.42)],
        ),
        (
            "指标 D3",
            [(0.0, -1.25), (0.20, -1.10), (0.42, -0.05), (0.66, 0.78), (0.84, 0.82), (0.92, 1.35), (0.965, 2.55), (1.0, 1.05)],
            [(0.0, 0.65), (0.25, 0.98), (0.55, 0.92), (0.76, 0.25), (0.88, -0.70), (1.0, -1.32)],
        ),
        # Group E
        (
            "指标 E1",
            [(0.0, 0.15), (0.24, 0.05), (0.52, -0.25), (0.74, 0.35), (0.89, 0.78), (1.0, 0.25)],
            [(0.0, 0.22), (0.28, 0.32), (0.56, 0.52), (0.74, 0.95), (0.87, 2.25), (0.96, 3.00), (1.0, 2.95)],
        ),
        (
            "指标 E2",
            [(0.0, -1.25), (0.24, -1.02), (0.54, -0.35), (0.75, 0.32), (0.89, 0.82), (1.0, 0.35)],
            [(0.0, 0.35), (0.26, 0.58), (0.54, 0.78), (0.73, 1.28), (0.86, 2.65), (0.95, 3.08), (1.0, 3.00)],
        ),
        (
            "指标 E3",
            [(0.0, -0.08), (0.26, -0.10), (0.54, -0.26), (0.74, 0.22), (0.88, 0.62), (1.0, 0.15)],
            [(0.0, 0.15), (0.28, 0.35), (0.56, 0.52), (0.73, 1.00), (0.86, 2.55), (0.95, 3.05), (1.0, 2.98)],
        ),
        # Group F
        (
            "指标 F1",
            [(0.0, 3.02), (0.09, 2.55), (0.18, 1.55), (0.32, 1.22), (0.56, 1.08), (0.80, 0.76), (1.0, 0.50)],
            [(0.0, 0.48), (0.32, 0.38), (0.62, -0.12), (0.84, -0.78), (1.0, -1.32)],
        ),
        (
            "指标 F2",
            [(0.0, 2.95), (0.09, 2.45), (0.18, 1.45), (0.32, 1.02), (0.56, 0.88), (0.80, 0.56), (1.0, 0.32)],
            [(0.0, 0.32), (0.34, 0.28), (0.64, -0.18), (0.84, -0.78), (1.0, -1.15)],
        ),
        (
            "指标 F3",
            [(0.0, 2.25), (0.14, 2.38), (0.28, 2.15), (0.42, 1.55), (0.62, 0.92), (0.85, 0.58), (1.0, 0.42)],
            [(0.0, 0.36), (0.34, 0.26), (0.64, -0.18), (0.85, -0.78), (1.0, -1.12)],
        ),
    ]

    def materialize(specs):
        left_rows, right_rows, labels = [], [], []
        for lbl, lk, rk in specs:
            l_arr, r_arr = _smooth_row(rng, lk, rk, n_half=n_half, noise=0.055)
            left_rows.append(l_arr)
            right_rows.append(r_arr)
            labels.append(lbl)
        return np.vstack(left_rows), np.vstack(right_rows), labels

    return materialize(top_specs), materialize(bot_specs)


def _draw_branch_strip(ax, branch_colors, n_half: int = 52):
    # Subtle per-bin tonal variation inside the 3 annotation segments
    rng = np.random.default_rng(123)
    c1 = np.array(_hex_to_rgb(branch_colors[0]))
    c2 = np.array(_hex_to_rgb(branch_colors[1]))
    c3 = np.array(_hex_to_rgb(branch_colors[2]))

    def make_half(is_left: bool):
        arr = np.zeros((1, n_half, 3), dtype=float)
        if is_left:
            cut = int(round(n_half * 0.27))
            for j in range(n_half):
                base = c1 if j < cut else c2
                jitter = rng.uniform(-0.045, 0.045)
                arr[0, j] = np.clip(base + jitter, 0.0, 1.0)
        else:
            cut = int(round(n_half * 0.70))
            for j in range(n_half):
                base = c2 if j < cut else c3
                jitter = rng.uniform(-0.045, 0.045)
                arr[0, j] = np.clip(base + jitter, 0.0, 1.0)
        return arr

    ax.imshow(make_half(True), aspect="auto", interpolation="nearest", extent=[0.0, 0.4965, 0.0, 1.0])
    ax.imshow(make_half(False), aspect="auto", interpolation="nearest", extent=[0.5035, 1.0, 0.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")


def _draw_grouped_heatmap(fig, x0, y0, w, h, left_mat, right_mat, labels, cmap, vmin, vmax, cax, ticks, label_fs=10.4):
    # Split vertically into 3 sub-blocks of 3 rows separated by crisp white gaps
    gap_y = 0.011
    sub_h = (h - 2.0 * gap_y) / 3.0
    mappable = None

    for g in range(3):
        # top group g=0 at highest y
        gy = y0 + (2 - g) * (sub_h + gap_y)
        r0, r1 = g * 3, (g + 1) * 3
        sub_l = left_mat[r0:r1, :]
        sub_r = right_mat[r0:r1, :]
        sub_lbl = labels[r0:r1]

        ax_l = fig.add_axes([x0, gy, w * 0.4965, sub_h])
        mappable = ax_l.imshow(
            sub_l, aspect="auto", interpolation="nearest", cmap=cmap, vmin=vmin, vmax=vmax
        )
        ax_l.set_xticks([])
        ax_l.set_yticks([])
        for sp in ax_l.spines.values():
            sp.set_visible(False)

        ax_r = fig.add_axes([x0 + w * 0.5035, gy, w * 0.4965, sub_h])
        ax_r.imshow(
            sub_r, aspect="auto", interpolation="nearest", cmap=cmap, vmin=vmin, vmax=vmax
        )
        ax_r.set_xticks([])
        ax_r.yaxis.tick_right()
        ax_r.set_yticks([0, 1, 2])
        ax_r.set_yticklabels(sub_lbl, fontsize=label_fs, color="#1A1A1A")
        ax_r.tick_params(axis="y", length=0, pad=5)
        for sp in ax_r.spines.values():
            sp.set_visible(False)

    cb = fig.colorbar(mappable, cax=cax)
    cb.set_ticks(ticks)
    cb.ax.tick_params(labelsize=9.8, length=0, pad=4, colors="#1A1A1A")
    cb.outline.set_visible(False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260417)
    cluster_colors, branch_colors, cmap = _resolve_theme()

    cluster_labels = [
        "簇群 A",
        "簇群 B",
        "簇群 C",
        "簇群 D",
        "过渡态",
        "初始簇",
        "簇群 E",
        "簇群 F",
        "簇群 G",
    ]

    # Exact reference aspect ratio: 2205 / 928 = 2.3761
    fig = plt.figure(figsize=(11.025, 4.64), facecolor="#FFFFFF")

    # Invisible corner anchors to lock output AR under bbox_inches="tight"
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none", zorder=-10)
    )
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ── Left Panel: Branching Trajectory Scatter ──────────────────────────────
    ax_sc = fig.add_axes([0.042, 0.145, 0.292, 0.745])
    ax_sc.set_facecolor("#FFFFFF")

    all_x, all_y, all_c, all_s, branches, node1, node2 = _build_trajectory_data(rng)

    # Trajectory scatter points
    point_colors = [cluster_colors[idx] for idx in all_c]
    ax_sc.scatter(all_x, all_y, s=all_s, c=point_colors, edgecolors="none", alpha=0.92, zorder=2, rasterized=False)

    # Thin dark backbone curves layered subtly along branch cores
    for ctrl in branches:
        s_ctrl = np.linspace(0.0, 1.0, len(ctrl))
        s_fine = np.linspace(0.0, 1.0, 80)
        bx = PchipInterpolator(s_ctrl, ctrl[:, 0])(s_fine)
        by = PchipInterpolator(s_ctrl, ctrl[:, 1])(s_fine)
        ax_sc.plot(bx, by, color="#4B4C4E", linewidth=0.95, alpha=0.80, zorder=3)

    # Branch milestone nodes 1 & 2
    for idx_lbl, node_xy in [("1", node1), ("2", node2)]:
        ax_sc.scatter([node_xy[0]], [node_xy[1]], s=115, c="#111111", edgecolors="none", zorder=5)
        ax_sc.text(
            node_xy[0], node_xy[1] - 0.002, idx_lbl,
            color="#FFFFFF", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=6,
        )

    # Minimal bottom-left L-shaped coordinate axes matching reference
    lx0, lx1 = 0.032, 0.425
    ly0, ly1 = 0.095, 0.415
    ax_sc.plot([lx0, lx1], [ly0, ly0], color="#1A1A1A", linewidth=1.25, solid_capstyle="projecting", zorder=4)
    ax_sc.plot([lx0, lx0], [ly0, ly1], color="#1A1A1A", linewidth=1.25, solid_capstyle="projecting", zorder=4)
    ax_sc.text((lx0 + lx1) * 0.5, ly0 - 0.038, "分量 1", fontsize=11.0, color="#1A1A1A", ha="center", va="top")
    ax_sc.text(lx0 - 0.038, (ly0 + ly1) * 0.5, "分量 2", fontsize=11.0, color="#1A1A1A", ha="right", va="center", rotation=90)

    ax_sc.set_xlim(-0.04, 0.98)
    ax_sc.set_ylim(0.02, 0.98)
    ax_sc.axis("off")

    # ── Cluster Legend (middle) ───────────────────────────────────────────────
    legend_handles = [
        Line2D(
            [0], [0], marker="o", linestyle="none",
            markersize=9.2, markerfacecolor=cluster_colors[i], markeredgecolor="none",
            label=cluster_labels[i],
        )
        for i in range(len(cluster_labels))
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="簇群类别",
        loc="center left",
        bbox_to_anchor=(0.342, 0.510),
        frameon=False,
        labelspacing=0.60,
        handletextpad=0.35,
        borderpad=0.2,
        fontsize=11.4,
        title_fontsize=12.0,
    )
    leg._legend_box.align = "left"
    for text in leg.get_texts():
        text.set_color("#1A1A1A")
    leg.get_title().set_color("#1A1A1A")

    # ── Right Panel H: Branch Annotation & Stacked Expression Heatmaps ───────
    n_half = 52
    (top_l, top_r, top_lbl), (bot_l, bot_r, bot_lbl) = _build_heatmap_blocks(rng, n_half=n_half)

    hm_x = 0.496
    hm_w = 0.334

    # Panel letter H
    fig.text(0.474, 0.916, "H", fontsize=18.0, fontweight="bold", color="#111111", ha="center", va="center")

    # Inline branch legend above top heatmap strip
    header_items = [
        (0.502, branch_colors[0], "分支 1"),
        (0.618, branch_colors[1], "前置阶段"),
        (0.750, branch_colors[2], "分支 2"),
    ]
    for hx, hcol, htxt in header_items:
        fig.patches.append(
            Rectangle((hx, 0.903), 0.0115, 0.025, transform=fig.transFigure, facecolor=hcol, edgecolor="none")
        )
        fig.text(hx + 0.0145, 0.915, htxt, fontsize=12.4, fontweight="bold", color=hcol, ha="left", va="center")

    # Top annotation bar + Top heatmap
    ax_strip_top = fig.add_axes([hm_x, 0.864, hm_w, 0.024])
    _draw_branch_strip(ax_strip_top, branch_colors, n_half=n_half)

    cax_top = fig.add_axes([0.906, 0.495, 0.010, 0.358])
    _draw_grouped_heatmap(
        fig, hm_x, 0.495, hm_w, 0.358,
        top_l, top_r, top_lbl,
        cmap=cmap, vmin=-1.2, vmax=3.2,
        cax=cax_top, ticks=[-1, 0, 1, 2, 3], label_fs=10.3,
    )

    # Bottom annotation bar + Bottom heatmap
    ax_strip_bot = fig.add_axes([hm_x, 0.436, hm_w, 0.024])
    _draw_branch_strip(ax_strip_bot, branch_colors, n_half=n_half)

    cax_bot = fig.add_axes([0.906, 0.068, 0.010, 0.358])
    _draw_grouped_heatmap(
        fig, hm_x, 0.068, hm_w, 0.358,
        bot_l, bot_r, bot_lbl,
        cmap=cmap, vmin=-2.2, vmax=3.2,
        cax=cax_bot, ticks=[-2, -1, 0, 1, 2, 3], label_fs=10.3,
    )

    # Shared vertical colorbar title reading top-to-bottom (matching reference)
    fig.text(
        0.963, 0.463, "平滑信号强度",
        fontsize=12.2, color="#1A1A1A", ha="center", va="center", rotation=270,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
