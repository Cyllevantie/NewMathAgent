import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
# Exact reference colors for hydrologic units 01..19 (sampled from reference)
_DEFAULT_HUC_COLORS = {
    1:  "#F89F7C",  # New England (peach)
    2:  "#866DB1",  # Mid-Atlantic (lavender-purple)
    3:  "#302D73",  # South Atlantic-Gulf (deep indigo)
    4:  "#B9539F",  # Great Lakes (magenta-orchid)
    5:  "#7951A1",  # Ohio (medium violet)
    6:  "#FBD702",  # Tennessee (bright yellow)
    7:  "#67C7C2",  # Upper Mississippi (teal/aqua)
    8:  "#1B6534",  # Lower Mississippi (forest green)
    9:  "#F1413C",  # Souris-Red-Rainy (vivid red; bar coral red blended)
    10: "#000000",  # Missouri (black)
    11: "#4A92CF",  # Arkansas-White-Red (sky blue)
    12: "#3CB371",  # Texas-Gulf (medium sea green)
    13: "#F68C21",  # Rio Grande (orange)
    14: "#4D2D7C",  # Upper Colorado (dark purple)
    15: "#ACA835",  # Lower Colorado (olive-gold)
    16: "#A1C0DD",  # Great Basin (periwinkle blue)
    17: "#9CDAE7",  # Pacific Northwest (light cyan)
    18: "#DB7193",  # California (rose pink)
    19: "#7F161A",  # Alaska (dark burgundy/maroon)
}

# Exact bar-segment tint for unit 09 (slightly softer coral in bar 52 of ref)
_DEFAULT_BAR_COLOR_09 = "#F3766E"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                   or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        base = list(get_palette("auto"))
        if len(base) < 2:
            base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        # Use palette directly and smoothly interpolate for 19 distinct colors
        cm = LinearSegmentedColormap.from_list("nma_pal_19", base, N=256)
        # Interleave indices so neighboring stacked segments show clear contrast
        order = [0, 10, 4, 14, 2, 12, 6, 16, 8, 18, 1, 11, 5, 15, 3, 13, 7, 17, 9]
        huc_colors = {i + 1: to_hex(cm(order[i] / 18.0)) for i in range(19)}
        bar_09 = huc_colors[9]
        ink_main = base[3] if len(base) > 3 else base[0]
        return huc_colors, bar_09, ink_main, True

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        order = [0, 10, 4, 14, 2, 12, 6, 16, 8, 18, 1, 11, 5, 15, 3, 13, 7, 17, 9]
        huc_colors = {i + 1: to_hex(cm(0.06 + 0.88 * (order[i] / 18.0))) for i in range(19)}
        bar_09 = huc_colors[9]
        ink_main = to_hex(cm(0.18))
        return huc_colors, bar_09, ink_main, True

    return dict(_DEFAULT_HUC_COLORS), _DEFAULT_BAR_COLOR_09, "#000000", False


# ---------------------------------------------------------------------------
# Data: Hydrologic unit counts across the 3 paired analysis groups
# ---------------------------------------------------------------------------
# Ordered bottom-to-top in stacked bars to match the reference figure 1:1
BAR_STACK_ORDER = [19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]

GROUP_COUNTS = {
    "g1": {  # Sum = 106 (Geochemistry + Geospatial + Static)
        1: 2, 2: 8, 3: 9, 4: 4, 5: 8, 6: 3, 7: 19, 8: 16, 9: 0, 10: 8,
        11: 0, 12: 3, 13: 2, 14: 2, 15: 3, 16: 0, 17: 5, 18: 8, 19: 6,
    },
    "g2": {  # Sum = 52 (All 4 dimensions)
        1: 1, 2: 8, 3: 6, 4: 0, 5: 2, 6: 1, 7: 2, 8: 0, 9: 2, 10: 5,
        11: 1, 12: 2, 13: 2, 14: 1, 15: 2, 16: 4, 17: 8, 18: 3, 19: 2,
    },
    "g3": {  # Sum = 5 (Geochemistry + Geospatial + Dynamic)
        1: 2, 2: 0, 3: 0, 4: 1, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0, 10: 2,
        11: 0, 12: 0, 13: 0, 14: 0, 15: 0, 16: 0, 17: 0, 18: 0, 19: 0,
    },
}

# Matrix rows (bottom to top: index 0..3) — desensed Chinese terminology
ANALYSIS_LABELS = ["动态特征", "静态特征", "地理空间", "地球化学"]
# Active row indices for each group column
GROUP_DOTS = [
    [3, 2, 1],     # 106
    [3, 2, 1, 0],  # 52
    [3, 2, 0],     # 5
]
# Exact marginal totals matching stacked bars
MARGINAL_TOTALS = [
    sum(GROUP_COUNTS["g2"].values()) + sum(GROUP_COUNTS["g3"].values()),  # 动态特征: 57
    sum(GROUP_COUNTS["g1"].values()) + sum(GROUP_COUNTS["g2"].values()),  # 静态特征: 158
    sum(GROUP_COUNTS["g1"].values()) + sum(GROUP_COUNTS["g2"].values()) + sum(GROUP_COUNTS["g3"].values()),  # 地理空间: 163
    sum(GROUP_COUNTS["g1"].values()) + sum(GROUP_COUNTS["g2"].values()) + sum(GROUP_COUNTS["g3"].values()),  # 地球化学: 163
]


