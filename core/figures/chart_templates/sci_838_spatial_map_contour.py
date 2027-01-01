# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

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
# Color / theme resolution (exact original defaults + full recolor support)
# ---------------------------------------------------------------------------
_DEFAULT_CB_COLORS = [
    "#8B928A",
    "#87AA96",
    "#99C08F",
    "#C7D186",
    "#ECE2B0",
    "#FFFEE5",
    "#D6E7E2",
    "#A7D4D7",
    "#91BCD1",
    "#91A2CC",
    "#8990A1",
]
_DEFAULT_MARKER_COLOR = "#3B46BC"
_DEFAULT_LAND_COLOR = "#B3B3B3"
_DEFAULT_CONTOUR_COLOR = "#808080"


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        cmap = mcolors.LinearSegmentedColormap.from_list("ref_crit", _DEFAULT_CB_COLORS, N=256)
        return cmap, _DEFAULT_MARKER_COLOR, _DEFAULT_LAND_COLOR, _DEFAULT_CONTOUR_COLOR

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        marker_c = mcolors.to_hex(cmap(0.92))
        land_c = mcolors.to_hex(cmap(0.62))
        contour_c = mcolors.to_hex(cmap(0.18))
    else:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        cmap = mcolors.LinearSegmentedColormap.from_list("recolor_crit", pal, N=256)
        marker_c = pal[0]
        land_c = pal[2 % len(pal)]
        contour_c = pal[1 % len(pal)]
    return cmap, marker_c, land_c, contour_c


# ---------------------------------------------------------------------------
# Equidistant conic projection centered at (lon0=-12°, lat0=55.4°)
# ---------------------------------------------------------------------------
LON_MIN, LON_MAX = -18.0, -6.0
LAT_MIN, LAT_MAX = 53.12, 57.78
LON0 = -12.0
LAT0 = 55.45
CONE_N = np.sin(np.deg2rad(LAT0))
RHO0 = 1.0 / np.tan(np.deg2rad(LAT0))  # radians of arc


def project(lon, lat):
    lon_a = np.asarray(lon, dtype=float)
    lat_a = np.asarray(lat, dtype=float)
    theta = CONE_N * np.deg2rad(lon_a - LON0)
    rho = RHO0 - np.deg2rad(lat_a - LAT0)
    x = rho * np.sin(theta)
    y = RHO0 - rho * np.cos(theta)
    return x, y


def _frame_boundary_lonlat(n_arc=120):
    bot_lon = np.linspace(LON_MIN, LON_MAX, n_arc)
    bot_lat = np.full_like(bot_lon, LAT_MIN)
    rgt_lat = np.linspace(LAT_MIN, LAT_MAX, 40)
    rgt_lon = np.full_like(rgt_lat, LON_MAX)
    top_lon = np.linspace(LON_MAX, LON_MIN, n_arc)
    top_lat = np.full_like(top_lon, LAT_MAX)
    lft_lat = np.linspace(LAT_MAX, LAT_MIN, 40)
    lft_lon = np.full_like(lft_lat, LON_MIN)
    lons = np.concatenate([bot_lon, rgt_lon, top_lon, lft_lon])
    lats = np.concatenate([bot_lat, rgt_lat, top_lat, lft_lat])
    return lons, lats


def _frame_normal_outward(lon, lat, side, eps=1e-4):
    """Compute unit outward normal in projected (x, y) coordinates."""
    if side in ("bottom", "top"):
        x1, y1 = project(lon - eps, lat)
        x2, y2 = project(lon + eps, lat)
        tx, ty = x2 - x1, y2 - y1
        if side == "bottom":
            nx, ny = ty, -tx
        else:
            nx, ny = -ty, tx
    else:
        x1, y1 = project(lon, lat - eps)
        x2, y2 = project(lon, lat + eps)
        tx, ty = x2 - x1, y2 - y1
        if side == "right":
            nx, ny = ty, -tx
        else:
            nx, ny = -ty, tx
    norm = np.hypot(nx, ny)
    return nx / norm, ny / norm


