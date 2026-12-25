import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colors():
    """Return exact reference palette by default, or recolored palette when env hook is set."""
    orig = {
        "bg": "#DCDCDC",
        "S1": "#48D1CC",     # cyan (ST-HSC)
        "S0": "#000080",     # navy (HSC)
        "B1": "#90EE90",     # light green (MkP)
        "B2": "#0000FF",     # blue (MPP2)
        "C1": "#FF6347",     # coral red (EryP)
        "M3p": "#8B008B",    # dark magenta (FR+ MPP3)
        "E1": "#2E8B57",     # sea green (mGMP)
        "E2": "#CC94CC",     # soft orchid (GP)
        "D1": "#FF8C00",     # orange (cMoP)
        "A1": "#6A5ACD",     # slate blue (CLP)
        "M4": "#FFD700",     # gold (MPP4)
        "M3m": "#FF1493",    # deep pink (FR- MPP3)
    }

    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not has_discrete and not cmap_name:
        return orig

    keys = ["S1", "S0", "B1", "B2", "C1", "M3p", "E1", "E2", "D1", "A1", "M4", "M3m"]
    out = {}
    if has_discrete:
        pal = list(get_palette("auto"))
        cmap = plt.get_cmap(cmap_name if cmap_name else "viridis")
        for i, k in enumerate(keys):
            if i < len(pal):
                out[k] = pal[i]
            else:
                rgba = cmap((i - len(pal) + 0.5) / max(1, len(keys) - len(pal)))
                out[k] = matplotlib.colors.to_hex(rgba)
        out["bg"] = "#C9D0D6"
    else:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.05, 0.95, len(keys))
        for k, v in zip(keys, vals):
            out[k] = matplotlib.colors.to_hex(cmap(v))
        out["bg"] = "#C9D0D6"
    return out


def _blob(rng, n, cx, cy, sx, sy, angle=0.0, clip_x=None, clip_y=None):
    theta = np.deg2rad(angle)
    ct, st = np.cos(theta), np.sin(theta)
    u = rng.normal(0.0, 1.0, size=n)
    v = rng.normal(0.0, 1.0, size=n)
    x = cx + ct * (u * sx) - st * (v * sy)
    y = cy + st * (u * sx) + ct * (v * sy)
    if clip_x is not None:
        x = np.clip(x, clip_x[0], clip_x[1])
    if clip_y is not None:
        y = np.clip(y, clip_y[0], clip_y[1])
    return x, y


def _curved_arm(rng, n, pts, width_fn, spread_power=1.0):
    """Sample points densely along a piecewise polyline spline with variable radial width."""
    pts = np.asarray(pts, dtype=float)
    seg = np.diff(pts, axis=0)
    seglen = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seglen)])
    total = cum[-1]

    # Sample parameter t in [0, 1] biased slightly if needed
    t = rng.uniform(0.0, 1.0, size=n) ** spread_power
    s = t * total
    idx = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seglen) - 1)
    frac = (s - cum[idx]) / np.maximum(seglen[idx], 1e-9)

    cx = pts[idx, 0] + frac * seg[idx, 0]
    cy = pts[idx, 1] + frac * seg[idx, 1]

    # Normal vector
    nx = -seg[idx, 1] / np.maximum(seglen[idx], 1e-9)
    ny = seg[idx, 0] / np.maximum(seglen[idx], 1e-9)

    w = width_fn(t)
    # Mix uniform disk cross-section + Gaussian for crisp filled ribbon edge
    r = rng.normal(0.0, 0.56, size=n)
    r = np.clip(r, -1.35, 1.35)
    # Add occasional rounder bulge
    x = cx + nx * r * w + rng.normal(0.0, 0.12, size=n) * w
    y = cy + ny * r * w + rng.normal(0.0, 0.12, size=n) * w
    return x, y