# ---------------------------------------------------------------------------
# Albers Equal-Area Conic projection for contiguous US & Alaska inset
# ---------------------------------------------------------------------------
def _albers(lon, lat, lon0=-96.0, lat0=38.0, lat1=29.5, lat2=45.5):
    lon = np.asarray(lon, dtype=float)
    lat = np.asarray(lat, dtype=float)
    rad = np.pi / 180.0
    p1, p2, p0 = lat1 * rad, lat2 * rad, lat0 * rad
    n = 0.5 * (np.sin(p1) + np.sin(p2))
    c = np.cos(p1) ** 2 + 2.0 * n * np.sin(p1)
    rho0 = np.sqrt(c - 2.0 * n * np.sin(p0)) / n
    rho = np.sqrt(c - 2.0 * n * np.sin(lat * rad)) / n
    theta = n * (lon - lon0) * rad
    return rho * np.sin(theta), rho0 - rho * np.cos(theta)


def _proj_pts(pts):
    arr = np.asarray(pts, dtype=float)
    x, y = _albers(arr[:, 0], arr[:, 1])
    return np.column_stack([x, y])


def _proj_alaska(pts):
    """Project Alaska cleanly and place it neatly below the Southeast US."""
    arr = np.asarray(pts, dtype=float)
    x, y = _albers(arr[:, 0], arr[:, 1], lon0=-154.0, lat0=63.0, lat1=55.0, lat2=65.0)
    # Tucked cleanly below regions 03/08 with generous white clearance from Florida
    sx, sy = x * 0.43 + 0.232, y * 0.43 - 0.308
    return np.column_stack([sx, sy])