# ---------------------------------------------------------------------------
# Fractal coastline perturbation for crisp natural coastal silhouette
# ---------------------------------------------------------------------------
def _subdivide_coast(pts, rng, n_iter=3, roughness=0.22):
    """Midpoint fractal displacement with clamped endpoints where on border."""
    arr = np.asarray(pts, dtype=float)
    for it in range(n_iter):
        new_pts = [arr[0]]
        amp = roughness * (0.56 ** it)
        for i in range(len(arr) - 1):
            p0, p1 = arr[i], arr[i + 1]
            # Keep straight map-boundary segments untouched
            if (abs(p0[0] - LON_MAX) < 0.01 and abs(p1[0] - LON_MAX) < 0.01) or (
                abs(p0[1] - LAT_MIN) < 0.01 and abs(p1[1] - LAT_MIN) < 0.01
            ) or (abs(p0[1] - LAT_MAX) < 0.01 and abs(p1[1] - LAT_MAX) < 0.01):
                new_pts.append(p1)
                continue
            mid = 0.5 * (p0 + p1)
            vec = p1 - p0
            seg_len = np.hypot(vec[0], vec[1])
            if seg_len > 0.015:
                perp = np.array([-vec[1] / seg_len, vec[0] / seg_len])
                # Scale lon slightly wider than lat for isotropic appearance
                disp = rng.normal(0.0, amp * seg_len)
                mid[0] += perp[0] * disp * 1.15
                mid[1] += perp[1] * disp * 0.85
            new_pts.append(mid)
            new_pts.append(p1)
        arr = np.array(new_pts)
    return arr


