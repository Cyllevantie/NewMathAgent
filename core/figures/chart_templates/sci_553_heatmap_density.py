import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.path import Path as MplPath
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


# ---------------------------------------------------------------------------
# Color palette & theme recolor hooks
# ---------------------------------------------------------------------------
DEFAULT_BIN_COLORS = [
    "#F6FBC1",  # <0.5
    "#ECCF73",  # (0.5-1]
    "#EF986B",  # (1-2]
    "#CB679B",  # (2-3]
    "#B052B3",  # (3-5]
    "#775285",  # (5-15]
    "#4A4542",  # >15
]

BIN_EDGES = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 15.0, 100.0]
BIN_LABELS = ["<0.5", "(0.5–1]", "(1–2]", "(2–3]", "(3–5]", "(5–15]", ">15"]


def resolve_bin_colors():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.05, 0.95, 7)]
    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) >= 7:
            return list(pal[:7])
        cm = matplotlib.colors.LinearSegmentedColormap.from_list("nma_auto", pal)
        return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.0, 1.0, 7)]
    return list(DEFAULT_BIN_COLORS)


# ---------------------------------------------------------------------------
# Albers Equal Area projection (tuned to California facet grid tilt ~11-12 deg)
# ---------------------------------------------------------------------------
def albers_forward(lon, lat, lat1=29.5, lat2=45.5, lat0=23.0, lon0=-101.8):
    deg = np.pi / 180.0
    phi1, phi2, phi0 = lat1 * deg, lat2 * deg, lat0 * deg
    lam0 = lon0 * deg
    n = 0.5 * (np.sin(phi1) + np.sin(phi2))
    c = np.cos(phi1) ** 2 + 2.0 * n * np.sin(phi1)
    rho0 = np.sqrt(c - 2.0 * n * np.sin(phi0)) / n

    phi = np.asarray(lat, dtype=float) * deg
    lam = np.asarray(lon, dtype=float) * deg
    theta = n * (lam - lam0)
    rho = np.sqrt(c - 2.0 * n * np.sin(phi)) / n
    x = rho * np.sin(theta)
    y = rho0 - rho * np.cos(theta)
    return x, y


# ---------------------------------------------------------------------------
# High-fidelity California mainland + Channel Islands polygons (lon, lat)
# ---------------------------------------------------------------------------
CA_MAINLAND_LONLAT = np.array([
    # Oregon border (W -> E)
    [-124.21, 42.00], [-123.50, 42.00], [-122.50, 42.00], [-121.50, 42.00],
    [-120.50, 42.00], [-120.00, 42.00],
    # Nevada border (N -> Lake Tahoe -> Colorado River)
    [-120.00, 41.00], [-120.00, 40.00], [-120.00, 39.00],
    [-119.30, 38.50], [-118.50, 37.93], [-117.70, 37.35],
    [-116.85, 36.73], [-116.00, 36.08], [-115.20, 35.46], [-114.63, 35.00],
    # Colorado River / Arizona border (N -> S)
    [-114.58, 34.80], [-114.50, 34.58], [-114.37, 34.43], [-114.15, 34.26],
    [-114.23, 34.14], [-114.43, 34.08], [-114.54, 33.90], [-114.56, 33.72],
    [-114.68, 33.54], [-114.72, 33.36], [-114.68, 33.16], [-114.52, 33.00],
    [-114.56, 32.86], [-114.72, 32.72],
    # Mexico border (E -> W)
    [-115.50, 32.66], [-116.30, 32.60], [-117.12, 32.53],
    # Pacific Coastline (S -> N)
    [-117.13, 32.65], [-117.25, 32.75], [-117.28, 32.86], [-117.34, 33.05],
    [-117.44, 33.24], [-117.61, 33.39], [-117.77, 33.52], [-117.92, 33.62],
    [-118.13, 33.74], [-118.30, 33.72], [-118.42, 33.80], [-118.45, 33.93],
    [-118.54, 34.03], [-118.80, 34.02], [-119.07, 34.09], [-119.22, 34.22],
    [-119.33, 34.34], [-119.58, 34.41], [-119.90, 34.43], [-120.22, 34.46],
    [-120.47, 34.45], [-120.64, 34.59], [-120.61, 34.76], [-120.65, 34.93],
    [-120.64, 35.14], [-120.86, 35.25], [-120.87, 35.42], [-121.02, 35.53],
    [-121.22, 35.66], [-121.37, 35.80], [-121.52, 36.01], [-121.68, 36.17],
    [-121.88, 36.32], [-121.94, 36.50], [-121.92, 36.62], [-121.79, 36.73],
    [-121.84, 36.88], [-122.02, 36.95], [-122.25, 37.04], [-122.42, 37.24],
    [-122.48, 37.46], [-122.51, 37.72], [-122.48, 37.82], [-122.59, 37.88],
    [-122.74, 37.93], [-123.01, 37.99], [-122.97, 38.18], [-123.06, 38.34],
    [-123.22, 38.52], [-123.45, 38.70], [-123.70, 38.92], [-123.77, 39.13],
    [-123.81, 39.35], [-123.78, 39.55], [-123.85, 39.77], [-124.03, 39.96],
    [-124.20, 40.15], [-124.36, 40.32], [-124.41, 40.44], [-124.33, 40.61],
    [-124.22, 40.79], [-124.14, 41.00], [-124.16, 41.20], [-124.08, 41.40],
    [-124.11, 41.60], [-124.20, 41.78], [-124.21, 42.00],
], dtype=float)