# ---------------------------------------------------------------------------
# High-fidelity contiguous US outer coastline + 18 HUC2 basin polygons
# ---------------------------------------------------------------------------
# Each HUC polygon is carefully constructed in (lon, lat) so adjacent units
# tile cleanly across the contiguous United States with authentic shapes.
HUC_POLYGONS_LONLAT = {
    # 17: Pacific Northwest (WA, OR, ID, western MT)
    17: [
        (-124.75, 48.35), (-123.1, 48.2), (-122.75, 49.0), (-117.0, 49.0),
        (-114.0, 49.0), (-112.9, 47.4), (-112.8, 45.7), (-110.9, 44.5),
        (-110.8, 43.2), (-111.3, 42.3), (-112.8, 42.0), (-114.2, 41.9),
        (-116.5, 41.7), (-119.0, 41.8), (-121.0, 41.95), (-122.2, 42.1),
        (-124.25, 42.0), (-124.55, 42.9), (-124.4, 44.5), (-124.0, 46.2),
        (-124.2, 47.3), (-124.75, 48.35),
    ],
    # 18: California
    18: [
        (-124.25, 42.0), (-122.2, 42.1), (-121.0, 41.95), (-120.0, 41.2),
        (-119.9, 39.2), (-119.2, 38.0), (-117.8, 36.8), (-116.0, 35.8),
        (-115.6, 34.4), (-114.8, 33.1), (-114.7, 32.7), (-117.15, 32.53),
        (-117.5, 33.4), (-118.4, 34.0), (-120.5, 34.5), (-121.3, 35.8),
        (-122.5, 37.8), (-123.7, 39.3), (-124.3, 40.4), (-124.25, 42.0),
    ],
    # 16: Great Basin (NV, W-UT)
    16: [
        (-121.0, 41.95), (-119.0, 41.8), (-116.5, 41.7), (-114.2, 41.9),
        (-112.8, 42.0), (-111.3, 42.3), (-111.1, 41.3), (-111.5, 39.8),
        (-112.8, 38.4), (-113.9, 37.4), (-114.8, 36.4), (-115.6, 35.8),
        (-116.0, 35.8), (-117.8, 36.8), (-119.2, 38.0), (-119.9, 39.2),
        (-120.0, 41.2), (-121.0, 41.95),
    ],
    # 14: Upper Colorado (UT, W-CO, SW-WY)
    14: [
        (-111.3, 42.3), (-110.8, 43.2), (-109.2, 42.8), (-107.4, 41.5),
        (-106.2, 40.3), (-106.0, 38.7), (-106.7, 37.3), (-107.6, 36.6),
        (-109.0, 36.8), (-110.8, 36.9), (-112.1, 36.95), (-113.9, 37.4),
        (-112.8, 38.4), (-111.5, 39.8), (-111.1, 41.3), (-111.3, 42.3),
    ],
    # 15: Lower Colorado (AZ, W-NM, SE-CA edge)
    15: [
        (-116.0, 35.8), (-115.6, 35.8), (-114.8, 36.4), (-113.9, 37.4),
        (-112.1, 36.95), (-110.8, 36.9), (-109.0, 36.8), (-108.4, 35.5),
        (-108.5, 33.8), (-108.9, 32.3), (-109.1, 31.33), (-111.1, 31.33),
        (-114.7, 32.5), (-114.7, 32.7), (-114.8, 33.1), (-115.6, 34.4),
        (-116.0, 35.8),
    ],
    # 13: Rio Grande (S-CO, NM, W-TX)
    13: [
        (-109.0, 36.8), (-107.6, 36.6), (-106.7, 37.3), (-106.1, 38.2),
        (-105.0, 37.7), (-104.7, 36.1), (-104.1, 34.5), (-103.5, 32.8),
        (-102.3, 31.2), (-100.7, 29.8), (-99.1, 27.6), (-97.2, 25.95),
        (-97.7, 26.2), (-99.6, 27.2), (-101.6, 29.5), (-103.1, 29.0),
        (-104.7, 30.2), (-106.4, 31.78), (-108.2, 31.78), (-109.1, 31.33),
        (-108.9, 32.3), (-108.5, 33.8), (-108.4, 35.5), (-109.0, 36.8),
    ],
    # 10: Missouri (MT, WY, ND, SD, NE, N-KS, MO)
    10: [
        (-114.0, 49.0), (-104.0, 49.0), (-101.8, 49.0), (-100.0, 47.4),
        (-98.4, 46.1), (-96.9, 45.2), (-96.0, 43.3), (-95.3, 41.8),
        (-94.2, 40.3), (-92.4, 39.7), (-90.2, 38.9), (-90.9, 38.0),
        (-93.1, 37.8), (-94.9, 38.1), (-96.4, 38.5), (-98.6, 39.1),
        (-101.5, 39.0), (-104.2, 39.0), (-106.0, 38.7), (-106.2, 40.3),
        (-107.4, 41.5), (-109.2, 42.8), (-110.8, 43.2), (-110.9, 44.5),
        (-112.8, 45.7), (-112.9, 47.4), (-114.0, 49.0),
    ],
    # 09: Souris-Red-Rainy (N-ND, NW-MN)
    9: [
        (-101.8, 49.0), (-95.15, 49.0), (-93.4, 48.6), (-93.8, 47.3),
        (-95.3, 46.3), (-96.9, 45.2), (-98.4, 46.1), (-100.0, 47.4),
        (-101.8, 49.0),
    ],
    # 11: Arkansas-White-Red (E-CO, S-KS, OK, N-TX, W-AR)
    11: [
        (-106.0, 38.7), (-104.2, 39.0), (-101.5, 39.0), (-98.6, 39.1),
        (-96.4, 38.5), (-94.9, 38.1), (-93.1, 37.8), (-91.7, 36.9),
        (-91.2, 35.6), (-91.4, 34.0), (-91.8, 32.3), (-92.4, 31.3),
        (-94.2, 32.2), (-95.8, 33.4), (-97.5, 33.6), (-99.3, 33.8),
        (-101.2, 34.3), (-103.5, 34.5), (-104.1, 34.5), (-104.7, 36.1),
        (-105.0, 37.7), (-106.1, 38.2), (-106.7, 37.3), (-106.0, 38.7),
    ],
    # 12: Texas-Gulf (TX)
    12: [
        (-103.5, 34.5), (-101.2, 34.3), (-99.3, 33.8), (-97.5, 33.6),
        (-95.8, 33.4), (-94.2, 32.2), (-93.8, 30.8), (-93.8, 29.7),
        (-94.8, 29.3), (-96.4, 28.4), (-97.3, 27.6), (-97.2, 25.95),
        (-98.4, 26.4), (-99.3, 27.5), (-100.3, 29.2), (-101.6, 29.8),
        (-102.3, 31.2), (-103.5, 32.8), (-104.1, 34.5), (-103.5, 34.5),
    ],
    # 07: Upper Mississippi (MN, WI, IA, IL)
    7: [
        (-96.9, 45.2), (-95.3, 46.3), (-93.8, 47.3), (-92.9, 47.6),
        (-91.8, 46.7), (-90.2, 46.2), (-89.2, 45.6), (-88.8, 44.0),
        (-88.2, 42.6), (-87.7, 41.3), (-87.8, 40.2), (-88.6, 39.2),
        (-89.3, 37.8), (-89.1, 37.0), (-90.2, 38.9), (-92.4, 39.7),
        (-94.2, 40.3), (-95.3, 41.8), (-96.0, 43.3), (-96.9, 45.2),
    ],
    # 08: Lower Mississippi (SE-MO, E-AR, W-TN, MS, LA)
    8: [
        (-93.1, 37.8), (-90.9, 38.0), (-90.2, 38.9), (-89.1, 37.0),
        (-88.6, 35.8), (-88.8, 34.6), (-89.3, 33.1), (-89.6, 31.5),
        (-89.4, 30.2), (-89.1, 29.2), (-90.2, 29.1), (-91.4, 29.4),
        (-93.0, 29.65), (-93.8, 29.7), (-93.8, 30.8), (-94.2, 32.2),
        (-92.4, 31.3), (-91.8, 32.3), (-91.4, 34.0), (-91.2, 35.6),
        (-91.7, 36.9), (-93.1, 37.8),
    ],
    # 04: Great Lakes (NE-MN, N-WI, MI, N-IN, N-OH, NW-NY)
    4: [
        (-93.4, 48.6), (-91.0, 48.2), (-89.0, 47.9), (-84.6, 46.5),
        (-82.5, 45.3), (-82.0, 43.0), (-79.0, 42.9), (-76.4, 43.9),
        (-74.8, 44.9), (-75.2, 43.4), (-77.2, 42.4), (-79.6, 42.1),
        (-81.3, 41.3), (-83.4, 41.0), (-85.2, 41.2), (-86.6, 41.4),
        (-87.7, 41.3), (-88.2, 42.6), (-88.8, 44.0), (-89.2, 45.6),
        (-90.2, 46.2), (-91.8, 46.7), (-92.9, 47.6), (-93.8, 47.3),
        (-93.4, 48.6),
    ],
    # 05: Ohio (IN, OH, KY, WV, W-PA, C-TN)
    5: [
        (-89.1, 37.0), (-89.3, 37.8), (-88.6, 39.2), (-87.8, 40.2),
        (-87.7, 41.3), (-86.6, 41.4), (-85.2, 41.2), (-83.4, 41.0),
        (-81.3, 41.3), (-79.6, 42.1), (-78.2, 42.0), (-78.0, 40.6),
        (-78.8, 39.4), (-79.7, 38.4), (-80.8, 37.2), (-81.9, 36.6),
        (-83.6, 36.6), (-85.5, 36.7), (-87.2, 36.5), (-88.3, 36.2),
        (-88.6, 35.8), (-89.1, 37.0),
    ],
    # 06: Tennessee (TN, N-AL, W-NC)
    6: [
        (-88.6, 35.8), (-88.3, 36.2), (-87.2, 36.5), (-85.5, 36.7),
        (-83.6, 36.6), (-81.9, 36.6), (-82.2, 35.7), (-83.2, 35.0),
        (-84.8, 34.8), (-86.2, 34.4), (-87.6, 34.5), (-88.6, 35.0),
        (-88.6, 35.8),
    ],
    # 03: South Atlantic-Gulf (NC, SC, GA, FL, AL, E-MS)
    3: [
        (-89.4, 30.2), (-89.6, 31.5), (-89.3, 33.1), (-88.8, 34.6),
        (-88.6, 35.0), (-87.6, 34.5), (-86.2, 34.4), (-84.8, 34.8),
        (-83.2, 35.0), (-82.2, 35.7), (-81.9, 36.6), (-80.8, 37.2),
        (-79.2, 37.2), (-77.7, 36.8), (-76.0, 36.6), (-75.5, 35.3),
        (-76.5, 34.6), (-78.0, 33.9), (-79.5, 32.8), (-80.9, 31.9),
        (-81.3, 30.3), (-80.6, 28.4), (-80.1, 26.6), (-80.4, 25.2),
        (-81.2, 25.1), (-82.0, 26.3), (-82.8, 28.1), (-84.0, 29.8),
        (-85.4, 29.9), (-87.2, 30.3), (-88.5, 30.2), (-89.4, 30.2),
    ],
    # 02: Mid-Atlantic (NY, PA, NJ, DE, MD, VA)
    2: [
        (-79.6, 42.1), (-77.2, 42.4), (-75.2, 43.4), (-74.8, 44.9),
        (-73.3, 45.0), (-73.3, 42.7), (-73.6, 41.2), (-72.3, 40.9),
        (-73.9, 40.5), (-74.1, 39.2), (-75.0, 38.7), (-75.8, 37.2),
        (-76.0, 36.6), (-77.7, 36.8), (-79.2, 37.2), (-80.8, 37.2),
        (-79.7, 38.4), (-78.8, 39.4), (-78.0, 40.6), (-78.2, 42.0),
        (-79.6, 42.1),
    ],
    # 01: New England (ME, NH, VT, MA, CT, RI)
    1: [
        (-73.3, 45.0), (-71.5, 45.2), (-70.6, 46.1), (-69.3, 47.4),
        (-68.0, 47.2), (-67.1, 45.4), (-67.0, 44.6), (-68.6, 44.1),
        (-70.0, 43.4), (-70.8, 42.6), (-70.5, 42.0), (-70.0, 41.7),
        (-71.2, 41.4), (-72.6, 41.2), (-73.6, 41.1), (-73.3, 42.7),
        (-73.3, 45.0),
    ],
}