def _make_land_polygons():
    rng = np.random.default_rng(4207)
    polys = []

    # Eastern main island (clipped cleanly at lon=-6.0, lat=53.12)
    main_island = [
        (-6.00, 53.12),
        (-9.50, 53.12),
        (-9.42, 53.18),
        (-9.08, 53.20),
        (-8.98, 53.27),
        (-9.22, 53.28),
        (-9.65, 53.25),
        (-9.95, 53.36),
        (-10.18, 53.44),
        (-10.02, 53.50),
        (-10.22, 53.55),
        (-10.00, 53.60),
        (-9.82, 53.67),
        (-9.90, 53.76),
        (-9.62, 53.80),
        (-9.55, 53.88),
        (-9.82, 53.90),
        (-10.15, 53.94),
        (-10.22, 54.03),
        (-9.95, 54.04),
        (-9.90, 54.16),
        (-10.08, 54.23),
        (-9.92, 54.30),
        (-9.65, 54.29),
        (-9.42, 54.24),
        (-9.18, 54.23),
        (-9.05, 54.28),
        (-8.82, 54.28),
        (-8.55, 54.30),
        (-8.42, 54.44),
        (-8.12, 54.58),
        (-8.14, 54.65),
        (-8.42, 54.62),
        (-8.76, 54.68),
        (-8.78, 54.76),
        (-8.50, 54.82),
        (-8.42, 54.96),
        (-8.45, 55.06),
        (-8.28, 55.15),
        (-8.00, 55.20),
        (-7.82, 55.23),
        (-7.62, 55.24),
        (-7.42, 55.20),
        (-7.32, 55.38),
        (-7.08, 55.30),
        (-6.90, 55.20),
        (-6.52, 55.24),
        (-6.12, 55.20),
        (-6.00, 55.12),
        (-6.00, 53.12),
    ]
    polys.append(_subdivide_coast(main_island, rng, n_iter=3, roughness=0.22))

    # Northeastern mainland fringe (Mull / Argyll / Highlands edge)
    ne_coast = [
        (-6.00, 55.35),
        (-6.22, 55.45),
        (-6.20, 55.66),
        (-6.08, 55.78),
        (-6.00, 55.82),
        (-6.00, 55.35),
    ]
    polys.append(_subdivide_coast(ne_coast, rng, n_iter=2, roughness=0.20))

    # Southern archipelago pair (Islay / Jura / Mull)
    islay = [
        (-6.50, 55.68), (-6.32, 55.62), (-6.06, 55.66), (-6.05, 55.84),
        (-6.26, 55.90), (-6.46, 55.84), (-6.50, 55.68),
    ]
    polys.append(_subdivide_coast(islay, rng, n_iter=2, roughness=0.25))

    mull = [
        (-6.38, 56.30), (-6.12, 56.28), (-6.00, 56.38), (-6.00, 56.66),
        (-6.24, 56.62), (-6.42, 56.52), (-6.38, 56.30),
    ]
    polys.append(_subdivide_coast(mull, rng, n_iter=2, roughness=0.26))

    tiree = [
        (-6.98, 56.46), (-6.78, 56.44), (-6.64, 56.54), (-6.76, 56.62),
        (-6.96, 56.56), (-6.98, 56.46),
    ]
    polys.append(_subdivide_coast(tiree, rng, n_iter=2, roughness=0.22))

    # Upper inner islands (Skye / Rum / Coll)
    skye = [
        (-6.78, 57.16), (-6.42, 57.10), (-6.08, 57.18), (-6.00, 57.42),
        (-6.18, 57.58), (-6.48, 57.66), (-6.72, 57.52), (-6.78, 57.32),
        (-6.78, 57.16),
    ]
    polys.append(_subdivide_coast(skye, rng, n_iter=3, roughness=0.28))

    rum = [
        (-6.44, 56.92), (-6.24, 56.92), (-6.18, 57.03), (-6.38, 57.06),
        (-6.48, 56.99), (-6.44, 56.92),
    ]
    polys.append(_subdivide_coast(rum, rng, n_iter=2, roughness=0.25))

    # Outer Hebrides chain (Barra -> Uists -> Harris/Lewis)
    hebrides_list = [
        [(-7.58, 56.92), (-7.46, 56.90), (-7.40, 57.02), (-7.50, 57.06), (-7.58, 56.92)],
        [(-7.44, 57.10), (-7.24, 57.10), (-7.20, 57.38), (-7.36, 57.40), (-7.46, 57.24), (-7.44, 57.10)],
        [(-7.44, 57.42), (-7.16, 57.44), (-7.06, 57.56), (-7.22, 57.64), (-7.48, 57.56), (-7.44, 57.42)],
        [(-7.22, 57.66), (-6.92, 57.64), (-6.70, 57.78), (-7.28, 57.78), (-7.22, 57.66)],
    ]
    for hb in hebrides_list:
        polys.append(_subdivide_coast(hb, rng, n_iter=2, roughness=0.26))

    # Small offshore islets near the main island west coast
    islets = [
        [(-9.76, 53.14), (-9.64, 53.14), (-9.62, 53.19), (-9.74, 53.20), (-9.76, 53.14)],
        [(-10.28, 53.60), (-10.18, 53.60), (-10.16, 53.66), (-10.28, 53.65), (-10.28, 53.60)],
        [(-8.52, 54.96), (-8.40, 54.96), (-8.38, 55.02), (-8.50, 55.03), (-8.52, 54.96)],
        [(-8.28, 55.26), (-8.16, 55.26), (-8.16, 55.31), (-8.28, 55.30), (-8.28, 55.26)],
        [(-7.32, 55.43), (-7.20, 55.44), (-7.22, 55.49), (-7.34, 55.47), (-7.32, 55.43)],
        [(-6.68, 56.10), (-6.54, 56.10), (-6.52, 56.19), (-6.64, 56.21), (-6.68, 56.10)],
        [(-8.62, 57.74), (-8.52, 57.73), (-8.50, 57.78), (-8.60, 57.78), (-8.62, 57.74)],
    ]
    for isl in islets:
        polys.append(_subdivide_coast(isl, rng, n_iter=2, roughness=0.22))

    # Small coastal inlets (negative bays represented as crisp light islands? No,
    # we already drew Lough Swilly / Donegal Bay / Galway Bay / Clew Bay nicely.)
    return polys