CHANNEL_ISLANDS_LONLAT = [
    # San Miguel
    np.array([[-120.45, 34.04], [-120.36, 34.07], [-120.30, 34.03], [-120.38, 34.00], [-120.45, 34.04]]),
    # Santa Rosa
    np.array([[-120.24, 34.00], [-120.06, 34.03], [-119.97, 33.96], [-120.08, 33.89], [-120.22, 33.94], [-120.24, 34.00]]),
    # Santa Cruz
    np.array([[-119.92, 34.04], [-119.72, 34.06], [-119.53, 34.02], [-119.59, 33.96], [-119.83, 33.97], [-119.92, 34.04]]),
    # San Nicolas
    np.array([[-119.57, 33.26], [-119.46, 33.27], [-119.44, 33.22], [-119.55, 33.22], [-119.57, 33.26]]),
    # Santa Catalina
    np.array([[-118.61, 33.47], [-118.49, 33.46], [-118.30, 33.34], [-118.36, 33.29], [-118.50, 33.36], [-118.61, 33.47]]),
    # San Clemente
    np.array([[-118.60, 33.03], [-118.53, 33.01], [-118.36, 32.84], [-118.41, 32.81], [-118.56, 32.94], [-118.60, 33.03]]),
]


def build_california_path():
    verts = []
    codes = []
    for ring in [CA_MAINLAND_LONLAT] + CHANNEL_ISLANDS_LONLAT:
        xs, ys = albers_forward(ring[:, 0], ring[:, 1])
        pts = np.column_stack([xs, ys])
        verts.append(pts[0])
        codes.append(MplPath.MOVETO)
        for p in pts[1:-1]:
            verts.append(p)
            codes.append(MplPath.LINETO)
        verts.append(pts[0])
        codes.append(MplPath.CLOSEPOLY)
    return MplPath(np.array(verts), np.array(codes))