# Great Lakes water polygons (drawn clean white/slate inside region 04)
GREAT_LAKES = [
    # Superior
    [(-92.1, 46.8), (-91.1, 47.5), (-89.2, 48.2), (-87.2, 48.7), (-85.3, 47.8),
     (-84.7, 46.5), (-86.8, 46.5), (-88.6, 46.9), (-90.6, 46.7), (-92.1, 46.8)],
    # Michigan
    [(-87.7, 41.6), (-86.9, 42.2), (-86.3, 43.6), (-85.8, 45.2), (-84.9, 45.8),
     (-86.2, 45.9), (-87.5, 44.6), (-87.8, 43.1), (-87.7, 41.6)],
    # Huron
    [(-84.6, 45.9), (-83.5, 46.2), (-81.6, 45.9), (-80.1, 44.7), (-81.8, 43.9),
     (-82.5, 43.0), (-83.2, 43.8), (-83.4, 45.0), (-84.6, 45.9)],
    # Erie
    [(-83.4, 41.6), (-81.8, 41.6), (-80.1, 42.2), (-78.9, 42.9), (-80.3, 42.7),
     (-82.2, 42.2), (-83.4, 41.6)],
    # Ontario
    [(-79.8, 43.3), (-78.0, 43.3), (-76.2, 43.6), (-76.5, 44.2), (-78.5, 44.0),
     (-79.8, 43.3)],
]

# Simplified state boundary lines for authentic geographic context
STATE_LINES = [
    [(-117.0, 49.0), (-117.0, 42.0)],  # WA/OR - ID
    [(-114.0, 49.0), (-114.0, 44.5), (-111.05, 44.5), (-111.05, 41.0)],  # ID/MT/WY
    [(-104.05, 49.0), (-104.05, 37.0)],  # MT/ND, WY/SD/NE, CO/KS
    [(-120.0, 42.0), (-120.0, 39.0), (-114.6, 35.0)],  # CA-NV
    [(-114.05, 42.0), (-114.05, 36.2)],  # NV-UT
    [(-111.05, 41.0), (-109.05, 41.0), (-109.05, 31.33)],  # UT/AZ - CO/NM
    [(-124.2, 42.0), (-114.05, 42.0)],  # OR/ID - CA/NV
    [(-124.0, 46.2), (-117.0, 46.0)],  # WA - OR
    [(-109.05, 37.0), (-94.6, 37.0)],  # UT/CO/KS/MO south
    [(-104.05, 46.0), (-96.4, 46.0)],  # ND - SD
    [(-104.05, 43.0), (-96.4, 43.0)],  # SD - NE
    [(-102.05, 40.0), (-95.3, 40.0)],  # NE - KS
    [(-100.0, 37.0), (-100.0, 34.5)],  # OK/TX panhandle
    [(-103.0, 37.0), (-103.0, 32.0), (-106.6, 32.0)],  # NM - TX
    [(-94.6, 40.6), (-94.6, 33.6)],  # IA/MO/AR west
    [(-91.2, 43.5), (-96.4, 43.5)],  # MN - IA
    [(-90.6, 40.4), (-95.8, 40.6)],  # IA - MO
    [(-90.2, 36.5), (-94.6, 36.5)],  # MO - AR
    [(-89.7, 33.0), (-94.0, 33.0)],  # AR - LA
    [(-87.5, 42.5), (-90.6, 42.5)],  # WI - IL
    [(-87.5, 41.7), (-87.5, 37.8)],  # IL - IN
    [(-84.8, 41.7), (-84.8, 38.8)],  # IN - OH
    [(-80.5, 42.0), (-80.5, 39.7)],  # OH - PA
    [(-80.5, 39.7), (-75.7, 39.7)],  # PA - MD
    [(-88.2, 35.0), (-85.0, 35.0)],  # MS/AL/GA - TN
    [(-84.3, 36.6), (-76.0, 36.6)],  # KY/VA - TN/NC
    [(-88.5, 34.9), (-88.1, 30.2)],  # MS - AL
    [(-85.6, 35.0), (-85.0, 31.0)],  # AL - GA
    [(-85.0, 31.0), (-81.2, 30.7)],  # GA - FL
]