# ---------------------------------------------------------------------------
# Realistic synthetic bathymetry field matching the trough/bank/slope geometry
# ---------------------------------------------------------------------------
def _make_bathymetry(lon_grid, lat_grid):
    # Eastern shelf break: runs nearly N-S at ~-9.4°.. -9.9° down to 55.2°N,
    # then bends sharply SW through the blue X (-11.82°W, 54.06°N) toward (-16°W, 53°N)
    lat_n = np.clip(lat_grid - 55.0, 0.0, 3.0)
    lat_s = np.clip(55.0 - lat_grid, 0.0, 3.0)
    s_curve = (
        -9.75
        - 0.25 * lat_n
        - 2.25 * (lat_s ** 1.38)
        - 0.22 * np.sin((lat_grid - 54.2) * 2.1)
    )
    # Steep narrow eastern slope (tightly bundled 500–2500 m contours!)
    dist_e = s_curve - lon_grid  # positive west of shelf break
    east_width = (
        0.34
        + 0.18 * np.exp(-((lat_grid - 56.15) / 0.85) ** 2)
        - 0.09 * np.exp(-((lat_grid - 54.06) / 0.55) ** 2)
    )
    east_slope = 0.5 * (1.0 + np.tanh(dist_e / east_width))

    # Western plateau / bank edge curving SW (-17.5, 54.2) -> NE (-13.6, 57.7)
    bank_edge = -15.45 + 1.05 * (lat_grid - 55.35) + 0.18 * np.sin((lat_grid - 54.5) * 2.4)
    dist_w = lon_grid - bank_edge  # positive east of bank edge
    west_width = 0.42 + 0.16 * np.exp(-((lat_grid - 56.2) / 0.9) ** 2)
    west_slope = 0.5 * (1.0 + np.tanh(dist_w / west_width))

    # Broad clean deep floor (~2280 m) inside the central trough, deepening sharply to >3100 m in SW
    sw_dist = (-(lon_grid + 14.3) * 0.72 + (54.05 - lat_grid) * 1.15)
    sw_drop = 0.5 * (1.0 + np.tanh(sw_dist / 0.58))
    floor = 2280.0 + 980.0 * sw_drop

    # Combine shelf + bank + clean trough floor
    depth = 150.0 + (floor - 150.0) * east_slope * west_slope

    # Keep far NW bank shallow (<900 m) with subtle broad ridges
    nw_cap = 260.0 * np.exp(-(((lon_grid + 17.2) / 1.4) ** 2 + ((lat_grid - 57.1) / 1.1) ** 2))
    depth -= nw_cap * (1.0 - 0.85 * west_slope)

    # Prominent closed seamount in upper-central trough (~11.0°W, 57.15°N)
    sm1 = 1150.0 * np.exp(-(((lon_grid + 11.00) / 0.34) ** 2 + ((lat_grid - 57.18) / 0.25) ** 2))
    # Secondary small northern ridge / knoll (~12.4°W, 57.62°N)
    sm2 = 850.0 * np.exp(-(((lon_grid + 12.28) / 0.38) ** 2 + ((lat_grid - 57.62) / 0.18) ** 2))
    # Tiny western bank peak at top-left (~17.1°W, 57.65°N)
    sm3 = 680.0 * np.exp(-(((lon_grid + 17.15) / 0.32) ** 2 + ((lat_grid - 57.64) / 0.18) ** 2))
    depth -= (sm1 + sm2 + sm3)

    # Deterministic seafloor roughness — strongest on flanks, muted inside central flat basin
    rng = np.random.default_rng(202604)
    n1 = gaussian_filter(rng.standard_normal(depth.shape), sigma=9.0)
    n2 = gaussian_filter(rng.standard_normal(depth.shape), sigma=3.8)
    n3 = gaussian_filter(rng.standard_normal(depth.shape), sigma=1.6)
    n1 /= np.std(n1) + 1e-12
    n2 /= np.std(n2) + 1e-12
    n3 /= np.std(n3) + 1e-12
    in_basin = east_slope * west_slope * (1.0 - sw_drop)
    rough_scale = 1.0 - 0.72 * np.clip((in_basin - 0.65) / 0.35, 0.0, 1.0)
    rough = (155.0 * n1 + 78.0 * n2 + 26.0 * n3) * rough_scale
    depth = np.clip(depth + rough, 40.0, 3800.0)
    return depth