# ---------------------------------------------------------------------------
# Procedural multi-scale wildfire PM2.5 spatial field generator (2008-2018)
# Each tuple: (lat, lon, amplitude, sigma_lat, sigma_lon, angle_deg)
# ---------------------------------------------------------------------------
YEAR_SPECS = {
    "2008": {
        "bg": 0.42, "grad_lat": 0.22, "noise": 0.62, "seed": 2008,
        "plumes": [
            (41.25, -123.35, 16.5, 0.72, 0.62, -18),
            (40.50, -122.70, 18.0, 0.85, 0.72, -15),
            (40.05, -121.65, 11.5, 0.78, 0.72, -20),
            (39.45, -122.65, 7.8, 0.78, 0.58, -12),
            (38.80, -121.85, 4.4, 0.75, 0.68, -25),
            (37.70, -121.35, 4.2, 0.75, 0.68, -32),
            (36.35, -121.55, 6.2, 0.50, 0.42, -28),
            (36.85, -120.20, 4.2, 0.80, 0.85, -22),
            (35.30, -119.50, 1.85, 0.88, 0.92, -25),
            (34.35, -118.25, 1.35, 0.55, 0.68, -10),
        ],
    },
    "2009": {
        "bg": 0.14, "grad_lat": 0.08, "noise": 0.58, "seed": 2009,
        "plumes": [
            (41.10, -122.75, 0.90, 0.85, 0.80, -10),
            (40.25, -121.15, 1.55, 0.68, 0.50, -12),
            (39.10, -121.05, 1.25, 0.60, 0.46, -20),
            (38.15, -120.55, 0.72, 0.68, 0.50, -22),
            (37.25, -119.65, 0.78, 0.65, 0.55, -25),
            (36.20, -121.45, 1.20, 0.48, 0.38, -30),
            (34.30, -118.10, 1.35, 0.34, 0.45, -10),
        ],
    },
    "2010": {
        "bg": 0.07, "grad_lat": 0.03, "noise": 0.45, "seed": 2010,
        "plumes": [
            (41.35, -121.90, 0.68, 0.48, 0.45, -10),
            (39.30, -120.90, 0.52, 0.45, 0.42, -18),
            (37.85, -119.80, 0.82, 0.38, 0.36, -18),
            (36.45, -118.85, 1.65, 0.46, 0.42, -22),
            (35.30, -118.35, 0.85, 0.38, 0.36, -12),
        ],
    },
    "2011": {
        "bg": 0.07, "grad_lat": 0.05, "noise": 0.48, "seed": 2011,
        "plumes": [
            (41.20, -123.15, 0.85, 0.62, 0.60, -15),
            (40.15, -122.25, 0.80, 0.72, 0.65, -20),
            (39.15, -121.15, 1.15, 0.58, 0.44, -22),
            (37.65, -119.85, 0.65, 0.55, 0.48, -22),
            (36.35, -118.65, 1.85, 0.44, 0.40, -15),
            (35.20, -118.50, 0.75, 0.38, 0.36, -10),
        ],
    },
    "2012": {
        "bg": 0.06, "grad_lat": 0.04, "noise": 0.48, "seed": 2012,
        "plumes": [
            (41.10, -120.75, 2.95, 0.62, 0.60, -12),
            (40.60, -122.25, 1.55, 0.60, 0.55, -15),
            (39.85, -121.45, 1.15, 0.52, 0.48, -18),
            (38.80, -121.10, 0.58, 0.52, 0.48, -22),
            (37.35, -120.40, 0.82, 0.42, 0.38, -22),
            (36.30, -120.20, 0.55, 0.40, 0.36, -20),
        ],
    },
    "2013": {
        "bg": 0.14, "grad_lat": 0.08, "noise": 0.58, "seed": 2013,
        "plumes": [
            (41.15, -122.75, 3.25, 0.58, 0.55, -14),
            (40.25, -121.55, 1.55, 0.80, 0.70, -18),
            (39.25, -122.10, 1.35, 0.76, 0.65, -22),
            (37.90, -120.05, 8.80, 0.42, 0.38, -24),
            (37.20, -119.55, 1.85, 0.62, 0.55, -22),
            (36.25, -120.30, 0.85, 0.72, 0.65, -25),
            (34.30, -117.40, 0.90, 0.55, 0.60, -12),
        ],
    },
    "2014": {
        "bg": 0.07, "grad_lat": 0.05, "noise": 0.56, "seed": 2014,
        "plumes": [
            (41.55, -123.35, 8.80, 0.42, 0.46, -12),
            (40.85, -121.65, 5.20, 0.52, 0.55, -18),
            (41.10, -120.85, 2.35, 0.55, 0.48, -10),
            (39.75, -121.60, 1.35, 0.64, 0.48, -20),
            (38.80, -120.65, 7.80, 0.34, 0.34, -22),
            (37.65, -119.95, 1.15, 0.52, 0.44, -22),
            (36.45, -119.35, 0.65, 0.46, 0.42, -22),
        ],
    },
    "2015": {
        "bg": 0.16, "grad_lat": 0.09, "noise": 0.60, "seed": 2015,
        "plumes": [
            (40.95, -123.45, 14.2, 0.54, 0.50, -14),
            (40.15, -122.45, 3.10, 0.72, 0.62, -18),
            (38.85, -122.65, 5.60, 0.38, 0.36, -20),
            (38.75, -120.55, 1.85, 0.58, 0.48, -22),
            (37.45, -119.95, 3.80, 0.52, 0.46, -24),
            (36.80, -118.95, 12.2, 0.40, 0.38, -22),
            (35.80, -118.60, 1.65, 0.52, 0.46, -18),
            (34.35, -117.15, 2.35, 0.30, 0.34, -10),
        ],
    },
    "2016": {
        "bg": 0.14, "grad_lat": 0.06, "noise": 0.58, "seed": 2016,
        "plumes": [
            (41.15, -122.65, 1.35, 0.75, 0.65, -15),
            (40.65, -121.35, 2.15, 0.52, 0.48, -18),
            (39.35, -121.85, 1.25, 0.72, 0.60, -20),
            (38.25, -120.85, 0.85, 0.65, 0.52, -22),
            (36.38, -121.75, 6.20, 0.48, 0.34, -30),
            (35.65, -120.55, 2.25, 0.62, 0.52, -26),
            (35.55, -118.55, 3.25, 0.46, 0.44, -18),
            (34.60, -118.85, 1.75, 0.52, 0.62, -15),
        ],
    },
    "2017": {
        "bg": 0.46, "grad_lat": 0.20, "noise": 0.64, "seed": 2017,
        "plumes": [
            (41.40, -123.10, 11.2, 0.64, 0.62, -14),
            (40.75, -122.25, 7.80, 0.76, 0.66, -18),
            (39.85, -122.55, 5.20, 0.82, 0.70, -20),
            (38.55, -122.60, 8.60, 0.50, 0.46, -24),
            (37.75, -121.55, 3.90, 0.76, 0.65, -28),
            (36.90, -120.30, 4.40, 0.75, 0.65, -28),
            (35.85, -119.55, 2.15, 0.76, 0.70, -26),
            (34.48, -119.22, 4.10, 0.42, 0.54, -12),
            (33.90, -117.70, 1.35, 0.52, 0.64, -10),
        ],
    },
    "2018": {
        "bg": 0.50, "grad_lat": 0.24, "noise": 0.68, "seed": 2018,
        "plumes": [
            (41.45, -123.05, 12.2, 0.70, 0.68, -14),
            (40.65, -122.55, 14.5, 0.72, 0.64, -16),
            (39.82, -121.62, 16.5, 0.58, 0.55, -18),
            (39.25, -122.85, 11.2, 0.64, 0.58, -22),
            (38.30, -121.80, 5.60, 0.76, 0.66, -24),
            (37.65, -120.55, 6.20, 0.70, 0.62, -26),
            (36.65, -119.85, 3.90, 0.72, 0.66, -26),
            (35.75, -119.15, 2.10, 0.76, 0.68, -24),
            (34.12, -118.80, 4.10, 0.38, 0.48, -14),
            (33.85, -117.45, 1.25, 0.52, 0.60, -10),
        ],
    },
}


