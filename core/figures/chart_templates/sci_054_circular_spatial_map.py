import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _resolve_colors():
    """Return (low_hex, mid_hex, high_hex, land_hex) honoring NMA env vars."""
    default_low = "#65B156"
    default_mid = "#FBEE35"
    default_high = "#CD2830"
    land_hex = "#EFEFEE"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            low_c, mid_c, high_c = pal[0], pal[1], pal[2]
        elif len(pal) == 2:
            low_c, mid_c, high_c = pal[0], "#F5D033", pal[1]
        else:
            low_c, mid_c, high_c = default_low, default_mid, default_high
        if cmap_name:
            try:
                cm = plt.get_cmap(cmap_name)

                def _rgba_hex(rgba):
                    return "#{:02X}{:02X}{:02X}".format(
                        int(round(rgba[0] * 255)),
                        int(round(rgba[1] * 255)),
                        int(round(rgba[2] * 255)),
                    )

                low_c = pal[0]
                mid_c = _rgba_hex(cm(0.55))
                high_c = pal[1] if len(pal) >= 2 else _rgba_hex(cm(0.90))
            except Exception:
                pass
        return low_c, mid_c, high_c, land_hex

    if cmap_name:
        try:
            cm = plt.get_cmap(cmap_name)

            def _rgba_hex(rgba):
                return "#{:02X}{:02X}{:02X}".format(
                    int(round(rgba[0] * 255)),
                    int(round(rgba[1] * 255)),
                    int(round(rgba[2] * 255)),
                )

            return _rgba_hex(cm(0.20)), _rgba_hex(cm(0.58)), _rgba_hex(cm(0.90)), land_hex
        except Exception:
            pass

    return default_low, default_mid, default_high, land_hex


