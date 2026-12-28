import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse
import numpy as np
from scipy import ndimage
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# --- Robinson-like pseudocylindrical projection calibrated to reference ---
_LAT_NODES = np.array([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90], dtype=float)
# Smooth width profile matching reference flat poles (pole_w/eq_w ~ 0.405) and gentle equatorial curvature
_X_NODES = np.array([
    1.0000, 0.9982, 0.9935, 0.9852, 0.9735, 0.9585, 0.9400, 0.9182, 0.8928,
    0.8640, 0.8312, 0.7942, 0.7530, 0.7072, 0.6565, 0.6005, 0.5390, 0.4728, 0.4020,
], dtype=float)
_Y_NODES = np.array([
    0.0000, 0.0565, 0.1130, 0.1695, 0.2260, 0.2825, 0.3390, 0.3955, 0.4520,
    0.5085, 0.5645, 0.6200, 0.6750, 0.7295, 0.7835, 0.8375, 0.8915, 0.9458, 1.0000,
], dtype=float)

_X_INTERP = PchipInterpolator(_LAT_NODES, _X_NODES)
_Y_INTERP = PchipInterpolator(_LAT_NODES, _Y_NODES)
_INV_Y_INTERP = PchipInterpolator(_Y_NODES, _LAT_NODES)

# Globe half-width / half-height ratio matching reference (830 / 505 ~ 1.644)
GLOBE_ASPECT = 1.644
LON0 = -90.0  # center meridian (90°W)


def proj_fwd(lat_deg, lon_deg, lon0=LON0):
    """Forward projection: (lat, lon) in degrees -> (x, y) with y in [-1, 1], x in [-GLOBE_ASPECT, GLOBE_ASPECT]."""
    lat = np.asarray(lat_deg, dtype=float)
    dlon = ((np.asarray(lon_deg, dtype=float) - lon0 + 180.0) % 360.0) - 180.0
    # Keep exact +/-180 edges if passed explicitly
    dlon = np.where(np.isclose(np.asarray(lon_deg, dtype=float) - lon0, 180.0), 180.0, dlon)
    dlon = np.where(np.isclose(np.asarray(lon_deg, dtype=float) - lon0, -180.0), -180.0, dlon)
    alat = np.clip(np.abs(lat), 0.0, 90.0)
    x = GLOBE_ASPECT * (dlon / 180.0) * _X_INTERP(alat)
    y = np.sign(lat) * _Y_INTERP(alat)
    return x, y


def proj_inv(x, y, lon0=LON0):
    """Inverse projection: (x, y) -> (lat, lon, inside_mask)."""
    ay = np.abs(y)
    inside = ay <= 1.0
    ay_c = np.clip(ay, 0.0, 1.0)
    lat = np.sign(y) * _INV_Y_INTERP(ay_c)
    half_w = GLOBE_ASPECT * _X_INTERP(np.abs(lat))
    inside &= (np.abs(x) <= half_w)
    safe_hw = np.where(half_w > 1e-6, half_w, 1.0)
    dlon = 180.0 * (x / safe_hw)
    lon = lon0 + np.clip(dlon, -180.0, 180.0)
    lon = ((lon + 180.0) % 360.0) - 180.0
    return lat, lon, inside


def _periodic_fbm(nlat, nlon, seed, octaves):
    """Multi-scale Gaussian-filtered noise wrapped periodically along longitude."""
    rng = np.random.default_rng(seed)
    out = np.zeros((nlat, nlon), dtype=np.float32)
    amp_sum = 0.0
    for sig_lat, sig_lon, amp in octaves:
        noise = rng.standard_normal((nlat, nlon)).astype(np.float32)
        sm = ndimage.gaussian_filter(noise, sigma=(sig_lat, sig_lon), mode=("nearest", "wrap"))
        sm -= sm.mean()
        std = sm.std()
        if std > 1e-6:
            sm /= std
        out += amp * sm
        amp_sum += amp
    out /= max(amp_sum, 1e-6)
    return out


