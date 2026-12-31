# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Circle, Polygon, Rectangle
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


def _mix_color(hex_c, target_rgb, frac):
    r, g, b = to_rgb(hex_c)
    tr, tg, tb = target_rgb
    return to_hex((r * (1.0 - frac) + tr * frac,
                   g * (1.0 - frac) + tg * frac,
                   b * (1.0 - frac) + tb * frac))


def _text_color(hex_c):
    r, g, b = to_rgb(hex_c)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return "#111111" if lum > 0.42 else "#F7F7F7"


def _build_color_map():
    """Return mapping of region code -> hex color, supporting theme recolor env vars."""
    default_colors = {
        # Group 甲 (orange/gold/yellow/olive)
        "甲-1": "#FFAA00",
        "甲-2": "#A87000",
        "甲-3": "#ECEC08",
        "甲-4": "#8A8A44",
        "甲-5": "#FFFF00",
        # Group 乙 (coral/crimson/red/pink)
        "乙-1": "#F57A7A",
        "乙-2": "#A70C0C",
        "乙-3": "#EE0000",
        "乙-4": "#FFBEBE",
        # Group 丙 (light blue/periwinkle/steel/sky)
        "丙-1": "#BED2FF",
        "丙-2": "#7A8EF5",
        "丙-3": "#2D68B1",
        "丙-4": "#73B2FF",
        # Group 丁 (sage teal/dark teal/aqua/cyan)
        "丁-1": "#6DC1A6",
        "丁-2": "#00A884",
        "丁-3": "#C2ECEE",
        "丁-4": "#00A9E6",
        "丁-5": "#73DFFF",
        # Group 戊 (lime/green)
        "戊-1": "#99E600",
        "戊-2": "#6EA800",
    }

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or
                   os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        groups = [
            ("甲", ["甲-1", "甲-2", "甲-3", "甲-4", "甲-5"], pal[0]),
            ("乙", ["乙-1", "乙-2", "乙-3", "乙-4"], pal[1]),
            ("丙", ["丙-1", "丙-2", "丙-3", "丙-4"], pal[2]),
            ("丁", ["丁-1", "丁-2", "丁-3", "丁-4", "丁-5"], pal[3]),
            ("戊", ["戊-1", "戊-2"], pal[4]),
        ]
        out = {}
        shade_specs = [
            (0.0, (1.0, 1.0, 1.0)),
            (0.32, (0.08, 0.08, 0.08)),
            (0.38, (1.0, 1.0, 1.0)),
            (0.50, (0.15, 0.15, 0.15)),
            (0.58, (1.0, 1.0, 1.0)),
        ]
        for _, keys, base in groups:
            for i, k in enumerate(keys):
                frac, tgt = shade_specs[i % len(shade_specs)]
                out[k] = _mix_color(base, tgt, frac)
        return out

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        keys = list(default_colors.keys())
        return {k: to_hex(cmap(i / max(1, len(keys) - 1))) for i, k in enumerate(keys)}

    return default_colors


