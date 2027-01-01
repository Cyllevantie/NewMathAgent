# -*- coding: utf-8 -*-
"""d00886: 三联南极冰架与冰盖厚度极地立体投影分布图 (1:1 独立纯代码复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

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


def polar_xy(lon_deg: np.ndarray, lat_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """South polar stereographic projection: 0 deg at top (+y), East clockwise (+x)."""
    lon = np.deg2rad(lon_deg)
    lat = np.asarray(lat_deg, dtype=np.float64)
    r = 2.0 * np.tan(np.deg2rad(90.0 + lat) * 0.5)
    return r * np.sin(lon), r * np.cos(lon)


def xy_to_lonlat(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Inverse South polar stereographic projection."""
    r = np.hypot(x, y)
    lat = 2.0 * np.rad2deg(np.arctan(0.5 * r)) - 90.0
    lon = np.rad2deg(np.arctan2(x, y))
    return lon, lat


def _subdivide_and_fractalize(pts_xy: np.ndarray, n_sub: int = 8, amp: float = 0.0085, seed: int = 42) -> np.ndarray:
    """Subdivide a closed polygon and add multi-scale deterministic fractal coastal roughness."""
    rng = np.random.default_rng(seed)
    p = np.vstack([pts_xy, pts_xy[0]])
    segs = []
    for i in range(len(pts_xy)):
        t = np.linspace(0.0, 1.0, n_sub, endpoint=False)[:, None]
        segs.append((1.0 - t) * p[i] + t * p[i + 1])
    out = np.vstack(segs)
    n = len(out)
    # Tangent & normal vectors
    prev_p = np.roll(out, 1, axis=0)
    next_p = np.roll(out, -1, axis=0)
    tang = next_p - prev_p
    norm_len = np.hypot(tang[:, 0], tang[:, 1])[:, None] + 1e-12
    normal = np.column_stack([-tang[:, 1], tang[:, 0]]) / norm_len
    # Periodic smooth noise via FFT harmonics
    freqs = np.fft.rfftfreq(n, d=1.0 / n)
    spec = np.zeros_like(freqs, dtype=np.complex128)
    mask = (freqs >= 8) & (freqs <= 160)
    m_cnt = mask.sum()
    phases = rng.uniform(0.0, 2.0 * np.pi, m_cnt)
    mags = (freqs[mask] ** (-1.15)) * rng.normal(1.0, 0.35, m_cnt)
    spec[mask] = mags * np.exp(1j * phases)
    disp = np.fft.irfft(spec, n=n)
    disp = disp / (np.std(disp) + 1e-12) * amp
    return out + normal * disp[:, None]


