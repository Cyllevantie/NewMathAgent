"""1:1 Replication of d00372 (Nat Sustain Fig 1):
Appalachian/Ohio basin DEM elevation & monitoring sites map (a),
10x10 gridded flow field & particle trajectories (b),
and 10x10 gridded vulnerability heatmap (c).
All labels localized into Chinese with standard Matplotlib vector rendering.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Polygon, Rectangle, RegularPolygon
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _get_color_scheme():
    """Return default reference palette or theme-recolored palette when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_pal = bool(pal_env or cust_env)
    use_cmap = bool(cmap_env)

    # Exact reference colors for default rendering
    dem_stops = [
        (121 / 255, 161 / 255, 95 / 255),
        (168 / 255, 205 / 255, 129 / 255),
        (209 / 255, 237 / 255, 156 / 255),
        (240 / 255, 238 / 255, 144 / 255),
        (242 / 255, 205 / 255, 134 / 255),
        (208 / 255, 159 / 255, 123 / 255),
        (177 / 255, 124 / 255, 111 / 255),
    ]
    dem_cmap = LinearSegmentedColormap.from_list("app_dem", dem_stops, N=256)
    dem_gray_cmap = plt.get_cmap("gray")

    if use_cmap:
        env_cm = plt.get_cmap(cmap_env)
        dem_cmap = env_cm
        dem_gray_cmap = env_cm

    if use_pal:
        p = get_palette("auto")
        def pick(idx, fallback):
            return p[idx % len(p)] if len(p) > 0 else fallback
        river_blue = pick(1, "#006BFF")
        spill_colors = [pick(0, "#FFE21A"), pick(2, "#1CA55A"), pick(3, "#2B627B"), pick(4, "#5F1A6D")]
        track_colors = [pick(i, "#885648") for i in range(max(len(p), 8))]
        vuln_colors = {
            "B": pick(1, "#00BFFF"),
            "Y": pick(4, "#F7F46A"),
            "O": pick(3, "#FF9436"),
            "R": pick(0, "#F0221E"),
        }
    else:
        river_blue = "#006BFF"
        spill_colors = ["#FFE21A", "#1CA55A", "#2B627B", "#5F1A6D"]
        track_colors = [
            "#7D4E42", "#C933A0", "#8D3BA8", "#E87A24",
            "#EDD83F", "#72DFF0", "#DF5BA8", "#A89830",
        ]
        vuln_colors = {
            "B": "#00BFFF",
            "Y": "#F7F46A",
            "O": "#FF9436",
            "R": "#F0221E",
        }

    return {
        "dem_cmap": dem_cmap,
        "dem_gray_cmap": dem_gray_cmap,
        "river_blue": river_blue,
        "well_face": "#CBCBCD",
        "well_edge": "#2F2F2F",
        "spill_colors": spill_colors,
        "track_colors": track_colors,
        "vuln_colors": vuln_colors,
    }


def _study_basin_polygon():
    """Detailed Appalachian/Ohio study basin boundary in reference panel-a pixel space (x: 0..950, y: 0..1015)."""
    pts = [
        # Start far SW tip (KY/VA/WV bottom apex) going clockwise along western edge
        (408, 912), (400, 895), (398, 868), (410, 848), (420, 838),
        (423, 822), (418, 808), (409, 798), (394, 806), (382, 796),
        (366, 814), (355, 822), (336, 832), (320, 834), (301, 822),
        (280, 836), (255, 849), (235, 853), (221, 844), (208, 852),
        (202, 838), (199, 810), (188, 792), (164, 792), (158, 813),
        (140, 805), (118, 806), (112, 775), (110, 756), (98, 740),
        (88, 738), (85, 720), (74, 706), (76, 682), (70, 655),
        (56, 622), (48, 598), (52, 570), (48, 548), (56, 526),
        (76, 514), (84, 502), (92, 488), (105, 474), (120, 474),
        (134, 466), (146, 466), (154, 456), (170, 444), (185, 448),
        (196, 434), (210, 420), (224, 412), (242, 412), (254, 404),
        (246, 386), (248, 368), (264, 360), (282, 344), (304, 342),
        (316, 330), (328, 326), (344, 314), (356, 300), (366, 286),
        (376, 284), (390, 272), (398, 256), (414, 240), (424, 224),
        (434, 206), (432, 186), (446, 178), (464, 176), (484, 178),
        (506, 180), (528, 174), (546, 166), (562, 162), (576, 152),
        (596, 148), (610, 134), (622, 128), (634, 120), (636, 104),
        (652, 98), (670, 110), (682, 118), (696, 122), (710, 118),
        (728, 122), (744, 120), (758, 110), (760, 94), (776, 86),
        (792, 82), (804, 72), (822, 62), (836, 62), (848, 72),
        (856, 88), (856, 108), (844, 120), (830, 126), (812, 138),
        (796, 148), (784, 156), (780, 172), (794, 188), (808, 200),
        (816, 218), (814, 236), (806, 256), (802, 274), (788, 288),
        (772, 294), (756, 304), (746, 316), (734, 330), (722, 344),
        (722, 360), (742, 368), (762, 376), (782, 384), (794, 396),
        (786, 412), (772, 424), (758, 434), (746, 444), (736, 456),
        (722, 468), (702, 470), (686, 474), (668, 488), (656, 502),
        (648, 520), (636, 536), (620, 548), (610, 566), (602, 588),
        (590, 608), (576, 624), (566, 638), (558, 654), (554, 672),
        (554, 694), (556, 718), (546, 738), (534, 756), (528, 774),
        (526, 796), (512, 818), (498, 836), (480, 846), (464, 868),
        (444, 882), (428, 896), (416, 912), (408, 912),
    ]
    arr = np.asarray(pts, dtype=float)
    # Subtle natural fractal coastal/watershed jitter along segments
    rng = np.random.default_rng(372)
    dense = []
    for i in range(len(arr) - 1):
        p0, p1 = arr[i], arr[i + 1]
        seg_len = np.hypot(*(p1 - p0))
        steps = max(2, int(seg_len / 5.5))
        t = np.linspace(0, 1, steps, endpoint=False)
        normal = np.array([-(p1[1] - p0[1]), p1[0] - p0[0]])
        nrm = np.hypot(*normal)
        if nrm > 1e-6:
            normal /= nrm
        jitter = np.zeros(steps)
        if steps > 2:
            jitter[1:] = rng.normal(0, 2.3, steps - 1)
            jitter = gaussian_filter(jitter, sigma=1.0)
            jitter[0] = 0.0
        for k in range(steps):
            dense.append(p0 + t[k] * (p1 - p0) + jitter[k] * normal)
    dense.append(arr[-1])
    return np.asarray(dense)