# ---------------------------------------------------------------------------
# Pure-numpy hierarchical Power Diagram (Weighted Voronoi Treemap)
# ---------------------------------------------------------------------------
def _poly_area(pts):
    if len(pts) < 3:
        return 0.0
    x = pts[:, 0]
    y = pts[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _poly_centroid(pts):
    if len(pts) < 3:
        return pts.mean(axis=0) if len(pts) else np.zeros(2)
    x = pts[:, 0]
    y = pts[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    a = 0.5 * np.sum(cross)
    if abs(a) < 1e-12:
        return pts.mean(axis=0)
    cx = np.sum((x + np.roll(x, -1)) * cross) / (6.0 * a)
    cy = np.sum((y + np.roll(y, -1)) * cross) / (6.0 * a)
    return np.array([cx, cy])


def _clip_poly_halfplane(poly, a, b, c):
    """Clip convex polygon to a*x + b*y <= c."""
    if len(poly) < 3:
        return np.empty((0, 2))
    out = []
    n = len(poly)
    vals = poly[:, 0] * a + poly[:, 1] * b - c
    for i in range(n):
        j = (i + 1) % n
        pi, pj = poly[i], poly[j]
        vi, vj = vals[i], vals[j]
        in_i = vi <= 1e-12
        in_j = vj <= 1e-12
        if in_i:
            out.append(pi)
        if in_i != in_j:
            denom = vi - vj
            if abs(denom) > 1e-14:
                t = vi / denom
                out.append(pi + t * (pj - pi))
    return np.array(out) if len(out) >= 3 else np.empty((0, 2))


def _power_cells(domain_poly, sites, weights):
    """Compute power diagram cells inside a convex polygon."""
    n = len(sites)
    cells = []
    for i in range(n):
        poly = domain_poly.copy()
        si = sites[i]
        wi = weights[i]
        ni_sq = si[0] * si[0] + si[1] * si[1]
        for j in range(n):
            if i == j:
                continue
            sj = sites[j]
            wj = weights[j]
            # ||p - si||^2 - wi <= ||p - sj||^2 - wj
            # 2*(sj - si) . p <= ||sj||^2 - ||si||^2 + wi - wj
            a = 2.0 * (sj[0] - si[0])
            b = 2.0 * (sj[1] - si[1])
            c = (sj[0] * sj[0] + sj[1] * sj[1]) - ni_sq + wi - wj
            poly = _clip_poly_halfplane(poly, a, b, c)
            if len(poly) < 3:
                break
        cells.append(poly)
    return cells


def _point_in_poly(pt, poly):
    if len(poly) < 3:
        return False
    x, y = pt
    n = len(poly)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside


def _inscribed_center_and_radius(poly):
    """Find approximate pole of inaccessibility (visual center) & clearance radius."""
    if len(poly) < 3:
        return np.zeros(2), 0.0
    xmin, ymin = poly.min(axis=0)
    xmax, ymax = poly.max(axis=0)
    xs = np.linspace(xmin, xmax, 22)
    ys = np.linspace(ymin, ymax, 22)
    best_pt = _poly_centroid(poly)
    best_d = -1.0

    p1 = poly
    p2 = np.roll(poly, -1, axis=0)
    seg = p2 - p1
    seg_len_sq = np.sum(seg * seg, axis=1) + 1e-15

    def min_dist_edges(pt):
        t = np.clip(np.sum((pt - p1) * seg, axis=1) / seg_len_sq, 0.0, 1.0)
        proj = p1 + seg * t[:, None]
        d = np.sqrt(np.sum((proj - pt) ** 2, axis=1))
        return float(d.min())

    if _point_in_poly(best_pt, poly):
        best_d = min_dist_edges(best_pt)

    for gx in xs:
        for gy in ys:
            pt = np.array([gx, gy])
            if _point_in_poly(pt, poly):
                d = min_dist_edges(pt)
                if d > best_d:
                    best_d = d
                    best_pt = pt
    return best_pt, max(0.0, best_d)


def _solve_voronoi_treemap(domain_poly, init_sites, target_values, n_iters=90, move_rate=0.22):
    """Iteratively optimize site locations and power weights to hit exact target areas."""
    total_area = _poly_area(domain_poly)
    vals = np.asarray(target_values, dtype=float)
    target_areas = total_area * (vals / vals.sum())
    sites = np.array(init_sites, dtype=float)
    weights = np.zeros(len(sites), dtype=float)

    # Scale initial step size relative to domain radius
    dom_rad = np.sqrt(total_area / np.pi)

    for it in range(n_iters):
        cells = _power_cells(domain_poly, sites, weights)
        areas = np.array([_poly_area(c) for c in cells])

        # Adapt weights to match target areas
        err = (target_areas - areas) / (total_area + 1e-12)
        step_w = 0.85 * (dom_rad ** 2) * (0.97 ** (it * 0.4))
        weights += step_w * err
        weights -= weights.mean()

        # Gentle Lloyd relaxation only in early/mid iterations to keep cells well-shaped
        if it < int(n_iters * 0.72):
            for i in range(len(sites)):
                if len(cells[i]) >= 3 and areas[i] > 1e-8:
                    cent = _poly_centroid(cells[i])
                    new_s = (1.0 - move_rate) * sites[i] + move_rate * cent
                    if _point_in_poly(new_s, domain_poly):
                        sites[i] = new_s

    cells = _power_cells(domain_poly, sites, weights)
    return cells


def _build_left_voronoi():
    """Construct 2-level hierarchical Voronoi treemap matching the reference topology."""
    theta = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    circle_poly = np.column_stack([np.cos(theta), np.sin(theta)])

    # Level 1 super-groups: 甲, 乙, 丙, 丁, 戊
    # Topology matches reference:
    #   甲 (huge): bottom, bottom-left, center-right
    #   乙 (red): upper-right, mid-right, top-right
    #   丙 (blue): upper-left, top-left
    #   丁 (teal): far-left middle
    #   戊 (lime): far-left lower
    g_defs = [
        ("甲", 155116.0, [0.06, -0.35], [
            ("甲-1", 85374, "30%", (0.28, -0.30)),
            ("甲-2", 32893, "11%", (-0.42, -0.30)),
            ("甲-3", 22411, "8%",  (-0.32, -0.78)),
            ("甲-4", 11061, "4%",  (0.18, -0.88)),
            ("甲-5", 3377,  "1%",  (-0.18, 0.08)),
        ]),
        ("乙", 59065.0, [0.52, 0.42], [
            ("乙-1", 33597, "12%", (0.36, 0.50)),
            ("乙-2", 17106, "6%",  (0.76, 0.08)),
            ("乙-3", 7065,  "2%",  (0.84, 0.46)),
            ("乙-4", 1297,  "",    (0.24, 0.92)),
        ]),
        ("丙", 49066.0, [-0.28, 0.56], [
            ("丙-1", 18290, "6%", (-0.18, 0.44)),
            ("丙-2", 14651, "5%", (-0.54, 0.44)),
            ("丙-3", 10339, "4%", (-0.08, 0.86)),
            ("丙-4", 5786,  "2%", (-0.46, 0.80)),
        ]),
        ("丁", 19805.0, [-0.74, 0.05], [
            ("丁-1", 5849, "2%", (-0.62, 0.14)),
            ("丁-2", 4980, "2%", (-0.82, -0.18)),
            ("丁-3", 4738, "2%", (-0.84, 0.10)),
            ("丁-4", 2764, "",   (-0.75, 0.34)),
            ("丁-5", 1474, "",   (-0.68, -0.05)),
        ]),
        ("戊", 3588.0, [-0.84, -0.45], [
            ("戊-1", 3168, "1%", (-0.82, -0.48)),
            ("戊-2", 420,  "",   (-0.88, -0.30)),
        ]),
    ]

    l1_sites = np.array([g[2] for g in g_defs], dtype=float)
    l1_vals = np.array([g[1] for g in g_defs], dtype=float)
    l1_cells = _solve_voronoi_treemap(circle_poly, l1_sites, l1_vals, n_iters=110, move_rate=0.14)

    all_cells = []
    for (gname, _, _, subs), gpoly in zip(g_defs, l1_cells):
        if len(gpoly) < 3:
            continue
        # Shift local initial seeds inside gpoly smoothly
        cent = _poly_centroid(gpoly)
        pmin, pmax = gpoly.min(axis=0), gpoly.max(axis=0)
        span = np.maximum(pmax - pmin, 1e-4)
        raw_seeds = np.array([s[3] for s in subs], dtype=float)
        # Blend raw desired position toward cell interior
        s_min, s_max = raw_seeds.min(axis=0), raw_seeds.max(axis=0)
        s_span = np.maximum(s_max - s_min, 1e-4)
        s_cent = raw_seeds.mean(axis=0)
        local_seeds = []
        for rs in raw_seeds:
            rel = (rs - s_cent) / s_span
            cand = cent + rel * span * 0.62
            if not _point_in_poly(cand, gpoly):
                cand = 0.55 * cent + 0.45 * cand
                if not _point_in_poly(cand, gpoly):
                    cand = cent.copy()
            local_seeds.append(cand)
        local_seeds = np.array(local_seeds)
        # Nudge identical seeds slightly
        for idx in range(len(local_seeds)):
            ang = 2 * np.pi * idx / max(1, len(local_seeds))
            local_seeds[idx] += 0.015 * span * np.array([np.cos(ang), np.sin(ang)])

        sub_vals = np.array([s[1] for s in subs], dtype=float)
        sub_cells = _solve_voronoi_treemap(gpoly, local_seeds, sub_vals, n_iters=105, move_rate=0.18)
        for (code, val, pct, _), spoly in zip(subs, sub_cells):
            if len(spoly) >= 3:
                all_cells.append((code, val, pct, spoly))
    return all_cells, l1_cells


# ---------------------------------------------------------------------------
# Dense Packed Circle Mosaic (right chart)
# ---------------------------------------------------------------------------
def _build_right_bubbles():
    """Generate densely packed, zero-overlap bubbles with realistic size distribution."""
    # Exact major bubble specs: (code, value, pct, group_key, init_xy_or_None)
    # Sum approx 286k; radii proportional to sqrt(value)
    major = [
        ("甲01", 74426, "26%", "甲-1", (-0.24, -0.02)),
        ("乙01", 30928, "11%", "乙-1", ( 0.43, -0.03)),
        ("甲02", 23087, "8%",  "甲-2", ( 0.21, -0.51)),
        ("乙02",  9309, "3%",  "乙-2", ( 0.19,  0.34)),
        ("甲03",  8428, "3%",  "甲-3", (-0.02,  0.54)),
        ("甲04",  8323, "3%",  "甲-1", (-0.09, -0.52)),
        ("丙01",  7611, "3%",  "丙-1", ( 0.49,  0.40)),
        ("丙02",  6097, "2%",  "丙-1", ( 0.51, -0.42)),
        ("乙03",  5544, "2%",  "乙-3", (-0.30,  0.55)),
        ("丙03",  5362, "2%",  "丙-1", ( 0.20,  0.63)),
        ("甲05",  4514, "2%",  "甲-3", (-0.35, -0.46)),
        ("丙04",  3997, "1%",  "丙-3", ( 0.41,  0.66)),
        ("甲06",  3767, "1%",  "甲-2", (-0.02, -0.74)),
        ("甲07",  3743, "1%",  "甲-3", (-0.47,  0.47)),
        ("甲08",  3529, "1%",  "甲-4", ( 0.62,  0.29)),
        ("甲09",  3461, "1%",  "甲-2", (-0.50, -0.34)),
        ("丙05",  3060, "1%",  "丙-3", (-0.18,  0.74)),
        ("丙06",  2976, "1%",  "丙-4", ( 0.65, -0.25)),
        ("丙07",  2974, "1%",  "丙-1", ( 0.02,  0.78)),
        ("戊01",  2704, "1%",  "戊-1", ( 0.48, -0.63)),
        ("乙04",  2669, "1%",  "乙-1", (-0.55,  0.31)),
        ("丙08",  2590, "1%",  "丙-1", (-0.30, -0.70)),
        ("丁01",  2491, "1%",  "丁-4", (-0.61, -0.20)),
        ("丁02",  2467, "1%",  "丁-2", ( 0.72,  0.08)),
        ("乙05",  2419, "1%",  "乙-2", ( 0.14, -0.78)),
        ("甲10",  2009, "1%",  "甲-3", (-0.65,  0.19)),
        # Smaller labeled bubbles (code only)
        ("丁03",  1750, "", "丁-1", None),
        ("甲11",  1650, "", "甲-4", None),
        ("甲12",  1550, "", "甲-4", None),
        ("甲13",  1480, "", "甲-1", None),
        ("甲14",  1400, "", "甲-3", None),
        ("乙06",  1350, "", "乙-2", None),
        ("甲15",  1300, "", "甲-5", None),
        ("丙09",  1250, "", "丙-1", None),
        ("丁04",  1200, "", "丁-1", None),
        ("丁05",  1180, "", "丁-3", None),
        ("甲16",  1150, "", "甲-3", None),
        ("甲17",  1100, "", "甲-2", None),
        ("丙10",  1050, "", "丙-2", None),
        ("甲18",  1000, "", "甲-5", None),
        ("丁06",   960, "", "丁-3", None),
        ("丙11",   920, "", "丙-1", None),
        ("丙12",   890, "", "丙-2", None),
        ("甲19",   860, "", "甲-3", None),
        ("丙13",   820, "", "丙-1", None),
        ("丙14",   790, "", "丙-1", None),
        ("乙07",   760, "", "乙-2", None),
        ("丙15",   730, "", "丙-3", None),
        ("乙08",   700, "", "乙-2", None),
        ("丙16",   680, "", "丙-4", None),
        ("丁07",   650, "", "丁-1", None),
        ("丁08",   620, "", "丁-3", None),
        ("戊02",   600, "", "戊-1", None),
        ("丁09",   580, "", "丁-1", None),
        ("乙09",   550, "", "乙-3", None),
        ("丙17",   530, "", "丙-1", None),
        ("丁10",   500, "", "丁-3", None),
        ("丙18",   480, "", "丙-1", None),
        ("甲20",   460, "", "甲-4", None),
        ("丁11",   440, "", "丁-1", None),
        ("丙19",   420, "", "丙-3", None),
        ("丁12",   400, "", "丁-2", None),
        ("乙10",   380, "", "乙-2", None),
        ("丙20",   360, "", "丙-4", None),
        ("甲21",   350, "", "甲-1", None),
        ("丁13",   330, "", "丁-3", None),
    ]

    # Add ~105 smaller unlabeled filler bubbles distributed by real group weights
    rng = np.random.default_rng(2026)
    group_choices = [
        "甲-1", "甲-2", "甲-3", "甲-4", "甲-5",
        "乙-1", "乙-2", "乙-3", "乙-4",
        "丙-1", "丙-2", "丙-3", "丙-4",
        "丁-1", "丁-2", "丁-3", "丁-4", "丁-5",
        "戊-1", "戊-2",
    ]
    group_probs = np.array([
        0.08, 0.05, 0.06, 0.05, 0.03,
        0.05, 0.06, 0.04, 0.05,
        0.08, 0.06, 0.05, 0.04,
        0.06, 0.07, 0.06, 0.04, 0.03,
        0.025, 0.015,
    ])
    group_probs /= group_probs.sum()

    filler = []
    for k in range(110):
        gk = str(rng.choice(group_choices, p=group_probs))
        val = float(320.0 * np.exp(-k / 42.0) + rng.uniform(12.0, 48.0))
        filler.append(("", val, "", gk, None))

    items = major + filler
    # Compute radii normalized to fit tightly inside R_outer = 0.968
    raw_r = np.array([np.sqrt(it[1]) for it in items], dtype=float)
    total_disk_area = np.sum(np.pi * raw_r ** 2)
    scale = np.sqrt(0.845 * np.pi * (0.968 ** 2) / total_disk_area)
    radii = raw_r * scale

    n_major_fixed = sum(1 for it in items if it[4] is not None)
    R_outer = 0.968
    gap = 0.0055

    xs = np.zeros(len(items), dtype=float)
    ys = np.zeros(len(items), dtype=float)

    # Place initial fixed anchors cleanly
    for i in range(n_major_fixed):
        xs[i], ys[i] = items[i][4]

    # Relax the first 26 major bubbles with zero overlap and gentle containment
    for _ in range(280):
        for i in range(n_major_fixed):
            for j in range(i + 1, n_major_fixed):
                dx = xs[j] - xs[i]
                dy = ys[j] - ys[i]
                dist = np.hypot(dx, dy) + 1e-12
                min_d = radii[i] + radii[j] + gap
                if dist < min_d:
                    push = 0.52 * (min_d - dist)
                    ux, uy = dx / dist, dy / dist
                    # Lighter circles move more than heavier ones
                    wi = 1.0 / (radii[i] ** 2 + 1e-4)
                    wj = 1.0 / (radii[j] ** 2 + 1e-4)
                    s = wi + wj
                    xs[i] -= push * ux * (wi / s) * 2.0
                    ys[i] -= push * uy * (wi / s) * 2.0
                    xs[j] += push * ux * (wj / s) * 2.0
                    ys[j] += push * uy * (wj / s) * 2.0
        # Pull gently toward original anchor + keep strictly inside outer circle
        for i in range(n_major_fixed):
            ax, ay = items[i][4]
            xs[i] += 0.008 * (ax - xs[i])
            ys[i] += 0.008 * (ay - ys[i])
            d = np.hypot(xs[i], ys[i])
            max_d = R_outer - radii[i] - 0.006
            if d > max_d:
                xs[i] *= max_d / d
                ys[i] *= max_d / d

    # Greedy tangency placement for all remaining circles (guarantees dense mosaic + zero overlaps!)
    placed = n_major_fixed
    ang_samples = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    for i in range(n_major_fixed, len(items)):
        ri = radii[i]
        best = None
        best_score = 1e9
        max_r = R_outer - ri - 0.005

        # Candidate ring positions tangent to existing bubbles
        px = xs[:placed]
        py = ys[:placed]
        pr = radii[:placed]

        # Test tangent spots around existing bubbles + a few ring samples
        for j in range(placed):
            td = pr[j] + ri + gap * 1.02
            cx_c = px[j] + td * np.cos(ang_samples)
            cy_c = py[j] + td * np.sin(ang_samples)
            rad_c = np.hypot(cx_c, cy_c)
            in_bound = rad_c <= max_r
            if not np.any(in_bound):
                continue
            cx_c = cx_c[in_bound]
            cy_c = cy_c[in_bound]
            rad_c = rad_c[in_bound]
            # Vectorized overlap check
            dx = cx_c[:, None] - px[None, :]
            dy = cy_c[:, None] - py[None, :]
            d2 = dx * dx + dy * dy
            min_d = (ri + pr + gap * 0.92)[None, :]
            valid = np.all(d2 >= min_d * min_d, axis=1)
            if np.any(valid):
                # Prefer close to center (with slight deterministic angular spread)
                scores = rad_c[valid]
                idx_min = int(np.argmin(scores))
                if scores[idx_min] < best_score:
                    best_score = float(scores[idx_min])
                    vx = cx_c[valid][idx_min]
                    vy = cy_c[valid][idx_min]
                    best = (float(vx), float(vy))

        if best is not None:
            xs[placed], ys[placed] = best
            placed += 1

    bubbles = []
    for i in range(placed):
        code, val, pct, gkey, _ = items[i]
        bubbles.append((code, val, pct, gkey, xs[i], ys[i], radii[i]))
    return bubbles


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _build_color_map()

    # Exact aspect ratio matching reference image (2013 x 1062 => 1.8955)
    fig = plt.figure(figsize=(10.065, 5.31), facecolor="#FFFFFF")

    # Full-figure background canvas axis (locks exact bbox aspect ratio via tiny white corners)
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    # Invisible exact-corner anchors so bbox_inches="tight" preserves native AR precisely
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, linewidth=0.01)

    # Dark charcoal-brown panel (#241A16) matching reference bounds
    panel_x0, panel_x1 = 0.096, 0.961
    panel_y0, panel_y1 = 0.072, 0.896
    ax_bg.add_patch(Rectangle(
        (panel_x0, panel_y0),
        panel_x1 - panel_x0,
        panel_y1 - panel_y0,
        facecolor="#241A16",
        edgecolor="none",
        zorder=0,
    ))

    # Bold panel tag 'a'
    ax_bg.text(0.043, 0.922, "a", fontsize=15.5, fontweight="bold",
               color="#111111", ha="center", va="center", zorder=5)

    # Center top title inside dark panel
    ax_bg.text(0.5285, 0.812, "有效覆盖面积\n(km²)", fontsize=12.8,
               color="#F4F1EE", ha="center", va="center", linespacing=1.30, zorder=5)

    # Square axes dimensions for both circles (identical radii!)
    fig_ar = 10.065 / 5.31
    h_frac = 0.785
    w_frac = h_frac / fig_ar
    y_bot = 0.484 - h_frac / 2.0

    cx_left = 0.309
    cx_right = 0.747

    # -----------------------------------------------------------------------
    # Left Panel: Hierarchical Voronoi Treemap inside circle
    # -----------------------------------------------------------------------
    ax_l = fig.add_axes([cx_left - w_frac / 2.0, y_bot, w_frac, h_frac])
    ax_l.set_xlim(-1.04, 1.04)
    ax_l.set_ylim(-1.04, 1.04)
    ax_l.set_aspect("equal")
    ax_l.axis("off")

    cells, l1_cells = _build_left_voronoi()

    # Fill & border for every sub-region cell
    for code, val, pct, poly in cells:
        fc = colors[code]
        ax_l.add_patch(Polygon(
            poly, closed=True,
            facecolor=fc, edgecolor="#14100E", linewidth=1.35, zorder=2,
        ))

    # Slightly heavier borders between super-groups for crisp visual hierarchy
    for gpoly in l1_cells:
        if len(gpoly) >= 3:
            ax_l.add_patch(Polygon(
                gpoly, closed=True,
                facecolor="none", edgecolor="#0A0706", linewidth=2.25, zorder=3,
            ))

    # Outer crisp boundary ring
    ax_l.add_patch(Circle(
        (0.0, 0.0), 1.0,
        facecolor="none", edgecolor="#E6E2DE", linewidth=1.3, zorder=4,
    ))

    # Smart typography inside each Voronoi cell (sized strictly by inscribed radius)
    for code, val, pct, poly in cells:
        center, rad = _inscribed_center_and_radius(poly)
        fc = colors[code]
        tc = _text_color(fc)

        if rad < 0.035:
            # Extremely narrow sliver: skip text to avoid overflow/overlap
            continue

        val_str = f"{int(round(val)):,}"
        if pct and rad >= 0.145:
            label = f"{code}\n{val_str}\n{pct}"
            fs_base = np.clip(rad * 42.0, 6.8, 19.5)
            # Slightly larger for dominant cell 甲-1
            if code == "甲-1":
                fs_base = 20.5
            elif code in ("乙-1", "甲-2"):
                fs_base = 16.0
            elif code in ("甲-3", "丙-1", "乙-2", "丙-2"):
                fs_base = 13.0
            ax_l.text(center[0], center[1], label, fontsize=fs_base,
                      color=tc, ha="center", va="center",
                      linespacing=1.18, zorder=6)
        elif pct and rad >= 0.095:
            label = f"{code}\n{val_str}\n{pct}"
            fs = np.clip(rad * 64.0, 5.8, 9.2)
            ax_l.text(center[0], center[1], label, fontsize=fs,
                      color=tc, ha="center", va="center",
                      linespacing=1.15, zorder=6)
        elif rad >= 0.068:
            label = f"{code}\n{val_str}" if not pct else f"{code}\n{val_str}\n{pct}"
            fs = np.clip(rad * 56.0, 4.9, 7.2)
            ax_l.text(center[0], center[1], label, fontsize=fs,
                      color=tc, ha="center", va="center",
                      linespacing=1.12, zorder=6)
        else:
            ax_l.text(center[0], center[1], code, fontsize=4.6,
                      color=tc, ha="center", va="center", zorder=6)

    # -----------------------------------------------------------------------
    # Right Panel: Dense Packed Bubble Mosaic inside circle
    # -----------------------------------------------------------------------
    ax_r = fig.add_axes([cx_right - w_frac / 2.0, y_bot, w_frac, h_frac])
    ax_r.set_xlim(-1.04, 1.04)
    ax_r.set_ylim(-1.04, 1.04)
    ax_r.set_aspect("equal")
    ax_r.axis("off")

    # Outer light boundary circle
    ax_r.add_patch(Circle(
        (0.0, 0.0), 0.992,
        facecolor="#191210", edgecolor="#ECE8E5", linewidth=1.6, zorder=1,
    ))

    bubbles = _build_right_bubbles()
    for code, val, pct, gkey, bx, by, br in bubbles:
        fc = colors[gkey]
        tc = _text_color(fc)
        ax_r.add_patch(Circle(
            (bx, by), br,
            facecolor=fc, edgecolor="#0E0A08", linewidth=0.85 if br > 0.06 else 0.45,
            zorder=2,
        ))
        if not code:
            continue
        if br >= 0.24:
            val_str = f"{int(round(val)):,}"
            ax_r.text(bx, by + br * 0.34, code, fontsize=br * 53.0,
                      color=tc, ha="center", va="center", zorder=5)
            ax_r.text(bx, by - br * 0.29, f"{val_str}\n{pct}", fontsize=br * 33.5,
                      color=tc, ha="center", va="center", linespacing=1.18, zorder=5)
        elif br >= 0.135:
            val_str = f"{int(round(val)):,}"
            ax_r.text(bx, by, f"{code}\n{val_str}\n{pct}",
                      fontsize=np.clip(br * 56.0, 6.2, 11.2),
                      color=tc, ha="center", va="center", linespacing=1.15, zorder=5)
        elif br >= 0.078:
            val_str = f"{int(round(val)):,}"
            lbl = f"{code}\n{val_str}\n{pct}" if pct else f"{code}\n{val_str}"
            ax_r.text(bx, by, lbl,
                      fontsize=np.clip(br * 52.0, 4.4, 6.8),
                      color=tc, ha="center", va="center", linespacing=1.10, zorder=5)
        elif br >= 0.044:
            ax_r.text(bx, by, code,
                      fontsize=np.clip(br * 72.0, 3.6, 5.2),
                      color=tc, ha="center", va="center", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