def _build_polys() -> dict[str, np.ndarray]:
    """Construct authentic Antarctica outer coastline, grounded ice-sheet, and residual West polygons."""
    # (lon_deg, lat_deg) going clockwise around Antarctica starting at 0 deg (top)
    outer_lonlat = np.array([
        # Queen Maud Land (0E -> 45E)
        (0.0, -70.0), (5.0, -70.0), (11.0, -70.0), (17.0, -70.0), (22.0, -70.3),
        (28.0, -70.2), (33.0, -69.5), (38.0, -69.2), (41.0, -68.4), (45.0, -67.8),
        # Enderby Land & Mac. Robertson Land (45E -> 75E)
        (48.0, -67.0), (51.5, -66.2), (55.0, -66.3), (58.0, -67.2), (61.5, -67.5),
        (65.5, -67.6), (68.5, -68.2), (69.8, -69.0), (71.5, -68.8), (74.2, -68.7),
        (76.0, -69.1), (78.5, -68.6),
        # Princess Elizabeth Land -> West Ice Shelf -> Wilkes Land (78E -> 140E)
        (81.5, -67.6), (84.5, -66.6), (87.5, -66.4), (91.0, -66.7), (95.0, -66.3),
        (98.5, -65.7), (101.5, -65.8), (104.5, -66.4), (108.0, -66.3), (111.0, -66.0),
        (114.5, -66.2), (118.0, -66.5), (121.0, -66.6), (124.5, -66.5), (128.0, -66.4),
        (131.5, -66.3), (134.5, -66.5), (138.0, -66.6), (141.0, -66.9),
        # George V Land -> Oates Land -> Victoria Land (141E -> 170E)
        (145.0, -67.4), (148.0, -68.0), (152.5, -68.4), (157.0, -69.2), (161.5, -70.1),
        (165.5, -70.8), (169.5, -71.3), (171.2, -72.0), (170.0, -73.4), (167.5, -74.6),
        (165.5, -75.8), (164.0, -77.1), (166.5, -77.8),
        # Ross Ice Shelf calving front (166E -> 158W)
        (171.0, -77.8), (176.0, -78.1), (180.0, -78.3), (-175.0, -78.5), (-169.5, -78.4),
        (-163.5, -78.1), (-158.0, -77.5),
        # Edward VII / Sulzberger / Marie Byrd Land (158W -> 110W)
        (-154.0, -76.9), (-149.5, -76.2), (-145.0, -75.5), (-140.5, -74.9), (-135.5, -74.5),
        (-131.0, -74.1), (-126.0, -73.7), (-121.0, -73.6), (-116.0, -73.6), (-111.5, -73.4),
        # Amundsen Sea / Pine Island / Thurston / Abbot (110W -> 85W)
        (-107.0, -73.2), (-102.5, -72.6), (-98.0, -72.0), (-95.0, -72.3), (-92.0, -72.9),
        (-88.0, -72.7), (-84.0, -72.5), (-79.5, -72.2),
        # Bellingshausen Sea / Alexander Island / Antarctic Peninsula West (85W -> 57W)
        (-76.0, -71.6), (-73.0, -70.6), (-70.0, -69.5), (-68.5, -68.0), (-67.0, -66.5),
        (-65.0, -65.2), (-62.2, -64.1), (-59.5, -63.5), (-57.2, -63.2),
        # Antarctic Peninsula East (Larsen C/B/A) (57W -> 62W)
        (-56.8, -64.2), (-58.8, -65.2), (-60.5, -66.2), (-61.2, -67.3), (-60.8, -68.6),
        (-61.2, -69.8), (-61.8, -71.2), (-61.2, -72.6), (-61.5, -73.9),
        # Ronne-Filchner Ice Shelf calving front (61W -> 34W)
        (-58.5, -75.0), (-54.0, -75.8), (-49.0, -76.5), (-43.5, -77.3), (-38.0, -77.7),
        (-33.5, -77.3),
        # Coats Land & western Queen Maud Land (33W -> 0)
        (-29.0, -76.3), (-24.5, -75.2), (-20.0, -73.9), (-16.0, -72.8), (-12.0, -71.7),
        (-8.0, -71.0), (-4.0, -70.4),
    ], dtype=np.float64)

    # Grounded ice sheet contour (retreats behind Filchner-Ronne, Ross, Amery, Larsen, Getz)
    grounded_lonlat = np.array([
        # Queen Maud Land (0E -> 45E)
        (0.0, -71.2), (5.0, -70.9), (11.0, -70.9), (17.0, -70.8), (22.0, -70.8),
        (28.0, -70.5), (33.0, -69.8), (38.0, -69.4), (41.0, -68.7), (45.0, -68.0),
        # Enderby Land -> Amery deep embayment (45E -> 78E)
        (48.0, -67.3), (51.5, -66.4), (55.0, -66.6), (58.0, -67.4), (61.5, -67.7),
        (65.5, -67.9), (68.0, -68.8), (68.4, -70.3), (68.8, -71.6), (70.0, -72.6),
        (71.5, -72.2), (72.6, -70.9), (73.5, -69.6), (76.0, -69.4), (78.5, -68.8),
        # Princess Elizabeth -> Wilkes Land (78E -> 141E)
        (81.5, -67.9), (84.5, -67.1), (87.5, -66.8), (91.0, -67.0), (95.0, -66.6),
        (98.5, -66.4), (101.5, -66.5), (104.5, -66.7), (108.0, -66.6), (111.0, -66.4),
        (114.5, -66.5), (118.0, -66.8), (121.0, -66.9), (124.5, -66.8), (128.0, -66.7),
        (131.5, -66.7), (134.5, -66.8), (138.0, -66.9), (141.0, -67.1),
        # George V -> Oates -> Victoria Land -> Transantarctic front (141E -> 165E)
        (145.0, -67.6), (148.0, -68.3), (152.5, -68.7), (157.0, -69.5), (161.5, -70.4),
        (165.5, -71.1), (169.5, -71.6), (170.5, -72.4), (169.2, -73.7), (166.5, -74.9),
        (164.0, -76.2), (162.5, -77.5), (161.5, -78.8), (160.8, -80.2), (161.5, -81.5),
        (164.0, -82.8), (168.5, -83.8), (175.0, -84.6), (-175.0, -85.1), (-165.0, -84.9),
        (-155.0, -84.2), (-148.0, -83.0), (-145.0, -81.5), (-147.0, -80.0), (-150.0, -78.8),
        # Marie Byrd Land & West Antarctica grounded (150W -> 90W)
        (-148.0, -77.3), (-143.0, -76.5), (-138.0, -75.8), (-133.0, -75.2), (-128.0, -74.9),
        (-123.0, -74.7), (-118.0, -74.8), (-113.0, -74.7), (-109.0, -74.6), (-105.0, -74.2),
        (-101.0, -73.5), (-96.5, -73.1), (-92.0, -73.6), (-87.5, -73.5), (-83.0, -73.4),
        (-78.5, -73.3),
        # Antarctic Peninsula grounded spine (78W -> 57W -> 66W)
        (-75.0, -72.4), (-71.5, -71.3), (-68.5, -70.0), (-67.4, -68.4), (-66.2, -66.8),
        (-64.2, -65.5), (-61.5, -64.4), (-58.8, -63.7), (-57.6, -63.5),
        (-58.2, -64.3), (-60.5, -65.5), (-62.5, -66.7), (-63.8, -68.0), (-63.5, -69.5),
        (-63.2, -71.0), (-62.8, -72.5), (-62.4, -74.0),
        # Deep Ronne-Filchner grounding line (62W -> 28W)
        (-64.0, -75.8), (-67.5, -77.2), (-73.0, -78.2), (-78.0, -79.4), (-80.5, -80.6),
        (-77.0, -81.8), (-69.0, -82.4), (-60.0, -82.6), (-51.0, -82.0), (-43.0, -81.2),
        (-36.0, -80.2), (-32.0, -78.9), (-28.5, -77.4),
        # Coats Land -> western Queen Maud Land (28W -> 0)
        (-25.0, -76.1), (-21.0, -74.8), (-17.5, -73.6), (-14.0, -72.7), (-10.0, -72.0),
        (-5.5, -71.6),
    ], dtype=np.float64)

    # Panel g: East Antarctica grounded sheet (West collapsed past Transantarctic / Pensacola line)
    east_lonlat = np.array([
        (0.0, -71.0), (5.0, -70.6), (11.0, -70.5), (17.0, -70.4), (22.0, -70.4),
        (28.0, -70.2), (33.0, -69.5), (38.0, -69.2), (41.0, -68.5), (45.0, -67.8),
        (48.0, -67.1), (51.5, -66.3), (55.0, -66.5), (58.0, -67.3), (61.5, -67.6),
        (65.5, -67.8), (68.0, -68.7), (68.4, -70.2), (68.8, -71.5), (70.0, -72.5),
        (71.5, -72.1), (72.6, -70.8), (73.5, -69.5), (76.0, -69.3), (78.5, -68.7),
        (81.5, -67.8), (84.5, -67.0), (87.5, -66.7), (91.0, -66.9), (95.0, -66.5),
        (98.5, -66.3), (101.5, -66.4), (104.5, -66.6), (108.0, -66.5), (111.0, -66.3),
        (114.5, -66.4), (118.0, -66.7), (121.0, -66.8), (124.5, -66.7), (128.0, -66.6),
        (131.5, -66.6), (134.5, -66.7), (138.0, -66.8), (141.0, -67.0),
        (145.0, -67.5), (148.0, -68.2), (152.5, -68.6), (157.0, -69.4), (161.5, -70.3),
        (165.5, -71.0), (169.5, -71.5), (170.5, -72.3), (169.2, -73.6), (166.5, -74.8),
        (164.0, -76.1), (162.5, -77.4), (161.5, -78.7), (160.8, -80.1), (161.5, -81.4),
        (164.0, -82.7), (168.5, -83.6), (176.0, -84.4), (-174.0, -84.8), (-162.0, -84.7),
        (-148.0, -84.2), (-135.0, -83.5), (-120.0, -82.8), (-105.0, -82.1), (-90.0, -81.6),
        (-74.0, -81.2), (-59.0, -80.9), (-48.0, -80.6), (-39.0, -79.8), (-33.0, -78.6),
        (-29.0, -77.3), (-25.0, -76.0), (-21.0, -74.7), (-17.5, -73.5), (-14.0, -72.6),
        (-10.0, -71.9), (-5.5, -71.4),
    ], dtype=np.float64)

    # Small residual West Antarctic dome visible in panel g (Marie Byrd Land highlands)
    west_cap_g = np.array([
        (-138.0, -76.3), (-132.0, -75.2), (-125.0, -74.8), (-119.0, -75.3),
        (-116.5, -76.5), (-118.5, -77.9), (-125.0, -78.6), (-132.5, -78.4), (-138.5, -77.5),
    ], dtype=np.float64)

    # Berkner Island grounded cap inside Ronne-Filchner
    berkner_lonlat = np.array([
        (-52.5, -78.1), (-48.0, -77.8), (-44.5, -78.4), (-43.5, -79.5),
        (-46.0, -80.3), (-50.5, -80.3), (-53.5, -79.5),
    ], dtype=np.float64)

    # Siple/Marie Byrd small peninsula cap near tip in panel g
    tip_cap_g = np.array([
        (-66.5, -67.8), (-65.0, -66.6), (-63.8, -66.4), (-64.4, -67.7),
        (-65.8, -68.9), (-67.4, -69.5), (-68.2, -68.8),
    ], dtype=np.float64)

    # Separate grounded Marie Byrd Land cap for panel f (more distinct embayment like reference)
    west_cap_f = np.array([
        (-147.0, -77.2), (-141.0, -75.6), (-132.0, -74.7), (-122.0, -74.6),
        (-112.0, -74.8), (-106.0, -75.6), (-105.5, -77.0), (-112.0, -78.4),
        (-123.0, -79.3), (-134.0, -79.5), (-143.0, -78.8),
    ], dtype=np.float64)

    outer_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(outer_lonlat[:, 0], outer_lonlat[:, 1])), n_sub=7, amp=0.0068, seed=11)
    grounded_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(grounded_lonlat[:, 0], grounded_lonlat[:, 1])), n_sub=7, amp=0.0058, seed=23)
    east_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(east_lonlat[:, 0], east_lonlat[:, 1])), n_sub=7, amp=0.0055, seed=31)
    west_cap_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(west_cap_g[:, 0], west_cap_g[:, 1])), n_sub=8, amp=0.0020, seed=43)
    west_cap_f_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(west_cap_f[:, 0], west_cap_f[:, 1])), n_sub=8, amp=0.0028, seed=47)
    berkner_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(berkner_lonlat[:, 0], berkner_lonlat[:, 1])), n_sub=6, amp=0.0018, seed=53)
    tip_cap_xy = _subdivide_and_fractalize(np.column_stack(polar_xy(tip_cap_g[:, 0], tip_cap_g[:, 1])), n_sub=6, amp=0.0015, seed=61)

    return {
        "outer": outer_xy,
        "grounded": grounded_xy,
        "east": east_xy,
        "west_cap": west_cap_xy,
        "west_cap_f": west_cap_f_xy,
        "berkner": berkner_xy,
        "tip_cap": tip_cap_xy,
    }