def _draw_background_states(ax):
    """Draw faint gray surrounding state outlines (OH, PA, VA/MD)."""
    # Ohio outline (extending left of the basin)
    ohio = [
        (68, 304), (145, 312), (225, 316), (315, 308), (382, 286),
        (424, 246), (434, 206), (430, 515), (340, 580), (140, 620),
        (110, 595), (68, 304),
    ]
    # Pennsylvania outline (extending right of the basin)
    pa = [
        (432, 186), (492, 198), (620, 208), (748, 212), (836, 212),
        (850, 232), (866, 250), (878, 268), (862, 290), (854, 312),
        (874, 332), (876, 354), (856, 374), (834, 392), (796, 408),
        (742, 418), (648, 424), (528, 428), (432, 428), (432, 186),
    ]
    # MD/VA extension below SW PA / east of WV
    va_ext = [
        (556, 616), (602, 580), (636, 540), (674, 520), (696, 536),
        (684, 558), (656, 588), (622, 614), (588, 636), (558, 656),
        (556, 616),
    ]
    for poly in (ohio, pa, va_ext):
        a = np.asarray(poly)
        ax.plot(a[:, 0], a[:, 1], color="#D2D2D4", lw=1.0, zorder=1)


def _draw_internal_state_borders(ax):
    """Draw faint white state lines clipped inside the study basin."""
    borders = [
        # NY / PA horizontal border near top right
        [(440, 210), (565, 214), (710, 214), (808, 210)],
        # OH / PA vertical-ish line (tilted ~6° CW matching North arrow)
        [(432, 224), (425, 340), (420, 456), (416, 488)],
        # PA / WV horizontal Mason-Dixon border
        [(416, 488), (535, 484), (645, 476), (692, 472)],
        # OH / WV / KY curving Ohio River border
        [(416, 488), (390, 520), (366, 564), (355, 610), (332, 652),
         (304, 686), (266, 718), (222, 742), (185, 760), (144, 780), (118, 796)],
        # KY / WV Tug Fork border
        [(295, 704), (318, 738), (350, 770), (382, 800)],
        # WV / VA ridge border
        [(528, 774), (512, 738), (492, 704), (484, 668), (508, 634),
         (538, 608), (566, 574), (594, 534), (620, 502), (646, 476)],
    ]
    for b in borders:
        a = np.asarray(b)
        ax.plot(a[:, 0], a[:, 1], color="#F7F7F5", lw=0.95, alpha=0.88, zorder=4)


