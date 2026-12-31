# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.lines import Line2D
import numpy as np
from scipy.spatial import Voronoi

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
# Color & theme handling
# ---------------------------------------------------------------------------
DEFAULT_GROUP_COLORS = [
    "#EEAC5B",  # 控制组
    "#DF868B",  # 基准组
    "#4AA258",  # 前向组
    "#C5CC83",  # 边界组
    "#D96BE3",  # 触发组
    "#6F9AC7",  # 执行组
    "#8F51A4",  # 感知组
]
GROUP_NAMES = ["控制组", "基准组", "前向组", "边界组", "触发组", "执行组", "感知组"]


def _resolve_colors_and_cmaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor_discrete = bool(pal_env or custom_env)
    if recolor_discrete:
        pal = list(get_palette("auto"))
        while len(pal) < 7:
            pal = pal + pal
        group_colors = pal[:7]
    else:
        group_colors = list(DEFAULT_GROUP_COLORS)

    if cmap_env:
        cmap_t = plt.get_cmap(cmap_env)
        cmap_g1 = plt.get_cmap(cmap_env)
        cmap_g2 = plt.get_cmap(cmap_env)
    elif recolor_discrete:
        # Derive diverging colormaps from the active discrete palette so theme recolor is clearly visible
        cmap_t = LinearSegmentedColormap.from_list(
            "t_recolor", [group_colors[5], "#F7F5F2", group_colors[1]], N=256
        )
        cmap_g1 = LinearSegmentedColormap.from_list(
            "g1_recolor", [group_colors[6], "#F7F5F2", group_colors[0]], N=256
        )
        cmap_g2 = LinearSegmentedColormap.from_list(
            "g2_recolor", [group_colors[4], "#F7F5F2", group_colors[2]], N=256
        )
    else:
        cmap_t = LinearSegmentedColormap.from_list(
            "t_orig", ["#4D4886", "#8783B5", "#F8F7F6", "#BF7F78", "#8A322E"], N=256
        )
        cmap_g1 = LinearSegmentedColormap.from_list(
            "g1_orig", ["#597084", "#9AA8B1", "#F8F7F5", "#E8BC98", "#D9854E"], N=256
        )
        cmap_g2 = LinearSegmentedColormap.from_list(
            "g2_orig", ["#9A6D90", "#C8ABC2", "#F8F7F5", "#B0BC87", "#6B8432"], N=256
        )

    return group_colors, cmap_t, cmap_g1, cmap_g2