def _fbm2d(ny: int, nx: int, seed: int = 7, power: float = 2.1) -> np.ndarray:
    """Deterministic 2D fractional Brownian motion field scaled to [-1, 1]."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    f = np.hypot(fx, fy)
    spec = rng.normal(size=(ny, nx // 2 + 1)) + 1j * rng.normal(size=(ny, nx // 2 + 1))
    f_safe = np.where(f > 0, f, 1.0)
    amp = np.where(f > 0, f_safe ** (-power * 0.5), 0.0)
    field = np.fft.irfft2(spec * amp, s=(ny, nx))
    field -= field.mean()
    std = field.std() + 1e-12
    return np.clip(field / (2.6 * std), -1.0, 1.0)


def _raster_mask(poly_xy: np.ndarray, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    pts = np.column_stack([X.ravel(), Y.ravel()])
    return MplPath(poly_xy).contains_points(pts).reshape(X.shape)


def _build_fields(polys: dict[str, np.ndarray], grid_n: int = 380):
    lim = 0.54
    xs = np.linspace(-lim, lim, grid_n)
    ys = np.linspace(-lim, lim, grid_n)
    X, Y = np.meshgrid(xs, ys)
    dx = xs[1] - xs[0]
    LON, LAT = xy_to_lonlat(X, Y)

    outer_mask = _raster_mask(polys["outer"], X, Y)
    grounded_e = _raster_mask(polys["grounded"], X, Y)
    east_g = _raster_mask(polys["east"], X, Y)
    west_cap_g = _raster_mask(polys["west_cap"], X, Y)
    west_cap_f = _raster_mask(polys["west_cap_f"], X, Y)
    tip_cap_g = _raster_mask(polys["tip_cap"], X, Y)
    # Panel f keeps East + Peninsula + Marie Byrd separated by an open Amundsen/Ross bay (smooth curved cut, no hard meridian line)
    in_amundsen_cut = (LON < -84.0) & (LON > -152.0) & (LAT > -80.2 + 0.04 * (LON + 118.0))
    grounded_f = (grounded_e & ~in_amundsen_cut) | west_cap_f
    grounded_g = east_g | west_cap_g | tip_cap_g

    # Slight coastal shelf fringe just outside the polygon for authentic radar-map silhouette
    dist_out = distance_transform_edt(~outer_mask) * dx
    dist_in_f = distance_transform_edt(grounded_f) * dx
    dist_in_e = distance_transform_edt(grounded_e) * dx
    dist_in_g = distance_transform_edt(grounded_g) * dx
    dist_in_outer = distance_transform_edt(outer_mask) * dx

    # Multi-scale texture resembling ice-sheet bedrock & flow ridges (rich marbled basins!)
    fbm_low = _fbm2d(grid_n, grid_n, seed=101, power=2.45)
    fbm_mid = _fbm2d(grid_n, grid_n, seed=202, power=1.85)
    fbm_hi = _fbm2d(grid_n, grid_n, seed=303, power=1.30)
    tex = 0.56 * fbm_low + 0.30 * fbm_mid + 0.14 * fbm_hi
    ridge = _fbm2d(grid_n, grid_n, seed=409, power=2.20)

    # --- Ice-sheet thickness (m), 0..4000 ---
    def dome(lon0: float, lat0: float, sig: float, amp: float) -> np.ndarray:
        x0, y0 = polar_xy(np.array([lon0]), np.array([lat0]))
        return amp * np.exp(-0.5 * ((X - x0[0]) ** 2 + (Y - y0[0]) ** 2) / (sig ** 2))

    # Realistic major East & West Antarctic ice domes (Dome A, Dome C, Dome F, Ridge B, Vostok)
    sheet_domes = (
        dome(77.0, -80.5, 0.125, 3600.0)
        + dome(123.0, -75.0, 0.105, 3250.0)
        + dome(38.0, -77.5, 0.095, 2950.0)
        + dome(102.0, -78.2, 0.095, 1150.0)
        + dome(148.0, -76.5, 0.075, 1100.0)
        + dome(-115.0, -81.0, 0.090, 2200.0)
        + dome(-130.0, -77.0, 0.065, 1400.0)
        + dome(-66.0, -68.0, 0.032, 950.0)
    )
    sheet_domes = np.clip(sheet_domes, 0.0, 3950.0)

    # Build rich Bedmap2-like marbled thickness field (blue basins reach deep inside!)
    def _compose_sheet(dist_in: np.ndarray, scale_base: float = 3450.0) -> np.ndarray:
        prof = 1.0 - np.exp(-dist_in / 0.088)
        t = 0.42 * sheet_domes + 0.58 * scale_base * prof
        # Carve strong blue topographic basins (Lambert, Aurora, Wilkes, Recovery, Byrd)
        t -= dome(69.5, -73.0, 0.042, 1300.0)
        t -= dome(112.0, -71.5, 0.048, 950.0)
        t -= dome(158.0, -79.5, 0.042, 950.0)
        t -= dome(15.0, -74.5, 0.052, 850.0)
        t -= dome(-28.0, -80.5, 0.052, 950.0)
        # Strong multi-scale marbling so cerulean & slate-blue weave between white ridges
        t += tex * (1350.0 * np.sqrt(np.clip(prof, 0.08, 1.0)) + 260.0)
        t += np.abs(ridge) * 420.0 * prof - 220.0 * prof
        # Sharp dark Prussian-blue coastal band
        taper = np.clip((dist_in / 0.026) ** 0.62, 0.0, 1.0)
        return np.clip(t * taper + 260.0 * (1.0 - taper) * prof, 0.0, 4050.0)

    thickness_e = _compose_sheet(dist_in_e, scale_base=3450.0)
    thickness_f = _compose_sheet(dist_in_f, scale_base=3450.0)
    thickness_g = _compose_sheet(dist_in_g, scale_base=3420.0)

    # Darken Peninsula spine and West caps cleanly
    peninsula_mask = (LON < -56.0) & (LON > -72.0) & (LAT > -73.0)
    thickness_e = np.where(peninsula_mask, thickness_e * (0.48 + 0.35 * (0.5 + 0.5 * fbm_mid)), thickness_e)
    thickness_f = np.where(peninsula_mask, thickness_f * (0.48 + 0.35 * (0.5 + 0.5 * fbm_mid)), thickness_f)
    thickness_f = np.where(west_cap_f, np.clip(thickness_f * 0.80 + 180.0, 160.0, 2150.0), thickness_f)
    thickness_g = np.where(west_cap_g, np.clip(thickness_g * 0.72 + 120.0, 120.0, 1650.0), thickness_g)
    thickness_g = np.where(tip_cap_g, np.clip(thickness_g * 0.55, 80.0, 950.0), thickness_g)

    sheet_e = np.where(grounded_e, thickness_e, np.nan)
    sheet_f = np.where(grounded_f, thickness_f, np.nan)
    speck_f = (dist_out < 0.008) & (fbm_hi > 0.50) & (LAT > -76.0) & (LON < -60.0)
    sheet_f = np.where(speck_f & ~grounded_f, np.clip(450.0 + 380.0 * fbm_hi, 80.0, 880.0), sheet_f)
    sheet_g = np.where(grounded_g, thickness_g, np.nan)

    # --- Ice-shelf thickness (m), 0..800 (panel e) ---
    shelf_core = outer_mask & (~grounded_e)
    ronne_x, ronne_y = polar_xy(np.array([-55.0]), np.array([-76.5]))
    ross_x, ross_y = polar_xy(np.array([-175.0]), np.array([-79.2]))
    amery_x, amery_y = polar_xy(np.array([71.0]), np.array([-70.5]))

    # Keep East Antarctic halo tighter & feathery; expand Ronne & Ross outward gently
    apron_width = 0.011 + 0.012 * (0.5 + 0.5 * fbm_low) + 0.007 * fbm_mid
    apron_boost = (
        0.032 * np.exp(-0.5 * ((X - ronne_x[0]) ** 2 + (Y - ronne_y[0]) ** 2) / 0.088 ** 2)
        + 0.034 * np.exp(-0.5 * ((X - ross_x[0]) ** 2 + (Y - ross_y[0]) ** 2) / 0.098 ** 2)
        + 0.013 * np.exp(-0.5 * ((X - amery_x[0]) ** 2 + (Y - amery_y[0]) ** 2) / 0.044 ** 2)
    )
    apron_mask = (~grounded_e) & (dist_out < (apron_width + apron_boost))
    shelf_mask = shelf_core | apron_mask

    dist_from_grounded = distance_transform_edt(~grounded_e) * dx
    ronne_weight = np.exp(-0.5 * ((X - ronne_x[0]) ** 2 + (Y - ronne_y[0]) ** 2) / 0.092 ** 2)
    # Carve strong blue topographic basins + restrict Ronne yellow to inner bay (LAT < -75.5)
    ronne_inner = ronne_weight * np.exp(-dist_from_grounded / 0.048) * np.clip((-74.5 - LAT) / 4.0, 0.0, 1.0)
    amery_weight = np.exp(-0.5 * ((X - amery_x[0]) ** 2 + (Y - amery_y[0]) ** 2) / 0.042 ** 2)
    amery_inner = amery_weight * np.exp(-dist_from_grounded / 0.034)
    ross_weight = np.exp(-0.5 * ((X - ross_x[0]) ** 2 + (Y - ross_y[0]) ** 2) / 0.115 ** 2)

    shelf_val = np.zeros_like(X)
    shelf_val += 360.0 * np.exp(-dist_from_grounded / 0.046)
    # Rich golden-yellow Ronne & Amery grounding arcs
    shelf_val += 530.0 * ronne_inner * (0.88 + 0.22 * (0.5 + 0.5 * fbm_mid))
    shelf_val += 490.0 * amery_inner * (0.90 + 0.20 * (0.5 + 0.5 * fbm_hi))
    # Deep indigo-navy Ross bay filling nicely across 6 o'clock
    shelf_val += 280.0 * ross_weight * np.exp(-dist_from_grounded / 0.12)
    shelf_val += 70.0 * fbm_mid + 42.0 * fbm_hi

    halo_fade = np.where(
        outer_mask,
        1.0,
        np.clip(1.0 - dist_out / (apron_width + apron_boost + 1e-6), 0.0, 1.0) ** 1.15,
    )
    shelf_val = np.clip(shelf_val * halo_fade, 0.0, 800.0)
    shelf_val = gaussian_filter(shelf_val, sigma=0.7)
    shelf_val = np.where(shelf_mask & (shelf_val > 14.0), shelf_val, np.nan)

    # Crisp golden grounding-line arc snugly inside inner Ronne-Filchner bay (not up Larsen Peninsula)
    ronne_gl = shelf_core & (dist_from_grounded < 0.022) & (ronne_weight > 0.32) & (LAT < -75.5)
    shelf_val = np.where(ronne_gl, np.clip(shelf_val + 260.0, 620.0, 800.0), shelf_val)

    # Narrow gold/yellow grounding-line speckles along East Antarctic coast in e, f, g
    east_coast_band_e = grounded_e & (dist_in_e < 0.010) & (fbm_hi > 0.34) & (LON > 10.0) & (LON < 165.0)
    east_coast_band_f = grounded_f & (dist_in_f < 0.010) & (fbm_hi > 0.36) & (LON > 10.0) & (LON < 165.0)
    east_coast_band_g = grounded_g & (dist_in_g < 0.010) & (fbm_hi > 0.40) & (LON > 10.0) & (LON < 165.0)
    gl_yellow_e = np.where(east_coast_band_e, 690.0 + 110.0 * fbm_hi, np.nan)
    gl_yellow_f = np.where(east_coast_band_f, 690.0 + 110.0 * fbm_hi, np.nan)
    gl_yellow_g = np.where(east_coast_band_g, 690.0 + 110.0 * fbm_hi, np.nan)

    return {
        "extent": [-lim, lim, -lim, lim],
        "sheet_e": sheet_e,
        "sheet_f": sheet_f,
        "sheet_g": sheet_g,
        "shelf_e": shelf_val,
        "gl_yellow_e": gl_yellow_e,
        "gl_yellow_f": gl_yellow_f,
        "gl_yellow_g": gl_yellow_g,
        "dist_in_outer": dist_in_outer,
    }


def _make_colormaps():
    """Return (cmap_shelf, cmap_sheet, label_accent_color) honoring theme env overrides."""
    # Exact sampled stops from reference image
    shelf_stops = [
        (0.000, "#F0B9FF"),
        (0.125, "#C2AADE"),
        (0.250, "#827DBD"),
        (0.375, "#45509F"),
        (0.500, "#05227E"),
        (0.625, "#3E4360"),
        (0.750, "#7A6C3D"),
        (0.875, "#BB971F"),
        (1.000, "#FAC100"),
    ]
    sheet_stops = [
        (0.000, "#02385A"),
        (0.125, "#035A8F"),
        (0.250, "#066FB0"),
        (0.375, "#3691C0"),
        (0.500, "#72A8CE"),
        (0.625, "#A3BCDA"),
        (0.750, "#CDCFE4"),
        (0.875, "#EBE5F1"),
        (1.000, "#FEF5FA"),
    ]
    cmap_shelf = LinearSegmentedColormap.from_list("ice_shelf_orig", shelf_stops, N=256)
    cmap_sheet = LinearSegmentedColormap.from_list("ice_sheet_orig", sheet_stops, N=256)
    accent = "#8B1F1F"

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base_c = plt.get_cmap(env_cmap)
        cmap_sheet = base_c.reversed() if hasattr(base_c, "reversed") else base_c
        cmap_shelf = base_c
        accent = matplotlib.colors.to_hex(base_c(0.18))
    elif env_pal or env_cust:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            # Build clearly distinct recolored ramps covering light->dark->accent
            c0, c1 = pal[0], pal[1]
            c2 = pal[2] if len(pal) > 2 else pal[0]
            c3 = pal[3] if len(pal) > 3 else "#F7F3EA"
            cmap_sheet = LinearSegmentedColormap.from_list("ice_sheet_recol", [c0, c1, "#F4F1EC"], N=256)
            cmap_shelf = LinearSegmentedColormap.from_list("ice_shelf_recol", ["#F5E6F0", c2, c0, c3], N=256)
            accent = c0

    return cmap_shelf, cmap_sheet, accent


def _draw_graticule(ax):
    """Draw polar stereographic graticule (80S, 70S, 60S dashed circles & 8 meridians)."""
    gcol = "#73767D"
    r60 = float(2.0 * np.tan(np.deg2rad(90.0 - 60.0) * 0.5))
    r70 = float(2.0 * np.tan(np.deg2rad(90.0 - 70.0) * 0.5))
    r80 = float(2.0 * np.tan(np.deg2rad(90.0 - 80.0) * 0.5))

    theta = np.linspace(0.0, 2.0 * np.pi, 360)
    # Outer ring (60S): crisp long dashes
    ax.plot(r60 * np.cos(theta), r60 * np.sin(theta), color=gcol, lw=1.0, ls=(0, (14, 7)), zorder=4)
    # Inner rings (70S, 80S) drawn softly over ice field
    ax.plot(r70 * np.cos(theta), r70 * np.sin(theta), color=gcol, lw=0.85, ls=(0, (18, 12)), zorder=6, alpha=0.85)
    ax.plot(r80 * np.cos(theta), r80 * np.sin(theta), color=gcol, lw=0.85, ls=(0, (16, 11)), zorder=6, alpha=0.85)

    # 8 radial meridians (0E top, clockwise)
    for deg in [0, 45, 90, 135, 180, -135, -90, -45]:
        rad = np.deg2rad(deg)
        x1, y1 = r60 * np.sin(rad), r60 * np.cos(rad)
        ax.plot([0.0, x1], [0.0, y1], color=gcol, lw=0.85, ls=(0, (16, 12)), zorder=6, alpha=0.88)
        # Small perpendicular tick on outer ring
        tx, ty = -np.cos(rad) * 0.015, np.sin(rad) * 0.015
        ax.plot([x1 - tx, x1 + tx], [y1 - ty, y1 + ty], color=gcol, lw=0.95, zorder=7)

    # Meridian labels placed just inside the outer ring (matching reference layout)
    label_specs = [
        (0.0, "0°", 0.0),
        (45.0, "45°东", -45.0),
        (90.0, "90°东", 0.0),
        (135.0, "135°东", 45.0),
        (-135.0, "135°西", -45.0),
        (-90.0, "90°西", 0.0),
        (-45.0, "45°西", 45.0),
    ]
    r_lbl = r60 * 0.875
    halo = dict(facecolor="#FFFFFF", edgecolor="none", pad=1.0, alpha=0.72)
    for deg, txt, rot in label_specs:
        rad = np.deg2rad(deg)
        xl, yl = r_lbl * np.sin(rad), r_lbl * np.cos(rad)
        # Keep label clear of Antarctica slightly for 0° and 45°E/135°W
        if deg in (0.0, 45.0, -45.0, -135.0, 135.0):
            xl, yl = r60 * 0.885 * np.sin(rad), r60 * 0.885 * np.cos(rad)
        ax.text(
            xl, yl, txt, fontsize=8.0, color="#2C2F35",
            ha="center", va="center", rotation=rot, rotation_mode="anchor",
            bbox=halo, zorder=9,
        )

    # 80°S latitude label tangent along the inner circle (~122°E)
    rad80 = np.deg2rad(126.0)
    ax.text(
        r80 * np.sin(rad80), r80 * np.cos(rad80), "80°南",
        fontsize=7.6, color="#2C2F35", ha="center", va="center",
        rotation=36.0, rotation_mode="anchor",
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.45), zorder=9,
    )


def _draw_coast_outline(ax, poly_xy: np.ndarray, lw: float = 0.95):
    codes = np.full(len(poly_xy), MplPath.LINETO, dtype=np.uint8)
    codes[0] = MplPath.MOVETO
    p = MplPath(np.vstack([poly_xy, poly_xy[0]]), np.append(codes, MplPath.CLOSEPOLY))
    ax.add_patch(PathPatch(p, facecolor="none", edgecolor="#777D84", lw=lw, joinstyle="round", zorder=5))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))

    polys = _build_polys()
    fields = _build_fields(polys, grid_n=380)
    cmap_shelf, cmap_sheet, accent_color = _make_colormaps()

    # Exact reference aspect ratio: 1428 / 751 = 1.901
    fig = plt.figure(figsize=(11.4, 6.0), facecolor="#FFFFFF")
    # Invisible full-canvas corner anchor dots to lock AR=1.900 under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    extent = fields["extent"]
    r_lim = 0.555

    # Three equal square map axes (width/height adjusted for fig AR=1.90)
    ax_w = 0.365
    ax_h = ax_w * (11.4 / 6.0)
    ax_y = 0.218
    ax_xs = [0.025, 0.332, 0.638]

    panel_titles = [("e", 0.056), ("f", 0.360), ("g", 0.674)]
    for label, lx in panel_titles:
        fig.text(lx, 0.905, label, fontsize=19, fontweight="bold", color="#000000", ha="left", va="center")

    # --- Panel e: Full ice sheet + ice shelves + polar graticule + East region label ---
    ax_e = fig.add_axes([ax_xs[0], ax_y, ax_w, ax_h])
    ax_e.set_facecolor("none")
    ax_e.imshow(
        fields["shelf_e"], origin="lower", extent=extent,
        cmap=cmap_shelf, vmin=0.0, vmax=800.0, interpolation="bilinear", zorder=2,
    )
    ax_e.imshow(
        fields["sheet_e"], origin="lower", extent=extent,
        cmap=cmap_sheet, vmin=0.0, vmax=4000.0, interpolation="bilinear", zorder=3,
    )
    ax_e.imshow(
        fields["gl_yellow_e"], origin="lower", extent=extent,
        cmap=cmap_shelf, vmin=0.0, vmax=800.0, interpolation="nearest", zorder=3.5,
    )
    _draw_coast_outline(ax_e, polys["outer"], lw=0.95)
    _draw_graticule(ax_e)
    ax_e.set_xlim(-r_lim, r_lim)
    ax_e.set_ylim(-r_lim, r_lim)
    ax_e.set_aspect("equal")
    ax_e.axis("off")

    # Maroon region label at lower-left of panel e (desensitized from EAIS)
    fig.text(0.058, 0.285, "东冰盖区", fontsize=11.0, fontweight="normal", color=accent_color, ha="center", va="center")

    # --- Panel f: Grounded ice sheet only (no graticule) ---
    ax_f = fig.add_axes([ax_xs[1], ax_y, ax_w, ax_h])
    ax_f.set_facecolor("none")
    ax_f.imshow(
        fields["sheet_f"], origin="lower", extent=extent,
        cmap=cmap_sheet, vmin=0.0, vmax=4000.0, interpolation="bilinear", zorder=3,
    )
    ax_f.imshow(
        fields["gl_yellow_f"], origin="lower", extent=extent,
        cmap=cmap_shelf, vmin=0.0, vmax=800.0, interpolation="nearest", zorder=3.5,
    )
    _draw_coast_outline(ax_f, polys["outer"], lw=1.05)
    ax_f.set_xlim(-r_lim, r_lim)
    ax_f.set_ylim(-r_lim, r_lim)
    ax_f.set_aspect("equal")
    ax_f.axis("off")

    # --- Panel g: East-only grounded ice sheet (West retreated, no graticule) ---
    ax_g = fig.add_axes([ax_xs[2], ax_y, ax_w, ax_h])
    ax_g.set_facecolor("none")
    ax_g.imshow(
        fields["sheet_g"], origin="lower", extent=extent,
        cmap=cmap_sheet, vmin=0.0, vmax=4000.0, interpolation="bilinear", zorder=3,
    )
    ax_g.imshow(
        fields["gl_yellow_g"], origin="lower", extent=extent,
        cmap=cmap_shelf, vmin=0.0, vmax=800.0, interpolation="nearest", zorder=3.5,
    )
    _draw_coast_outline(ax_g, polys["outer"], lw=1.05)
    ax_g.set_xlim(-r_lim, r_lim)
    ax_g.set_ylim(-r_lim, r_lim)
    ax_g.set_aspect("equal")
    ax_g.axis("off")

    # --- Bottom horizontal colorbars (matching reference position & top ticks) ---
    cb_y = 0.070
    cb_h = 0.024
    cb_w = 0.382

    # Left colorbar: Ice-shelf thickness
    cax_l = fig.add_axes([0.089, cb_y, cb_w, cb_h])
    sm_l = plt.cm.ScalarMappable(cmap=cmap_shelf, norm=plt.Normalize(vmin=0.0, vmax=800.0))
    sm_l.set_array([])
    cb_l = fig.colorbar(sm_l, cax=cax_l, orientation="horizontal")
    cb_l.set_ticks([0, 200, 400, 600, 800])
    cb_l.set_ticklabels(["0", "200", "400", "600", "800"])
    cax_l.xaxis.set_ticks_position("top")
    cax_l.tick_params(axis="x", which="major", direction="out", length=4.0, width=0.85, pad=5, labelsize=11.5, colors="#151515")
    for spine in cax_l.spines.values():
        spine.set_linewidth(0.85)
        spine.set_edgecolor("#222222")
    fig.text(0.089 + cb_w * 0.5, 0.184, "冰架厚度 (m)", fontsize=13.0, color="#151515", ha="center", va="center")

    # Right colorbar: Ice-sheet thickness
    cax_r = fig.add_axes([0.552, cb_y, cb_w, cb_h])
    sm_r = plt.cm.ScalarMappable(cmap=cmap_sheet, norm=plt.Normalize(vmin=0.0, vmax=4000.0))
    sm_r.set_array([])
    cb_r = fig.colorbar(sm_r, cax=cax_r, orientation="horizontal")
    cb_r.set_ticks([0, 1000, 2000, 3000, 4000])
    cb_r.set_ticklabels(["0", "1,000", "2,000", "3,000", "4,000"])
    cax_r.xaxis.set_ticks_position("top")
    cax_r.tick_params(axis="x", which="major", direction="out", length=4.0, width=0.85, pad=5, labelsize=11.5, colors="#151515")
    for spine in cax_r.spines.values():
        spine.set_linewidth(0.85)
        spine.set_edgecolor("#222222")
    fig.text(0.552 + cb_w * 0.5, 0.184, "冰盖厚度 (m)", fontsize=13.0, color="#151515", ha="center", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