def _generate_dem_field(basin_poly, seed=372):
    """Create realistic Appalachian DEM raster with bright NW lowlands and warm NE-SW folded ridges."""
    nx, ny = 420, 460
    xs = np.linspace(35, 870, nx)
    ys = np.linspace(55, 925, ny)
    XX, YY = np.meshgrid(xs, ys)

    # Rotate along NE-SW Appalachian strike axis
    # Line running SW (420, 880) -> NE (760, 220)
    dx = XX - 420.0
    dy = YY - 880.0
    ang = np.deg2rad(-54.0)
    u = dx * np.cos(ang) + dy * np.sin(ang)   # along strike
    v = -dx * np.sin(ang) + dy * np.cos(ang)  # across strike (+ = SE toward high ridges)

    # Base regional elevation: bright lime-green lowlands (0.12-0.38) rising sharply to tan/terracotta SE ridges (0.72-0.96)
    base = 0.22 + 0.56 * (1.0 / (1.0 + np.exp(-(v - 62.0) / 56.0)))
    # Higher Allegheny plateau in northern PA/NY corner (yellow-green -> warm yellow)
    base += 0.22 * np.exp(-((XX - 665) ** 2 / 46000.0 + (YY - 225) ** 2 / 26000.0))
    # Prominent high yellow-tan spine along SE WV / VA border (x~440..540, y~550..880)
    base += 0.34 * np.exp(-((XX - 475) ** 2 / 7800.0 + (YY - 790) ** 2 / 19000.0))
    base += 0.28 * np.exp(-((XX - 560) ** 2 / 6800.0 + (YY - 585) ** 2 / 16000.0))
    # Lower green Ohio River valley SW & west
    base -= 0.14 * np.exp(-((XX - 190) ** 2 / 34000.0 + (YY - 670) ** 2 / 46000.0))
    # Deep green notch just west of eastern ridges
    base -= 0.10 * np.exp(-((XX - 710) ** 2 / 9000.0 + (YY - 410) ** 2 / 9000.0))

    # Multi-scale folded Appalachian Valley & Ridge texture
    rng = np.random.default_rng(seed)
    ridges = (
        0.13 * np.sin(v * 0.25 + 0.7 * np.sin(u * 0.032))
        + 0.075 * np.sin(v * 0.55 + 0.85 * np.cos(u * 0.055))
        + 0.045 * np.sin(v * 1.15 + 0.65 * np.sin(u * 0.095))
    )
    ridge_mask = 1.0 / (1.0 + np.exp(-(v - 18.0) / 48.0))

    # Dendritic plateau noise (fBm)
    n1 = gaussian_filter(rng.normal(0, 1, (ny, nx)), sigma=13)
    n2 = gaussian_filter(rng.normal(0, 1, (ny, nx)), sigma=5.0)
    n3 = gaussian_filter(rng.normal(0, 1, (ny, nx)), sigma=1.8)
    n4 = gaussian_filter(rng.normal(0, 1, (ny, nx)), sigma=0.75)
    fbm = (0.42 * n1 / n1.std() + 0.28 * n2 / n2.std()
           + 0.19 * n3 / n3.std() + 0.11 * n4 / n4.std())

    elev = base + ridge_mask * ridges * 1.18 + 0.115 * fbm
    # Crisp topographic hillshade blended into DEM
    gy, gx = np.gradient(elev)
    shade = np.clip(-gx * 2.2 - gy * 1.8, -0.09, 0.09)
    dem = np.clip(elev + shade, 0.02, 0.99)

    # Mask strictly inside basin polygon
    path = MplPath(basin_poly)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    inside = path.contains_points(pts).reshape(ny, nx)
    dem_masked = np.ma.masked_where(~inside, dem)
    return xs, ys, dem_masked, path


def _sample_sites_in_basin(basin_path):
    """Generate realistic clustered monitoring wells and yearly spill sites inside the basin."""
    rng = np.random.default_rng(2026)

    def sample_gauss_cluster(cx, cy, sx, sy, ang_deg, n):
        th = np.deg2rad(ang_deg)
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        x = cx + u * np.cos(th) - v * np.sin(th)
        y = cy + u * np.sin(th) + v * np.cos(th)
        pts = np.column_stack([x, y])
        keep = basin_path.contains_points(pts)
        return pts[keep]

    def sample_segment_band(x0, y0, x1, y1, width, n):
        t = rng.uniform(0, 1, n)
        dx, dy = x1 - x0, y1 - y0
        L = np.hypot(dx, dy)
        nx_v, ny_v = -dy / L, dx / L
        off = rng.normal(0, width, n)
        x = x0 + t * dx + off * nx_v
        y = y0 + t * dy + off * ny_v
        pts = np.column_stack([x, y])
        return pts[basin_path.contains_points(pts)]

    # UOG / monitoring wells (light gray hexagons)
    wells = np.vstack([
        # Core SW PA / northern WV / E OH dense cluster
        sample_gauss_cluster(435, 480, 44, 72, 18, 420),
        sample_gauss_cluster(472, 365, 36, 56, 32, 220),
        sample_gauss_cluster(415, 585, 32, 42, 8, 170),
        # Elongated SW WV corridor
        sample_segment_band(360, 745, 425, 585, 22, 195),
        # NE PA Marcellus belt
        sample_segment_band(545, 285, 792, 198, 20, 260),
        sample_gauss_cluster(732, 226, 48, 20, -18, 160),
        # Sparse western OH/WV scatter
        sample_gauss_cluster(348, 482, 46, 65, 10, 65),
        sample_gauss_cluster(496, 428, 30, 38, 25, 80),
    ])
    # Downsample slightly for clean visual parity
    idx = rng.choice(len(wells), size=min(1050, len(wells)), replace=False)
    wells = wells[idx]

    # Spills 2007–2011 (yellow circles) - heavy in NE PA, central-east belt & SW PA
    sp_07 = np.vstack([
        sample_segment_band(555, 320, 785, 204, 18, 88),
        sample_segment_band(485, 430, 608, 275, 22, 55),
        sample_gauss_cluster(452, 412, 35, 46, 20, 42),
        sample_gauss_cluster(585, 395, 28, 35, 20, 26),
    ])
    # Spills 2012–2015 (green triangles)
    sp_12 = np.vstack([
        sample_segment_band(575, 280, 795, 200, 14, 72),
        sample_gauss_cluster(468, 385, 28, 42, 22, 52),
        sample_gauss_cluster(445, 472, 25, 30, 12, 32),
        sample_gauss_cluster(522, 328, 24, 22, 25, 20),
    ])
    # Spills 2016–2019 (slate-teal squares)
    sp_16 = np.vstack([
        sample_gauss_cluster(414, 468, 24, 34, 10, 32),
        sample_gauss_cluster(445, 492, 22, 28, -10, 20),
        sample_gauss_cluster(388, 535, 18, 20, 0, 10),
        sample_segment_band(680, 232, 788, 202, 12, 16),
    ])
    # Spills 2020–2023 (purple crosses)
    sp_20 = np.vstack([
        sample_gauss_cluster(412, 444, 20, 28, 12, 46),
        sample_gauss_cluster(422, 496, 20, 22, -8, 26),
        sample_gauss_cluster(468, 380, 18, 22, 18, 14),
        sample_segment_band(690, 224, 784, 200, 10, 12),
    ])

    return wells, [sp_07, sp_12, sp_16, sp_20]