def _europe_polygons():
    """Carefully proportioned European vector polygons in [0,100]x[0,100] (origin bottom-left)."""
    # Iceland (NW corner)
    iceland = [
        (5.5, 86.2), (6.8, 87.6), (8.2, 87.8), (8.8, 86.6), (9.8, 87.4),
        (11.4, 87.8), (12.6, 86.6), (13.8, 87.2), (14.8, 86.2), (15.5, 84.4),
        (15.2, 82.6), (14.0, 81.2), (12.4, 79.8), (10.4, 79.3), (8.6, 79.8),
        (7.4, 80.8), (6.4, 81.8), (6.6, 83.0), (5.2, 83.5), (5.0, 84.7),
        (6.4, 85.1),
    ]

    # Ireland
    ireland = [
        (10.6, 56.2), (12.2, 57.5), (13.8, 57.6), (14.8, 56.4), (14.6, 54.4),
        (15.3, 52.6), (14.8, 50.6), (13.4, 49.0), (11.2, 48.2), (9.8, 49.0),
        (9.6, 50.4), (10.5, 51.6), (9.9, 53.0), (10.2, 54.4), (9.6, 55.3),
    ]

    # Great Britain (wider Scotland highlands, East Anglia bulge, Cornwall peninsula)
    britain = [
        # Scotland N/NW
        (17.8, 67.2), (19.6, 67.6), (21.6, 67.4), (21.8, 66.0), (20.2, 64.6),
        (21.4, 63.8), (22.6, 63.0), (22.4, 61.0), (20.8, 59.8), (21.6, 58.2),
        # NE England -> East Anglia -> Kent
        (22.2, 56.2), (22.8, 54.0), (24.0, 52.2), (25.2, 51.4), (25.4, 49.8),
        (24.2, 48.8), (24.6, 47.4), (22.8, 46.6), (20.8, 46.2), (19.2, 45.8),
        # Cornwall -> Wales -> Irish Sea -> West Scotland
        (17.4, 45.0), (15.4, 43.8), (15.1, 44.6), (16.8, 46.2), (18.4, 47.0),
        (17.4, 48.0), (16.0, 48.8), (16.0, 50.2), (17.4, 51.0), (17.8, 52.8),
        (18.2, 54.6), (17.6, 56.2), (18.2, 57.6), (17.2, 59.0), (16.6, 61.0),
        (16.8, 63.2), (16.2, 65.2),
    ]
    hebrides = [(15.0, 64.8), (15.6, 65.8), (16.2, 65.0), (15.6, 63.2)]
    orkney = [(21.2, 68.8), (22.1, 69.3), (22.4, 68.4), (21.6, 68.0)]

    # Iberia + France + Central/Eastern Europe + Italy + Balkans + Greece + Anatolia
    eurasia = [
        # Portugal West coast (straight vertical-ish Atlantic face)
        (2.2, 11.4), (2.7, 14.8), (3.4, 18.2), (4.0, 21.6), (3.8, 24.4),
        # Galicia & Cantabrian coast (Bay of Biscay south)
        (4.8, 26.6), (7.2, 26.8), (10.4, 26.4), (13.8, 26.0), (16.8, 25.8),
        (18.0, 26.6),
        # French Atlantic coast -> unmistakable Brittany nose
        (18.0, 29.6), (17.2, 32.6), (15.8, 34.4), (13.2, 35.4), (12.8, 36.6),
        (14.6, 37.6), (16.8, 37.6), (17.8, 38.8), (17.6, 40.2),
        # Normandy -> Dover -> Benelux -> Germany North Sea
        (19.6, 40.8), (22.0, 41.4), (24.4, 42.8), (26.2, 44.6), (27.8, 46.6),
        (29.0, 48.2), (30.6, 48.6), (31.8, 49.6),
        # Jutland (Denmark) sticking up cleanly
        (31.8, 51.8), (32.0, 54.4), (33.0, 56.2), (34.2, 55.8), (34.6, 53.6),
        (34.2, 51.2), (35.4, 50.2),
        # Baltic South coast (Germany, Poland, Baltics)
        (37.4, 50.0), (39.8, 50.8), (42.0, 51.8), (44.0, 52.8), (45.8, 53.8),
        (47.2, 55.2), (47.4, 57.6), (47.8, 59.8), (49.4, 60.4), (50.6, 59.0),
        (51.8, 60.8), (52.8, 62.6), (54.4, 63.6),
        # Eastern edge (Belarus/Ukraine/Moldova/Romania/Danube Delta)
        (56.0, 62.6), (56.6, 59.6), (56.2, 56.0), (55.2, 52.2), (54.2, 48.6),
        (53.4, 45.2), (53.6, 42.4), (55.2, 40.4), (57.8, 39.2), (60.6, 38.0),
        (63.4, 36.6), (65.8, 34.8), (67.6, 32.8), (68.2, 30.8), (67.2, 28.8),
        # Bulgaria/Black Sea West coast -> Bosporus strait
        (65.6, 26.8), (65.2, 24.4), (65.8, 22.4), (67.4, 21.8),
        # Anatolia (Turkey) - sharp realistic trapezoid
        (69.8, 22.6), (72.6, 23.6), (76.0, 24.4), (79.6, 24.8), (83.2, 24.4),
        (86.4, 23.4), (89.4, 22.2), (91.4, 20.6), (92.2, 18.8),
        (91.2, 17.0), (89.0, 15.6), (86.4, 14.4),
        # South Turkey coast (flat-concave Med shore)
        (83.6, 13.8), (80.8, 12.8), (78.4, 13.0), (76.2, 13.8), (73.8, 13.4),
        (71.4, 13.6), (69.0, 14.2), (67.4, 15.4),
        # Aegean East coast of Turkey
        (66.8, 17.2), (66.6, 19.2), (65.2, 20.0),
        # Thrace -> Halkidiki -> Greece peninsula -> Peloponnese
        (63.0, 19.6), (60.8, 18.4), (59.2, 16.6), (58.2, 14.4), (57.2, 12.6),
        (56.0, 11.4), (55.2, 9.6), (53.6, 9.4), (52.6, 11.2), (51.8, 13.4),
        # Albania -> Croatia (Adriatic East coast, narrower crisp Adriatic gulf)
        (50.8, 15.8), (49.6, 18.4), (48.0, 20.8), (45.8, 23.0), (43.4, 24.6),
        (41.6, 25.0),
        # Italy Adriatic coast -> unmistakable diagonal boot (Puglia heel & Calabria toe)
        (40.8, 23.4), (42.2, 21.0), (44.0, 18.6), (45.8, 16.2), (47.8, 13.8),
        (49.6, 11.6), (48.6, 10.6), (46.8, 12.2), (46.0, 13.0), (45.6, 10.4),
        (44.8, 8.2), (43.4, 7.6), (42.6, 9.6),
        # Italy Tyrrhenian coast -> Liguria -> French Riviera
        (41.6, 12.2), (39.6, 15.0), (37.6, 17.8), (35.8, 20.8), (34.4, 23.2),
        (32.4, 24.2), (30.2, 23.0), (28.0, 22.4), (25.8, 22.2), (24.0, 21.2),
        # Gulf of Lion -> Catalonia -> Spanish Med coast -> Gibraltar -> Algarve
        (22.6, 19.4), (20.8, 17.8), (18.8, 16.0), (17.2, 13.8), (15.8, 11.2),
        (14.0, 9.2), (11.4, 8.6), (8.6, 8.8), (5.8, 9.6), (3.4, 10.6),
    ]

    # Scandinavia (Norway + Sweden + Finland with crisp wide Gulf of Bothnia & straighter east border)
    scandinavia = [
        # Norway SW -> jagged West coast -> North Cape
        (32.4, 59.6), (31.0, 62.0), (30.6, 65.2), (31.4, 68.4), (32.8, 71.8),
        (34.4, 75.2), (36.2, 78.6), (38.0, 82.0), (39.8, 85.4), (42.0, 88.6),
        (44.4, 91.6), (47.0, 93.8), (50.0, 94.8), (52.8, 94.4), (54.8, 92.4),
        # Kola edge -> Eastern Finland border down to Gulf of Finland
        (55.4, 88.8), (55.8, 84.8), (56.6, 80.8), (57.6, 76.8), (58.4, 72.8),
        (58.6, 69.0), (57.2, 66.2), (54.6, 65.0), (51.6, 64.8),
        # Finland West coast curving cleanly up Gulf of Bothnia
        (50.2, 66.6), (49.6, 70.0), (49.8, 73.6), (50.4, 77.2), (50.6, 80.6),
        (49.2, 83.0), (47.2, 83.0),
        # Sweden East coast down Gulf of Bothnia -> Stockholm -> Skane
        (46.2, 80.0), (45.2, 76.2), (44.4, 72.2), (43.4, 68.2), (42.6, 64.4),
        (41.8, 60.8), (40.4, 58.0), (38.8, 57.2), (37.6, 58.4), (37.0, 61.0),
        (35.6, 62.0), (34.0, 61.2),
    ]

    # Danish islands (Zealand & Funen) + Gotland
    zealand = [(36.0, 54.8), (37.2, 55.4), (37.8, 54.2), (36.8, 53.2), (35.4, 53.6)]
    gotland = [(44.4, 60.4), (45.0, 61.8), (45.6, 61.2), (45.0, 59.6)]

    # Mediterranean islands
    corsica = [(32.2, 19.6), (33.0, 20.4), (33.4, 18.8), (32.9, 17.2), (32.0, 17.6)]
    sardinia = [(31.4, 16.4), (32.8, 16.6), (33.4, 14.4), (32.8, 11.8), (31.4, 12.0), (30.8, 14.2)]
    sicily = [(38.8, 7.6), (41.8, 8.0), (43.4, 7.2), (42.8, 5.2), (40.4, 5.8), (38.4, 6.6)]
    crete = [(57.4, 6.2), (61.6, 6.0), (62.0, 5.0), (57.6, 5.2)]
    cyprus = [(79.2, 7.2), (81.4, 8.0), (81.0, 6.6), (79.0, 6.2)]
    mallorca = [(20.6, 12.6), (22.2, 13.2), (22.6, 12.0), (21.0, 11.6)]

    # Subtle coastal lagoon/lake cutouts for Scandinavian/Baltic authenticity
    cutouts = [
        # Gulf of Riga notch
        [(48.0, 58.6), (49.4, 59.2), (49.6, 57.6), (48.4, 57.2)],
        # Small Swedish lakes (Vänern / Vättern)
        [(39.8, 63.6), (41.0, 64.2), (41.2, 62.8), (40.0, 62.4)],
    ]

    return [
        iceland, ireland, britain, hebrides, orkney,
        eurasia, scandinavia, zealand, gotland,
        corsica, sardinia, sicily, crete, cyprus, mallorca,
    ], cutouts


