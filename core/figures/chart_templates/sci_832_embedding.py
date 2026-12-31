# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np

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


# Exact reference palette per cluster key
DEFAULT_COLORS = {
    "dentate": "#F3756D",
    "ca1": "#B1A133",
    "ca3": "#CF952A",
    "mossy": "#F0679C",
    "sub_top": "#05BBD6",
    "subiculum": "#05BBD6",
    "gaba2": "#2AB0E6",
    "gaba3": "#918AC2",
    "gaba4": "#E46AA8",
    "gaba1": "#87AC3F",
    "nsc": "#32B885",
    "rgl": "#47B449",
    "astro": "#22BBB0",
    "oligo1": "#E58524",
    "oligo2": "#AC7EB8",
    "microglia": "#2EB451",
    "immune": "#C773AE",
    "opc": "#529BD4",
}

CLUSTER_ORDER = [
    "dentate", "oligo1", "gaba1", "rgl", "ca3", "ca1", "astro",
    "nsc", "microglia", "gaba2", "subiculum", "gaba3", "opc",
    "oligo2", "sub_top", "immune", "mossy", "gaba4",
]


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.06, 0.94, len(CLUSTER_ORDER))
        return {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(CLUSTER_ORDER, vals)}
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 1:
            return dict(DEFAULT_COLORS)
        if len(pal) < len(CLUSTER_ORDER):
            # Build smooth distinct expansion when custom palette is short
            cmap = matplotlib.colors.LinearSegmentedColormap.from_list("nma_recolor", pal)
            vals = np.linspace(0.0, 1.0, len(CLUSTER_ORDER))
            out = {}
            for i, k in enumerate(CLUSTER_ORDER):
                out[k] = pal[i] if i < len(pal) else matplotlib.colors.to_hex(cmap(vals[i]))
            return out
        return {k: pal[i % len(pal)] for i, k in enumerate(CLUSTER_ORDER)}
    return dict(DEFAULT_COLORS)


def _bezier_samples(rng, pts, n, width_fn, jitter_bias=0.0, power=1.0):
    """Sample points along a smooth quadratic/cubic Bezier path with varying perpendicular width."""
    pts = np.asarray(pts, dtype=float)
    m = len(pts) - 1
    u = rng.uniform(0.0, 1.0, n) ** power
    # Bernstein basis
    from math import comb
    xy = np.zeros((n, 2), dtype=float)
    dxy = np.zeros((n, 2), dtype=float)
    for i in range(m + 1):
        b = comb(m, i) * (u ** i) * ((1.0 - u) ** (m - i))
        xy += b[:, None] * pts[i]
    for i in range(m):
        db = m * comb(m - 1, i) * (u ** i) * ((1.0 - u) ** (m - 1 - i))
        dxy += db[:, None] * (pts[i + 1] - pts[i])
    norm = np.hypot(dxy[:, 0], dxy[:, 1]) + 1e-9
    nx, ny = -dxy[:, 1] / norm, dxy[:, 0] / norm
    w = width_fn(u)
    off = (rng.normal(0.0, 1.0, n) + jitter_bias) * w
    # Slight tangential scatter
    tx, ty = dxy[:, 0] / norm, dxy[:, 1] / norm
    toff = rng.normal(0.0, 0.08, n)
    xy[:, 0] += nx * off + tx * toff
    xy[:, 1] += ny * off + ty * toff
    return xy[:, 0], xy[:, 1]