def _draw_us_inset(fig, river_blue):
    """Draw stylized continental US inset map with highlighted Appalachian study region."""
    # Exact normalized position matching reference top-left inset (x:67..336, y_img:56..226)
    ax_in = fig.add_axes([67 / 1768, 1 - 226 / 1015, 269 / 1768, 170 / 1015])
    ax_in.set_facecolor("#FFFFFF")
    for sp in ax_in.spines.values():
        sp.set_edgecolor("#BCBCBE")
        sp.set_linewidth(1.0)
    ax_in.set_xticks([])
    ax_in.set_yticks([])

    # Continental US outer silhouette (lon, lat mapped nicely with simple scaling)
    us_outer = np.array([
        [-124.7, 48.2], [-122.8, 49.0], [-116.0, 49.0], [-104.0, 49.0],
        [-95.2, 49.0], [-92.0, 48.0], [-89.0, 47.9], [-86.0, 46.5],
        [-84.4, 46.4], [-82.6, 45.2], [-82.4, 43.0], [-83.4, 41.7],
        [-80.5, 42.1], [-78.8, 42.9], [-76.2, 43.8], [-74.7, 45.0],
        [-71.5, 45.0], [-69.2, 47.4], [-67.0, 45.1], [-68.8, 44.0],
        [-70.8, 42.8], [-70.0, 41.7], [-72.0, 41.3], [-74.0, 40.5],
        [-74.8, 39.0], [-75.5, 37.5], [-76.0, 35.2], [-78.5, 33.8],
        [-81.0, 31.8], [-80.1, 27.0], [-80.4, 25.2], [-81.7, 25.8],
        [-82.8, 28.0], [-84.2, 30.0], [-87.5, 30.3], [-89.2, 29.1],
        [-91.5, 29.5], [-94.0, 29.7], [-97.2, 27.8], [-97.2, 25.9],
        [-99.5, 27.5], [-101.6, 29.8], [-103.5, 29.0], [-106.5, 31.8],
        [-111.0, 31.3], [-114.8, 32.5], [-117.1, 32.5], [-119.5, 34.4],
        [-121.8, 36.2], [-122.5, 38.0], [-124.2, 40.5], [-124.5, 43.5],
        [-124.0, 46.3], [-124.7, 48.2],
    ])
    ax_in.add_patch(Polygon(us_outer, closed=True, facecolor="#FFFFFF",
                            edgecolor="#4A4A4C", lw=0.85, zorder=2))

    # Crisp simplified internal US state grid lines
    state_lines = [
        # West vertical-ish
        [(-117.0, 49.0), (-117.0, 42.0), (-114.0, 42.0), (-114.0, 35.0)],
        [(-111.0, 49.0), (-111.0, 31.3)],
        [(-109.0, 41.0), (-109.0, 31.3)],
        [(-104.0, 49.0), (-104.0, 32.0)],
        [(-102.0, 41.0), (-102.0, 36.5), (-100.0, 36.5), (-100.0, 28.0)],
        [(-96.5, 49.0), (-96.5, 43.5), (-95.5, 40.0), (-94.5, 36.5), (-94.0, 29.7)],
        [(-91.5, 45.0), (-91.0, 40.5), (-89.5, 37.0), (-91.0, 33.0), (-89.8, 29.5)],
        [(-87.5, 42.5), (-87.5, 37.5), (-88.3, 30.3)],
        [(-84.8, 42.0), (-84.8, 38.5), (-85.2, 30.2)],
        [(-80.5, 42.1), (-80.5, 39.7), (-82.0, 37.2), (-81.0, 35.0), (-80.8, 32.0)],
        [(-75.2, 42.0), (-75.2, 39.7), (-77.0, 37.0), (-76.0, 35.5)],
        # Horizontal-ish parallels
        [(-124.2, 46.2), (-117.0, 46.2)],
        [(-124.4, 42.0), (-111.0, 42.0)],
        [(-120.0, 39.0), (-114.0, 35.0)],
        [(-114.0, 45.0), (-104.0, 45.0)],
        [(-111.0, 41.0), (-95.5, 41.0)],
        [(-109.0, 37.0), (-94.5, 37.0)],
        [(-103.0, 33.0), (-94.0, 33.0)],
        [(-96.5, 43.5), (-91.0, 43.5)],
        [(-95.0, 40.0), (-80.5, 40.0)],
        [(-94.5, 36.5), (-76.0, 36.5)],
        [(-91.0, 33.0), (-80.5, 33.0)],
        [(-89.0, 35.0), (-81.0, 35.0)],
        [(-85.0, 38.5), (-75.5, 38.5)],
        [(-80.5, 42.0), (-73.5, 42.0)],
        [(-87.5, 31.0), (-81.5, 31.0)],
        [(-73.5, 45.0), (-73.5, 41.0)],
    ]
    for sl in state_lines:
        a = np.asarray(sl)
        ax_in.plot(a[:, 0], a[:, 1], color="#5A5A5C", lw=0.6, zorder=3)

    # Highlighted Appalachian / Ohio study region in bright blue
    hl = np.array([
        [-84.1, 38.8], [-82.8, 40.0], [-81.2, 41.3], [-79.2, 42.1],
        [-76.8, 42.7], [-75.5, 42.6], [-76.0, 41.2], [-77.4, 40.0],
        [-79.1, 39.2], [-80.7, 37.8], [-82.0, 37.0], [-83.2, 37.7],
        [-84.1, 38.8],
    ])
    ax_in.add_patch(Polygon(hl, closed=True, facecolor=river_blue,
                            edgecolor=river_blue, lw=0.8, zorder=4))

    ax_in.set_xlim(-128.5, -63.0)
    ax_in.set_ylim(21.5, 53.5)
    ax_in.set_aspect(1.22)