# ---------------------------------------------------------------------------
# Pure-code geometric manifold Voronoi tessellation (abstract topological views)
# ---------------------------------------------------------------------------
def _point_in_poly(pts: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Vectorized ray-casting point-in-polygon check."""
    x, y = pts[:, 0], pts[:, 1]
    n = len(poly)
    inside = np.zeros(len(pts), dtype=bool)
    x1, y1 = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    for i in range(n):
        cond = (y1[i] > y) != (y2[i] > y)
        denom = (y2[i] - y1[i]) if abs(y2[i] - y1[i]) > 1e-12 else 1e-12
        x_int = (x2[i] - x1[i]) * (y - y1[i]) / denom + x1[i]
        inside ^= cond & (x < x_int)
    return inside


def _clip_poly_to_convex_or_bbox(subject: np.ndarray, xmin, xmax, ymin, ymax) -> np.ndarray:
    """Fast clipping against an axis-aligned bounding box."""
    def _clip_edge(poly, inside_fn, intersect_fn):
        if len(poly) == 0:
            return poly
        out = []
        s = poly[-1]
        s_in = inside_fn(s)
        for e in poly:
            e_in = inside_fn(e)
            if e_in:
                if not s_in:
                    out.append(intersect_fn(s, e))
                out.append(e)
            elif s_in:
                out.append(intersect_fn(s, e))
            s, s_in = e, e_in
        return np.array(out) if out else np.empty((0, 2))

    p = subject
    p = _clip_edge(p, lambda q: q[0] >= xmin, lambda a, b: np.array([xmin, a[1] + (b[1] - a[1]) * (xmin - a[0]) / (b[0] - a[0] + 1e-12)]))
    p = _clip_edge(p, lambda q: q[0] <= xmax, lambda a, b: np.array([xmax, a[1] + (b[1] - a[1]) * (xmax - a[0]) / (b[0] - a[0] + 1e-12)]))
    p = _clip_edge(p, lambda q: q[1] >= ymin, lambda a, b: np.array([a[0] + (b[0] - a[0]) * (ymin - a[1]) / (b[1] - a[1] + 1e-12), ymin]))
    p = _clip_edge(p, lambda q: q[1] <= ymax, lambda a, b: np.array([a[0] + (b[0] - a[0]) * (ymax - a[1]) / (b[1] - a[1] + 1e-12), ymax]))
    return p


def _clip_to_polygon_convex_approx(cell: np.ndarray, boundary: np.ndarray, center: np.ndarray) -> np.ndarray:
    """Clip a Voronoi cell cleanly into the radial silhouette boundary."""
    if len(cell) < 3:
        return cell
    # Clip against bounding box first, then clamp vertices outside the silhouette onto the boundary ray
    bmin, bmax = boundary.min(axis=0), boundary.max(axis=0)
    cell = _clip_poly_to_convex_or_bbox(cell, bmin[0], bmax[0], bmin[1], bmax[1])
    if len(cell) < 3:
        return cell
    inside = _point_in_poly(cell, boundary)
    if inside.all():
        return cell
    # Project outside vertices radially to nearest boundary point along ray from local centroid
    c = boundary.mean(axis=0)
    b_ang = np.arctan2(boundary[:, 1] - c[1], boundary[:, 0] - c[0])
    b_rad = np.hypot(boundary[:, 0] - c[0], boundary[:, 1] - c[1])
    order = np.argsort(b_ang)
    b_ang = b_ang[order]
    b_rad = b_rad[order]
    b_ang_ext = np.concatenate([b_ang - 2 * np.pi, b_ang, b_ang + 2 * np.pi])
    b_rad_ext = np.concatenate([b_rad, b_rad, b_rad])

    out = cell.copy()
    for i in range(len(out)):
        if not inside[i]:
            ang = np.arctan2(out[i, 1] - c[1], out[i, 0] - c[0])
            r_max = float(np.interp(ang, b_ang_ext, b_rad_ext))
            r_cur = np.hypot(out[i, 0] - c[0], out[i, 1] - c[1])
            if r_cur > r_max and r_cur > 1e-8:
                scale = r_max / r_cur
                out[i] = c + (out[i] - c) * scale
    return out


def _make_outer_silhouette(mirror: bool = False) -> np.ndarray:
    """Organic convex folded-shell silhouette (domain-neutral abstract topology)."""
    t = np.linspace(0, 2 * np.pi, 140, endpoint=False)
    rx = 0.94 + 0.08 * np.cos(t) - 0.06 * np.sin(2 * t)
    ry = 0.68 + 0.05 * np.sin(t) - 0.08 * np.sin(t) ** 3 + 0.03 * np.cos(3 * t)
    x = rx * np.cos(t)
    y = ry * np.sin(t)
    # Slight lower arch concavity on left-bottom (like a tilted kidney-oval manifold)
    notch = np.exp(-((t - 4.25) / 0.42) ** 2) * 0.24
    y += notch * (0.65)
    # Subtle lower-right taper
    taper = np.exp(-((t - 5.2) / 0.7) ** 2) * 0.14
    y += taper * 0.35
    x *= 1.0 - 0.10 * np.exp(-((t - 5.3) / 0.6) ** 2)
    # Slight dorsal ridge rounding
    y += 0.045 * np.exp(-((t - 1.6) / 0.7) ** 2)
    if mirror:
        x = -x
    return np.column_stack([x, y])


def _make_inner_silhouette(mirror: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Arch-shaped cross-sectional manifold silhouette with a smooth recessed core cavity."""
    t = np.linspace(0, 2 * np.pi, 140, endpoint=False)
    rx = 1.02 + 0.04 * np.cos(t)
    ry = 0.66 - 0.04 * np.cos(2 * t)
    x = rx * np.cos(t)
    y = ry * np.sin(t)
    # Flatten bottom slightly and carve a subtle curved lower stem-lobe
    bottom = y < -0.10
    y[bottom] = -0.10 + (y[bottom] + 0.10) * 0.56
    # Subtle lower-right curved tail lobe (keeps exact visual balance of lower-row views)
    tail_ang = 5.05
    tail_w = np.exp(-((t - tail_ang) / 0.38) ** 2)
    y -= 0.16 * tail_w
    x -= 0.06 * tail_w
    # Inner recessed core (dark gray ellipse slightly tilted)
    ct = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    cx = 0.44 * np.cos(ct) + 0.05
    cy = 0.24 * np.sin(ct) - 0.12
    # Slight arch tilt
    cy += 0.06 * np.cos(ct)
    if mirror:
        x = -x
        cx = -cx
    return np.column_stack([x, y]), np.column_stack([cx, cy])


def _build_voronoi_template(boundary: np.ndarray, seed: int, n_target: int = 125):
    """Precompute clipped Voronoi polygons + cell centroids inside a boundary."""
    rng = np.random.default_rng(seed)
    bmin, bmax = boundary.min(axis=0), boundary.max(axis=0)
    # Quasi-regular jittered hex grid inside boundary for realistic parcellation density
    nx = int(np.sqrt(n_target * 2.1 * (bmax[0] - bmin[0]) / max(bmax[1] - bmin[1], 1e-3)))
    ny = int(np.sqrt(n_target * 2.1 * (bmax[1] - bmin[1]) / max(bmax[0] - bmin[0], 1e-3)))
    xs = np.linspace(bmin[0] - 0.05, bmax[0] + 0.05, max(nx, 8))
    ys = np.linspace(bmin[1] - 0.05, bmax[1] + 0.05, max(ny, 6))
    dx = (xs[1] - xs[0])
    dy = (ys[1] - ys[0])
    sites = []
    for j, yy in enumerate(ys):
        off = 0.5 * dx if (j % 2 == 1) else 0.0
        for xx in xs:
            px = xx + off + rng.uniform(-0.34 * dx, 0.34 * dx)
            py = yy + rng.uniform(-0.34 * dy, 0.34 * dy)
            sites.append([px, py])
    sites = np.array(sites)
    mask = _point_in_poly(sites, boundary)
    inner_sites = sites[mask]
    # Add outer ring of ghost points so Voronoi cells near the boundary remain bounded
    gt = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    cx, cy = boundary.mean(axis=0)
    ghosts = np.column_stack([cx + 2.8 * np.cos(gt), cy + 2.2 * np.sin(gt)])
    all_sites = np.vstack([inner_sites, ghosts])
    vor = Voronoi(all_sites)

    polys = []
    centroids = []
    for idx in range(len(inner_sites)):
        reg_idx = vor.point_region[idx]
        region = vor.regions[reg_idx]
        if not region or -1 in region:
            continue
        cell = vor.vertices[region]
        clipped = _clip_to_polygon_convex_approx(cell, boundary, inner_sites[idx])
        if len(clipped) >= 3:
            polys.append(clipped)
            centroids.append(clipped.mean(axis=0))
    return polys, np.array(centroids)


def _eval_manifold_field(centroids: np.ndarray, mode: str, view_idx: int, rng_seed: int) -> np.ndarray:
    """Evaluate smooth, structured spatial field across each view's Voronoi centroids."""
    x = centroids[:, 0]
    y = centroids[:, 1]
    rng = np.random.default_rng(rng_seed)
    xm = -x if (view_idx % 2 == 1) else x  # mirrored left/right views share spatial field

    if mode == "sa_g1":
        # Slate-blue/gray central & dorsal bands, warm terracotta upper-front & lower-back lobes
        val = (
            0.55 * np.sin(2.4 * xm + 0.6) * np.cos(1.8 * y)
            + 0.45 * np.tanh(2.2 * xm - 0.1)
            - 0.65 * np.exp(-((xm + 0.12) ** 2 / 0.12 + (y - 0.18) ** 2 / 0.16))
            + 0.50 * np.exp(-((xm - 0.62) ** 2 / 0.18 + (y - 0.25) ** 2 / 0.22))
            + 0.45 * np.exp(-((xm + 0.55) ** 2 / 0.14 + (y + 0.25) ** 2 / 0.16))
        )
        if view_idx >= 2:
            val = (
                -0.62 * np.exp(-((xm - 0.02) ** 2 / 0.20 + (y - 0.34) ** 2 / 0.12))
                + 0.55 * np.exp(-((xm + 0.62) ** 2 / 0.22 + (y - 0.05) ** 2 / 0.22))
                + 0.48 * np.exp(-((xm - 0.58) ** 2 / 0.20 + (y + 0.05) ** 2 / 0.20))
                + 0.15 * xm
            )
    elif mode == "re_g2":
        # Olive-green upper half, muted plum-mauve lower half
        val = (
            0.85 * np.tanh(2.6 * y - 0.05)
            + 0.28 * np.sin(3.2 * xm)
            - 0.30 * np.exp(-((xm + 0.35) ** 2 / 0.14 + (y + 0.20) ** 2 / 0.12))
        )
        if view_idx >= 2:
            val = (
                0.55 * np.exp(-((xm + 0.15) ** 2 / 0.16 + (y - 0.38) ** 2 / 0.14))
                - 0.48 * np.exp(-((xm - 0.52) ** 2 / 0.25 + (y + 0.08) ** 2 / 0.24))
                - 0.35 * np.exp(-((xm + 0.62) ** 2 / 0.20 + (y + 0.15) ** 2 / 0.18))
                + 0.25 * y
            )
    elif mode == "a_age":
        val = (
            0.40 * np.exp(-((xm - 0.45) ** 2 / 0.20 + (y - 0.18) ** 2 / 0.20))
            - 0.44 * np.exp(-((xm + 0.40) ** 2 / 0.20 + (y + 0.12) ** 2 / 0.18))
            + 0.26 * np.sin(2.9 * xm + 1.4 * y)
            - 0.06
        )
        if view_idx >= 2:
            val = (
                0.38 * np.exp(-((xm + 0.28) ** 2 / 0.28 + (y - 0.26) ** 2 / 0.20))
                - 0.30 * np.exp(-((xm - 0.38) ** 2 / 0.25 + (y + 0.05) ** 2 / 0.18))
                - 0.12 * xm
            )
    elif mode == "a_path":
        val = (
            0.66 * np.exp(-((xm - 0.55) ** 2 / 0.22 + (y + 0.05) ** 2 / 0.24))
            + 0.46 * np.exp(-((xm + 0.58) ** 2 / 0.20 + (y + 0.18) ** 2 / 0.18))
            - 0.56 * np.exp(-((xm + 0.05) ** 2 / 0.16 + (y - 0.12) ** 2 / 0.22))
            + 0.16 * np.cos(3.4 * xm)
        )
        if view_idx >= 2:
            val = (
                0.48 * np.exp(-((xm + 0.30) ** 2 / 0.24 + (y - 0.20) ** 2 / 0.22))
                - 0.48 * np.exp(-((xm - 0.35) ** 2 / 0.22 + (y + 0.12) ** 2 / 0.20))
                + 0.26 * np.exp(-((xm - 0.58) ** 2 / 0.16 + (y - 0.26) ** 2 / 0.14))
            )
    elif mode == "b_age":
        val = (
            -0.46 * np.exp(-((xm + 0.22) ** 2 / 0.26 + (y + 0.08) ** 2 / 0.24))
            + 0.34 * np.exp(-((xm - 0.50) ** 2 / 0.22 + (y - 0.24) ** 2 / 0.20))
            + 0.22 * np.sin(2.7 * xm - 1.2 * y)
            - 0.08
        )
        if view_idx >= 2:
            val = (
                0.32 * np.exp(-((xm + 0.38) ** 2 / 0.26 + (y - 0.28) ** 2 / 0.20))
                - 0.38 * np.exp(-((xm - 0.20) ** 2 / 0.28 + (y + 0.05) ** 2 / 0.20))
                - 0.12
            )
    else:  # b_path (mostly negative soft indigo-purple with pale/warm patches)
        val = (
            -0.62 * np.exp(-((xm - 0.15) ** 2 / 0.38 + (y - 0.08) ** 2 / 0.34))
            - 0.36 * np.exp(-((xm + 0.48) ** 2 / 0.22 + (y + 0.10) ** 2 / 0.22))
            + 0.34 * np.exp(-((xm - 0.62) ** 2 / 0.16 + (y + 0.18) ** 2 / 0.14))
            - 0.10
        )
        if view_idx >= 2:
            val = (
                -0.50 * np.exp(-((xm + 0.10) ** 2 / 0.36 + (y + 0.04) ** 2 / 0.28))
                + 0.24 * np.exp(-((xm + 0.55) ** 2 / 0.18 + (y - 0.28) ** 2 / 0.16))
                - 0.10
            )

    val += rng.normal(0.0, 0.14, size=len(val))
    return np.clip(val, -1.0, 1.0)


def _draw_2x2_manifold_grid(fig, rect, templates, mode: str, cmap, seed_base: int, title: str = ""):
    """Draw a 2x2 grid of Voronoi-parcellated abstract topological surface views."""
    left, bottom, width, height = rect
    ax = fig.add_axes([left, bottom, width, height])
    ax.set_xlim(-2.35, 2.35)
    ax.set_ylim(-1.58, 1.55)
    ax.set_aspect("equal")
    ax.axis("off")

    offsets = [
        (-1.16, 0.74),   # top-left (outer L)
        (1.16, 0.74),    # top-right (outer R)
        (-1.16, -0.78),  # bottom-left (inner L)
        (1.16, -0.78),   # bottom-right (inner R)
    ]

    norm = Normalize(vmin=-1.0, vmax=1.0)
    for i, (ox, oy) in enumerate(offsets):
        boundary, core, polys, centroids = templates[i]
        vals = _eval_manifold_field(centroids, mode, i, seed_base + i * 31)
        fcolors = cmap(norm(vals))
        # Subtle lower-edge shading for gentle 3D volume cue
        ys_n = np.clip((centroids[:, 1] - centroids[:, 1].min()) / (np.ptp(centroids[:, 1]) + 1e-6), 0.0, 1.0)
        shade = 0.90 + 0.10 * ys_n
        fcolors[:, :3] = np.clip(fcolors[:, :3] * shade[:, None], 0.0, 1.0)

        shifted_polys = [p + np.array([ox, oy]) for p in polys]
        pc = PatchCollection(
            [MplPolygon(sp, closed=True) for sp in shifted_polys],
            facecolors=fcolors,
            edgecolors="#2E2E2E",
            linewidths=0.30,
            zorder=2,
        )
        ax.add_collection(pc)

        # Crisp silhouette outer contour
        b_sh = boundary + np.array([ox, oy])
        ax.plot(np.append(b_sh[:, 0], b_sh[0, 0]), np.append(b_sh[:, 1], b_sh[0, 1]),
                color="#262626", lw=0.72, zorder=4)

        # Subtle internal structural crease lines for top outer shells
        if i < 2:
            sgn = -1.0 if i == 1 else 1.0
            cx1 = ox + sgn * np.array([-0.55, -0.18, 0.18, 0.56])
            cy1 = oy + np.array([0.08, -0.06, 0.04, 0.22])
            ax.plot(cx1, cy1, color="#252525", lw=0.65, alpha=0.55, solid_capstyle="round", zorder=3)
            cx2 = ox + sgn * np.array([0.16, 0.02, -0.08])
            cy2 = oy + np.array([0.05, 0.26, 0.52])
            ax.plot(cx2, cy2, color="#252525", lw=0.55, alpha=0.45, solid_capstyle="round", zorder=3)
        else:
            # Dark gray recessed inner core cavity for bottom inner views
            c_sh = core + np.array([ox, oy])
            ax.add_patch(MplPolygon(c_sh, closed=True, facecolor="#6C6E70",
                                    edgecolor="#2E2E2E", linewidth=0.55, zorder=5))

    if title:
        ax.text(0.5, 1.03, title, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=11.0, color="#1A1A1A", fontweight="normal")
    return ax


# ---------------------------------------------------------------------------
# Correlated multi-cluster synthetic data generator (exact sample Pearson r)
# ---------------------------------------------------------------------------
def _force_exact_corr(x: np.ndarray, y: np.ndarray, target_r: float) -> np.ndarray:
    """Adjust x minimally along orthogonal component to hit exact Pearson correlation target_r."""
    xm = x - x.mean()
    ym = y - y.mean()
    std_x = xm.std()
    std_y = ym.std()
    # Orthogonalize xm against ym
    proj = np.dot(xm, ym) / (np.dot(ym, ym) + 1e-12)
    x_orth = xm - proj * ym
    x_orth_n = x_orth / (x_orth.std() + 1e-12)
    y_n = ym / (std_y + 1e-12)
    new_x_n = target_r * y_n + np.sqrt(max(1.0 - target_r ** 2, 1e-6)) * x_orth_n
    return new_x_n * std_x + x.mean()


def _generate_cohort_data(cohort: str, seed: int):
    """Generate 1000 unit nodes across 7 groups with realistic cluster structure & exact target r."""
    rng = np.random.default_rng(seed)
    # Counts sum to 1000
    counts = np.array([150, 225, 120, 65, 125, 165, 150])
    groups = np.repeat(np.arange(7), counts)

    # Group centers in (G1, G2) gradient space (matching original cluster topography)
    if cohort == "A":
        g1_mu = np.array([18.0, 22.0, -5.0, 12.0, -2.0, -18.0, -15.0])
        g1_sd = np.array([12.0, 11.5, 9.0, 10.5, 9.5, 7.0, 8.5])
        g2_mu = np.array([9.0, -8.0, 14.0, 1.0, -2.0, -12.0, -1.0])
        g2_sd = np.array([9.0, 8.5, 7.5, 7.5, 7.0, 7.0, 7.0])
        # Target t-value centers for (阶段因子, 偏移因子)
        t1_mu = np.array([2.2, 0.2, 3.6, 0.8, 0.2, -2.4, -1.8])
        t1_sd = np.array([2.1, 2.0, 1.7, 2.3, 2.0, 1.8, 2.1])
        t2_mu = np.array([2.3, 2.6, -1.8, 1.0, -2.2, -2.8, -3.0])
        t2_sd = np.array([1.7, 1.6, 1.4, 1.8, 1.4, 1.1, 1.2])
        # Target exact correlations matching the reference figure
        r_t1_g1, r_t2_g1, r_t1_g2, r_t2_g2 = 0.22, 0.74, 0.75, 0.24
    else:
        g1_mu = np.array([13.0, 16.0, -12.0, 9.0, -6.0, -15.0, -13.0])
        g1_sd = np.array([9.5, 9.0, 7.5, 8.5, 7.5, 6.5, 7.5])
        g2_mu = np.array([8.0, -7.0, 9.0, 0.5, -2.5, -9.0, -1.5])
        g2_sd = np.array([7.5, 7.5, 6.5, 6.5, 6.5, 6.5, 6.0])
        t1_mu = np.array([0.4, -0.5, -0.1, -0.3, -0.6, -1.3, -0.9])
        t1_sd = np.array([1.0, 0.9, 0.8, 1.0, 0.9, 0.8, 0.9])
        t2_mu = np.array([-0.1, -0.2, -1.4, -0.6, -1.3, -2.0, -1.2])
        t2_sd = np.array([0.75, 0.75, 0.70, 0.80, 0.70, 0.65, 0.65])
        r_t1_g1, r_t2_g1, r_t1_g2, r_t2_g2 = 0.09, 0.54, 0.68, 0.31

    g1 = rng.normal(g1_mu[groups], g1_sd[groups])
    g2 = rng.normal(g2_mu[groups], g2_sd[groups])
    t1_g1 = _force_exact_corr(rng.normal(t1_mu[groups], t1_sd[groups]), g1, r_t1_g1)
    t2_g1 = _force_exact_corr(rng.normal(t2_mu[groups], t2_sd[groups]), g1, r_t2_g1)
    t1_g2 = _force_exact_corr(rng.normal(t1_mu[groups], t1_sd[groups]), g2, r_t1_g2)
    t2_g2 = _force_exact_corr(rng.normal(t2_mu[groups], t2_sd[groups]), g2, r_t2_g2)

    return groups, g1, g2, t1_g1, t2_g1, t1_g2, t2_g2


def _draw_scatter_cell(
    fig,
    rect,
    x,
    y,
    groups,
    group_colors,
    xlim,
    ylim,
    title_str,
    left_cbar=None,
    bottom_cbar=None,
):
    """Draw a single clean framed scatter subplot with OLS line and optional adjacent colorbars."""
    left, bottom, width, height = rect
    ax = fig.add_axes([left, bottom, width, height])

    # Random plotting order so colors interleave cleanly without layering bias
    rng = np.random.default_rng(1234 + int(abs(x.mean() * 100)))
    perm = rng.permutation(len(x))
    colors = np.array(group_colors)[groups[perm]]
    ax.scatter(
        x[perm],
        y[perm],
        c=colors,
        s=11.5,
        alpha=0.28,
        edgecolors="none",
        linewidths=0,
        rasterized=True,
        zorder=2,
    )

    # True OLS regression line of plotted data
    slope, intercept = np.polyfit(x, y, 1)
    x_lo = np.percentile(x, 0.3)
    x_hi = np.percentile(x, 99.7)
    x_line = np.linspace(max(x_lo, xlim[0] + 0.03 * (xlim[1] - xlim[0])),
                         min(x_hi, xlim[1] - 0.03 * (xlim[1] - xlim[0])), 50)
    ax.plot(x_line, slope * x_line + intercept, color="#262626", lw=2.3, solid_capstyle="round", zorder=4)

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#2F2F2F")
        sp.set_linewidth(0.85)

    ax.set_title(title_str, fontsize=9.8, color="#1A1A1A", pad=6.5, fontweight="normal")

    # Left vertical gradient bar (with y-ticks directly on its left!)
    if left_cbar is not None:
        cmap_v, yticks, vcenter_zero = left_cbar
        c_w = 0.0072
        c_gap = 0.0038
        cax = fig.add_axes([left - c_gap - c_w, bottom, c_w, height])
        if vcenter_zero:
            vmax = max(abs(ylim[0]), abs(ylim[1]))
            vals = np.linspace(-vmax, vmax, 256).reshape(-1, 1)
            cax.imshow(
                vals, aspect="auto", cmap=cmap_v, origin="lower",
                extent=[0, 1, ylim[0], ylim[1]], vmin=-vmax, vmax=vmax,
            )
            cax.set_ylim(ylim)
        else:
            vals = np.linspace(ylim[0], ylim[1], 256).reshape(-1, 1)
            cax.imshow(vals, aspect="auto", cmap=cmap_v, origin="lower", extent=[0, 1, ylim[0], ylim[1]])
        cax.set_xticks([])
        cax.set_yticks(yticks)
        cax.set_yticklabels([f"{t:g}" for t in yticks], fontsize=8.8, color="#222222")
        cax.tick_params(axis="y", which="both", length=2.2, width=0.65, pad=3.2, color="#333333")
        for sp in cax.spines.values():
            sp.set_visible(True)
            sp.set_color("#333333")
            sp.set_linewidth(0.6)

    # Bottom horizontal gradient bar (with x-ticks directly below it!)
    if bottom_cbar is not None:
        cmap_h, xticks = bottom_cbar
        c_h = 0.0125
        c_gap = 0.0085
        cax = fig.add_axes([left, bottom - c_gap - c_h, width, c_h])
        xmax_abs = max(abs(xlim[0]), abs(xlim[1]))
        vals = np.linspace(xlim[0], xlim[1], 256).reshape(1, -1)
        cax.imshow(
            vals, aspect="auto", cmap=cmap_h, origin="lower",
            extent=[xlim[0], xlim[1], 0, 1], vmin=-xmax_abs, vmax=xmax_abs,
        )
        cax.set_yticks([])
        cax.set_xticks(xticks)
        cax.set_xticklabels([f"{t:g}" for t in xticks], fontsize=8.8, color="#222222")
        cax.tick_params(axis="x", which="both", length=2.2, width=0.65, pad=3.2, color="#333333")
        for sp in cax.spines.values():
            sp.set_visible(True)
            sp.set_color("#333333")
            sp.set_linewidth(0.6)

    return ax


def build_figure(out_png: Path):
    group_colors, cmap_t, cmap_g1, cmap_g2 = _resolve_colors_and_cmaps()

    # Exact aspect ratio match to reference (2168x1098, AR = 1.9745)
    fig = plt.figure(figsize=(13.8, 6.99), facecolor="#FFFFFF")

    # Invisible corner anchors to prevent bbox_inches="tight" from skewing AR
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FEFEFE", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FEFEFE", alpha=0.01)

    # Precompute the 4 Voronoi manifold view templates (reused identically across all 8 mini-maps)
    b_ol = _make_outer_silhouette(mirror=False)
    b_or = _make_outer_silhouette(mirror=True)
    b_il, c_il = _make_inner_silhouette(mirror=False)
    b_ir, c_ir = _make_inner_silhouette(mirror=True)
    templates = [
        (b_ol, None, *_build_voronoi_template(b_ol, seed=101, n_target=120)),
        (b_or, None, *_build_voronoi_template(b_or, seed=202, n_target=120)),
        (b_il, c_il, *_build_voronoi_template(b_il, seed=303, n_target=115)),
        (b_ir, c_ir, *_build_voronoi_template(b_ir, seed=404, n_target=115)),
    ]

    cohorts = [
        {
            "key": "A",
            "x_shift": 0.000,
            "panel_letter": "a",
            "title": "队列 A",
            "n_label": "973",
            "seed": 42,
            "mode_t1": "a_age",
            "mode_t2": "a_path",
            "xlim1": (-10.8, 8.0),
            "xticks1": [-10, -5, 0, 5],
            "xlim2": (-6.0, 6.8),
            "xticks2": [-4, 0, 4],
            "ylim1": (-34, 48),
            "yticks1": [-20, 0, 20, 40],
            "ylim2": (-26, 33),
            "yticks2": [-20, -10, 0, 10, 20, 30],
            "titles": [
                r"$r = 0.22,\ P_{\mathrm{perm}} = 0.080$",
                r"$r = 0.74,\ P_{\mathrm{perm}} < 0.001$",
                r"$r = 0.75,\ P_{\mathrm{perm}} < 0.001$",
                r"$r = 0.24,\ P_{\mathrm{perm}} = 0.014$",
            ],
        },
        {
            "key": "B",
            "x_shift": 0.502,
            "panel_letter": "b",
            "title": "队列 B",
            "n_label": "129",
            "seed": 84,
            "mode_t1": "b_age",
            "mode_t2": "b_path",
            "xlim1": (-4.3, 3.1),
            "xticks1": [-4, -2, 0, 2],
            "xlim2": (-3.8, 1.5),
            "xticks2": [-3, -2, -1, 0, 1],
            "ylim1": (-33, 34),
            "yticks1": [-20, 0, 20],
            "ylim2": (-25, 25),
            "yticks2": [-20, -10, 0, 10, 20],
            "titles": [
                r"$r = 0.09,\ P_{\mathrm{perm}} = 0.336$",
                r"$r = 0.54,\ P_{\mathrm{perm}} < 0.001$",
                r"$r = 0.68,\ P_{\mathrm{perm}} < 0.001$",
                r"$r = 0.31,\ P_{\mathrm{perm}} = 0.001$",
            ],
        },
    ]

    # Shared vertical layout coordinates
    top_map_y, top_map_h = 0.692, 0.184
    row1_y, row_h = 0.418, 0.214
    row2_y = 0.146
    sc_w = 0.136
    sc_gap = 0.013

    for idx_c, cfg in enumerate(cohorts):
        dx = cfg["x_shift"]

        # Panel letter, cohort title, and model specification subtitle
        fig.text(dx + 0.008, 0.974, cfg["panel_letter"], fontsize=15.5, fontweight="bold",
                 color="#111111", va="center", ha="left")
        fig.text(dx + 0.028, 0.974,
                 f"{cfg['title']}（$N$ = {cfg['n_label']}）",
                 fontsize=12.4, color="#1A1A1A", va="center", ha="left", fontweight="normal")
        fig.text(dx + 0.028, 0.936,
                 r"特征分 $S_{\mathrm{unit}}$ ~ 阶段因子 + 偏移因子 + 分组 + 噪声",
                 fontsize=10.2, color="#262626", va="center", ha="left")

        col1_x = dx + 0.205
        col2_x = col1_x + sc_w + sc_gap
        left_map_x = dx + 0.008
        left_map_w = 0.132

        # Top 2x2 Voronoi manifold maps above scatter columns
        _draw_2x2_manifold_grid(
            fig, [col1_x + 0.002, top_map_y, sc_w - 0.004, top_map_h],
            templates, cfg["mode_t1"], cmap_t, seed_base=1100 + idx_c * 300, title="阶段因子",
        )
        _draw_2x2_manifold_grid(
            fig, [col2_x + 0.002, top_map_y, sc_w - 0.004, top_map_h],
            templates, cfg["mode_t2"], cmap_t, seed_base=1200 + idx_c * 300, title="偏移因子",
        )

        # Left 2x2 Voronoi manifold maps beside scatter rows
        _draw_2x2_manifold_grid(
            fig, [left_map_x, row1_y + 0.013, left_map_w, top_map_h],
            templates, "sa_g1", cmap_g1, seed_base=1300 + idx_c * 300, title="主轴 G1",
        )
        _draw_2x2_manifold_grid(
            fig, [left_map_x, row2_y + 0.013, left_map_w, top_map_h],
            templates, "re_g2", cmap_g2, seed_base=1400 + idx_c * 300, title="次轴 G2",
        )

        # Generate cohort data
        groups, g1, g2, t1_g1, t2_g1, t1_g2, t2_g2 = _generate_cohort_data(cfg["key"], cfg["seed"])

        # Row 1: 主轴 G1 vs (阶段因子, 偏移因子)
        _draw_scatter_cell(
            fig, [col1_x, row1_y, sc_w, row_h],
            t1_g1, g1, groups, group_colors,
            cfg["xlim1"], cfg["ylim1"], cfg["titles"][0],
            left_cbar=(cmap_g1, cfg["yticks1"], True),
        )
        _draw_scatter_cell(
            fig, [col2_x, row1_y, sc_w, row_h],
            t2_g1, g1, groups, group_colors,
            cfg["xlim2"], cfg["ylim1"], cfg["titles"][1],
        )

        # Row 2: 次轴 G2 vs (阶段因子, 偏移因子)
        _draw_scatter_cell(
            fig, [col1_x, row2_y, sc_w, row_h],
            t1_g2, g2, groups, group_colors,
            cfg["xlim1"], cfg["ylim2"], cfg["titles"][2],
            left_cbar=(cmap_g2, cfg["yticks2"], True),
            bottom_cbar=(cmap_t, cfg["xticks1"]),
        )
        _draw_scatter_cell(
            fig, [col2_x, row2_y, sc_w, row_h],
            t2_g2, g2, groups, group_colors,
            cfg["xlim2"], cfg["ylim2"], cfg["titles"][3],
            bottom_cbar=(cmap_t, cfg["xticks2"]),
        )

        # Shared Y-axis label (centered vertically across rows 1 & 2)
        fig.text(dx + 0.160, 0.5 * (row2_y + row1_y + row_h), "梯度得分",
                 fontsize=10.5, color="#1A1A1A", rotation=90, va="center", ha="center")

        # Shared X-axis label (centered horizontally across cols 1 & 2)
        fig.text(0.5 * (col1_x + col2_x + sc_w), 0.072, r"节点亲和度 $t$ 值",
                 fontsize=10.5, color="#1A1A1A", va="center", ha="center")

    # Shared bottom horizontal legend (7 discrete group markers)
    handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=7.8,
               markerfacecolor=c, markeredgecolor="none", label=lbl)
        for c, lbl in zip(group_colors, GROUP_NAMES)
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 0.008),
        ncol=7,
        frameon=False,
        fontsize=9.8,
        handletextpad=0.35,
        columnspacing=1.85,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