def _gauss_blob(lat_g, lon_g, clat, clon, slat, slon, amp=1.0, rot_deg=0.0):
    """Anisotropic spherical-like Gaussian blob accounting for longitude wrap & cos(lat)."""
    dlon = ((lon_g - clon + 180.0) % 360.0) - 180.0
    dlat = lat_g - clat
    dx = dlon * np.cos(np.radians(np.clip(clat, -75.0, 75.0)))
    dy = dlat
    if rot_deg != 0.0:
        th = np.radians(rot_deg)
        ct, st = np.cos(th), np.sin(th)
        rx = ct * dx + st * dy
        ry = -st * dx + ct * dy
        dx, dy = rx, ry
    return amp * np.exp(-0.5 * ((dx / slon) ** 2 + (dy / slat) ** 2))


def build_lunar_fields(nlat=460, nlon=920):
    """Synthesize realistic lunar albedo/relief and crustal magnetic field (0-199 nT)."""
    lats = np.linspace(-90.0, 90.0, nlat, dtype=np.float32)
    lons = np.linspace(-180.0, 180.0, nlon, dtype=np.float32)
    lon_g, lat_g = np.meshgrid(lons, lats)

    # 1. Base terrain & fractal albedo
    fbm_coarse = _periodic_fbm(nlat, nlon, 11, [(22, 28, 0.48), (9, 13, 0.34), (4.0, 5.2, 0.18)])
    fbm_fine = _periodic_fbm(nlat, nlon, 29, [(2.0, 2.6, 0.40), (0.9, 1.2, 0.35), (0.4, 0.5, 0.25)])

    albedo = 0.56 + 0.105 * fbm_coarse + 0.088 * fbm_fine
    height = 0.50 + 0.25 * fbm_coarse + 0.18 * fbm_fine

    # Major nearside lunar maria (darker smooth basaltic plains)
    maria = [
        # (clat, clon, slat, slon, depth, rot)
        (18.0, -52.0, 18.0, 16.0, 0.26, -20),   # Oceanus Procellarum N
        (2.0, -48.0, 14.0, 14.0, 0.22, 10),     # Oceanus Procellarum S
        (33.0, -16.0, 13.0, 15.0, 0.25, -10),   # Mare Imbrium
        (28.0, 17.5, 10.0, 11.0, 0.24, 5),      # Mare Serenitatis
        (8.5, 31.0, 9.5, 12.0, 0.23, -15),      # Sea of Tranquility (east-central basin)
        (17.0, 59.0, 6.0, 7.5, 0.24, 0),        # Mare Crisium
        (-8.0, 51.0, 10.0, 8.5, 0.20, 15),      # Mare Fecunditatis
        (-15.0, 35.0, 5.5, 5.5, 0.16, 0),       # Mare Nectaris
        (-24.0, -39.0, 7.0, 7.5, 0.20, 0),      # Mare Humorum
        (-21.0, -17.0, 10.0, 10.0, 0.19, 10),   # Mare Nubium
        (-10.0, -23.0, 7.0, 8.0, 0.19, 0),      # Mare Cognitum
        (-19.5, -93.0, 6.5, 6.5, 0.16, 0),      # Mare Orientale
        (56.0, -25.0, 7.0, 22.0, 0.18, 0),      # Mare Frigoris
        (42.0, 48.0, 7.0, 8.0, 0.14, 0),        # Lacus Somniorum / north
        (-53.0, -169.0, 24.0, 28.0, 0.14, -20), # South Pole-Aitken floor darkening
        (-36.0, -152.0, 7.0, 7.5, 0.08, 0),     # Apollo basin interior
    ]
    maria_mask = np.zeros_like(albedo)
    for clat, clon, slat, slon, depth, rot in maria:
        b = _gauss_blob(lat_g, lon_g, clat, clon, slat, slon, amp=depth, rot_deg=rot)
        maria_mask = np.maximum(maria_mask, b)

    # Organic coastline edges for maria
    coast = np.clip((maria_mask + 0.035 * fbm_coarse + 0.018 * fbm_fine) / 0.24, 0.0, 1.0)
    coast = coast ** 1.25
    albedo -= 0.23 * coast
    height -= 0.16 * coast

    # 2. Procedural craters (dense on highlands/farside, sparser in maria)
    rng = np.random.default_rng(77)
    n_craters = 1250
    for i in range(n_craters):
        # Latitude-uniform sampling on sphere
        u = rng.uniform(-1.0, 1.0)
        clat = np.degrees(np.arcsin(u))
        clon = rng.uniform(-180.0, 180.0)
        # Skip overly dense cratering in deep maria center
        iy = int((clat + 90.0) / 180.0 * (nlat - 1))
        ix = int((clon + 180.0) / 360.0 * (nlon - 1))
        if coast[iy, ix] > 0.65 and rng.random() < 0.72:
            continue

        rad_lat = rng.choice([0.9, 1.5, 2.3, 3.6, 5.5], p=[0.42, 0.28, 0.16, 0.10, 0.04]) * rng.uniform(0.8, 1.25)
        cosl = max(np.cos(np.radians(clat)), 0.25)
        rad_lon = rad_lat / cosl
        # Bounding box in grid indices
        ry = max(int(rad_lat * 2.2 / 180.0 * nlat), 2)
        rx = max(int(rad_lon * 2.2 / 360.0 * nlon), 2)
        y0, y1 = max(0, iy - ry), min(nlat, iy + ry + 1)
        x_idx = (np.arange(ix - rx, ix + rx + 1) % nlon)
        sub_lat = lat_g[y0:y1, :][:, x_idx]
        sub_lon = lon_g[y0:y1, :][:, x_idx]
        dlon = ((sub_lon - clon + 180.0) % 360.0) - 180.0
        r = np.sqrt(((sub_lat - clat) / rad_lat) ** 2 + ((dlon * cosl) / rad_lat) ** 2)

        bowl = -np.exp(-1.9 * (r ** 2)) * (r < 1.35)
        rim = 0.55 * np.exp(-18.0 * ((r - 0.98) ** 2))
        strength = rng.uniform(0.05, 0.15) * (1.0 - 0.45 * coast[iy, ix])
        dh = strength * (bowl + rim)
        height[y0:y1, x_idx] += dh
        albedo[y0:y1, x_idx] += 0.36 * strength * rim
        # Occasional faint bright young-crater ejecta halo
        if i % 19 == 0:
            halo = 0.09 * np.exp(-1.3 * (r ** 2))
            albedo[y0:y1, x_idx] += halo

    # Prominent ray craters (Tycho / Copernicus / Kepler / Jackson-like highlights)
    ray_craters = [
        (-43.3, -11.2, 3.8, 0.16),
        (9.7, -20.1, 3.2, 0.14),
        (8.1, -38.0, 2.2, 0.10),
        (22.0, -163.0, 2.6, 0.12),
        (-28.0, -172.0, 2.4, 0.10),
    ]
    for clat, clon, rad, amp in ray_craters:
        cosl = max(np.cos(np.radians(clat)), 0.3)
        dlon = ((lon_g - clon + 180.0) % 360.0) - 180.0
        r = np.sqrt(((lat_g - clat) / rad) ** 2 + ((dlon * cosl) / rad) ** 2)
        albedo += amp * np.exp(-0.45 * r)

    # Hillshade illumination from upper-left (crisp lunar relief contrast)
    gy, gx = np.gradient(height)
    shade = np.clip(0.5 + 4.4 * (gx * -0.75 + gy * 0.65), 0.14, 0.96)
    albedo = np.clip(albedo * (0.68 + 0.62 * shade), 0.10, 0.98)

    # 3. Crustal magnetic field intensity B (0 - 199 nT)
    mag_noise_c = _periodic_fbm(nlat, nlon, 105, [(4.2, 5.2, 0.45), (1.9, 2.4, 0.35), (0.85, 1.1, 0.20)])
    mag_noise_f = _periodic_fbm(nlat, nlon, 211, [(0.9, 1.1, 0.45), (0.45, 0.55, 0.35), (0.25, 0.30, 0.20)])
    raw_patch = np.clip(0.52 + 0.34 * mag_noise_c + 0.28 * mag_noise_f, 0.0, 1.35)

    # Spatial probability envelope reproducing iconic Nature Fig 1 anomaly clusters
    env = np.zeros_like(albedo)
    clusters = [
        # --- SPA basin rim & interior (strongest anomaly cluster!) ---
        (-28.0, -172.0, 14.0, 14.0, 1.25, -20),  # NW SPA rim
        (-42.0, -178.0, 13.0, 13.0, 1.18, -10),  # W SPA rim
        (-54.0, -170.0, 12.0, 14.0, 0.92, -30),  # SW SPA floor
        (-26.0, -148.0, 10.0, 12.0, 1.12, 20),   # N SPA rim
        (-30.0, -130.0, 9.0, 9.0, 1.15, -15),    # NE SPA rim (bright rust cluster!)
        (-46.0, -134.0, 10.0, 10.0, 0.85, 10),   # E Apollo crater rim
        (-68.0, -130.0, 12.0, 18.0, 0.72, -25),  # S SPA
        # --- Farside northern & mid-lat clusters (upper-left globe) ---
        (36.0, 174.0, 13.0, 16.0, 0.95, 25),
        (24.0, 165.0, 10.0, 13.0, 0.90, -15),
        (52.0, 152.0, 11.0, 18.0, 0.82, 10),
        (5.0, 166.0, 11.0, 14.0, 0.78, 0),
        (-10.0, 172.0, 12.0, 14.0, 0.86, 15),
        (16.0, -150.0, 10.0, 12.0, 0.72, -20),
        (-2.0, -164.0, 11.0, 13.0, 0.80, 10),
        # --- Central farside / antipodal scattered patches ---
        (-12.0, -108.0, 8.0, 10.0, 0.78, 0),
        (-38.0, -102.0, 9.0, 11.0, 0.74, -20),
        (-60.0, -78.0, 10.0, 15.0, 0.72, 15),
        (-42.0, -52.0, 9.0, 12.0, 0.62, 0),
        # --- North polar & upper-center bright spots ---
        (76.0, -102.0, 7.0, 18.0, 1.05, 0),
        (68.0, 158.0, 8.0, 18.0, 0.82, 0),
        (62.0, -50.0, 8.0, 16.0, 0.52, 0),
        # --- Nearside faint anomalies (Reiner Gamma, Descartes, Crisium, S highlands) ---
        (7.5, -59.0, 4.5, 5.5, 0.76, 20),        # Reiner Gamma
        (-9.0, 15.5, 5.0, 5.5, 0.56, 0),         # Descartes / Apollo 16
        (14.0, 48.0, 7.0, 8.5, 0.62, 0),         # Nearside E patches
        (-18.0, 32.0, 9.0, 11.0, 0.58, -10),
        (-32.0, 48.0, 11.0, 16.0, 0.76, 15),     # SE highlands cyan/tan clusters
        (-48.0, 22.0, 12.0, 18.0, 0.66, -10),
        (45.0, 58.0, 10.0, 12.0, 0.72, 20),      # NE limb
        (25.0, 72.0, 10.0, 11.0, 0.64, 0),
        (5.0, 76.0, 9.0, 10.0, 0.58, 0),
        # --- Weak global background scatter ---
        (0.0, -135.0, 42.0, 55.0, 0.28, 0),
        (0.0, 165.0, 45.0, 55.0, 0.28, 0),
        (-40.0, -90.0, 35.0, 65.0, 0.24, 0),
        (-10.0, 30.0, 38.0, 48.0, 0.22, 0),
    ]
    for clat, clon, slat, slon, amp, rot in clusters:
        env = np.maximum(env, _gauss_blob(lat_g, lon_g, clat, clon, slat, slon, amp=amp, rot_deg=rot))

    # Thresholded, clustered crustal field matching sharp speckly Nature appearance
    raw_b = env * (raw_patch ** 1.45)
    # Sharpen peaks while leaving low-field maria dark slate blue
    b_norm = np.clip((raw_b - 0.16) / 0.88, 0.0, 1.0)
    b_norm = b_norm ** 1.15
    # Add occasional pinpoint high-field cores inside strong envelopes
    pinpoints = np.clip((mag_noise_f - 0.75) * 1.4, 0.0, 1.0) * np.clip(env - 0.48, 0.0, 1.0)
    b_norm = np.clip(b_norm + 0.58 * pinpoints, 0.0, 1.0)

    # Extra very high peaks strictly along SPA rim & Apollo rim for deep rust accents
    rim_boost = (
        _gauss_blob(lat_g, lon_g, -30.0, -172.0, 9.0, 9.0, 0.44)
        + _gauss_blob(lat_g, lon_g, -29.0, -132.0, 7.0, 7.0, 0.48)
        + _gauss_blob(lat_g, lon_g, -46.0, -177.0, 8.0, 7.0, 0.42)
        + _gauss_blob(lat_g, lon_g, -43.0, -136.0, 6.5, 6.0, 0.36)
        + _gauss_blob(lat_g, lon_g, -36.0, -162.0, 7.0, 7.0, 0.36)
    ) * np.clip(mag_noise_f + 0.40, 0.0, 1.3)
    b_norm = np.clip(b_norm + 0.65 * rim_boost, 0.0, 1.0)

    return albedo, b_norm