def generate_field(lon_grid, lat_grid, spec):
    rng = np.random.default_rng(spec["seed"])
    z = np.full_like(lon_grid, spec["bg"], dtype=float)
    # Gentle latitudinal gradient (north slightly higher smoke burden)
    z += spec["grad_lat"] * np.clip((lat_grid - 33.5) / 8.5, 0.0, 1.0)

    for plat, plon, amp, slat, slon, ang in spec["plumes"]:
        th = np.deg2rad(ang)
        dlat = lat_grid - plat
        dlon = (lon_grid - plon) * np.cos(np.deg2rad(plat))
        u = dlon * np.cos(th) + dlat * np.sin(th)
        v = -dlon * np.sin(th) + dlat * np.cos(th)
        r2 = (u / (slon * 0.80)) ** 2 + (v / slat) ** 2
        # Heavy-tailed slightly irregular plume kernel
        z += amp * np.exp(-0.5 * r2)

    # Multi-scale spatial texture (organic ragged wildfire plumes)
    coarse = gaussian_filter(rng.normal(0.0, 1.0, lon_grid.shape), sigma=3.1)
    coarse /= (coarse.std() + 1e-9)
    med = gaussian_filter(rng.normal(0.0, 1.0, lon_grid.shape), sigma=1.45)
    med /= (med.std() + 1e-9)
    fine = gaussian_filter(rng.normal(0.0, 1.0, lon_grid.shape), sigma=0.65)
    fine /= (fine.std() + 1e-9)
    mod = np.exp(spec["noise"] * (0.48 * coarse + 0.34 * med + 0.18 * fine))
    z = z * mod
    return np.clip(z, 0.02, 45.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bin_colors = resolve_bin_colors()
    cmap = ListedColormap(bin_colors)
    norm = BoundaryNorm(BIN_EDGES, ncolors=7, clip=True)

    # Exact California clip path in Albers coordinates
    ca_path = build_california_path()
    ca_verts = ca_path.vertices
    xmin_ca, xmax_ca = ca_verts[:, 0].min(), ca_verts[:, 0].max()
    ymin_ca, ymax_ca = ca_verts[:, 1].min(), ca_verts[:, 1].max()
    dx_ca = xmax_ca - xmin_ca
    dy_ca = ymax_ca - ymin_ca

    # Panel axis limits (tight framing matching reference California width ~91%)
    xlim = (xmin_ca - 0.028 * dx_ca, xmax_ca + 0.028 * dx_ca)
    ylim = (ymin_ca - 0.022 * dy_ca, ymax_ca + 0.024 * dy_ca)
    panel_w_data = xlim[1] - xlim[0]
    panel_h_data = ylim[1] - ylim[0]

    # Evaluation grid in geographic lon/lat (~72 x 86 crisp cells across CA)
    lon_1d = np.linspace(-124.6, -114.0, 72)
    lat_1d = np.linspace(32.3, 42.2, 86)
    LON, LAT = np.meshgrid(lon_1d, lat_1d)
    # Cell edges for pcolormesh
    dlon = lon_1d[1] - lon_1d[0]
    dlat = lat_1d[1] - lat_1d[0]
    lon_e = np.linspace(lon_1d[0] - dlon / 2, lon_1d[-1] + dlon / 2, len(lon_1d) + 1)
    lat_e = np.linspace(lat_1d[0] - dlat / 2, lat_1d[-1] + dlat / 2, len(lat_1d) + 1)
    LONE, LATE = np.meshgrid(lon_e, lat_e)
    XE, YE = albers_forward(LONE, LATE)

    # Generate all 11 years + exact multi-year mean
    years = [str(y) for y in range(2008, 2019)]
    fields = {}
    stack = []
    for y in years:
        f = generate_field(LON, LAT, YEAR_SPECS[y])
        fields[y] = f
        stack.append(f)
    fields["全部年份"] = np.mean(stack, axis=0)
    panel_titles = years + ["全部年份"]

    # Graticule lines in geographic lon/lat projected to Albers
    grat_lons = [-124.0, -122.0, -120.0, -118.0, -116.0, -114.0]
    grat_lats = [33.0, 35.0, 37.0, 39.0, 41.0, 43.0]
    lam_line = np.linspace(-126.5, -112.0, 80)
    phi_line = np.linspace(31.0, 44.0, 80)

    # Figure geometry matching reference 696 x 631 (AR = 1.1030)
    fig_w, fig_h = 7.60, 6.89
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Normalized layout positions (measured from reference 696x631)
    # 4 columns: panel width ~0.1435, gap ~0.0158
    # 3 rows: total panel+strip height ~0.320, strip height ~0.0565, map height ~0.2635, gap ~0.0185
    left0 = 0.008
    pw = 0.1430
    xgap = 0.0158
    top0 = 0.992
    strip_h = 0.0555
    map_h = 0.2635
    ygap = 0.0185

    strip_color = "#E3E1E2"
    bg_color = "#F1F1F1"
    border_color = "#3A3A3A"

    for idx, title in enumerate(panel_titles):
        r = idx // 4
        c = idx % 4
        x0 = left0 + c * (pw + xgap)
        y_top = top0 - r * (strip_h + map_h + ygap)
        y_strip = y_top - strip_h
        y_map = y_strip - map_h

        # Strip header box
        ax_s = fig.add_axes([x0, y_strip, pw, strip_h])
        ax_s.set_facecolor(strip_color)
        for sp in ax_s.spines.values():
            sp.set_visible(False)
        ax_s.set_xticks([])
        ax_s.set_yticks([])
        ax_s.text(
            0.5, 0.48, title,
            ha="center", va="center",
            fontsize=11.0 if title != "全部年份" else 10.2,
            fontweight="normal",
            color="#1A1A1A",
            transform=ax_s.transAxes,
        )

        # Map panel axes
        ax = fig.add_axes([x0, y_map, pw, map_h])
        ax.set_facecolor(bg_color)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_aspect("equal", adjustable="box")

        # White ggplot2-style graticules behind California
        for glon in grat_lons:
            gx, gy = albers_forward(np.full_like(phi_line, glon), phi_line)
            ax.plot(gx, gy, color="#FFFFFF", linewidth=1.65, zorder=1)
        for glat in grat_lats:
            gx, gy = albers_forward(lam_line, np.full_like(lam_line, glat))
            ax.plot(gx, gy, color="#FFFFFF", linewidth=1.65, zorder=1)

        # Clip patch for California mainland + Channel Islands
        clip_patch = mpatches.PathPatch(
            ca_path,
            facecolor="none",
            edgecolor="none",
            transform=ax.transData,
        )
        ax.add_patch(clip_patch)

        # Rasterized gridded PM2.5 field clipped precisely to California boundary
        mesh = ax.pcolormesh(
            XE, YE, fields[title],
            cmap=cmap, norm=norm,
            shading="flat",
            edgecolors="none",
            linewidth=0.0,
            rasterized=True,
            zorder=2,
        )
        mesh.set_clip_path(clip_patch)

        # Crisp California coastline + state border outline
        outline = mpatches.PathPatch(
            ca_path,
            facecolor="none",
            edgecolor=border_color,
            linewidth=0.68,
            joinstyle="round",
            zorder=4,
        )
        ax.add_patch(outline)

    # Right-side discrete legend matching reference position & square swatches
    ax_leg = fig.add_axes([0.662, 0.235, 0.325, 0.505])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    # Legend title above swatches (matches "Mean fire-only PM2.5 μg/m³")
    ax_leg.text(
        0.03, 0.892,
        r"平均火源 $\mathrm{PM}_{2.5}\ (\mu\mathrm{g/m}^3)$",
        fontsize=11.6,
        color="#1A1A1A",
        ha="left",
        va="bottom",
    )

    swatch_x = 0.038
    swatch_w = 0.140
    swatch_h = 0.099
    swatch_gap = 0.011
    y_start = 0.840 - swatch_h

    for i, (color, label) in enumerate(zip(bin_colors, BIN_LABELS)):
        yy = y_start - i * (swatch_h + swatch_gap)
        rect = mpatches.Rectangle(
            (swatch_x, yy), swatch_w, swatch_h,
            facecolor=color,
            edgecolor="#FFFFFF",
            linewidth=0.5,
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            swatch_x + swatch_w + 0.052,
            yy + swatch_h * 0.48,
            label,
            fontsize=11.2,
            color="#1A1A1A",
            ha="left",
            va="center",
        )

    # Keep exact target canvas ratio without bbox cropping whitespace unevenly
    # Invisible anchor points in figure coordinates keep exact 7.60 x 6.89 footprint
    fig.patches.append(
        mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                           facecolor="none", edgecolor="none", linewidth=0.0)
    )
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