def _poly_fill_cloud(rng, verts, n, edge_sigma=0.22, inner_bias=0.92):
    """Generate a dense organic scatter cloud inside a smooth closed polygon."""
    from matplotlib.path import Path as MplPath
    verts = np.asarray(verts, dtype=float)
    # Catmull-Rom / periodic interpolation for smooth organic silhouette
    t = np.linspace(0, len(verts), 180, endpoint=False)
    idx = np.floor(t).astype(int)
    f = t - idx
    p0 = verts[(idx - 1) % len(verts)]
    p1 = verts[idx % len(verts)]
    p2 = verts[(idx + 1) % len(verts)]
    p3 = verts[(idx + 2) % len(verts)]
    f2, f3 = f * f, f * f * f
    smooth = 0.5 * (
        (2 * p1)
        + (-p0 + p2) * f[:, None]
        + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2[:, None]
        + (-p0 + 3 * p1 - 3 * p2 + p3) * f3[:, None]
    )
    path = MplPath(smooth)
    xmin, ymin = smooth.min(axis=0) - edge_sigma
    xmax, ymax = smooth.max(axis=0) + edge_sigma
    xs_out, ys_out = [], []
    need = n
    while need > 0:
        batch = max(int(need * 2.2), 500)
        cand = np.column_stack([rng.uniform(xmin, xmax, batch), rng.uniform(ymin, ymax, batch)])
        inside = path.contains_points(cand)
        pts = cand[inside]
        if len(pts) == 0:
            continue
        # Soft fuzzy boundary jitter
        pts = pts + rng.normal(0.0, edge_sigma, pts.shape)
        take = min(len(pts), need)
        # Keep most points inside
        keep = rng.random(len(pts)) < inner_bias
        pts = pts[keep][:take]
        if len(pts) > 0:
            xs_out.append(pts[:, 0])
            ys_out.append(pts[:, 1])
            need -= len(pts)
    return np.concatenate(xs_out), np.concatenate(ys_out)