def _draw_north_arrow(ax):
    """Draw sharp black/white tilted compass arrow at top-right of panel a."""
    cx, cy = 892, 68
    ang = np.deg2rad(8.5)  # clockwise tilt matching reference
    def rot(px, py):
        return (cx + px * np.cos(ang) - py * np.sin(ang),
                cy + px * np.sin(ang) + py * np.cos(ang))
    tip = rot(0, -54)
    left = rot(-14, 10)
    right = rot(14, 10)
    notch = rot(0, 0)
    ax.add_patch(Polygon([tip, left, notch], closed=True, facecolor="#1F1F1F",
                         edgecolor="#1F1F1F", lw=0.8, zorder=10))
    ax.add_patch(Polygon([tip, right, notch], closed=True, facecolor="#FFFFFF",
                         edgecolor="#1F1F1F", lw=0.8, zorder=10))
    nt = rot(0, 21)
    ax.text(nt[0], nt[1], "N", fontsize=11.0, fontweight="bold", ha="center", va="center",
            rotation=-8.5, color="#1A1A1A", zorder=10)


def _draw_panel_a_legend(fig, ax, scheme):
    """Draw clean Chinese legend + scale bar + elevation colorbar in panel a."""
    # Scale bar at bottom-left of panel a
    ax.add_patch(Rectangle((46, 932), 240, 34, facecolor="#FFFFFF",
                           edgecolor="#1A1A1A", lw=1.6, zorder=10))
    ax.text(166, 914, "250", fontsize=11.5, ha="center", va="bottom", color="#1A1A1A", zorder=10)
    ax.text(299, 950, "km", fontsize=11.5, ha="left", va="center", color="#1A1A1A", zorder=10)

    # Legend items stacked on lower-right of panel a (in image coords: x=626..865, y=566..990)
    lx = 628
    # 1. Study region hollow blue rounded box
    ax.add_patch(mpatches.FancyBboxPatch(
        (lx + 4, 582), 36, 14, boxstyle="round,pad=1.8,rounding_size=3.0",
        facecolor="none", edgecolor=scheme["river_blue"], lw=2.3, zorder=10))
    ax.text(lx + 58, 589, "研究区域", fontsize=11.5, va="center", ha="left", color="#1A1A1A", zorder=10)

    # 2. UOG wells (monitoring wells) gray hexagon
    ax.scatter([lx + 22], [634], s=36, marker="h",
               facecolor=scheme["well_face"], edgecolor="#767678", lw=0.7, zorder=10)
    ax.text(lx + 58, 634, "非常规井位", fontsize=11.5, va="center", ha="left", color="#1A1A1A", zorder=10)

    # 3. Spills, year header + 4 year bands
    ax.text(lx + 2, 682, "泄漏年份", fontsize=11.5, fontweight="normal",
            va="center", ha="left", color="#1A1A1A", zorder=10)
    labels = ["2007–2011", "2012–2015", "2016–2019", "2020–2023"]
    markers = ["o", "^", "s", "x"]
    sizes = [42, 46, 36, 44]
    y_rows = [720, 760, 800, 840]
    for yr, mk, sz, yv, col in zip(labels, markers, sizes, y_rows, scheme["spill_colors"]):
        if mk == "x":
            ax.scatter([lx + 22], [yv], s=sz, marker=mk, c=col, linewidths=1.5, zorder=10)
        else:
            ax.scatter([lx + 22], [yv], s=sz, marker=mk, facecolor=col,
                       edgecolor="#2C2C2C", linewidths=0.55, zorder=10)
        ax.text(lx + 46, yv, yr, fontsize=11.0, va="center", ha="left", color="#1A1A1A", zorder=10)

    # 4. Elevation (m) vertical gradient bar (generous spacing above colorbar)
    ax.text(lx + 2, 892, "高程 (m)", fontsize=11.5, va="center", ha="left", color="#1A1A1A", zorder=10)
    grad = np.linspace(1.0, 0.0, 128).reshape(-1, 1)
    ax.imshow(grad, extent=(lx + 2, lx + 50, 998, 926), origin="upper",
              cmap=scheme["dem_cmap"], aspect="auto", zorder=10)
    ax.text(lx + 68, 928, "1,721", fontsize=11.0, va="center", ha="left", color="#1A1A1A", zorder=10)
    ax.text(lx + 68, 996, "0", fontsize=11.0, va="center", ha="left", color="#1A1A1A", zorder=10)


def _river_polylines():
    """Exact left & right NHD flowlines shared by panels b and c in 10x10 grid coords (x:0..10, y:0..10)."""
    left_main = np.array([
        [0.10, 10.0], [0.22, 9.2], [0.65, 8.2], [1.18, 7.2],
        [1.72, 6.2], [1.75, 5.1], [1.92, 4.0], [2.02, 2.8],
        [2.28, 1.9], [2.62, 1.0], [3.08, 0.0],
    ])
    left_trib = np.array([
        [0.0, 3.12], [0.65, 2.96], [1.35, 2.82], [1.98, 2.48],
    ])
    right_main = np.array([
        [7.48, 10.0], [7.62, 9.0], [7.88, 7.9], [8.14, 6.9],
        [8.42, 6.0], [8.75, 5.2], [9.18, 4.6], [9.62, 4.15], [10.0, 3.75],
    ])
    return left_main, left_trib, right_main


