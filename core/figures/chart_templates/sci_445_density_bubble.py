import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_colors = [
        "#D386B6",  # 类型 A (粉紫)
        "#B85627",  # 类型 B (锈橙)
        "#5D9DBA",  # 类型 C (钢蓝)
        "#F29D1F",  # 类型 D (亮橙，仅图例展示)
        "#BB9945",  # 类型 E (橄榄金)
        "#C0A8D1",  # 类型 F (浅薰衣草)
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        out = []
        for i in range(6):
            out.append(pal[i % len(pal)])
        return out
    return default_colors


def _tangent_candidates(x1, y1, r1, x2, y2, r2, r):
    """Return up to two circle centers of radius r externally tangent to (1) and (2)."""
    dx = x2 - x1
    dy = y2 - y1
    d = np.hypot(dx, dy)
    a_dist = r1 + r
    b_dist = r2 + r
    if d < 1e-12 or d > a_dist + b_dist or d < abs(a_dist - b_dist):
        return ()
    proj = (a_dist * a_dist - b_dist * b_dist + d * d) / (2.0 * d)
    h_sq = a_dist * a_dist - proj * proj
    if h_sq < 0.0:
        h_sq = 0.0
    h = np.sqrt(h_sq)
    ux = dx / d
    uy = dy / d
    mx = x1 + proj * ux
    my = y1 + proj * uy
    if h < 1e-12:
        return ((mx, my),)
    px = -uy * h
    py = ux * h
    return ((mx + px, my + py), (mx - px, my - py))


def _place_tangent_to(c1, c2, r, side=1, existing=None):
    """Place circle of radius r tangent to c1 and c2, choosing the side (+1 or -1) relative to c1->c2."""
    x1, y1, r1 = c1
    x2, y2, r2 = c2
    cands = _tangent_candidates(x1, y1, r1, x2, y2, r2, r)
    if not cands:
        raise ValueError("Cannot place tangent circle")
    vx = x2 - x1
    vy = y2 - y1
    best = None
    for cx, cy in cands:
        cross = vx * (cy - y1) - vy * (cx - x1)
        if side * cross >= -1e-9:
            best = (cx, cy)
            break
    if best is None:
        best = cands[0]
    if existing is not None:
        cx, cy = best
        for ex, ey, er in existing:
            if np.hypot(cx - ex, cy - ey) < r + er - 1e-4:
                # Fallback to non-overlapping candidate if any
                for cx2, cy2 in cands:
                    ok = all(np.hypot(cx2 - ax, cy2 - ay) >= r + ar - 1e-4 for ax, ay, ar in existing)
                    if ok:
                        return cx2, cy2, r
                break
    return best[0], best[1], r


def _build_packing(seed=42):
    """Build a dense circular tangent packing closely matching the reference composition.

    Returns (xs, ys, rs, cat_idx) normalized to approximately unit radius.
    Categories: 0=pink(A), 1=rust(B), 2=blue(C), 3=orange(D), 4=gold(E), 5=lilac(F)
    """
    rng = np.random.default_rng(seed)

    # Seed the core hero cluster matching the exact visual hierarchy of the reference:
    # - Central trio of large rust circles across the middle
    # - Large pink above center, lilac upper-right, gold duo below center
    circles = []  # list of (x, y, r, cat)
    gap = 0.004

    # 0: Largest central-left rust
    r0 = 0.242
    c0 = (-0.115, 0.025, r0)
    circles.append((*c0, 1))

    # 1: Second largest central-right rust (to the right of c0)
    r1 = 0.205
    c1 = (c0[0] + r0 + r1 + gap, 0.015, r1)
    circles.append((*c1, 1))

    # 2: Large pink above c0 & c1
    r2 = 0.185
    x2, y2, _ = _place_tangent_to(c0, c1, r2 + gap, side=1)
    c2 = (x2, y2, r2)
    circles.append((*c2, 0))

    # 3: Third large rust on far right next to c1
    r3 = 0.158
    c3 = (c1[0] + r1 + r3 + gap, -0.025, r3)
    circles.append((*c3, 1))

    # 4: Large gold below c0 & c1
    r4 = 0.172
    x4, y4, _ = _place_tangent_to(c0, c1, r4 + gap, side=-1)
    c4 = (x4, y4, r4)
    circles.append((*c4, 4))

    # 5: Second large gold to the right of c4 (below c1 & c3)
    r5 = 0.168
    x5, y5, _ = _place_tangent_to(c4, c3, r5 + gap, side=-1)
    c5 = (x5, y5, r5)
    if np.hypot(x5 - c1[0], y5 - c1[1]) < r5 + r1 + gap - 1e-4:
        x5, y5, _ = _place_tangent_to(c4, c1, r5 + gap, side=-1)
        c5 = (x5, y5, r5)
    circles.append((*c5, 4))

    # 6: Large lilac upper-right (above c1 & c3)
    r6 = 0.148
    x6, y6, _ = _place_tangent_to(c1, c3, r6 + gap, side=1)
    c6 = (x6, y6, r6)
    circles.append((*c6, 5))

    # Helper to safely place optional hero circles around exact pairs
    def _try_hero(pa, pb, r_h, side_h, cat_h):
        cands = _tangent_candidates(pa[0], pa[1], pa[2], pb[0], pb[1], pb[2], r_h + gap)
        if not cands:
            return None
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        ordered = sorted(
            cands,
            key=lambda p: -side_h * (vx * (p[1] - pa[1]) - vy * (p[0] - pa[0])),
        )
        for cx_h, cy_h in ordered:
            if all(np.hypot(cx_h - ex, cy_h - ey) >= r_h + er + gap - 1e-4 for ex, ey, er, _ in circles):
                tup = (cx_h, cy_h, r_h)
                circles.append((*tup, cat_h))
                return tup
        return None

    c7 = _try_hero(c0, c2, 0.125, 1, 0)    # pink upper-left
    if c7 is not None:
        _try_hero(c7, c0, 0.120, 1, 0)     # pink left
    _try_hero(c4, c0, 0.118, 1, 1)         # rust lower-left
    _try_hero(c2, c6, 0.105, 1, 4)         # gold upper-center-right
    c13 = _try_hero(c2, c0, 0.110, -1, 0)
    if c13 is None and c7 is not None:
        _try_hero(c2, c7, 0.112, 1, 5)     # lilac upper-left
    _try_hero(c4, c5, 0.110, -1, 0)        # pink bottom-center
    _try_hero(c5, c3, 0.095, 1, 2)         # blue far-right below c3

    # Also reserve a few prominent medium-large hero circles in the outer ring
    # by placing them with the tangent packer using specific target categories
    planned_extra_cats = [
        (0.115, 0),  # pink
        (0.112, 0),  # pink
        (0.108, 0),  # pink
        (0.106, 0),  # pink
        (0.104, 1),  # rust
        (0.100, 0),  # pink
        (0.098, 1),  # rust
        (0.096, 4),  # gold
        (0.095, 0),  # pink
        (0.094, 5),  # lilac
        (0.093, 1),  # rust
        (0.092, 0),  # pink
    ]

    # Filter out any accidental overlap in hero seed before recentering
    hero = []
    for cx, cy, cr, cat in circles:
        if all(np.hypot(cx - hx, cy - hy) >= cr + hr - 1e-4 for hx, hy, hr, _ in hero):
            hero.append((cx, cy, cr, cat))

    # Center hero cluster around (0, 0)
    xs_h = np.array([c[0] for c in hero])
    ys_h = np.array([c[1] for c in hero])
    rs_h = np.array([c[2] for c in hero])
    cx_m = 0.5 * ((xs_h - rs_h).min() + (xs_h + rs_h).max())
    cy_m = 0.5 * ((ys_h - rs_h).min() + (ys_h + rs_h).max())

    cx_list = [c[0] - cx_m for c in hero]
    cy_list = [c[1] - cy_m for c in hero]
    cr_list = [c[2] for c in hero]
    cc_list = [c[3] for c in hero]

    # Pre-plan progressively smaller bubble radii matching the dense Nature rim silhouette
    radii_plan = (
        [r for r, _ in planned_extra_cats]
        + list(np.linspace(0.090, 0.072, 18))
        + list(np.linspace(0.071, 0.056, 26))
        + list(np.linspace(0.055, 0.043, 40))
        + list(np.linspace(0.042, 0.033, 62))
        + list(np.linspace(0.032, 0.025, 88))
        + list(np.linspace(0.024, 0.019, 130))
        + list(np.linspace(0.0185, 0.0145, 210))
        + list(np.linspace(0.0142, 0.0112, 290))
    )
    forced_cats = [c for _, c in planned_extra_cats]

    # Pre-sample arrays for fast tangent packing
    max_n = len(hero) + len(radii_plan) + 10
    ax = np.empty(max_n, dtype=float)
    ay = np.empty(max_n, dtype=float)
    ar = np.empty(max_n, dtype=float)
    n = len(hero)
    ax[:n] = cx_list
    ay[:n] = cy_list
    ar[:n] = cr_list

    pack_gap = 0.0028
    # Keep track of rough outer radius to focus neighbor search cleanly
    cur_outer = float(np.max(np.hypot(ax[:n], ay[:n]) + ar[:n]))

    for idx_r, r_new in enumerate(radii_plan):
        r_eff = r_new + pack_gap
        # Select candidate neighbor circles that can possibly contribute to tight inner/rim positions
        xs = ax[:n]
        ys = ay[:n]
        rs = ar[:n]
        dists_center = np.hypot(xs, ys)
        if n > 140:
            # Focus on circles in the outer shell for speed (and dense circular rim!)
            shell_cut = max(0.0, cur_outer - 0.32 - 2.0 * r_eff)
            active_idx = np.where((dists_center + rs) >= shell_cut)[0]
        else:
            active_idx = np.arange(n)

        best_score = 1e18
        best_xy = None

        # Only evaluate nearby pairs within active_idx
        ax_a = xs[active_idx]
        ay_a = ys[active_idx]
        ar_a = rs[active_idx]
        m = len(active_idx)
        for ii in range(m):
            x1 = ax_a[ii]
            y1 = ay_a[ii]
            r1 = ar_a[ii]
            # Vectorized distance to later circles in active_idx
            if ii + 1 >= m:
                break
            dx = ax_a[ii + 1:] - x1
            dy = ay_a[ii + 1:] - y1
            dd = np.hypot(dx, dy)
            max_d = r1 + ar_a[ii + 1:] + 2.0 * r_eff
            min_d = np.abs(r1 - ar_a[ii + 1:])
            valid = (dd > 1e-12) & (dd <= max_d) & (dd >= min_d)
            if not np.any(valid):
                continue
            js = np.where(valid)[0] + (ii + 1)
            for jj in js:
                x2 = ax_a[jj]
                y2 = ay_a[jj]
                r2 = ar_a[jj]
                d = dd[jj - (ii + 1)]
                a_dist = r1 + r_eff
                b_dist = r2 + r_eff
                proj = (a_dist * a_dist - b_dist * b_dist + d * d) / (2.0 * d)
                h_sq = a_dist * a_dist - proj * proj
                if h_sq < 0.0:
                    continue
                h = np.sqrt(h_sq)
                ux = (x2 - x1) / d
                uy = (y2 - y1) / d
                mx = x1 + proj * ux
                my = y1 + proj * uy
                px = -uy * h
                py = ux * h
                for cx_c, cy_c in ((mx + px, my + py), (mx - px, my - py)):
                    # Minimize radial distance from origin (with tiny jitter for organic balance)
                    sc = np.hypot(cx_c, cy_c)
                    if sc >= best_score:
                        continue
                    # Fast overlap check against all existing circles
                    odx = xs - cx_c
                    ody = ys - cy_c
                    min_req = rs + r_eff - 1e-4
                    if np.all(odx * odx + ody * ody >= min_req * min_req):
                        best_score = sc
                        best_xy = (cx_c, cy_c)

        if best_xy is None:
            continue

        ax[n] = best_xy[0]
        ay[n] = best_xy[1]
        ar[n] = r_new
        cur_outer = max(cur_outer, best_score + r_new)

        # Assign category matching exact visual profile of each radial band:
        # - Medium band: rust & pink dominate, plus occasional gold & blue
        # - Outer rim band: predominantly pink, rust, and scattered blue, rare gold
        if idx_r < len(forced_cats):
            cat = forced_cats[idx_r]
        elif r_new >= 0.058:
            p = [0.46, 0.36, 0.11, 0.0, 0.05, 0.02]
            cat = int(rng.choice(6, p=p))
        elif r_new >= 0.032:
            p = [0.44, 0.36, 0.13, 0.0, 0.05, 0.02]
            cat = int(rng.choice(6, p=p))
        elif r_new >= 0.019:
            p = [0.48, 0.31, 0.14, 0.0, 0.05, 0.02]
            cat = int(rng.choice(6, p=p))
        else:
            p = [0.56, 0.25, 0.13, 0.0, 0.04, 0.02]
            cat = int(rng.choice(6, p=p))
        cc_list.append(cat)
        n += 1

    ax = ax[:n]
    ay = ay[:n]
    ar = ar[:n]
    cats = np.array(cc_list, dtype=int)

    # Recenter and normalize to unit outer radius
    cx_f = 0.5 * ((ax - ar).min() + (ax + ar).max())
    cy_f = 0.5 * ((ay - ar).min() + (ay + ar).max())
    ax -= cx_f
    ay -= cy_f
    rmax = float(np.max(np.hypot(ax, ay) + ar))
    ax /= rmax
    ay /= rmax
    ar /= rmax
    return ax, ay, ar, cats


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    labels = ["类型 A", "类型 B", "类型 C", "类型 D", "类型 E", "类型 F"]

    xs, ys, rs, cats = _build_packing(seed=17)

    # Match reference aspect ratio (496 x 569 => ar = 0.872) and exact framing
    fig = plt.figure(figsize=(4.96, 5.69), facecolor="#FFFFFF")

    # Main circle-packing axes positioned slightly right of center (making room for 'c')
    # Reference: cx = 274/496 = 0.552, cy = (569-262)/569 = 0.540, R = 181/496 = 0.365 of width
    r_frac_w = 0.370
    r_frac_h = r_frac_w * (4.96 / 5.69)
    cx_fig = 0.550
    cy_fig = 0.538
    ax = fig.add_axes([cx_fig - r_frac_w, cy_fig - r_frac_h, 2.0 * r_frac_w, 2.0 * r_frac_h])
    ax.set_aspect("equal")
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-1.02, 1.02)
    ax.axis("off")

    patches = [Circle((x, y), r) for x, y, r in zip(xs, ys, rs)]
    facecolors = [colors[c] for c in cats]
    # Thin crisp black outlines scaled gently with radius so the tiny outer rim stays clean
    linewidths = np.clip(0.32 + 2.85 * rs, 0.35, 0.98)
    edgecolors = ["#141414"] * len(patches)

    pc = PatchCollection(
        patches,
        facecolors=facecolors,
        edgecolors=edgecolors,
        linewidths=linewidths,
        zorder=2,
    )
    ax.add_collection(pc)

    # Panel label 'c' (top left)
    fig.text(
        0.082,
        0.925,
        "c",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Title centered above the circle packing
    fig.text(
        cx_fig,
        0.916,
        "系统类别构成",
        fontsize=15.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
    )

    # Bottom legend: 2 rows x 3 columns, matching reference row-major order
    # Row 1: 类型 A, 类型 B, 类型 C
    # Row 2: 类型 D, 类型 E, 类型 F
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markersize=14.2,
            markerfacecolor=colors[i],
            markeredgecolor="#141414",
            markeredgewidth=1.05,
            label=labels[i],
        )
        for i in range(6)
    ]
    # Matplotlib fills ncol=3 column-major, so reorder [0,3,1,4,2,5] => Row1=(A,B,C), Row2=(D,E,F)
    leg_order = [0, 3, 1, 4, 2, 5]
    leg = fig.legend(
        handles=[legend_handles[i] for i in leg_order],
        ncol=3,
        loc="center",
        bbox_to_anchor=(cx_fig - 0.005, 0.125),
        frameon=False,
        fontsize=13.2,
        handletextpad=0.38,
        columnspacing=1.18,
        labelspacing=0.68,
        borderaxespad=0.0,
    )
    for text in leg.get_texts():
        text.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