def _carve_hole(x, y, cx, cy, rx, ry, keep_prob=0.10, rng=None, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    dx, dy = x - cx, y - cy
    u = (ca * dx + sa * dy) / rx
    v = (-sa * dx + ca * dy) / ry
    inside = (u * u + v * v) < 1.0
    if rng is None:
        return x[~inside], y[~inside]
    keep = (~inside) | (rng.random(len(x)) < keep_prob)
    return x[keep], y[keep]


def generate_clusters(seed=202604):
    rng = np.random.default_rng(seed)
    data = {}

    # 1. 核心簇群 D (huge coral teardrop + down-right neck into 起始态群)
    dg_verts = [
        (-3.3, 5.2), (-2.9, 7.3), (-1.4, 9.4), (0.1, 10.6),
        (2.1, 9.9), (4.6, 8.6), (6.3, 6.6), (6.7, 4.9),
        (5.5, 3.2), (3.8, 2.7), (2.1, 3.4), (0.2, 3.6),
        (-1.7, 3.8), (-3.0, 4.4),
    ]
    dx1, dy1 = _poly_fill_cloud(rng, dg_verts, 20000, edge_sigma=0.14)
    # Slight airy internal filaments on left and lower edge
    dx1, dy1 = _carve_hole(dx1, dy1, -1.65, 7.7, 0.25, 0.20, 0.25, rng)
    dx1, dy1 = _carve_hole(dx1, dy1, 2.9, 2.9, 0.55, 0.35, 0.45, rng, angle=-0.3)
    # Downward tapering neck connecting to 起始态群
    dx2, dy2 = _bezier_samples(
        rng, [(2.8, 4.4), (3.8, 3.0), (4.9, 1.4), (3.8, 0.1)], 3600,
        lambda u: 0.72 * (1.0 - 0.62 * u) + 0.10
    )
    # Sparse diffuse tail beneath main left-center
    dx3, dy3 = _bezier_samples(
        rng, [(1.9, 3.9), (3.1, 2.2), (3.6, 0.6)], 900,
        lambda u: 0.85 * (1.0 - 0.4 * u)
    )
    # Small stray wisps
    dx4 = rng.normal(1.2, 0.6, 180)
    dy4 = rng.normal(2.2, 0.7, 180)
    # A tiny coral edge speck inside top left of dg
    data["dentate"] = (
        np.concatenate([dx1, dx2, dx3, dx4]),
        np.concatenate([dy1, dy2, dy3, dy4]),
    )

    # 2. 主簇 A1 (olive-gold dome + thin hollow lower loop)
    ca1_verts = [
        (-0.2, 14.9), (0.0, 16.1), (0.9, 17.0), (2.2, 16.9),
        (3.3, 16.1), (3.6, 14.9), (3.1, 14.1), (1.9, 14.2),
        (0.4, 14.3),
    ]
    ax1, ay1 = _poly_fill_cloud(rng, ca1_verts, 3500, edge_sigma=0.08)
    # Hollow arc inside lower lobe
    ax1, ay1 = _carve_hole(ax1, ay1, 1.35, 14.6, 0.58, 0.30, 0.22, rng)
    # Thin lower U-loop dipping to y~12.2
    ax2, ay2 = _bezier_samples(
        rng, [(0.0, 14.7), (-0.1, 13.2), (0.7, 12.15), (1.6, 13.0), (2.4, 14.0)], 480,
        lambda u: 0.11 + 0.08 * np.exp(-((u - 0.5) / 0.18) ** 2)
    )
    # Subtle inner thin streaks
    ax3, ay3 = _bezier_samples(
        rng, [(0.45, 14.0), (0.65, 12.75), (1.35, 12.75)], 130,
        lambda u: 0.08
    )
    data["ca1"] = (
        np.concatenate([ax1, ax2, ax3]),
        np.concatenate([ay1, ay2, ay3]),
    )

    # 3. 主簇 A3 (amber-gold arched dome + lower hanging lobe + tiny sliver near NSC)
    ca3_verts = [
        (-11.2, 10.6), (-10.9, 11.6), (-9.6, 12.15), (-8.1, 12.15),
        (-6.9, 11.5), (-6.3, 10.2), (-6.7, 9.7), (-7.9, 10.0),
        (-9.4, 9.9), (-10.7, 10.0),
    ]
    bx1, by1 = _poly_fill_cloud(rng, ca3_verts, 3100, edge_sigma=0.10)
    # Lower hanging pouch
    bx2_v = [(-9.5, 10.4), (-8.0, 10.3), (-7.9, 8.2), (-8.6, 7.65), (-9.4, 7.9)]
    bx2, by2 = _poly_fill_cloud(rng, bx2_v, 950, edge_sigma=0.12)
    bx2, by2 = _carve_hole(bx2, by2, -8.55, 8.95, 0.42, 0.50, 0.25, rng)
    # Wispy right tail
    bx3, by3 = _bezier_samples(
        rng, [(-7.2, 10.3), (-6.5, 9.6), (-6.2, 8.9)], 150,
        lambda u: 0.09
    )
    # Small gold sliver just above NSC (as in ref around x=0.9, y=1.3)
    bx4, by4 = _bezier_samples(
        rng, [(0.3, 1.55), (1.1, 1.25), (2.2, 0.65), (2.8, 0.3)], 340,
        lambda u: 0.14
    )
    bx5 = rng.normal(2.5, 0.25, 140)
    by5 = rng.normal(0.55, 0.18, 140)
    data["ca3"] = (
        np.concatenate([bx1, bx2, bx3, bx4, bx5]),
        np.concatenate([by1, by2, by3, by4, by5]),
    )

    # 4. 桥接态 (tiny pink diagonal cluster at top-left-center)
    mx, my = _bezier_samples(
        rng, [(-8.0, 13.7), (-7.75, 14.2), (-7.45, 14.55)], 75,
        lambda u: 0.09
    )
    data["mossy"] = (mx, my)

    # 5. Unlabeled small cyan cluster near (-4.0, 12.6)
    st1x, st1y = _poly_fill_cloud(
        rng, [(-4.4, 12.3), (-4.2, 13.0), (-3.8, 12.9), (-3.7, 12.2)], 240, edge_sigma=0.06
    )
    st2x, st2y = _bezier_samples(
        rng, [(-3.9, 12.55), (-3.3, 12.35), (-2.65, 12.0)], 95,
        lambda u: 0.05
    )
    data["sub_top"] = (np.concatenate([st1x, st2x]), np.concatenate([st1y, st2y]))

    # 6. 过渡簇 S (Subiculum, cyan compact oval)
    sx1, sy1 = _poly_fill_cloud(
        rng, [(-8.1, 4.9), (-7.7, 5.7), (-6.8, 5.8), (-6.1, 5.1), (-6.5, 4.2), (-7.5, 4.1)],
        1150, edge_sigma=0.09
    )
    data["subiculum"] = (sx1, sy1)

    # 7. 分支态 2 (GABA.2, sky-blue winged cluster with right tail)
    g2_1x, g2_1y = _poly_fill_cloud(
        rng, [(-13.2, 5.2), (-12.5, 6.2), (-11.3, 5.8), (-11.0, 5.1), (-11.9, 4.7), (-12.8, 4.4)],
        820, edge_sigma=0.10
    )
    g2_1x, g2_1y = _carve_hole(g2_1x, g2_1y, -12.3, 5.3, 0.35, 0.25, 0.28, rng)
    g2_2x, g2_2y = _bezier_samples(
        rng, [(-11.4, 5.3), (-10.7, 4.75), (-10.1, 4.25)], 210,
        lambda u: 0.07 * (1.0 - 0.35 * u)
    )
    g2_3x, g2_3y = _bezier_samples(
        rng, [(-13.2, 6.1), (-12.8, 6.8), (-12.3, 6.5)], 95,
        lambda u: 0.11
    )
    data["gaba2"] = (
        np.concatenate([g2_1x, g2_2x, g2_3x]),
        np.concatenate([g2_1y, g2_2y, g2_3y]),
    )

    # 8. 分支态 3 (GABA.3, lavender curved two-part cluster)
    g3_1x, g3_1y = _poly_fill_cloud(
        rng, [(-13.0, 0.7), (-12.4, 1.4), (-11.4, 1.1), (-11.3, 0.2), (-12.2, -0.1), (-12.8, 0.1)],
        760, edge_sigma=0.09
    )
    g3_2x, g3_2y = _bezier_samples(
        rng, [(-12.7, 1.1), (-13.3, 2.0), (-14.0, 2.2)], 320,
        lambda u: 0.18 * (1.0 - 0.35 * u)
    )
    data["gaba3"] = (np.concatenate([g3_1x, g3_2x]), np.concatenate([g3_1y, g3_2y]))

    # 9. 分支态 4 (GABA.4, tiny magenta spot)
    data["gaba4"] = (rng.normal(-9.75, 0.14, 30), rng.normal(2.55, 0.12, 30))

    # 10. 分支态 1 (GABA.1, olive green teardrop + long right wispy bridge)
    g1_1x, g1_1y = _poly_fill_cloud(
        rng, [(-8.4, -1.6), (-8.1, -0.3), (-7.0, 0.8), (-5.5, 1.2), (-4.2, 0.4),
              (-4.8, -1.1), (-6.3, -2.5), (-7.8, -2.5)],
        3400, edge_sigma=0.14
    )
    g1_1x, g1_1y = _carve_hole(g1_1x, g1_1y, -6.4, 0.4, 0.55, 0.30, 0.30, rng, angle=-0.2)
    g1_1x, g1_1y = _carve_hole(g1_1x, g1_1y, -5.6, -1.3, 0.65, 0.42, 0.35, rng, angle=0.5)
    # Long right filament toward 起始态群
    g1_2x, g1_2y = _bezier_samples(
        rng, [(-4.8, -0.3), (-3.0, -0.6), (-0.8, -0.7), (1.1, -0.6)], 550,
        lambda u: 0.19 * (1.0 - 0.45 * u)
    )
    g1_3x, g1_3y = _bezier_samples(
        rng, [(-6.2, 0.95), (-4.8, 1.4), (-3.8, 0.8)], 220,
        lambda u: 0.12
    )
    # Sparse dust tail near left
    g1_4x = rng.normal(-8.6, 0.35, 110)
    g1_4y = rng.normal(-0.4, 0.40, 110)
    data["gaba1"] = (
        np.concatenate([g1_1x, g1_2x, g1_3x, g1_4x]),
        np.concatenate([g1_1y, g1_2y, g1_3y, g1_4y]),
    )

    # 11. 起始态群 (Neural stem cells, seafoam green dense horizontal bridge + arms)
    ns1x, ns1y = _poly_fill_cloud(
        rng, [(0.6, -0.9), (1.8, -0.1), (3.4, 0.6), (3.9, -0.4), (3.5, -1.3), (1.8, -1.5)],
        1950, edge_sigma=0.14
    )
    # Left arching arm along y~-0.2
    ns2x, ns2y = _bezier_samples(
        rng, [(1.9, -0.5), (-0.4, -0.2), (-2.9, 0.15)], 420,
        lambda u: 0.08 + 0.06 * (1 - u)
    )
    # Sweeping filaments connecting down-left into 发散过渡态
    ns3x, ns3y = _bezier_samples(
        rng, [(2.8, -0.9), (1.2, -1.7), (-0.8, -2.9), (-2.8, -4.4)], 560,
        lambda u: 0.12 + 0.08 * np.sin(np.pi * u)
    )
    # Upper-left narrow arc curving into top of 发散过渡态
    ns4x, ns4y = _bezier_samples(
        rng, [(2.0, -0.8), (0.3, -1.3), (-1.4, -2.5), (-3.0, -3.9)], 380,
        lambda u: 0.10
    )
    data["nsc"] = (
        np.concatenate([ns1x, ns2x, ns3x, ns4x]),
        np.concatenate([ns1y, ns2y, ns3y, ns4y]),
    )

    # 12. 发散过渡态 (Radial glia-like, grass green tilted lobe + sweeping diagonal filaments)
    rg1x, rg1y = _poly_fill_cloud(
        rng, [(-5.6, -5.5), (-4.7, -4.6), (-3.0, -4.2), (-2.3, -5.1),
              (-2.6, -6.5), (-3.8, -7.4), (-5.0, -7.2)],
        3200, edge_sigma=0.16
    )
    # Sweeping upward-right multi-strand bridge toward 起始态群
    rg2x, rg2y = _bezier_samples(
        rng, [(-4.8, -5.0), (-2.4, -3.7), (0.1, -2.5), (2.2, -1.4)], 900,
        lambda u: 0.22 * (1.0 - 0.35 * u)
    )
    rg3x, rg3y = _bezier_samples(
        rng, [(-3.0, -5.8), (-0.5, -3.9), (1.4, -2.5), (2.9, -1.4)], 580,
        lambda u: 0.18 * (1.0 - 0.3 * u)
    )
    # Sparse diffuse rightward dots toward 支撑稳态
    rg4x, rg4y = _bezier_samples(
        rng, [(-3.2, -6.8), (-1.8, -7.1), (-0.5, -6.7)], 240,
        lambda u: 0.28
    )
    # Tiny green satellite islet at (1.9, -6.2)
    rg5x = rng.normal(1.9, 0.20, 180)
    rg5y = rng.normal(-6.15, 0.18, 180)
    # Tiny stray dot on top of CA3 green speck (authentic detail!)
    rg6x = rng.normal(-9.28, 0.08, 35)
    rg6y = rng.normal(9.42, 0.08, 35)
    data["rgl"] = (
        np.concatenate([rg1x, rg2x, rg3x, rg4x, rg5x, rg6x]),
        np.concatenate([rg1y, rg2y, rg3y, rg4y, rg5y, rg6y]),
    )

    # 13. 支撑稳态 (Astrocyte, teal vertical curved lobe + wispy lower left skirt)
    as1x, as1y = _poly_fill_cloud(
        rng, [(-1.0, -7.9), (-0.7, -5.8), (-0.1, -4.1), (0.2, -4.4),
              (0.3, -6.2), (0.7, -7.2), (0.1, -8.2), (-0.6, -8.3)],
        2400, edge_sigma=0.14
    )
    # Thin diffuse left skirt reaching into 发散过渡态
    as2x, as2y = _bezier_samples(
        rng, [(-0.2, -5.6), (-1.4, -6.3), (-2.6, -6.9)], 480,
        lambda u: 0.42 * (1.0 - 0.35 * u)
    )
    # Small lower-right wisp
    as3x = rng.normal(0.95, 0.22, 160)
    as3y = rng.normal(-6.55, 0.25, 160)
    data["astro"] = (
        np.concatenate([as1x, as2x, as3x]),
        np.concatenate([as1y, as2y, as3y]),
    )

    # 14. 外层稳态 1 (Oligodendrocyte.1, iconic bold sweeping orange C/J ribbon)
    # Upper thin curving neck emerging from 起始态群
    ol1x, ol1y = _bezier_samples(
        rng, [(4.1, -1.2), (6.4, -1.35), (8.6, -2.05), (9.55, -3.6)], 820,
        lambda u: 0.06 + 0.22 * (u ** 2.4)
    )
    # Main thick crescent ribbon sweeping around bottom-right to bottom-center
    ol2x, ol2y = _bezier_samples(
        rng, [(9.5, -3.3), (10.35, -6.5), (7.5, -10.5), (2.2, -11.95)], 7200,
        lambda u: 0.28 + 0.20 * np.sin(np.pi * u * 0.9)
    )
    ol3x, ol3y = _bezier_samples(
        rng, [(2.6, -11.9), (-0.5, -12.45), (-2.7, -12.25), (-3.8, -11.4)], 4200,
        lambda u: 0.34 * (1.0 - 0.62 * u) + 0.06
    )
    # Subtle extra fullness along lower outer bend
    ol4x, ol4y = _bezier_samples(
        rng, [(8.5, -7.6), (5.5, -10.3), (1.0, -11.75)], 2800,
        lambda u: 0.30
    )
    # Tiny connecting tip toward 先导簇 P
    ol5x, ol5y = _bezier_samples(
        rng, [(-3.5, -11.5), (-4.1, -11.15), (-4.6, -11.0)], 160,
        lambda u: 0.05
    )
    data["oligo1"] = (
        np.concatenate([ol1x, ol2x, ol3x, ol4x, ol5x]),
        np.concatenate([ol1y, ol2y, ol3y, ol4y, ol5y]),
    )

    # 15. 外层稳态 2 (Oligodendrocyte.2, compact purple oval + sparse wisps)
    o2_1x, o2_1y = _poly_fill_cloud(
        rng, [(3.9, -4.1), (4.1, -3.2), (5.2, -3.2), (5.7, -4.0), (5.1, -4.8), (4.2, -4.7)],
        640, edge_sigma=0.14
    )
    o2_2x, o2_2y = _bezier_samples(
        rng, [(5.5, -3.9), (6.4, -3.7), (7.1, -3.5)], 75,
        lambda u: 0.14
    )
    o2_3x = rng.normal(4.0, 0.35, 90)
    o2_3y = rng.normal(-2.5, 0.32, 90)
    data["oligo2"] = (
        np.concatenate([o2_1x, o2_2x, o2_3x]),
        np.concatenate([o2_1y, o2_2y, o2_3y]),
    )

    # 16. 响应态群 (Microglia, green C-shaped sickle + lower long tail)
    mc1x, mc1y = _bezier_samples(
        rng, [(-12.2, -2.5), (-14.7, -2.4), (-15.0, -5.2), (-13.1, -6.7)], 1350,
        lambda u: 0.11 + 0.08 * np.sin(np.pi * u)
    )
    mc2x, mc2y = _bezier_samples(
        rng, [(-13.3, -6.6), (-11.3, -6.8), (-9.5, -5.5)], 280,
        lambda u: 0.06 * (1.0 - 0.35 * u)
    )
    # Inner tiny scattered green flecks inside the C-curve
    mc3x, mc3y = _bezier_samples(
        rng, [(-12.8, -5.6), (-12.6, -4.4), (-12.0, -3.5)], 180,
        lambda u: 0.18
    )
    mc4x, mc4y = _bezier_samples(
        rng, [(-12.6, -2.8), (-11.4, -2.8), (-10.9, -2.4)], 80,
        lambda u: 0.10
    )
    data["microglia"] = (
        np.concatenate([mc1x, mc2x, mc3x, mc4x]),
        np.concatenate([mc1y, mc2y, mc3y, mc4y]),
    )

    # 17. 警戒簇 (Immune, small orchid-magenta patch)
    im1x, im1y = _poly_fill_cloud(
        rng, [(-9.0, -5.6), (-8.5, -5.3), (-8.0, -5.8), (-8.2, -6.3), (-8.8, -6.2)],
        195, edge_sigma=0.10
    )
    data["immune"] = (im1x, im1y)

    # 18. 先导簇 P (OPC, steel blue hollow donut head + crisp tail into 外层稳态 1)
    op1x, op1y = _poly_fill_cloud(
        rng, [(-8.8, -10.7), (-8.6, -9.8), (-7.8, -9.6), (-7.1, -10.2),
              (-7.2, -11.3), (-8.1, -11.8), (-8.7, -11.4)],
        820, edge_sigma=0.09
    )
    op1x, op1y = _carve_hole(op1x, op1y, -7.85, -10.55, 0.36, 0.34, 0.15, rng)
    op2x, op2y = _bezier_samples(
        rng, [(-7.2, -10.8), (-5.8, -10.85), (-4.0, -11.2)], 210,
        lambda u: 0.06
    )
    # Subtle tiny blue wisps near (2.2, -2.7) and (-8.2, -4.0)
    op3x, op3y = _bezier_samples(
        rng, [(1.6, -3.2), (2.2, -2.5), (2.8, -2.1)], 85,
        lambda u: 0.09
    )
    op4x = rng.normal(-8.15, 0.06, 25)
    op4y = rng.normal(-3.95, 0.16, 25)
    data["opc"] = (
        np.concatenate([op1x, op2x, op3x, op4x]),
        np.concatenate([op1y, op2y, op3y, op4y]),
    )

    return data


def build_figure():
    colors = _resolve_colors()
    clusters = generate_clusters()

    # Exact aspect ratio of reference 1142 x 804 (AR=1.4204)
    fig = plt.figure(figsize=(9.52, 6.70), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-20)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", linewidths=0, edgecolors="none")

    # Exact spine rectangle mapped from reference image
    ax = fig.add_axes([0.1103, 0.1393, 0.8468, 0.7948], facecolor="#FFFFFF")

    # Draw order matching reference occlusion visually
    draw_order = [
        "dentate", "oligo1", "gaba1", "rgl", "astro", "nsc",
        "ca1", "ca3", "subiculum", "sub_top", "gaba2", "gaba3",
        "gaba4", "oligo2", "microglia", "immune", "opc", "mossy",
    ]
    for key in draw_order:
        x, y = clusters[key]
        pt_size = 1.65 if key in ("dentate", "oligo1", "ca1", "ca3", "gaba1", "rgl", "astro", "nsc") else 2.2
        if key in ("mossy", "gaba4", "immune"):
            pt_size = 2.6
        ax.scatter(
            x, y,
            s=pt_size,
            c=colors[key],
            marker="o",
            linewidths=0,
            edgecolors="none",
            alpha=0.96,
            rasterized=True,
            zorder=2 if key not in ("nsc", "oligo1", "mossy") else 3,
        )

    # Desensitized Chinese labels placed strictly at reference cluster centroids with zero overlaps
    halo = [pe.withStroke(linewidth=0.95, foreground=(1.0, 1.0, 1.0, 0.42))]
    labels = [
        (1.65, 15.15, "主簇 A1"),
        (-8.65, 10.25, "主簇 A3"),
        (-7.35, 14.95, "桥接态"),
        (2.05, 6.25, "核心簇群 D"),
        (-7.15, 4.95, "过渡簇 S"),
        (-12.45, 5.45, "分支态 2"),
        (-13.15, 0.55, "分支态 3"),
        (-10.00, 2.55, "分支态 4"),
        (-5.30, 0.35, "分支态 1"),
        (1.65, -0.65, "起始态群"),
        (-3.65, -5.15, "发散过渡态"),
        (0.25, -7.25, "支撑稳态"),
        (5.65, -9.85, "外层稳态 1"),
        (5.35, -3.70, "外层稳态 2"),
        (-12.70, -6.30, "响应态群"),
        (-8.35, -6.45, "警戒簇"),
        (-7.85, -10.55, "先导簇 P"),
    ]
    for lx, ly, text in labels:
        ax.text(
            lx, ly, text,
            fontsize=10.0,
            color="#0B0B0B",
            ha="center",
            va="center",
            zorder=10,
            path_effects=halo,
        )

    # Axis limits, ticks, labels & Nature clean L-spines
    ax.set_xlim(-16.00, 11.57)
    ax.set_ylim(-14.23, 18.37)
    ax.set_xticks([-15, -10, -5, 0, 5, 10])
    ax.set_yticks([-10, 0, 10])
    ax.tick_params(axis="both", which="major", labelsize=10.2, length=4.5, width=0.85, pad=5, color="#222222", labelcolor="#111111")

    ax.set_xlabel("UMAP1", fontsize=11.5, color="#111111", labelpad=8)
    ax.set_ylabel("UMAP2", fontsize=11.5, color="#111111", labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")

    # Top-left bold lowercase panel letter matching reference
    fig.text(0.042, 0.918, "g", fontsize=18.5, fontweight="bold", color="#111111", ha="left", va="baseline")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