def _generate_map_image(low_hex, mid_hex, high_hex, land_hex, size=1150, seed=2025):
    """Render ultra-delicate Nature-style European disturbance raster map."""
    rng = np.random.default_rng(seed)
    polys, cutouts = _europe_polygons()

    mask_img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask_img)

    def _to_px(poly):
        return [(x / 100.0 * (size - 1), (100.0 - y) / 100.0 * (size - 1)) for x, y in poly]

    for p in polys:
        draw.polygon(_to_px(p), fill=255)
    for c in cutouts:
        draw.polygon(_to_px(c), fill=0)

    mask = np.array(mask_img) > 127

    # Fine organic coastline perturbation (fjords, estuaries, bays)
    coast_dist = distance_transform_edt(mask)
    sea_dist = distance_transform_edt(~mask)
    rough = gaussian_filter(rng.standard_normal((size, size)), sigma=3.2)
    rough += 0.55 * gaussian_filter(rng.standard_normal((size, size)), sigma=1.15)
    edge_band = (coast_dist < 8.0) | (sea_dist < 6.0)
    signed = (coast_dist - sea_dist) + np.where(edge_band, rough * 3.1, 0.0)
    mask = signed > 0.3

    dist_in = distance_transform_edt(mask)

    # High-frequency fine grain + dendritic ridge texture (resembles real GIS rivers/wetlands)
    n_micro = gaussian_filter(rng.standard_normal((size, size)), sigma=0.45)
    n_fine = gaussian_filter(rng.standard_normal((size, size)), sigma=1.05)
    n_med = gaussian_filter(rng.standard_normal((size, size)), sigma=2.9)
    n_ridge_src = gaussian_filter(rng.standard_normal((size, size)), sigma=6.5)

    for arr in (n_micro, n_fine, n_med, n_ridge_src):
        arr /= (arr.std() + 1e-8)

    # Thin dendritic valley/ridge filaments
    dendritic = np.exp(-((n_ridge_src) / 0.24) ** 2)

    yy, xx = np.mgrid[0:size, 0:size]
    nx = xx / (size - 1) * 100.0
    ny = 100.0 - yy / (size - 1) * 100.0

    def _gauss2d(cx, cy, sx, sy, amp=1.0):
        return amp * np.exp(-(((nx - cx) / sx) ** 2 + ((ny - cy) / sy) ** 2) * 0.5)

    # Subtle alpine/highland green regions matching Nature original
    green_hubs = (
        _gauss2d(10.6, 83.6, 4.6, 3.6, 1.35) +     # Iceland
        _gauss2d(19.6, 62.8, 2.8, 4.2, 1.45) +     # Scottish Highlands
        _gauss2d(35.8, 69.2, 3.6, 8.8, 1.45) +     # Norway fjords & mountains
        _gauss2d(43.2, 81.8, 4.4, 8.2, 1.38) +     # North Norway / Lapland
        _gauss2d(49.2, 88.6, 4.2, 4.0, 1.10) +     # Far north Scandinavia
        _gauss2d(34.6, 28.4, 6.4, 2.6, 0.98) +     # Alps arc
        _gauss2d(10.8, 21.8, 4.0, 3.2, 0.72) +     # NW Iberia
        _gauss2d(8.4, 10.6, 1.8, 1.6, 0.85) +      # SW Spain (b)
        _gauss2d(11.8, 52.8, 2.2, 3.2, 0.78) +     # Ireland west
        _gauss2d(18.6, 49.4, 2.2, 3.4, 0.65) +     # Wales / Pennines
        _gauss2d(54.2, 36.2, 3.8, 2.6, 0.55) +     # Carpathians rim
        _gauss2d(79.6, 17.8, 2.0, 1.6, 0.75)       # Anatolia lake edge
    )

    # Subtle, localized high-disturbance (red/yellow) regions matching original
    red_hubs = (
        _gauss2d(67.2, 31.6, 2.2, 2.2, 1.32) +     # Danube delta (e)
        _gauss2d(56.4, 31.4, 4.4, 3.8, 0.78) +     # Carpathian / Danube plains
        _gauss2d(13.0, 53.0, 1.4, 1.8, 0.92) +     # Ireland central (c)
        _gauss2d(23.8, 50.8, 1.8, 2.6, 0.74) +     # East Anglia / Humber
        _gauss2d(28.0, 46.8, 2.2, 2.0, 0.62) +     # Rhine delta
        _gauss2d(21.4, 23.2, 2.4, 1.8, 0.58) +     # Rhone delta
        _gauss2d(37.4, 23.6, 3.0, 1.6, 0.55) +     # Po Valley
        _gauss2d(79.8, 17.6, 1.8, 1.5, 1.15) +     # Central Anatolia cluster
        _gauss2d(88.2, 20.6, 3.0, 2.2, 0.62) +     # Eastern Anatolia
        _gauss2d(33.2, 52.8, 1.4, 2.8, 0.58)       # Wadden / Denmark coast
    )

    # Delicate thin coastal fringe
    coastal = np.exp(-((dist_in - 1.0) / 2.2) ** 2) * (dist_in > 0)

    # Keep ~87% of interior clean pale grey (#EFEFEE) — authentic Nature airy elegance!
    presence = (
        0.46 * n_micro + 0.42 * n_fine + 0.28 * n_med
        + 0.42 * dendritic
        + 1.02 * green_hubs
        + 0.78 * red_hubs
        + 0.52 * coastal
    )

    rgb = np.full((size, size, 3), 255, dtype=np.uint8)
    land_rgb = np.array(_hex_to_rgb(land_hex), dtype=np.uint8)
    low_rgb = np.array(_hex_to_rgb(low_hex), dtype=np.uint8)
    mid_rgb = np.array(_hex_to_rgb(mid_hex), dtype=np.uint8)
    high_rgb = np.array(_hex_to_rgb(high_hex), dtype=np.uint8)

    rgb[mask] = land_rgb

    # High threshold for fine scattered specks inside grey continent
    active = mask & (presence > 1.56)

    # Class assignment: mostly green in alpine/northern hubs, red/yellow in deltas/plains
    class_field = (red_hubs - 0.88 * green_hubs) + 0.34 * n_med + 0.24 * n_fine
    is_low = active & (class_field < 0.05)
    is_mid = active & (class_field >= 0.05) & (class_field < 0.30)
    is_high = active & (class_field >= 0.30)

    # Soft translucent blend so tiny pixel specks look delicate and crisp like Nature raster plates
    strength = np.clip((presence - 1.48) / 0.95, 0.28, 0.88)

    for cond, col in [(is_low, low_rgb), (is_mid, mid_rgb), (is_high, high_rgb)]:
        w = strength[cond, None]
        blended = (w * col + (1.0 - w) * land_rgb).astype(np.uint8)
        rgb[cond] = blended

    return rgb


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00054.png"
    )

    low_c, mid_c, high_c, land_c = _resolve_colors()

    # Aspect ratio matching original 2295 x 1702 = 1.3484
    fig = plt.figure(figsize=(11.80, 8.55), dpi=240, facecolor="#FFFFFF")

    # ── Panel a: Main spatial map ──────────────────────────────────────────────
    ax_map = fig.add_axes([0.004, 0.010, 0.918, 0.980], facecolor="#FFFFFF")
    map_rgb = _generate_map_image(low_c, mid_c, high_c, land_c, size=1150, seed=2025)
    ax_map.imshow(map_rgb, extent=[0, 100, 0, 100], origin="upper", interpolation="bilinear")
    ax_map.set_xlim(0, 100)
    ax_map.set_ylim(0, 100)
    ax_map.set_aspect("equal")
    ax_map.axis("off")

    # Panel label 'a'
    fig.text(0.032, 0.938, "a", fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")

    # Four small hollow black inset boxes b, c, d, e matching original positions
    insets = [
        ("b", 7.2, 9.5, 0.95, 0.95, 1.45, 0.25),     # SW Iberia
        ("c", 12.8, 52.2, 0.95, 0.95, 1.55, 0.12),   # Central Ireland
        ("d", 32.0, 71.2, 0.95, 0.95, -1.65, 0.45),  # West Norway fjord
        ("e", 67.2, 31.4, 0.95, 0.95, 1.55, -0.30),  # Danube delta
    ]
    for lbl, x, y, w, h, dx, dy in insets:
        rect = Rectangle(
            (x - w / 2, y - h / 2), w, h,
            linewidth=1.05, edgecolor="#111111", facecolor="none", zorder=5
        )
        ax_map.add_patch(rect)
        ax_map.text(
            x + dx, y + dy, lbl,
            fontsize=9.5, fontweight="bold", color="#111111",
            va="center", ha="center", zorder=6
        )

    # ── Panel f: Stacked 100% bar chart (top right) ────────────────────────────
    ax_bar = fig.add_axes([0.630, 0.718, 0.350, 0.238], facecolor="#FFFFFF")
    categories = [
        "内陆低洼带",
        "滨海缓冲带",
        "高寒蓄水区",
        "山地稀疏带",
        "潮间过渡带",
        "高盐沉积区",
    ]
    low_vals = np.array([39.0, 64.0, 79.6, 88.0, 76.0, 96.0])
    mid_vals = np.array([11.0, 14.0, 6.8, 5.0, 24.0, 4.0])
    high_vals = np.array([50.0, 22.0, 13.6, 7.0, 0.0, 0.0])

    x = np.arange(len(categories))
    bw = 0.56
    ax_bar.bar(x, low_vals, width=bw, color=low_c, edgecolor="none", zorder=3)
    ax_bar.bar(x, mid_vals, bottom=low_vals, width=bw, color=mid_c, edgecolor="none", zorder=3)
    ax_bar.bar(x, high_vals, bottom=low_vals + mid_vals, width=bw, color=high_c, edgecolor="none", zorder=3)

    ax_bar.set_ylim(0, 103)
    ax_bar.set_xlim(-0.55, len(categories) - 0.45)
    ax_bar.set_yticks([20, 40, 60, 80, 100])
    ax_bar.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=9.2, color="#1F2937")
    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(categories, fontsize=8.9, color="#1F2937", rotation=38, ha="right", rotation_mode="anchor")
    ax_bar.set_ylabel("各类别区域面积占比 (%)", fontsize=9.3, color="#111827", labelpad=5)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(0.85)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["bottom"].set_linewidth(0.85)
    ax_bar.spines["bottom"].set_color("#222222")
    ax_bar.tick_params(axis="both", length=3.5, width=0.85, color="#222222", pad=3)

    # Panel label 'f'
    fig.text(0.562, 0.945, "f", fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")

    # ── Panel g: Exploded pie chart (mid right) ────────────────────────────────
    ax_pie = fig.add_axes([0.622, 0.302, 0.278, 0.292], facecolor="#FFFFFF")
    sizes = [6.8, 13.6, 79.6]
    pie_colors = [mid_c, high_c, low_c]
    explode = (0.20, 0.14, 0.0)

    ax_pie.pie(
        sizes,
        explode=explode,
        colors=pie_colors,
        startangle=142,
        counterclock=True,
        radius=0.92,
        wedgeprops=dict(linewidth=0.0, edgecolor="none"),
    )
    ax_pie.set_aspect("equal")
    ax_pie.set_xlim(-1.45, 1.55)
    ax_pie.set_ylim(-1.12, 1.12)
    ax_pie.axis("off")

    ax_pie.text(-1.18, 0.26, "6.8% ± 1.5%", fontsize=9.8, color="#111111", ha="right", va="center")
    ax_pie.text(-1.14, -0.34, "13.6% ± 3.0%", fontsize=9.8, color="#111111", ha="right", va="center")
    ax_pie.text(1.06, -0.02, "79.6% ± 7.0%", fontsize=9.8, color="#111111", ha="left", va="center")

    # Panel label 'g'
    fig.text(0.618, 0.562, "g", fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")

    # ── Bottom-right legend ────────────────────────────────────────────────────
    legend_handles = [
        Patch(facecolor=low_c, edgecolor="none", label="低扰动区"),
        Patch(facecolor=mid_c, edgecolor="none", label="中扰动区"),
        Patch(facecolor=high_c, edgecolor="none", label="高扰动区"),
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="扰动强度等级",
        loc="lower right",
        bbox_to_anchor=(0.915, 0.048),
        frameon=False,
        handlelength=1.9,
        handleheight=1.15,
        handletextpad=0.65,
        labelspacing=0.68,
        fontsize=9.6,
        title_fontsize=10.2,
    )
    leg._legend_box.align = "left"
    for txt in leg.get_texts():
        txt.set_color("#111111")
    leg.get_title().set_color("#111111")
    leg.get_title().set_fontweight("normal")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