# Alaska (region 19): main landmass + SE panhandle + Aleutian chain
ALASKA_MAIN_LONLAT = [
    (-141.0, 69.6), (-145.5, 70.1), (-150.5, 70.5), (-156.5, 71.3),
    (-161.5, 70.3), (-166.2, 68.8), (-164.0, 67.0), (-167.2, 65.6),
    (-164.5, 64.5), (-161.5, 64.7), (-165.0, 63.0), (-166.0, 61.5),
    (-162.8, 59.8), (-158.0, 58.6), (-160.2, 56.2), (-163.5, 55.0),
    (-167.2, 53.8), (-164.5, 54.4), (-159.5, 55.8), (-156.0, 57.2),
    (-153.2, 58.6), (-151.0, 60.2), (-149.2, 59.8), (-146.5, 60.5),
    (-142.8, 60.0), (-139.0, 59.2), (-136.0, 58.2), (-133.5, 56.7),
    (-131.0, 55.2), (-130.5, 54.8), (-132.2, 56.0), (-134.8, 58.0),
    (-138.0, 59.8), (-141.0, 60.6), (-141.0, 69.6),
]

ALASKA_ISLANDS_LONLAT = [
    [(-169.0, 53.1), (-172.0, 52.3), (-176.2, 51.9), (-179.0, 52.1),
     (-175.8, 52.3), (-171.8, 52.8), (-168.8, 53.4)],
    [(-154.5, 57.1), (-153.0, 57.9), (-152.2, 57.6), (-153.6, 56.8)],
    [(-135.8, 57.0), (-134.2, 56.5), (-133.6, 55.4), (-134.8, 56.2)],
]

# Badge anchor positions (lon, lat) inside each HUC2 unit matching ref layout
BADGE_POS_LONLAT = {
    1:  (-69.2, 45.2),
    2:  (-76.1, 41.0),
    3:  (-80.2, 33.4),
    4:  (-84.5, 43.8),
    5:  (-82.5, 38.7),
    6:  (-84.8, 35.6),
    7:  (-90.5, 42.8),
    8:  (-90.6, 33.4),
    9:  (-96.6, 47.4),
    10: (-101.6, 43.8),
    11: (-96.7, 35.8),
    12: (-98.3, 30.8),
    13: (-105.0, 33.4),
    14: (-109.1, 39.2),
    15: (-111.4, 34.0),
    16: (-116.2, 39.6),
    17: (-118.2, 45.8),
    18: (-120.7, 36.8),
}
BADGE_POS_ALASKA_LONLAT = (-150.5, 63.3)