def _draw_panel_b_surface_and_tracks(ax, scheme):
    """Draw 10x10 grid with smooth grayscale distance/DEM field, NHD flowlines, hex wells & particle tracks."""
    left_main, left_trib, right_main = _river_polylines()

    # Smooth continuous elevation/valley surface (bright ridges, dark valleys along rivers)
    ng = 220
    gx = np.linspace(0, 10, ng)
    gy = np.linspace(0, 10, ng)
    GX, GY = np.meshgrid(gx, gy)

    def min_dist_to_poly(poly):
        dmin = np.full_like(GX, 1e9)
        for i in range(len(poly) - 1):
            p0, p1 = poly[i], poly[i + 1]
            v = p1 - p0
            l2 = np.dot(v, v)
            t = np.clip(((GX - p0[0]) * v[0] + (GY - p0[1]) * v[1]) / l2, 0.0, 1.0)
            px = p0[0] + t * v[0]
            py = p0[1] + t * v[1]
            d = np.hypot(GX - px, GY - py)
            dmin = np.minimum(dmin, d)
        return dmin

    d_left = np.minimum(min_dist_to_poly(left_main), min_dist_to_poly(left_trib))
    d_right = min_dist_to_poly(right_main)
    d_min = np.minimum(d_left, d_right)

    # Combine valley darkening + broad ridge brightening matching reference
    surf = np.clip(d_min / 3.4, 0.0, 1.0)
    surf = 0.14 + 0.86 * (surf ** 0.72)
    # Extra dark pocket along left middle & right upper-middle valley
    surf -= 0.14 * np.exp(-((GX - 0.8) ** 2 / 1.8 + (GY - 3.6) ** 2 / 3.2))
    surf -= 0.12 * np.exp(-((GX - 9.2) ** 2 / 1.8 + (GY - 4.4) ** 2 / 2.2))
    # Bright crest top-center and bottom-right
    surf += 0.15 * np.exp(-((GX - 4.5) ** 2 / 6.0 + (GY - 9.6) ** 2 / 2.2))
    surf += 0.18 * np.exp(-((GX - 7.8) ** 2 / 4.5 + (GY - 0.4) ** 2 / 2.8))
    surf = np.clip(gaussian_filter(surf, sigma=1.6), 0.02, 0.99)

    ax.imshow(surf, extent=(0, 10, 0, 10), origin="lower",
              cmap=scheme["dem_gray_cmap"], vmin=0.0, vmax=1.0, zorder=0)

    # 10x10 gray grid lines
    for i in range(11):
        ax.plot([i, i], [0, 10], color="#6C6C6E", lw=1.4, zorder=2)
        ax.plot([0, 10], [i, i], color="#6C6C6E", lw=1.4, zorder=2)

    # Blue NHD flowlines
    for line in (left_main, left_trib, right_main):
        ax.plot(line[:, 0], line[:, 1], color=scheme["river_blue"], lw=2.3,
                solid_capstyle="round", zorder=3)

    # Fanning dense piecewise particle tracks matching reference ribbons
    rng = np.random.default_rng(77)
    tcol = scheme["track_colors"]
    # Explicit reference-like color accents (brown, magenta, purple, orange, yellow, cyan, pink)
    is_recolor = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cyan_col = tcol[1 % len(tcol)] if is_recolor else "#7BEAF5"

    def draw_kinked_bundle(src, mid_list, tgt_list, colors, n_lines, lw=1.65, alpha=0.95):
        for k in range(n_lines):
            m = np.asarray(mid_list[k % len(mid_list)], dtype=float) + rng.normal(0, 0.14, (len(mid_list[k % len(mid_list)]), 2))
            t = np.asarray(tgt_list[k % len(tgt_list)], dtype=float) + rng.normal(0, 0.05, 2)
            pts = np.vstack([src, m, t])
            col = colors[k % len(colors)]
            ax.plot(pts[:, 0], pts[:, 1], color=col, lw=lw, alpha=alpha,
                    solid_joinstyle="round", solid_capstyle="round", zorder=4)

    upper_hex = np.array([4.5, 8.5])
    lower_hex = np.array([5.5, 3.5])

    # 1. Upper hex -> left river fan (dense magenta / purple / brown / orange / yellow ribbon)
    draw_kinked_bundle(
        upper_hex,
        [
            [[3.6, 8.3], [2.7, 7.6]],
            [[3.4, 8.1], [2.5, 7.4]],
            [[3.8, 8.2], [2.9, 7.3]],
            [[3.2, 7.9], [2.3, 7.1]],
        ],
        [[1.72, 6.85], [1.82, 6.65], [2.05, 6.95], [1.68, 6.45], [2.30, 7.15]],
        tcol, 24, lw=1.7,
    )

    # 2. Upper hex -> right river upper branch
    draw_kinked_bundle(
        upper_hex,
        [
            [[5.7, 8.8], [6.8, 9.0]],
            [[5.8, 8.7], [6.9, 8.9]],
            [[5.6, 8.6], [6.7, 8.8]],
        ],
        [[7.60, 9.05], [7.68, 8.90], [7.78, 8.70]],
        [cyan_col] + tcol, 14, lw=1.6,
    )

    # 3. Upper hex -> right river sweeping middle ribbon (vivid cyan bottom + magenta/yellow/orange top)
    draw_kinked_bundle(
        upper_hex,
        [
            [[5.5, 8.0], [6.7, 7.5], [7.8, 7.2]],
            [[5.4, 7.8], [6.6, 7.2], [7.9, 6.9]],
            [[5.3, 7.6], [6.5, 7.0], [7.7, 6.7]],
            [[5.2, 7.4], [6.2, 6.6], [7.6, 6.2]],
        ],
        [[8.14, 6.95], [8.25, 6.60], [8.38, 6.18], [8.55, 5.75]],
        tcol[0:5] + [tcol[6 % len(tcol)]], 22, lw=1.75,
    )
    # Extra prominent cyan sweeping ribbon under upper-right bundle
    draw_kinked_bundle(
        upper_hex,
        [[[5.3, 7.1], [6.3, 6.4], [7.5, 5.9]], [[5.2, 7.0], [6.1, 6.2], [7.4, 5.8]]],
        [[8.38, 6.10], [8.52, 5.78]],
        [cyan_col], 6, lw=2.0, alpha=0.92,
    )

    # 4. Lower hex -> left river fan (dense purple / brown / magenta / orange)
    draw_kinked_bundle(
        lower_hex,
        [
            [[4.4, 3.7], [3.1, 3.9]],
            [[4.3, 3.5], [3.0, 3.7]],
            [[4.5, 3.9], [3.2, 4.1]],
        ],
        [[1.82, 3.75], [1.72, 3.55], [1.85, 4.05], [1.62, 3.35]],
        tcol, 20, lw=1.7,
    )

    # 5. Lower hex -> bottom of left river sweeping down to (3.1, 0.0)
    draw_kinked_bundle(
        lower_hex,
        [
            [[4.8, 2.5], [3.9, 1.3]],
            [[4.6, 2.4], [3.7, 1.2]],
            [[4.3, 2.2], [3.5, 1.0]],
            [[5.0, 2.6], [4.1, 1.4]],
        ],
        [[3.08, 0.02], [3.15, 0.04], [3.00, 0.02], [3.22, 0.05]],
        tcol[0:5] + [tcol[6 % len(tcol)]], 22, lw=1.75,
    )

    # 6. Lower hex -> NE right river sweeping fan + cyan upper highlight
    draw_kinked_bundle(
        lower_hex,
        [
            [[6.3, 4.1], [7.4, 4.9]],
            [[6.4, 4.3], [7.6, 5.1]],
            [[6.2, 3.9], [7.3, 4.6]],
            [[6.5, 4.4], [7.9, 5.3]],
        ],
        [[8.70, 5.28], [8.85, 5.05], [9.05, 4.82], [8.52, 5.55]],
        tcol[0:5] + [tcol[6 % len(tcol)]], 24, lw=1.75,
    )
    draw_kinked_bundle(
        lower_hex,
        [[[6.3, 4.6], [7.1, 5.5]], [[6.4, 4.7], [7.2, 5.6]]],
        [[8.02, 5.95], [8.15, 5.82]],
        [cyan_col], 6, lw=2.0, alpha=0.92,
    )

    # Two gray hexagonal well markers
    for hx, hy in (upper_hex, lower_hex):
        ax.add_patch(RegularPolygon((hx, hy), numVertices=6, radius=0.41, orientation=np.pi / 2,
                                    facecolor=scheme["well_face"], edgecolor="#1E1E1E", lw=1.0, zorder=6))

    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def _draw_panel_c_heatmap(ax, scheme):
    """Draw exact 10x10 gridded vulnerability heatmap matching reference panel c."""
    # Transcribed exact row 0 (top) to row 9 (bottom) from reference image
    grid_codes = [
        ["W", "W", "W", "W", "B", "B", "R", "R", "W", "W"],  # top row (y=9..10)
        ["W", "W", "R", "R", "R", "R", "R", "Y", "B", "W"],  # hex at col 4
        ["W", "R", "R", "R", "R", "R", "R", "R", "O", "W"],
        ["W", "R", "R", "B", "B", "Y", "O", "R", "R", "W"],
        ["W", "W", "R", "B", "B", "W", "Y", "R", "R", "W"],
        ["W", "W", "R", "R", "R", "B", "R", "R", "R", "O"],
        ["W", "R", "R", "R", "R", "R", "R", "O", "Y", "O"],  # hex at col 5
        ["W", "R", "B", "R", "R", "R", "W", "W", "W", "W"],
        ["W", "W", "R", "R", "R", "Y", "W", "W", "W", "W"],
        ["W", "W", "W", "R", "Y", "W", "W", "W", "W", "W"],  # bottom row (y=0..1)
    ]
    vc = scheme["vuln_colors"]
    cmap_dict = {"W": "#FFFFFF", "B": vc["B"], "Y": vc["Y"], "O": vc["O"], "R": vc["R"]}

    for r in range(10):
        y = 9 - r
        for c in range(10):
            col = cmap_dict[grid_codes[r][c]]
            ax.add_patch(Rectangle((c, y), 1.0, 1.0, facecolor=col, edgecolor="none", zorder=0))

    # Crisp 10x10 gray grid lines
    for i in range(11):
        ax.plot([i, i], [0, 10], color="#6C6C6E", lw=1.45, zorder=2)
        ax.plot([0, 10], [i, i], color="#6C6C6E", lw=1.45, zorder=2)

    # Identical blue NHD flowlines
    left_main, left_trib, right_main = _river_polylines()
    for line in (left_main, left_trib, right_main):
        ax.plot(line[:, 0], line[:, 1], color=scheme["river_blue"], lw=2.35,
                solid_capstyle="round", zorder=3)

    # Identical two gray hexagonal well markers
    for hx, hy in ((4.5, 8.5), (5.5, 3.5)):
        ax.add_patch(RegularPolygon((hx, hy), numVertices=6, radius=0.41, orientation=np.pi / 2,
                                    facecolor=scheme["well_face"], edgecolor="#1E1E1E", lw=1.0, zorder=5))

    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def _draw_right_legends(fig, scheme):
    """Draw clean Chinese legends to the right of panels b and c."""
    # Panel b legend
    ax_lb = fig.add_axes([0.842, 0.805, 0.148, 0.145])
    ax_lb.set_xlim(0, 1)
    ax_lb.set_ylim(0, 1)
    ax_lb.axis("off")
    ax_lb.plot([0.02, 0.28], [0.72, 0.72], color=scheme["track_colors"][0], lw=1.8)
    ax_lb.text(0.35, 0.72, "粒子轨迹", fontsize=12.0, va="center", ha="left", color="#1A1A1A")
    ax_lb.plot([0.02, 0.28], [0.30, 0.30], color=scheme["river_blue"], lw=3.0)
    ax_lb.text(0.35, 0.30, "河网流线", fontsize=12.0, va="center", ha="left", color="#1A1A1A")

    # Panel c legend
    ax_lc = fig.add_axes([0.842, 0.135, 0.152, 0.275])
    ax_lc.set_xlim(0, 1)
    ax_lc.set_ylim(0, 1)
    ax_lc.axis("off")
    ax_lc.text(0.02, 0.89, "脆弱性指数", fontsize=12.5, va="center", ha="left", color="#1A1A1A")

    vc = scheme["vuln_colors"]
    items = [
        (vc["B"], r"$0.0 < V \leq 0.1$", 0.67),
        (vc["Y"], r"$0.1 < V \leq 0.5$", 0.48),
        (vc["O"], r"$0.5 < V \leq 0.9$", 0.29),
        (vc["R"], r"$0.9 < V \leq 1.0$", 0.10),
    ]
    for col, txt, yv in items:
        ax_lc.add_patch(Rectangle((0.02, yv - 0.055), 0.24, 0.11, facecolor=col, edgecolor="none"))
        ax_lc.text(0.33, yv, txt, fontsize=11.5, va="center", ha="left", color="#1A1A1A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    scheme = _get_color_scheme()

    # Exact reference aspect ratio: 1768 / 1015 = 1.7419
    fig = plt.figure(figsize=(11.05, 6.34375), facecolor="#FFFFFF")

    # Panel a: full left region
    ax_a = fig.add_axes([0.008, 0.005, 0.548, 0.990])
    ax_a.set_facecolor("#FFFFFF")
    ax_a.set_xlim(0, 955)
    ax_a.set_ylim(1010, 8)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    _draw_background_states(ax_a)

    basin_poly = _study_basin_polygon()
    xs, ys, dem_masked, basin_path = _generate_dem_field(basin_poly)

    # Render DEM inside basin polygon
    ax_a.imshow(
        dem_masked,
        extent=(xs[0], xs[-1], ys[-1], ys[0]),
        origin="upper",
        cmap=scheme["dem_cmap"],
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=2,
    )
    _draw_internal_state_borders(ax_a)

    # Bright blue study basin boundary
    ax_a.plot(basin_poly[:, 0], basin_poly[:, 1], color=scheme["river_blue"],
              lw=2.85, solid_joinstyle="round", solid_capstyle="round", zorder=5)

    # Monitoring wells + yearly spill events
    wells, spills = _sample_sites_in_basin(basin_path)
    ax_a.scatter(wells[:, 0], wells[:, 1], s=18, marker="h",
                 facecolor=scheme["well_face"], edgecolor=scheme["well_edge"],
                 linewidths=0.42, zorder=6)

    markers = ["o", "^", "s", "x"]
    sizes = [18, 22, 16, 20]
    for pts, mk, sz, col, zo in zip(spills, markers, sizes, scheme["spill_colors"], [7, 8, 9, 9]):
        if mk == "x":
            ax_a.scatter(pts[:, 0], pts[:, 1], s=sz, marker=mk, c=col,
                         linewidths=1.0, zorder=zo)
        else:
            ax_a.scatter(pts[:, 0], pts[:, 1], s=sz, marker=mk, facecolor=col,
                         edgecolor="#222222", linewidths=0.38, zorder=zo)

    _draw_north_arrow(ax_a)
    _draw_panel_a_legend(fig, ax_a, scheme)
    _draw_us_inset(fig, scheme["river_blue"])

    # Panel b: top-right 10x10 gridded flowlines & particle tracks
    ax_b = fig.add_axes([1041 / 1768, 1 - 473 / 1015, 410 / 1768, 410 / 1015])
    _draw_panel_b_surface_and_tracks(ax_b, scheme)

    # Panel c: bottom-right 10x10 gridded vulnerability heatmap
    ax_c = fig.add_axes([1037 / 1768, 1 - 986 / 1015, 418 / 1768, 418 / 1015])
    _draw_panel_c_heatmap(ax_c, scheme)

    _draw_right_legends(fig, scheme)

    # Bold lowercase panel labels a, b, c
    fig.text(0.011, 0.960, "a", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.576, 0.960, "b", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.576, 0.468, "c", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