def _fill_disk_arm(rng, n, pts, radii, t_bias=1.0):
    """Dense filled curved manifold using overlapping circular disks along a spine."""
    pts = np.asarray(pts, dtype=float)
    radii = np.asarray(radii, dtype=float)
    seg = np.diff(pts, axis=0)
    seglen = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seglen)])
    total = cum[-1]

    t = rng.random(n) ** t_bias
    s = t * total
    idx = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seglen) - 1)
    frac = (s - cum[idx]) / np.maximum(seglen[idx], 1e-9)

    cx = pts[idx, 0] + frac * seg[idx, 0]
    cy = pts[idx, 1] + frac * seg[idx, 1]
    rad = radii[idx] + frac * (radii[idx + 1] - radii[idx])

    ang = rng.uniform(0.0, 2.0 * np.pi, size=n)
    # sqrt(U) gives crisp uniform disk density with sharp organic edges
    rr = rad * (rng.random(n) ** 0.52)
    return cx + rr * np.cos(ang), cy + rr * np.sin(ang)


def _generate_umap_data(seed=20260565):
    """Generate 30,074 synthetic UMAP coordinates faithfully matching the 13-cluster manifold."""
    rng = np.random.default_rng(seed)
    xs, ys, labels = [], [], []

    def add(x, y, lab):
        xs.append(np.asarray(x, dtype=float))
        ys.append(np.asarray(y, dtype=float))
        labels.append(np.full(len(x), lab, dtype=object))

    # 1. Background detached islands & faint internal gray patches (bg: ~950 pts)
    # Top-left island (-10.6, 6.2) with tail down-right
    gx, gy = _blob(rng, 280, -10.55, 6.2, 0.52, 0.42, angle=-25)
    add(gx, gy, "bg")
    gx, gy = _blob(rng, 100, -9.9, 5.55, 0.55, 0.22, angle=-32)
    add(gx, gy, "bg")
    gx, gy = _blob(rng, 55, -10.8, 6.85, 0.14, 0.28, angle=10)
    add(gx, gy, "bg")
    # Small detached speckles near top-left island
    gx, gy = _blob(rng, 45, -11.35, 5.7, 0.12, 0.12)
    add(gx, gy, "bg")
    # Mid-left gray blob (-7.65, -1.2) + arched trail
    gx, gy = _blob(rng, 120, -7.65, -1.2, 0.30, 0.26, angle=20)
    add(gx, gy, "bg")
    gx, gy = _curved_arm(
        rng, 70,
        [[-7.55, -0.5], [-7.25, 0.15], [-6.65, 0.45], [-6.05, 0.22]],
        lambda t: 0.10 + 0.04 * np.sin(np.pi * t),
    )
    add(gx, gy, "bg")
    # Lower-left faint streak (-7.1, -2.3) -> (-6.1, -3.2)
    gx, gy = _curved_arm(
        rng, 35, [[-7.0, -2.35], [-6.3, -3.05]], lambda t: 0.06
    )
    add(gx, gy, "bg")
    # Faint gray halo inside central-right bridge
    gx, gy = _blob(rng, 220, 1.55, 2.75, 0.72, 0.85, angle=-18)
    add(gx, gy, "bg")
    gx, gy = _blob(rng, 60, -0.4, 5.4, 0.38, 0.35)
    add(gx, gy, "bg")

    # 2. Core S0 (HSC, navy): tight top cap around (-0.25, 6.9) (~320 pts)
    x, y = _fill_disk_arm(
        rng, 260,
        [[-0.85, 7.45], [-0.25, 7.35], [0.18, 6.95], [0.22, 6.35]],
        [0.24, 0.35, 0.32, 0.25],
    )
    add(x, y, "S0")
    x, y = _blob(rng, 60, -0.45, 6.65, 0.55, 0.55)
    add(x, y, "S0")

    # 3. Core S1 (ST-HSC, cyan): rounded upper dome around (-0.95, 6.6) (~950 pts)
    x, y = _fill_disk_arm(
        rng, 700,
        [[-1.85, 6.35], [-1.15, 7.05], [-0.45, 6.75], [-0.15, 5.85]],
        [0.58, 0.72, 0.65, 0.48],
    )
    add(x, y, "S1")
    x, y = _blob(rng, 250, -0.8, 5.85, 0.85, 0.65, angle=15)
    add(x, y, "S1")

    # 4. Cluster B1 (MkP, light green): upper-right ear/lobe (~1,450 pts)
    x, y = _fill_disk_arm(
        rng, 1250,
        [[4.55, 5.15], [5.15, 5.95], [5.65, 5.85], [5.85, 5.05], [5.55, 4.15], [4.95, 3.85]],
        [0.58, 0.72, 0.65, 0.60, 0.55, 0.45],
    )
    add(x, y, "B1")
    x, y = _blob(rng, 200, 5.45, 6.25, 0.36, 0.32)
    add(x, y, "B1")

    # 5. Cluster B2 (MPP2, pure blue): big arched bridge (~2,850 pts)
    x, y = _fill_disk_arm(
        rng, 1950,
        [[0.75, 5.05], [1.95, 5.45], [3.25, 5.55], [4.45, 5.25], [4.45, 4.15],
         [3.75, 2.95], [3.15, 1.85]],
        [0.72, 0.85, 0.88, 0.82, 0.82, 0.78, 0.62],
    )
    add(x, y, "B2")
    # Blue dots spilling down the root of the coral arm & inner bridge
    x, y = _fill_disk_arm(
        rng, 620,
        [[3.85, 4.05], [4.75, 3.15], [5.75, 2.35], [6.75, 1.45]],
        [0.68, 0.62, 0.48, 0.36],
    )
    add(x, y, "B2")
    x, y = _blob(rng, 240, 2.15, 3.45, 0.78, 1.05, angle=-10)
    add(x, y, "B2")
    # Stray blue speckles inside left detached island
    x, y = _blob(rng, 35, -10.55, 6.15, 0.32, 0.22)
    add(x, y, "B2")

    # 6. Cluster C1 (EryP, coral red): thick curved right arm (~6,800 pts)
    x, y = _fill_disk_arm(
        rng, 6100,
        [[4.65, 3.55], [5.95, 2.65], [7.25, 1.55], [8.35, 0.25],
         [9.25, -1.25], [9.85, -2.65], [10.30, -3.75], [10.50, -4.25]],
        [0.56, 0.84, 0.96, 1.08, 1.20, 1.32, 1.34, 1.05],
        t_bias=0.72,  # denser toward lower club tip
    )
    add(x, y, "C1")
    # Extra inner bulge on the right side of the club tip
    x, y = _blob(rng, 420, 10.10, -3.45, 0.68, 1.02, angle=18)
    add(x, y, "C1")
    # A couple coral specks bridging up into MPP2
    x, y = _blob(rng, 280, 4.05, 3.85, 0.72, 0.55, angle=-32)
    add(x, y, "C1")

    # 7. Cluster M3+ (FR+ MPP3, dark magenta): dense central-right bridge (~1,600 pts)
    x, y = _fill_disk_arm(
        rng, 1250,
        [[0.25, 5.15], [0.65, 3.95], [1.05, 2.65], [1.35, 1.35], [1.25, 0.15]],
        [0.82, 0.95, 0.98, 0.85, 0.65],
    )
    add(x, y, "M3p")
    # Controlled scatter dipping left into central trunk
    x, y = _blob(rng, 300, -0.25, 1.85, 0.95, 1.35, angle=-8)
    add(x, y, "M3p")
    # Few specks along detached mid-left curved streak
    x, y = _curved_arm(
        rng, 25, [[-7.2, 0.1], [-6.6, 0.42], [-6.0, 0.25]], lambda t: 0.08
    )
    add(x, y, "M3p")

    # 8. Cluster M4 (MPP4, gold): huge upper-left shoulder + tight central trunk (~4,700 pts)
    x, y = _fill_disk_arm(
        rng, 3050,
        [[-2.15, 6.45], [-3.25, 5.45], [-3.95, 4.15], [-3.85, 2.55],
         [-3.05, 0.95], [-2.55, -0.65], [-2.15, -2.05]],
        [0.82, 0.98, 1.00, 1.08, 1.18, 1.24, 1.10],
    )
    add(x, y, "M4")
    # Tight mixed central spillover down toward orange/green waist
    x, y = _blob(rng, 1000, -2.05, 0.65, 1.05, 1.75, angle=-10)
    add(x, y, "M4")
    x, y = _blob(rng, 650, -1.95, -2.25, 0.92, 1.15, angle=-5)
    add(x, y, "M4")

    # 9. Cluster M3- (FR- MPP3, deep pink): dense upper-central core + tight bridge (~2,850 pts)
    x, y = _fill_disk_arm(
        rng, 2000,
        [[-1.65, 5.55], [-1.55, 4.35], [-1.25, 3.05], [-0.75, 1.75], [-0.25, 0.65]],
        [0.92, 1.02, 1.02, 0.95, 0.78],
    )
    add(x, y, "M3m")
    # Intermixed pink scatter bridging neatly to cyan/blue/gold
    x, y = _blob(rng, 550, -0.95, 3.65, 1.15, 1.45, angle=-12)
    add(x, y, "M3m")
    x, y = _blob(rng, 280, -1.35, -0.15, 0.88, 1.05)
    add(x, y, "M3m")
    # Tiny pink accents on the mid-left curved streak
    x, y = _curved_arm(
        rng, 25, [[-7.35, 0.0], [-6.85, 0.35]], lambda t: 0.07
    )
    add(x, y, "M3m")

    # 10. Cluster A1 (CLP, slate blue): left flank protrusion + tight central scatter (~850 pts)
    x, y = _fill_disk_arm(
        rng, 440,
        [[-4.95, 3.35], [-4.85, 2.65], [-4.65, 2.05]],
        [0.34, 0.44, 0.36],
    )
    add(x, y, "A1")
    x, y = _blob(rng, 270, -2.65, 0.95, 0.92, 1.05, angle=-15)
    add(x, y, "A1")
    x, y = _blob(rng, 100, -2.95, 3.25, 0.82, 0.82)
    add(x, y, "A1")
    # Specks in top-left gray island
    x, y = _blob(rng, 20, -10.55, 6.25, 0.25, 0.20)
    add(x, y, "A1")

    # 11. Cluster D1 (cMoP, orange): large lower-left lobe + tight upper scatter (~3,450 pts)
    x, y = _fill_disk_arm(
        rng, 2550,
        [[-3.75, -2.15], [-4.45, -3.55], [-4.55, -4.75], [-4.05, -5.85], [-3.15, -5.85]],
        [0.88, 1.08, 1.12, 0.92, 0.72],
    )
    add(x, y, "D1")
    x, y = _blob(rng, 700, -2.95, -2.45, 0.92, 1.32, angle=-18)
    add(x, y, "D1")
    x, y = _blob(rng, 200, -2.35, -0.35, 0.82, 1.05)
    add(x, y, "D1")

    # 12. Cluster E1 (mGMP, sea green): thick lower sheath seamlessly wrapping E2 (~2,550 pts)
    x, y = _fill_disk_arm(
        rng, 1750,
        [[-1.35, -2.55], [-1.35, -4.15], [-1.65, -5.75], [-2.15, -7.25], [-2.05, -8.65], [-1.35, -9.45]],
        [0.75, 0.88, 1.05, 1.12, 1.02, 0.78],
    )
    add(x, y, "E1")
    # Mixed green scatter rising into the waist
    x, y = _blob(rng, 800, -2.15, -2.85, 0.98, 1.65, angle=-12)
    add(x, y, "E1")

    # 13. Cluster E2 (GP, soft orchid): rounded bottom club foot merged cleanly with E1 (~1,750 pts)
    x, y = _fill_disk_arm(
        rng, 1480,
        [[-1.85, -9.85], [-1.15, -9.65], [-0.75, -8.75], [-0.85, -7.55], [-1.25, -6.35]],
        [0.72, 1.05, 1.12, 0.98, 0.78],
    )
    add(x, y, "E2")
    x, y = _blob(rng, 270, -1.25, -8.35, 0.78, 1.05, angle=10)
    add(x, y, "E2")

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    lab_all = np.concatenate(labels)

    # Guarantee exact total count = 30,074
    target = 30074
    if len(x_all) > target:
        keep = rng.choice(len(x_all), size=target, replace=False)
        x_all, y_all, lab_all = x_all[keep], y_all[keep], lab_all[keep]
    elif len(x_all) < target:
        extra = rng.choice(len(x_all), size=target - len(x_all), replace=True)
        jx = rng.normal(0.0, 0.08, size=len(extra))
        jy = rng.normal(0.0, 0.08, size=len(extra))
        x_all = np.concatenate([x_all, x_all[extra] + jx])
        y_all = np.concatenate([y_all, y_all[extra] + jy])
        lab_all = np.concatenate([lab_all, lab_all[extra]])

    return x_all, y_all, lab_all


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00565.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _build_colors()
    x, y, labs = _generate_umap_data()

    # Exact figure proportions matching reference 1853 x 1926 (AR = 0.962)
    fig = plt.figure(figsize=(7.72, 8.02), facecolor="#FFFFFF")
    # Axes placement matching original spines cleanly
    ax = fig.add_axes([0.128, 0.106, 0.830, 0.778], facecolor="#FFFFFF")

    # Draw detached gray background first, then randomly interleaved colored points
    # so the multi-cluster mixing zones look authentically speckled like a real UMAP.
    rng = np.random.default_rng(77)
    mask_bg = labs == "bg"
    ax.scatter(
        x[mask_bg],
        y[mask_bg],
        c=colors["bg"],
        s=4.5,
        marker="o",
        edgecolors="none",
        linewidths=0,
        zorder=1,
    )

    # Interleave main clusters randomly for natural mixed boundaries
    # Keep tiny pure caps (S0, B1, S1, C1 tip, E2 bottom edge) slightly boosted in draw order
    main_mask = ~mask_bg
    idx_main = np.where(main_mask)[0]
    rng.shuffle(idx_main)

    # Slight z-ordering tweak: put S0 on top near the apex while mixing trunk clusters randomly
    # Map labels to RGBA array for a single crisp vectorized scatter pass
    color_arr = np.array([matplotlib.colors.to_rgba(colors[l], alpha=0.96) for l in labs[idx_main]])
    size_arr = np.full(len(idx_main), 5.8)
    # Tiny bump for sparse dark cap S0 so it reads crisply
    s0_local = labs[idx_main] == "S0"
    size_arr[s0_local] = 6.6

    ax.scatter(
        x[idx_main],
        y[idx_main],
        c=color_arr,
        s=size_arr,
        marker="o",
        edgecolors="none",
        linewidths=0,
        zorder=2,
    )

    # Crisp re-draw of outer clean edges of S0 cap and a few MkP boundary points
    s0_idx = np.where(labs == "S0")[0]
    if len(s0_idx) > 0:
        sub = s0_idx[::2]
        ax.scatter(
            x[sub], y[sub], c=colors["S0"], s=6.2, marker="o",
            edgecolors="none", linewidths=0, zorder=3,
        )

    # Subtle cluster label callouts with matching colored leader lines
    # Format: (text, color_key, xy_target, xy_line_start, xy_text, ha, va)
    callouts = [
        ("簇 S1", "S1", (-1.15, 7.05), (-2.05, 7.92), (-2.15, 8.08), "right", "center"),
        ("簇 S0", "S0", (0.05, 7.15), (0.98, 7.92), (1.12, 8.05), "left", "center"),
        ("簇 B1", "B1", (5.55, 6.05), (6.45, 7.22), (6.58, 7.42), "left", "center"),
        ("簇 B2", "B2", (4.55, 4.45), (7.10, 3.88), (7.30, 3.85), "left", "center"),
        ("簇 C1", "C1", (9.25, 0.25), (10.12, 1.18), (10.25, 1.35), "left", "center"),
        ("簇 M3$^{+}$", "M3p", (1.65, 2.35), (3.12, -0.58), (3.25, -0.75), "center", "top"),
        ("簇 E1", "E1", (-1.15, -5.55), (0.62, -5.55), (0.82, -5.55), "left", "center"),
        ("簇 E2", "E2", (-2.05, -9.65), (-3.02, -10.35), (-3.18, -10.55), "right", "center"),
        ("簇 D1", "D1", (-4.75, -4.65), (-6.50, -6.08), (-6.68, -6.28), "right", "center"),
        ("簇 A1", "A1", (-4.95, 2.75), (-6.22, 1.62), (-6.42, 1.45), "right", "center"),
        ("簇 M4", "M4", (-4.15, 4.55), (-5.80, 5.08), (-6.02, 5.15), "right", "center"),
        ("簇 M3$^{-}$", "M3m", (-1.65, 4.75), (-5.22, 6.98), (-5.42, 7.12), "right", "center"),
    ]
    for txt, ck, xy, xyl, xyt, ha, va in callouts:
        col = colors[ck]
        # Darken bright gold slightly for legibility on white background when using original palette
        text_col = "#E5B800" if (ck == "M4" and col.upper() == "#FFD700") else col
        ax.plot(
            [xyl[0], xy[0]],
            [xyl[1], xy[1]],
            color=text_col,
            lw=1.7,
            solid_capstyle="round",
            zorder=5,
        )
        ax.text(
            xyt[0],
            xyt[1],
            txt,
            color=text_col,
            fontsize=11.5,
            fontweight="bold",
            ha=ha,
            va=va,
            zorder=6,
        )

    # Black direction arrows & generic branch labels (placed cleanly in outer whitespace)
    branches = [
        # (label, arrow_start, arrow_end, text_xy, ha, va)
        ("分支 A", (-5.75, 3.35), (-6.95, 4.00), (-8.45, 4.35), "center", "center"),
        ("分支 B", (6.40, 6.15), (7.60, 6.55), (9.15, 6.50), "center", "center"),
        ("分支 C", (10.60, -5.35), (11.05, -6.55), (10.65, -7.15), "center", "top"),
        ("分支 D", (-6.05, -4.55), (-7.15, -4.55), (-9.00, -4.55), "center", "center"),
        ("分支 E", (0.28, -10.15), (0.68, -11.20), (1.35, -10.65), "left", "center"),
    ]
    for btxt, a0, a1, txy, ha, va in branches:
        ax.annotate(
            "",
            xy=a1,
            xytext=a0,
            arrowprops=dict(
                arrowstyle="-|>",
                color="#111111",
                lw=2.5,
                mutation_scale=15,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=7,
        )
        ax.text(
            txy[0],
            txy[1],
            btxt,
            color="#111111",
            fontsize=11.5,
            fontweight="normal",
            ha=ha,
            va=va,
            zorder=7,
        )

    # Bottom-left legend swatch + sample count
    swatch_x, swatch_y = -11.35, -9.15
    rect = Rectangle(
        (swatch_x, swatch_y),
        0.72,
        0.58,
        facecolor=colors["bg"],
        edgecolor="none",
        zorder=6,
    )
    ax.add_patch(rect)
    ax.text(
        swatch_x + 1.0,
        swatch_y + 0.28,
        "背景未归类簇",
        color="#111111",
        fontsize=11.5,
        ha="left",
        va="center",
        zorder=6,
    )
    ax.text(
        -12.25,
        -10.75,
        "30,074 个样本",
        color="#111111",
        fontsize=11.2,
        ha="left",
        va="center",
        zorder=6,
    )

    # Axis limits, ticks, spines, and labels
    ax.set_xlim(-12.67, 12.48)
    ax.set_ylim(-11.35, 8.73)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_yticks([5, 0, -5, -10])
    ax.set_xticklabels(["-10", "-5", "0", "5", "10"], fontsize=11.5, color="#111111")
    ax.set_yticklabels(["5", "0", "-5", "-10"], fontsize=11.5, color="#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=1.6, pad=5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.6)
    ax.spines["bottom"].set_linewidth(1.6)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel("UMAP 1", fontsize=12.5, color="#111111", labelpad=6)
    ax.set_ylabel("UMAP 2", fontsize=12.5, color="#111111", labelpad=6)
    ax.set_title(
        "精细分类标注：二级细分流形 — 基准集",
        fontsize=14.8,
        color="#111111",
        pad=14,
        fontweight="normal",
    )

    # Panel identifier 'F' in upper-left margin
    fig.text(0.036, 0.945, "F", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