# Major river trunks per basin (start -> end in lon, lat) for organic dendritic fill
RIVER_SEEDS = {
    1:  [((-70.2, 46.8), (-69.6, 44.3)), ((-72.5, 44.6), (-72.6, 41.4)),
         ((-68.3, 46.5), (-67.6, 45.0)), ((-71.3, 43.9), (-70.6, 42.7))],
    2:  [((-76.5, 43.6), (-76.1, 37.3)), ((-74.5, 44.2), (-73.9, 40.6)),
         ((-78.8, 38.8), (-76.3, 37.9)), ((-75.5, 42.1), (-74.9, 39.1)),
         ((-79.2, 37.6), (-76.6, 36.9))],
    3:  [((-84.5, 34.4), (-84.9, 30.0)), ((-87.4, 33.8), (-88.0, 30.6)),
         ((-82.4, 34.8), (-80.8, 32.0)), ((-80.2, 36.4), (-76.4, 35.1)),
         ((-81.5, 35.3), (-79.1, 33.2)), ((-81.5, 29.8), (-81.0, 26.2)),
         ((-83.2, 32.8), (-81.6, 31.1)), ((-86.4, 32.6), (-86.8, 30.9))],
    4:  [((-86.1, 45.5), (-84.5, 43.0)), ((-84.2, 46.4), (-82.9, 44.2)),
         ((-90.0, 47.4), (-87.6, 46.8)), ((-85.6, 41.8), (-83.5, 41.6)),
         ((-78.0, 42.5), (-76.8, 43.4)), ((-88.5, 44.6), (-87.7, 43.2)),
         ((-82.0, 42.2), (-80.2, 42.1))],
    5:  [((-79.5, 41.6), (-88.8, 37.1)), ((-80.2, 38.0), (-82.6, 38.9)),
         ((-83.4, 37.4), (-86.8, 37.9)), ((-85.4, 40.9), (-87.9, 38.4)),
         ((-83.2, 40.6), (-84.8, 39.0)), ((-81.8, 40.7), (-81.5, 39.4)),
         ((-86.2, 39.6), (-87.4, 37.9))],
    6:  [((-82.6, 36.3), (-88.1, 35.2)), ((-87.9, 34.7), (-85.5, 34.6)),
         ((-84.2, 35.3), (-86.8, 35.8))],
    7:  [((-95.2, 46.9), (-89.3, 37.2)), ((-90.8, 45.6), (-91.1, 42.6)),
         ((-94.4, 44.9), (-92.4, 43.5)), ((-88.9, 42.4), (-90.1, 39.6)),
         ((-93.8, 42.9), (-91.4, 40.5)), ((-91.5, 44.6), (-89.8, 41.8))],
    8:  [((-90.3, 37.8), (-89.3, 29.5)), ((-93.1, 35.4), (-91.3, 31.8)),
         ((-89.6, 35.4), (-90.8, 32.3)), ((-92.7, 33.4), (-91.7, 30.2)),
         ((-90.1, 32.6), (-90.9, 30.1))],
    9:  [((-96.8, 45.8), (-97.2, 48.9)), ((-100.8, 48.6), (-97.5, 48.2)),
         ((-94.5, 47.6), (-96.4, 48.6))],
    10: [((-111.5, 45.8), (-90.6, 38.9)), ((-108.5, 48.2), (-101.2, 47.2)),
         ((-108.2, 44.2), (-103.5, 45.8)), ((-105.6, 41.8), (-96.2, 41.0)),
         ((-102.0, 43.2), (-97.5, 42.6)), ((-103.8, 39.5), (-94.8, 39.0)),
         ((-106.5, 46.5), (-100.4, 44.8)), ((-96.6, 44.8), (-96.0, 42.2)),
         ((-99.6, 40.2), (-95.4, 39.8)), ((-110.2, 47.5), (-104.2, 47.9))],
    11: [((-105.6, 38.4), (-91.6, 34.4)), ((-102.4, 35.6), (-93.2, 33.8)),
         ((-99.6, 34.2), (-92.2, 32.0)), ((-98.5, 38.1), (-94.6, 36.2)),
         ((-93.6, 37.3), (-91.5, 35.2)), ((-103.8, 36.7), (-96.2, 35.2))],
    12: [((-101.8, 33.6), (-95.0, 29.8)), ((-100.2, 31.8), (-96.4, 28.8)),
         ((-98.2, 33.0), (-94.2, 30.1)), ((-99.6, 30.2), (-97.1, 27.6)),
         ((-102.8, 32.6), (-98.0, 29.2)), ((-95.8, 32.4), (-94.4, 29.9))],
    13: [((-106.8, 37.2), (-97.5, 26.2)), ((-104.8, 34.6), (-101.4, 29.8)),
         ((-107.6, 34.8), (-106.2, 31.9)), ((-105.6, 32.6), (-102.8, 30.4))],
    14: [((-109.6, 42.6), (-111.8, 37.1)), ((-106.6, 40.0), (-110.4, 37.6)),
         ((-107.2, 38.1), (-109.5, 37.3)), ((-110.4, 41.2), (-109.5, 38.6))],
    15: [((-111.8, 36.8), (-114.6, 32.7)), ((-109.6, 34.2), (-114.2, 32.9)),
         ((-110.6, 32.0), (-112.9, 32.8)), ((-112.5, 35.5), (-113.8, 33.8)),
         ((-109.5, 36.0), (-111.9, 35.0))],
    16: [((-117.4, 41.3), (-119.2, 39.6)), ((-112.8, 41.2), (-112.2, 39.8)),
         ((-114.6, 40.5), (-116.8, 38.2)), ((-115.6, 38.4), (-118.4, 36.9)),
         ((-112.6, 38.6), (-114.2, 37.6)), ((-118.8, 40.6), (-117.2, 38.4))],
    17: [((-117.8, 48.6), (-123.9, 46.2)), ((-112.0, 43.4), (-119.2, 46.2)),
         ((-115.5, 48.4), (-118.8, 47.4)), ((-122.4, 43.2), (-122.7, 45.8)),
         ((-114.6, 46.5), (-117.4, 46.1)), ((-118.8, 44.0), (-120.6, 45.7)),
         ((-121.6, 48.2), (-122.9, 47.4)), ((-123.4, 43.8), (-124.2, 43.1)),
         ((-114.2, 44.4), (-116.8, 43.9))],
    18: [((-121.8, 41.2), (-122.1, 37.8)), ((-119.4, 35.4), (-121.6, 37.6)),
         ((-123.4, 40.8), (-124.0, 39.6)), ((-118.5, 34.8), (-117.2, 33.2)),
         ((-120.4, 39.4), (-121.5, 38.1)), ((-121.0, 36.8), (-122.2, 35.6)),
         ((-122.8, 39.4), (-123.6, 38.2))],
}

ALASKA_RIVER_SEEDS = [
    ((-141.5, 65.1), (-163.5, 62.6)),
    ((-148.5, 67.2), (-152.5, 64.9)),
    ((-156.5, 68.0), (-157.8, 64.8)),
    ((-152.0, 62.4), (-159.8, 60.4)),
    ((-144.2, 62.8), (-145.6, 60.5)),
    ((-154.0, 69.8), (-152.0, 68.2)),
    ((-148.5, 69.6), (-146.8, 68.2)),
    ((-158.8, 66.8), (-162.8, 65.6)),
    ((-159.2, 60.2), (-157.8, 58.6)),
]