# ---------------------------------------------------------------------------
# Main figure builder
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    cmap, marker_color, land_color, contour_color = _resolve_theme()

    # Exact aspect ratio matching reference image (774x714 -> AR=1.084)
    fig = plt.figure(figsize=(6.45, 5.95), dpi=240, facecolor="#FFFFFF")

    # White corner anchors so bbox_inches="tight" locks exact canvas AR
    fig.patches.extend([
        mpatches.Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure,
                           facecolor="#FFFFFF", edgecolor="none", zorder=0),
        mpatches.Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure,
                           facecolor="#FFFFFF", edgecolor="none", zorder=0),
    ])

    # Map axes (transparent, frameless; we draw the exact curved conic frame)
    ax = fig.add_axes([0.195, 0.395, 0.680, 0.535], facecolor="none")
    ax.set_axis_off()

    b_lons, b_lats = _frame_boundary_lonlat(n_arc=160)
    bx, by = project(b_lons, b_lats)
    xmin, xmax = bx.min(), bx.max()
    ymin, ymax = by.min(), by.max()
    pad_x = 0.015 * (xmax - xmin)
    pad_y = 0.02 * (ymax - ymin)
    ax.set_xlim(xmin - pad_x, xmax + pad_x)
    ax.set_ylim(ymin - pad_y, ymax + pad_y)
    ax.set_aspect("equal", adjustable="box")

    # Build clip path for the curved conic map box
    verts = np.column_stack([bx, by])
    frame_path = mpath.Path(verts, closed=True)
    clip_patch = mpatches.PathPatch(
        frame_path, transform=ax.transData, facecolor="#FFFFFF", edgecolor="none", zorder=1
    )
    ax.add_patch(clip_patch)

    # Bathymetry grid & contours clipped to curved frame
    lon_1d = np.linspace(LON_MIN - 0.15, LON_MAX + 0.15, 360)
    lat_1d = np.linspace(LAT_MIN - 0.15, LAT_MAX + 0.15, 280)
    lg, tg = np.meshgrid(lon_1d, lat_1d)
    xg, yg = project(lg, tg)
    depth = _make_bathymetry(lg, tg)

    levels = [500, 1000, 1500, 2000, 2500, 3000]
    cs = ax.contour(
        xg, yg, depth,
        levels=levels,
        colors=[contour_color],
        linewidths=0.95,
        zorder=2,
    )
    cs.set_clip_path(clip_patch)

    # Carefully placed contour labels (1,000 west & east, 2,000 east, 3,000 SW)
    # Using exact manual positions for clean crisp alignment without collisions
    def _lbl_pt(lon_t, lat_t, target_level):
        px, py = project(lon_t, lat_t)
        return (float(px), float(py))

    # Pick closest actual contour points near target coordinates for crisp inline labels
    manual_targets = [
        (1000, -15.40, 55.35),
        (1000, -9.85, 56.15),
        (2000, -10.55, 55.02),
        (3000, -16.10, 53.52),
    ]
    manual_pts = []
    for lv, lo_t, la_t in manual_targets:
        idx = levels.index(lv)
        tx, ty = project(lo_t, la_t)
        best_p = None
        best_d = 1e9
        for seg in cs.allsegs[idx]:
            if len(seg) < 5:
                continue
            d2 = (seg[:, 0] - tx) ** 2 + (seg[:, 1] - ty) ** 2
            k = int(np.argmin(d2))
            if d2[k] < best_d:
                best_d = float(d2[k])
                best_p = (float(seg[k, 0]), float(seg[k, 1]))
        if best_p is not None:
            manual_pts.append(best_p)

    clbls = ax.clabel(
        cs,
        levels=[1000, 2000, 3000],
        inline=True,
        inline_spacing=3.0,
        manual=manual_pts,
        fontsize=12.5,
        fmt=lambda v: f"{int(v):,}",
        colors="#111111",
    )
    for txt in clbls:
        txt.set_zorder(6)
        txt.set_fontweight("normal")
        txt.set_bbox(dict(facecolor="#FFFFFF", edgecolor="none", pad=0.45, alpha=0.88))

    # Landmass polygons clipped to frame
    for poly_ll in _make_land_polygons():
        px, py = project(poly_ll[:, 0], poly_ll[:, 1])
        patch = mpatches.Polygon(
            np.column_stack([px, py]),
            closed=True,
            facecolor=land_color,
            edgecolor="none",
            zorder=4,
        )
        patch.set_clip_path(clip_patch)
        ax.add_patch(patch)

    # Blue 'X' reference station marker at (11.82°W, 54.06°N)
    mx, my = project(-11.82, 54.06)
    ax.plot(
        mx, my,
        marker="x",
        markersize=14.2,
        markeredgewidth=4.3,
        color=marker_color,
        linestyle="none",
        zorder=7,
    )

    # Region annotations (Chinese-localized & domain-desensitized)
    rx, ry = project(-12.60, 55.55)
    ax.text(
        rx, ry, "中央\n深槽",
        ha="center", va="center",
        fontsize=13.5, color="#111111",
        linespacing=1.18,
        zorder=8,
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.72),
    )

    ix, iy = project(-7.78, 54.02)
    ax.text(
        ix, iy, "东部陆域",
        ha="center", va="center",
        fontsize=13.0, color="#111111",
        zorder=8,
        bbox=dict(facecolor=land_color, edgecolor="none", pad=0.5, alpha=0.82),
    )

    # Crisp curved black border drawn on top of everything inside frame
    ax.plot(bx, by, color="#111111", linewidth=1.25, zorder=9, solid_capstyle="round")

    # Outward ticks and geographic coordinate labels
    tick_len = 0.0028
    # Bottom ticks (labeled)
    for lo, lbl in [(-18.0, "西经 18°"), (-12.0, "西经 12°"), (-6.0, "西经 6°")]:
        x0, y0 = project(lo, LAT_MIN)
        nx, ny = _frame_normal_outward(lo, LAT_MIN, "bottom")
        ax.plot([x0, x0 + nx * tick_len], [y0, y0 + ny * tick_len],
                color="#111111", linewidth=1.2, zorder=10, clip_on=False)
        ax.text(
            x0 + nx * (tick_len * 2.15), y0 + ny * (tick_len * 2.15),
            lbl, ha="center", va="top",
            fontsize=12.0, color="#111111", clip_on=False,
        )

    # Top ticks (unlabeled, matching original)
    for lo in (-18.0, -12.0, -6.0):
        x0, y0 = project(lo, LAT_MAX)
        nx, ny = _frame_normal_outward(lo, LAT_MAX, "top")
        ax.plot([x0, x0 + nx * tick_len], [y0, y0 + ny * tick_len],
                color="#111111", linewidth=1.2, zorder=10, clip_on=False)

    # Left ticks (labeled)
    for la, lbl in [(54.0, "北纬 54°"), (56.0, "北纬 56°")]:
        x0, y0 = project(LON_MIN, la)
        nx, ny = _frame_normal_outward(LON_MIN, la, "left")
        ax.plot([x0, x0 + nx * tick_len], [y0, y0 + ny * tick_len],
                color="#111111", linewidth=1.2, zorder=10, clip_on=False)
        ax.text(
            x0 + nx * (tick_len * 2.0), y0 + ny * (tick_len * 2.0),
            lbl, ha="right", va="center",
            fontsize=12.0, color="#111111", clip_on=False,
        )

    # Right ticks (unlabeled, matching original)
    for la in (54.0, 56.0):
        x0, y0 = project(LON_MAX, la)
        nx, ny = _frame_normal_outward(LON_MAX, la, "right")
        ax.plot([x0, x0 + nx * tick_len], [y0, y0 + ny * tick_len],
                color="#111111", linewidth=1.2, zorder=10, clip_on=False)

    # Panel label 'c' at top-left
    fig.text(0.112, 0.892, "c", fontsize=18.0, fontweight="bold", color="#111111", va="bottom", ha="left")

    # -----------------------------------------------------------------------
    # Bottom horizontal colorbar (exact bbox & log10 ticks)
    # -----------------------------------------------------------------------
    cax = fig.add_axes([0.155, 0.132, 0.720, 0.044])
    grad = np.linspace(0.0, 1.0, 512)[np.newaxis, :]
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[-1.0, 1.0, 0.0, 1.0], origin="lower")
    cax.set_yticks([])

    tick_vals = [0.1, 0.3, 1.0, 3.0, 10.0]
    tick_pos = [np.log10(v) for v in tick_vals]
    tick_lbls = ["0.1", "0.3", "1", "3", "10"]
    cax.set_xticks(tick_pos)
    cax.set_xticklabels(tick_lbls, fontsize=12.5, color="#111111")
    cax.xaxis.set_ticks_position("top")
    cax.xaxis.set_label_position("top")
    cax.tick_params(axis="x", which="major", direction="in", length=4.5, width=1.15, pad=4, colors="#111111")
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.35)

    # Colorbar title above top ticks
    fig.text(
        0.515, 0.248, r"$\log_{10}$ M2 临界度",
        ha="center", va="center", fontsize=13.5, color="#111111",
    )

    # Regime labels below colorbar
    fig.text(0.155, 0.072, "亚临界", ha="center", va="center", fontsize=12.8, color="#111111")
    fig.text(0.515, 0.072, "临界", ha="center", va="center", fontsize=12.8, color="#111111")
    fig.text(0.875, 0.072, "超临界", ha="center", va="center", fontsize=12.8, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    build_figure(out_png)


if __name__ == "__main__":
    main()