def make_reference_cmap():
    """Exact Nature Fig 1 colorbar gradient sampled from 0 nT to 199 nT."""
    stops = [
        (0.000, "#8DA7D1"),
        (0.125, "#91ADD3"),
        (0.250, "#9AC8DE"),
        (0.375, "#B5E2E8"),
        (0.500, "#DAEDDF"),
        (0.625, "#E8E6BD"),
        (0.750, "#DCC89D"),
        (0.875, "#CFAD93"),
        (1.000, "#BF8F82"),
    ]
    return LinearSegmentedColormap.from_list("lunar_bfield", stops, N=256)


def make_map_anomaly_cmap():
    """Slightly richer anomaly ramp for blending over dark lunar slate-blue surface."""
    stops = [
        (0.00, "#506E9C"),
        (0.18, "#6FA6CD"),
        (0.34, "#8FD2DC"),
        (0.48, "#C6E2C5"),
        (0.62, "#E3C878"),
        (0.78, "#C9854B"),
        (0.92, "#9C5A37"),
        (1.00, "#7A432C"),
    ]
    return LinearSegmentedColormap.from_list("lunar_bfield_map", stops, N=256)


def render_projected_globe(albedo, b_norm, recolor_cmap=None, img_h=620, img_w=1040):
    """Project (lat, lon) albedo & magnetic field directly onto the Robinson-like pixel grid."""
    pad_x = 1.015
    pad_y = 1.015
    xs = np.linspace(-GLOBE_ASPECT * pad_x, GLOBE_ASPECT * pad_x, img_w)
    ys = np.linspace(pad_y, -pad_y, img_h)  # top row = +y (+90°N)
    x_grid, y_grid = np.meshgrid(xs, ys)

    lat_g, lon_g, inside = proj_inv(x_grid, y_grid, lon0=LON0)

    nlat, nlon = albedo.shape
    row_f = (lat_g + 90.0) / 180.0 * (nlat - 1)
    col_f = ((lon_g + 180.0) % 360.0) / 360.0 * (nlon - 1)

    alb_p = ndimage.map_coordinates(albedo, [row_f, col_f], order=1, mode="nearest")
    b_p = ndimage.map_coordinates(b_norm, [row_f, col_f], order=1, mode="nearest")

    if recolor_cmap is not None:
        # Theme-recolor mode: map combined albedo + magnetic intensity vividly across target cmap
        val = np.clip(0.18 + 0.34 * alb_p + 0.62 * b_p, 0.0, 1.0)
        cmap_rgb = recolor_cmap(val)[..., :3]
        shade = 0.72 + 0.42 * alb_p
        rgb = np.clip(cmap_rgb * shade[..., None], 0.0, 1.0)
    else:
        # Exact reference appearance: dark slate-blue lunar globe + semi-transparent magnetic overlay
        low_col = np.array([0x2B, 0x35, 0x5E], dtype=np.float32) / 255.0   # deep mare navy-slate
        mid_col = np.array([0x4C, 0x58, 0x82], dtype=np.float32) / 255.0   # highland slate-blue
        hi_col = np.array([0x8A, 0x93, 0xA4], dtype=np.float32) / 255.0    # crisp bright crater rims / rays

        t1 = np.clip((alb_p - 0.14) / 0.42, 0.0, 1.0)[..., None]
        t2 = np.clip((alb_p - 0.55) / 0.34, 0.0, 1.0)[..., None]
        base_rgb = low_col * (1.0 - t1) + mid_col * t1
        base_rgb = base_rgb * (1.0 - t2) + hi_col * t2

        # Apply subtle low-field bluish tint + vivid clustered anomaly hues
        anom_cmap = make_map_anomaly_cmap()
        anom_rgb = anom_cmap(b_p)[..., :3]
        # Alpha rises steeply once b_norm > ~0.06 so maria stay crisp navy-blue while anomalies pop
        alpha = np.clip((b_p - 0.04) / 0.48, 0.0, 0.94) ** 0.88
        # Modulate anomaly slightly by underlying topography so it reads like real surface overlay
        topo_mod = 0.68 + 0.50 * np.clip(alb_p, 0.2, 0.96)
        anom_shaded = np.clip(anom_rgb * topo_mod[..., None], 0.0, 1.0)
        rgb = base_rgb * (1.0 - alpha[..., None]) + anom_shaded * alpha[..., None]

    # Smooth anti-aliased edge mask
    mask_f = ndimage.gaussian_filter(inside.astype(np.float32), sigma=0.65)
    rgba = np.ones((img_h, img_w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0.0, 1.0)
    rgba[..., 3] = np.clip(mask_f, 0.0, 1.0)

    extent = [-GLOBE_ASPECT * pad_x, GLOBE_ASPECT * pad_x, -pad_y, pad_y]
    return rgba, extent


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_palette = bool(pal_env or custom_env)
    use_cmap = bool(cmap_env)

    # Resolve colormaps & discrete accent colors
    recolor_cmap = None
    if use_cmap:
        recolor_cmap = plt.get_cmap(cmap_env)
        cb_cmap = recolor_cmap
    elif use_palette:
        pal = get_palette("auto")
        cb_cmap = LinearSegmentedColormap.from_list("pal_cmap", pal[:min(6, len(pal))], N=256)
        recolor_cmap = cb_cmap
    else:
        cb_cmap = make_reference_cmap()

    if use_palette:
        pal = get_palette("auto")
        c_ce6 = pal[0]
        c_luna = pal[1] if len(pal) > 1 else "#FF9D00"
        c_apollo_oval = pal[2] if len(pal) > 2 else "#F5E942"
        c_dot = "#FFFFFF"
    else:
        c_ce6 = "#D92121"
        c_luna = "#FFA200"
        c_apollo_oval = "#F3E84A"
        c_dot = "#FFFFFF"

    # Build synthetic lunar surface & magnetic anomaly fields
    albedo, b_norm = build_lunar_fields(nlat=460, nlon=920)
    globe_rgba, extent = render_projected_globe(albedo, b_norm, recolor_cmap=recolor_cmap, img_h=620, img_w=1040)

    # Exact canvas matching 1055x535 (ar = 1.972)
    fig = plt.figure(figsize=(10.55, 5.35), facecolor="#FFFFFF")
    # Globe axis occupying exact visual footprint left-center
    ax = fig.add_axes([0.044, 0.054, 0.808, 0.938])
    ax.set_facecolor("none")

    ax.imshow(globe_rgba, extent=extent, origin="upper", interpolation="bilinear", zorder=1)

    # Build exact globe boundary polygon for clipping overlays cleanly at the rim
    from matplotlib.patches import Polygon
    lat_edge = np.linspace(-90.0, 90.0, 120)
    ex_r, ey_r = proj_fwd(lat_edge, np.full_like(lat_edge, LON0 + 180.0), lon0=LON0)
    ex_l, ey_l = proj_fwd(lat_edge[::-1], np.full_like(lat_edge, LON0 - 180.0), lon0=LON0)
    globe_poly = Polygon(np.column_stack([np.concatenate([ex_r, ex_l]), np.concatenate([ey_r, ey_l])]),
                         closed=True, facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(globe_poly)

    # Crisp gray graticule lines (every 30° lat and 30° lon)
    grid_color = "#6E737D"
    lat_dense = np.linspace(-90.0, 90.0, 240)
    for lon in np.arange(LON0 - 180.0, LON0 + 180.0 + 0.1, 30.0):
        gx, gy = proj_fwd(lat_dense, np.full_like(lat_dense, lon), lon0=LON0)
        lw = 1.45 if np.isclose(abs(lon - LON0), 180.0) else 1.05
        ax.plot(gx, gy, color=grid_color, lw=lw, alpha=0.92, solid_capstyle="round", zorder=2)

    lon_dense = np.linspace(LON0 - 180.0, LON0 + 180.0, 240)
    for lat in np.arange(-90.0, 90.1, 30.0):
        gx, gy = proj_fwd(np.full_like(lon_dense, lat), lon_dense, lon0=LON0)
        lw = 1.55 if abs(lat) == 90.0 else 1.05
        ax.plot(gx, gy, color=grid_color, lw=lw, alpha=0.94, solid_capstyle="round", zorder=2)

    # Outer dashed white ellipse: South Pole-Aitken (SPA) basin (clipped cleanly at globe rim)
    spa_ellipse = Ellipse(
        xy=(-0.600, -0.680),
        width=0.92,
        height=1.18,
        angle=35.0,
        fill=False,
        edgecolor="#FFFFFF",
        linewidth=2.3,
        linestyle=(0, (4.2, 3.0)),
        zorder=4,
    )
    ax.add_patch(spa_ellipse)
    spa_ellipse.set_clip_path(globe_poly)

    # Inner dashed yellow ellipse: Apollo crater inside SPA basin
    apollo_ellipse = Ellipse(
        xy=(-0.575, -0.450),
        width=0.28,
        height=0.33,
        angle=24.0,
        fill=False,
        edgecolor=c_apollo_oval,
        linewidth=2.2,
        linestyle=(0, (3.2, 2.2)),
        zorder=5,
    )
    ax.add_patch(apollo_ellipse)

    # Arrows & Chinese basin/crater annotations (clean normal weight, crisp legibility)
    # 1. South Pole-Aitken basin label + white arrow
    ax.annotate(
        "南极-艾特肯盆地",
        xy=(-0.805, -0.220),
        xytext=(-1.045, 0.085),
        color="#FFFFFF",
        fontsize=12.5,
        ha="center",
        va="center",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color="#FFFFFF",
            lw=1.7,
            shrinkA=4,
            shrinkB=2,
        ),
        zorder=8,
    )

    # 2. Apollo crater label + yellow arrow
    ax.annotate(
        "阿波罗撞击坑",
        xy=(-0.428, -0.448),
        xytext=(-0.210, -0.325),
        color=c_apollo_oval,
        fontsize=12.5,
        ha="left",
        va="center",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color=c_apollo_oval,
            lw=1.8,
            shrinkA=3,
            shrinkB=2,
        ),
        zorder=8,
    )

    # --- Real lunar landing site coordinates (lat, lon_east) ---
    # Chang'e-5: white asterisk star
    ce5_x, ce5_y = proj_fwd(43.06, -51.92, lon0=LON0)
    ax.plot(ce5_x, ce5_y, marker=(6, 2, 0), markersize=10.5, markerfacecolor="#FFFFFF",
            markeredgecolor="#FFFFFF", markeredgewidth=1.35, linestyle="none", zorder=7)
    ax.text(ce5_x, ce5_y - 0.068, "嫦娥五号", color="#FFFFFF", fontsize=12.0,
            ha="center", va="top", zorder=8)

    # Chang'e-6: red 5-pointed star with thin crisp white border
    ce6_x, ce6_y = proj_fwd(-41.64, -153.99, lon0=LON0)
    ax.plot(ce6_x, ce6_y, marker="*", markersize=14.0, markerfacecolor=c_ce6,
            markeredgecolor="#FFFFFF", markeredgewidth=0.95, linestyle="none", zorder=9)
    ax.text(ce6_x + 0.02, ce6_y - 0.072, "嫦娥六号", color="#FFFFFF", fontsize=12.0,
            ha="center", va="top", zorder=9)

    # Apollo sites: white circles
    apollo_sites = [
        ("阿波罗15", 26.13, 3.63, (-0.015, 0.055), "center", "bottom"),
        ("阿波罗17", 20.19, 30.77, (0.010, 0.055), "center", "bottom"),
        ("阿波罗12", -3.01, -23.42, (-0.015, 0.052), "center", "bottom"),
        ("阿波罗14", -3.65, -17.47, (0.005, -0.058), "center", "top"),
        ("阿波罗11", 0.67, 23.47, (-0.015, 0.054), "center", "bottom"),
        ("阿波罗16", -8.97, 15.50, (0.015, -0.058), "center", "top"),
    ]
    for label, lat, lon, (dx, dy), ha, va in apollo_sites:
        sx, sy = proj_fwd(lat, lon, lon0=LON0)
        ax.plot(sx, sy, marker="o", markersize=7.4, markerfacecolor=c_dot,
                markeredgecolor=c_dot, markeredgewidth=0.5, linestyle="none", zorder=7)
        ax.text(sx + dx, sy + dy, label, color="#FFFFFF", fontsize=11.0,
                ha=ha, va=va, zorder=8)

    # Luna sites: orange squares (zero overlap between markers & labels)
    luna_sites = [
        ("月球24", 12.71, 62.21, (-0.015, 0.056), "center", "bottom"),
        ("月球20", 3.57, 56.50, (0.060, 0.000), "left", "center"),
        ("月球16", -0.68, 56.30, (-0.015, -0.058), "center", "top"),
    ]
    for label, lat, lon, (dx, dy), ha, va in luna_sites:
        sx, sy = proj_fwd(lat, lon, lon0=LON0)
        ax.plot(sx, sy, marker="s", markersize=7.0, markerfacecolor=c_luna,
                markeredgecolor="#2A2F42", markeredgewidth=0.4, linestyle="none", zorder=7)
        ax.text(sx + dx, sy + dy, label, color="#FFFFFF", fontsize=11.0,
                ha=ha, va=va, zorder=8)

    # --- Coordinate labels outside globe boundary ---
    lat_labels = [(60, "60°N"), (30, "30°N"), (0, "0°"), (-30, "30°S"), (-60, "60°S")]
    for lat, txt in lat_labels:
        lx, ly = proj_fwd(lat, LON0 - 180.0, lon0=LON0)
        ax.text(lx - 0.065, ly, txt, color="#1A1A1A", fontsize=11.8,
                ha="right", va="center", clip_on=False)

    # Bottom longitude labels spaced cleanly across the flat bottom pole edge (matching original!)
    lon_labels = [
        (-0.66, "270°W"),
        (-0.04, "90°W"),
        (0.58, "90°E"),
    ]
    for lx, txt in lon_labels:
        ax.text(lx, -1.036, txt, color="#1A1A1A", fontsize=11.8,
                ha="center", va="top", clip_on=False)

    pad_x, pad_y = 1.015, 1.015
    ax.set_xlim(-GLOBE_ASPECT * pad_x, GLOBE_ASPECT * pad_x)
    ax.set_ylim(-pad_y, pad_y)
    ax.set_aspect("equal")
    ax.axis("off")

    # --- Right-side compact vertical colorbar (matching reference proportions) ---
    cb_ax = fig.add_axes([0.890, 0.376, 0.044, 0.252])
    grad = np.linspace(1.0, 0.0, 256)[:, None]
    cb_ax.imshow(grad, aspect="auto", cmap=cb_cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_visible(False)

    cb_ax.text(1.16, 0.99, "199 nT", transform=cb_ax.transAxes, color="#1A1A1A",
               fontsize=11.8, ha="left", va="top")
    cb_ax.text(1.16, 0.01, "0 nT", transform=cb_ax.transAxes, color="#1A1A1A",
               fontsize=11.8, ha="left", va="bottom")

    # Keep exact 1055x535 aspect ratio (do not distort with tight cropping of whitespace)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