def _make_branch(ax, p0, p1, color, depth, lw, rng, clip_patch, zorder=2):
    """Draw a sinuous branching river segment clipped strictly inside a basin."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    v = p1 - p0
    L = np.linalg.norm(v)
    if L < 1e-5:
        return
    u = v / L
    perp = np.array([-u[1], u[0]])

    n_pts = 9 if depth >= 2 else 5
    t = np.linspace(0.0, 1.0, n_pts)
    phase = rng.uniform(0, 2 * np.pi)
    freq = rng.uniform(1.2, 2.5)
    amp = L * rng.uniform(0.05, 0.14) * np.sin(np.pi * t)
    wiggle = amp * np.sin(freq * np.pi * t + phase)
    pts = p0[None, :] + t[:, None] * v[None, :] + wiggle[:, None] * perp[None, :]

    line, = ax.plot(
        pts[:, 0], pts[:, 1],
        color=color, linewidth=lw, alpha=0.95,
        solid_capstyle="round", solid_joinstyle="round",
        zorder=zorder,
    )
    line.set_clip_path(clip_patch)

    if depth <= 0:
        return

    n_children = 3 if depth >= 2 else 2
    for _ in range(n_children):
        idx = int(rng.integers(1, n_pts - 1))
        anchor = pts[idx]
        side = rng.choice([-1.0, 1.0])
        ang = side * rng.uniform(0.38, 1.18)
        ca, sa = np.cos(ang), np.sin(ang)
        rot = np.array([[ca, -sa], [sa, ca]])
        # Tributary points upstream away from outlet direction
        child_dir = rot @ (-u)
        child_len = L * rng.uniform(0.30, 0.56)
        child_start = anchor + child_dir * child_len
        _make_branch(ax, child_start, anchor, color, depth - 1, lw * 0.66, rng, clip_patch, zorder=zorder)


# ---------------------------------------------------------------------------
# Build Figure
# ---------------------------------------------------------------------------
def main():
    huc_colors, bar_09_color, ink_main, is_recolor = _resolve_colors()
    rng = np.random.default_rng(202604)

    fig = plt.figure(figsize=(10.34, 10.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel label 'b'
    # ------------------------------------------------------------------
    fig.text(
        0.056, 0.946, "b",
        fontsize=20, fontweight="bold", color="#000000",
        ha="left", va="top",
    )

    # ------------------------------------------------------------------
    # 1. Stacked Bar Chart (aligned in x with UpSet matrix below)
    # ------------------------------------------------------------------
    ax_bar = fig.add_axes([0.194, 0.376, 0.654, 0.398])
    ax_bar.set_facecolor("none")

    xs = np.array([0.0, 1.0, 2.0])
    group_keys = ["g1", "g2", "g3"]
    bar_width = 0.725

    bottoms = np.zeros(3)
    for huc_id in BAR_STACK_ORDER:
        vals = np.array([GROUP_COUNTS[gk][huc_id] for gk in group_keys], dtype=float)
        color = bar_09_color if (huc_id == 9 and not is_recolor) else huc_colors[huc_id]
        # Only draw segments with positive height
        mask = vals > 0
        if np.any(mask):
            ax_bar.bar(
                xs[mask], vals[mask], width=bar_width, bottom=bottoms[mask],
                color=color, edgecolor="none", linewidth=0.0, zorder=2,
            )
        bottoms += vals

    # Bold total labels right above each stacked bar
    for xi, tot in zip(xs, bottoms):
        ax_bar.text(
            xi, tot + 2.2, f"{int(round(tot))}",
            ha="center", va="bottom", fontsize=15.0, fontweight="bold", color="#000000",
        )

    ax_bar.set_xlim(-0.56, 2.56)
    ax_bar.set_ylim(0, 108)
    ax_bar.set_xticks([])
    ax_bar.set_yticks([0, 25, 50, 75, 100])
    ax_bar.tick_params(axis="y", labelsize=13.0, length=5, width=1.1, color="#000000", pad=6)
    ax_bar.set_ylabel("样本数量", fontsize=16, color="#000000", labelpad=10)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.1)
    ax_bar.spines["bottom"].set_linewidth(1.1)
    ax_bar.spines["left"].set_color("#000000")
    ax_bar.spines["bottom"].set_color("#000000")

    # ------------------------------------------------------------------
    # 2. UpSet Matrix (bottom-center, strictly aligned with ax_bar)
    # ------------------------------------------------------------------
    ax_upset = fig.add_axes([0.194, 0.130, 0.654, 0.205])
    ax_upset.set_facecolor("none")

    ax_upset.set_xlim(-0.56, 2.56)
    ax_upset.set_ylim(-0.5, 3.5)
    ax_upset.set_xticks([])
    ax_upset.set_yticks([])
    for sp in ax_upset.spines.values():
        sp.set_visible(False)

    # Subtle horizontal row guides from right of label to right edge
    for r in range(4):
        ax_upset.plot([0.0, 2.04], [r, r], color="#D6D9DC", linewidth=0.95, zorder=1)
        ax_upset.text(
            -0.12, r, ANALYSIS_LABELS[r],
            ha="right", va="center", fontsize=13.5, color="#000000",
        )

    dot_color = ink_main if is_recolor else "#000000"
    for xi, rows in zip(xs, GROUP_DOTS):
        ax_upset.plot(
            [xi, xi], [min(rows), max(rows)],
            color=dot_color, linewidth=2.4, zorder=3,
        )
        ax_upset.scatter(
            [xi] * len(rows), rows,
            s=410, color=dot_color, edgecolors="none", zorder=4,
        )

    # Vertical category label cleanly close to row labels
    fig.text(
        0.078, 0.232, "分析维度",
        rotation=90, ha="center", va="center", fontsize=16, color="#000000",
    )

    # Bottom paired-group bracket & caption
    bx0, bx1 = 0.0, 2.0
    ax_upset.plot([bx0, bx1], [-0.95, -0.95], color="#000000", linewidth=1.25, clip_on=False)
    ax_upset.plot([bx0, bx0], [-1.07, -0.83], color="#000000", linewidth=1.25, clip_on=False)
    ax_upset.plot([bx1, bx1], [-1.07, -0.83], color="#000000", linewidth=1.25, clip_on=False)
    ax_upset.text(
        1.0, -1.42, "联合分析组合",
        ha="center", va="center", fontsize=15.5, color="#000000", clip_on=False,
    )

    # ------------------------------------------------------------------
    # 3. Bottom-Right Marginal Horizontal Bars (strictly aligned in y)
    # ------------------------------------------------------------------
    ax_hbars = fig.add_axes([0.782, 0.130, 0.106, 0.205])
    ax_hbars.set_facecolor("none")

    y_rows = np.arange(4, dtype=float)
    hbar_color = ink_main if is_recolor else "#000000"
    ax_hbars.barh(
        y_rows, MARGINAL_TOTALS, height=0.62,
        color=hbar_color, edgecolor="none", zorder=2,
    )

    ax_hbars.set_ylim(-0.5, 3.5)
    ax_hbars.set_xlim(0, 195)
    ax_hbars.set_yticks([])
    ax_hbars.set_xticks([0, 150])
    ax_hbars.tick_params(axis="x", labelsize=12.5, length=5, width=1.1, color="#000000", pad=6)
    ax_hbars.set_xlabel("样本数量", fontsize=14.5, color="#000000", labelpad=5)

    ax_hbars.spines["top"].set_visible(False)
    ax_hbars.spines["right"].set_visible(False)
    ax_hbars.spines["left"].set_visible(False)
    ax_hbars.spines["bottom"].set_linewidth(1.1)
    ax_hbars.spines["bottom"].set_color("#000000")

    # ------------------------------------------------------------------
    # 4. Hydrologic Unit River-Network Inset Map (Contiguous US + Alaska)
    # ------------------------------------------------------------------
    ax_map = fig.add_axes([0.415, 0.412, 0.548, 0.515])
    ax_map.set_facecolor("none")
    ax_map.set_aspect("equal")
    for sp in ax_map.spines.values():
        sp.set_visible(False)
    ax_map.set_xticks([])
    ax_map.set_yticks([])

    # First draw white fill + thin charcoal outline for each HUC2 polygon
    clip_patches = {}
    for hid, poly_ll in HUC_POLYGONS_LONLAT.items():
        xy = _proj_pts(poly_ll)
        patch = mpatches.Polygon(
            xy, closed=True, facecolor="#FFFFFF",
            edgecolor="#262A30", linewidth=0.65, zorder=1.2,
        )
        ax_map.add_patch(patch)
        clip_patches[hid] = patch

    # Great Lakes water shapes (light crisp outline & pale slate fill)
    for lake_ll in GREAT_LAKES:
        xy = _proj_pts(lake_ll)
        lk = mpatches.Polygon(
            xy, closed=True, facecolor="#FFFFFF",
            edgecolor="#525862", linewidth=0.55, zorder=1.5,
        )
        ax_map.add_patch(lk)

    # Subtle internal state boundaries
    for sline in STATE_LINES:
        xy = _proj_pts(sline)
        ax_map.plot(
            xy[:, 0], xy[:, 1],
            color="#363B42", linewidth=0.45, alpha=0.58, zorder=1.4,
        )

    # Dendritic branching river networks colored strictly by hydrologic unit
    for hid, seeds in RIVER_SEEDS.items():
        cp = clip_patches[hid]
        col = huc_colors[hid]
        for p0_ll, p1_ll in seeds:
            p0_xy = _proj_pts([p0_ll])[0]
            p1_xy = _proj_pts([p1_ll])[0]
            _make_branch(ax_map, p0_xy, p1_xy, col, depth=3, lw=0.88, rng=rng, clip_patch=cp, zorder=2.1)

    # Re-stroke crisp dark basin borders lightly on top of clipped river tips
    for hid, poly_ll in HUC_POLYGONS_LONLAT.items():
        xy = _proj_pts(poly_ll)
        ax_map.plot(
            xy[:, 0], xy[:, 1],
            color="#1F2328", linewidth=0.62, zorder=2.8,
        )

    # Alaska inset (unit 19)
    ak_xy = _proj_alaska(ALASKA_MAIN_LONLAT)
    ak_patch = mpatches.Polygon(
        ak_xy, closed=True, facecolor="#FFFFFF",
        edgecolor="#1F2328", linewidth=0.65, zorder=1.2,
    )
    ax_map.add_patch(ak_patch)
    for isl in ALASKA_ISLANDS_LONLAT:
        ixy = _proj_alaska(isl)
        ip = mpatches.Polygon(
            ixy, closed=True, facecolor="#FFFFFF",
            edgecolor="#1F2328", linewidth=0.55, zorder=1.3,
        )
        ax_map.add_patch(ip)
    for p0_ll, p1_ll in ALASKA_RIVER_SEEDS:
        p0_xy = _proj_alaska([p0_ll])[0]
        p1_xy = _proj_alaska([p1_ll])[0]
        _make_branch(ax_map, p0_xy, p1_xy, huc_colors[19], depth=3, lw=0.78, rng=rng, clip_patch=ak_patch, zorder=2.1)
    ax_map.plot(ak_xy[:, 0], ak_xy[:, 1], color="#1F2328", linewidth=0.65, zorder=2.8)

    # White-on-color rectangular hydrologic unit badges (01..19); dark ink on bright yellow 06
    def _badge_text_color(hex_col):
        h = hex_col.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        return "#111111" if lum > 185 else "#FFFFFF"

    for hid, pos_ll in BADGE_POS_LONLAT.items():
        px, py = _proj_pts([pos_ll])[0]
        col = huc_colors[hid]
        tc = _badge_text_color(col)
        ax_map.text(
            px, py, f"{hid:02d}",
            ha="center", va="center", fontsize=11.8, fontweight="bold",
            color=tc, zorder=5,
            bbox=dict(boxstyle="square,pad=0.14", facecolor=col, edgecolor="none"),
        )

    ak_bx, ak_by = _proj_alaska([BADGE_POS_ALASKA_LONLAT])[0]
    ak_col = huc_colors[19]
    ax_map.text(
        ak_bx, ak_by, "19",
        ha="center", va="center", fontsize=11.8, fontweight="bold",
        color=_badge_text_color(ak_col), zorder=5,
        bbox=dict(boxstyle="square,pad=0.14", facecolor=ak_col, edgecolor="none"),
    )

    ax_map.set_xlim(-0.42, 0.445)
    ax_map.set_ylim(-0.415, 0.260)
    ax_map.text(
        0.02, 0.268, "水文分区单元",
        ha="center", va="bottom", fontsize=16, color="#000000",
    )

    # ------------------------------------------------------------------
    # Save output
    # ------------------------------------------------------------------
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
