"""
d00326 - Multi-panel paleoclimate-style multi-proxy time series & stacked area chart.
Standalone pure-Matplotlib 1:1 replication with Chinese localization,
term desensitization, and dynamic NMA palette/cmap recolor hooks.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Southern Africa coastline rings (lon, lat) populated from geo_world_110m.
SA_POLYS: list[list[tuple[float, float]]] = [[(16.4, -28.6), (16.8, -28.0), (17.2, -28.4), (17.4, -28.8), (17.8, -28.8), (18.4, -29.0), (19.0, -29.0), (19.8, -28.4), (19.8, -24.8), (20.2, -25.0), (20.8, -25.8), (20.6, -26.4), (20.8, -26.8), (21.6, -26.8), (22.2, -26.2), (22.6, -26.0), (22.8, -25.6), (23.4, -25.2), (23.8, -25.4), (24.2, -25.6), (25.0, -25.8), (25.6, -25.4), (25.8, -25.2), (26.0, -24.6), (26.4, -24.6), (26.8, -24.2), (27.2, -23.6), (28.0, -22.8), (29.4, -22.0), (29.8, -22.2), (30.4, -22.2), (30.6, -22.2), (31.2, -22.2), (31.6, -23.6), (32.0, -24.4), (31.8, -25.4), (31.8, -25.8), (31.4, -25.6), (31.0, -25.8), (31.0, -26.0), (30.6, -26.4), (30.6, -26.8), (31.2, -27.2), (31.8, -27.2), (32.0, -26.8), (32.8, -26.8), (32.6, -27.4), (32.4, -28.4), (32.2, -28.8), (31.6, -29.2), (31.4, -29.4), (31.0, -30.0), (30.6, -30.4), (30.0, -31.2), (29.0, -32.2), (28.2, -32.8), (27.4, -33.2), (26.4, -33.6), (26.0, -33.6), (25.8, -34.0), (25.2, -33.8), (24.6, -34.0), (23.6, -33.8), (23.0, -34.0), (22.6, -33.8), (21.6, -34.2), (20.6, -34.4), (20.0, -34.8), (19.6, -34.8), (19.2, -34.4), (18.8, -34.4), (18.4, -34.0), (18.4, -34.2), (18.2, -33.8), (18.2, -33.2), (18.0, -32.6), (18.2, -32.4), (18.2, -31.6), (17.6, -30.8), (17.0, -29.8)], [(29.0, -29.0), (29.4, -29.2), (29.0, -29.8), (28.8, -30.0), (28.2, -30.2), (28.2, -30.6), (27.8, -30.6), (27.0, -29.8), (27.6, -29.2), (28.0, -28.8), (28.6, -28.6)], [(29.4, -22.0), (28.0, -22.8), (27.2, -23.6), (26.8, -24.2), (26.4, -24.6), (26.0, -24.6), (25.8, -25.2), (25.6, -25.4), (25.0, -25.8), (24.2, -25.6), (23.8, -25.4), (23.4, -25.2), (22.8, -25.6), (22.6, -26.0), (22.2, -26.2), (21.6, -26.8), (20.8, -26.8), (20.6, -26.4), (20.8, -25.8), (20.2, -25.0), (19.8, -24.8), (19.8, -21.8), (20.8, -21.8), (21.0, -18.2), (21.6, -18.2), (23.2, -17.8), (23.6, -18.2), (24.2, -17.8), (24.6, -17.8), (25.0, -17.6), (25.2, -17.8), (25.6, -18.6), (25.8, -18.8), (26.2, -19.2), (27.2, -20.4), (27.8, -20.4), (27.8, -20.8), (28.0, -21.4), (28.8, -21.6)], [(19.8, -24.8), (19.8, -28.4), (19.0, -29.0), (18.4, -29.0), (17.8, -28.8), (17.4, -28.8), (17.2, -28.4), (16.8, -28.0), (16.4, -28.6), (15.6, -27.8), (15.2, -27.0), (15.0, -26.2), (14.8, -25.4), (14.4, -23.8), (14.4, -22.6), (14.2, -22.2), (13.8, -21.6), (13.4, -20.8), (12.8, -19.6), (12.6, -19.0), (11.8, -18.0), (11.8, -17.4), (12.2, -17.2), (12.8, -17.0), (13.4, -17.0), (14.0, -17.4), (14.2, -17.4), (18.2, -17.4), (19.0, -17.8), (21.4, -18.0), (23.2, -17.6), (24.0, -17.2), (24.6, -17.4), (25.0, -17.6), (24.6, -17.8), (24.2, -17.8), (23.6, -18.2), (23.2, -17.8), (21.6, -18.2), (21.0, -18.2), (20.8, -21.8), (19.8, -21.8)], [(34.6, -11.6), (35.4, -11.4), (36.6, -11.8), (36.8, -11.6), (37.4, -11.6), (37.8, -11.2), (38.4, -11.2), (39.6, -10.8), (40.4, -10.4), (40.4, -10.8), (40.4, -11.8), (40.6, -12.6), (40.6, -14.2), (40.8, -14.6), (40.4, -15.4), (40.0, -16.2), (39.4, -16.8), (38.6, -17.2), (37.4, -17.6), (36.2, -18.6), (35.8, -18.8), (35.2, -19.6), (34.8, -19.8), (34.8, -20.4), (35.2, -21.2), (35.4, -21.8), (35.4, -22.2), (35.6, -22.0), (35.6, -23.0), (35.4, -23.6), (35.6, -23.8), (35.4, -24.2), (35.0, -24.4), (34.2, -24.8), (33.0, -25.4), (32.6, -25.8), (32.6, -26.2), (33.0, -26.2), (32.8, -26.8), (32.0, -26.8), (32.0, -26.2), (31.8, -25.8), (31.8, -25.4), (32.0, -24.4), (31.6, -23.6), (31.2, -22.2), (32.2, -21.2), (32.6, -20.4), (32.8, -19.8), (32.6, -19.4), (32.6, -18.6), (32.8, -18.0), (32.8, -16.8), (32.4, -16.4), (31.8, -16.4), (31.6, -16.0), (31.2, -15.8), (30.4, -15.8), (30.2, -15.6), (30.2, -14.8), (33.2, -14.0), (33.8, -14.4), (34.0, -14.4), (34.4, -14.6), (34.6, -15.0), (34.4, -15.4), (34.4, -16.2), (35.0, -16.8), (35.4, -16.2), (35.8, -15.8), (35.6, -14.6), (35.2, -13.8), (35.0, -13.6), (34.6, -13.6), (34.2, -12.2)], [(32.0, -26.8), (31.8, -27.2), (31.2, -27.2), (30.6, -26.8), (30.6, -26.4), (31.0, -26.0), (31.0, -25.8), (31.4, -25.6), (31.8, -25.8), (32.0, -26.2)]]


def _get_colors() -> dict[str, str]:
    """Return reference colors by default, or recolored palette when env hook is active."""
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if not use_recolor:
        return {
            "a_s1": "#C4E0B0",
            "a_s2": "#78C4C4",
            "a_s3": "#00BCC4",
            "a_s4": "#2068A8",
            "band_p1": "#FCC8E4",
            "band_p2": "#E0E0F0",
            "b_pts": "#2B2B2B",
            "b_line": "#78C4C4",
            "b_ci": "#9E9E9E",
            "n1": "#E09F00",
            "n2": "#880000",
            "n3": "#A8007C",
            "s1": "#006400",
            "s2": "#14345C",
            "s3": "#00889C",
            "d_line": "#00BCC4",
            "f_iso": "#705890",
            "f_obl": "#D44C38",
            "map_flow": "#D96B27",
            "map_land": "#D5D3D5",
            "map_edge": "#777777",
        }
    pal = list(get_palette("auto"))
    if len(pal) < 8:
        pal = (pal * 3)[:8]
    return {
        "a_s1": pal[2],
        "a_s2": pal[3],
        "a_s3": pal[1],
        "a_s4": pal[0],
        "band_p1": pal[5],
        "band_p2": pal[4],
        "b_pts": "#303030",
        "b_line": pal[0],
        "b_ci": "#A8A8A8",
        "n1": pal[4],
        "n2": pal[0],
        "n3": pal[5],
        "s1": pal[2],
        "s2": pal[3],
        "s3": pal[1],
        "d_line": pal[1],
        "f_iso": pal[3],
        "f_obl": pal[0],
        "map_flow": pal[0],
        "map_land": "#D6D4D0",
        "map_edge": "#555555",
    }


def _get_ocean_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    return LinearSegmentedColormap.from_list(
        "ref_ocean",
        ["#1A4B8C", "#1F639C", "#2E84A5", "#56B4A9", "#8FC9BA", "#C9D8EC"],
    )


def _loess_with_ci(x: np.ndarray, y: np.ndarray, x_eval: np.ndarray, span: float = 0.045):
    """Pure-numpy tricube local linear regression with approximate 95% confidence ribbon."""
    n = len(x)
    k = max(8, int(round(span * n)))
    yhat = np.empty_like(x_eval, dtype=float)
    se = np.empty_like(x_eval, dtype=float)
    # Precompute global residual scale iteratively (one pass is fast & clean)
    for idx, x0 in enumerate(x_eval):
        d = np.abs(x - x0)
        h = np.partition(d, min(k, n - 1))[min(k, n - 1)]
        if h <= 0:
            h = 1.0
        u = np.clip(d / h, 0.0, 1.0)
        w = (1.0 - u ** 3) ** 3
        dx = x - x0
        s0 = np.sum(w)
        s1 = np.sum(w * dx)
        s2 = np.sum(w * dx * dx)
        t0 = np.sum(w * y)
        t1 = np.sum(w * dx * y)
        det = s0 * s2 - s1 * s1
        if det > 1e-12:
            a = (s2 * t0 - s1 * t1) / det
            b = (s0 * t1 - s1 * t0) / det
        else:
            a = t0 / max(s0, 1e-12)
            b = 0.0
        yhat[idx] = a
        resid = y - (a + b * dx)
        wsum = max(s0, 1e-12)
        sigma2 = np.sum(w * resid * resid) / wsum
        neff = (wsum ** 2) / max(np.sum(w * w), 1e-12)
        se[idx] = np.sqrt(max(sigma2 / max(neff, 1.0), 0.0))
    return yhat, 1.96 * se


def _generate_data():
    rng = np.random.default_rng(20260326)

    # Panel a: 4 multi-proxy time series (2900 - 3500)
    # Site A1 (sparse circles, ~27.3 - 30.3)
    x_a1 = np.array([
        2900, 2912, 2934, 2948, 2962, 2978, 2996, 3015, 3032, 3045,
        3065, 3082, 3102, 3120, 3138, 3156, 3175, 3192, 3212, 3230,
        3247, 3258, 3272, 3288, 3304, 3322, 3338, 3356, 3375, 3392,
        3410, 3428, 3445, 3460, 3478, 3495,
    ], dtype=float)
    y_a1 = np.array([
        29.1, 30.0, 29.3, 29.8, 29.6, 29.5, 29.3, 28.6, 28.7, 28.0,
        28.1, 28.4, 27.9, 27.8, 27.7, 27.7, 27.9, 28.3, 28.1, 27.9,
        27.3, 29.0, 28.3, 27.8, 28.3, 28.8, 28.3, 28.5, 29.1, 29.9,
        29.5, 29.3, 28.9, 29.2, 30.1, 30.3,
    ], dtype=float)

    # Site A2 (triangles, ~16.8 - 23.8)
    x_a2 = np.linspace(2900, 3496, 175)
    base_a2 = (
        20.8
        + 0.75 * np.sin((x_a2 - 2940) / 105.0)
        + 0.55 * np.cos((x_a2 - 3010) / 38.0)
        - 1.6 * np.exp(-((x_a2 - 2925) / 22.0) ** 2)
        - 2.9 * np.exp(-((x_a2 - 3303) / 12.0) ** 2)
        + 1.6 * np.exp(-((x_a2 - 3488) / 20.0) ** 2)
        + 0.65 * np.exp(-((x_a2 - 3088) / 22.0) ** 2)
    )
    y_a2 = np.clip(base_a2 + rng.normal(0, 0.78, len(x_a2)) + 0.55 * np.sin(x_a2 * 0.19), 16.8, 24.1)

    # Site A3 (dense bright cyan line, 2952 - 3498)
    x_a3 = np.linspace(2952, 3498, 420)
    base_a3 = (
        20.8
        + 0.45 * np.sin((x_a3 - 2960) / 62.0)
        + 0.35 * np.sin((x_a3 - 3000) / 17.0)
        - 1.2 * np.exp(-((x_a3 - 2958) / 9.0) ** 2)
        + 0.6 * np.exp(-((x_a3 - 3240) / 25.0) ** 2)
        + 1.8 * np.exp(-((x_a3 - 3496) / 10.0) ** 2)
    )
    noise_a3 = np.convolve(rng.normal(0, 0.55, len(x_a3) + 2), [0.25, 0.5, 0.25], mode="valid")
    y_a3 = np.clip(base_a3 + noise_a3, 18.8, 23.2)

    # Site A4 (deep blue triangles, 2900 - 3498)
    x_a4 = np.linspace(2900, 3498, 175)
    base_a4 = (
        13.2
        + 1.6 * np.sin((x_a4 - 3040) / 72.0)
        - 3.4 * np.exp(-((x_a4 - 2968) / 12.0) ** 2)
        - 3.8 * np.exp(-((x_a4 - 3008) / 9.0) ** 2)
        + 2.8 * np.exp(-((x_a4 - 3132) / 28.0) ** 2)
        - 2.6 * np.exp(-((x_a4 - 3236) / 13.0) ** 2)
        - 2.3 * np.exp(-((x_a4 - 3328) / 12.0) ** 2)
        + 3.6 * np.exp(-((x_a4 - 3398) / 28.0) ** 2)
        - 5.6 * np.exp(-((x_a4 - 3463) / 15.0) ** 2)
        + 2.7 * np.exp(-((x_a4 - 3493) / 10.0) ** 2)
    )
    y_a4 = np.clip(base_a4 + rng.normal(0, 0.85, len(x_a4)) + 0.8 * np.sin(x_a4 * 0.21), 7.3, 18.0)

    # Panel b: Ti/Al scatter (~1480 pts) + LOESS
    x_b = np.sort(rng.uniform(2900, 3498, 1480))
    trend_b = (
        3.00
        - 0.85 * np.exp(-((x_b - 2980) / 55.0) ** 2)
        + 0.78 * np.exp(-((x_b - 3105) / 55.0) ** 2)
        + 0.72 * np.exp(-((x_b - 3260) / 48.0) ** 2)
        - 0.65 * np.exp(-((x_b - 3355) / 38.0) ** 2)
        + 0.35 * np.sin(x_b * 0.085)
        + 0.42 * np.sin(x_b * 0.27)
        + 0.28 * np.cos(x_b * 0.49)
    )
    # Skewed right tail just like Ti/Al proxy records
    noise_b = rng.gamma(shape=2.6, scale=0.45, size=len(x_b)) - 1.15
    y_b = np.clip(trend_b + noise_b, 1.3, 9.6)
    # Inject sparse high spikes
    spike_idx = rng.choice(len(x_b), size=62, replace=False)
    y_b[spike_idx] = np.clip(y_b[spike_idx] + rng.uniform(1.6, 4.3, size=62), 2.5, 9.6)
    x_b_eval = np.linspace(2901, 3497, 260)
    y_b_loess, y_b_ci = _loess_with_ci(x_b, y_b, x_b_eval, span=0.032)

    # Panel c, d, e share exact x grid (2955 - 3423)
    x_cde = np.concatenate([
        np.array([2955, 2988, 3022, 3044]),
        np.linspace(3050, 3423, 124),
    ])
    m = len(x_cde)

    # Panel c (inverted stacked: N1 golden, N2 crimson, N3 magenta)
    env_c = np.clip(
        0.16
        + 0.80 * np.exp(-((x_cde - 3132) / 68.0) ** 2)
        + 0.45 * np.exp(-((x_cde - 3212) / 52.0) ** 2)
        + 0.72 * np.exp(-((x_cde - 3288) / 36.0) ** 2)
        + 0.58 * np.exp(-((x_cde - 3398) / 42.0) ** 2),
        0.10, 1.05,
    )
    env_c[:3] = [0.16, 0.16, 0.30]
    n1 = np.clip(env_c * rng.uniform(2.5, 11.5, m) + 1.8, 1.0, 14.0)
    n2 = np.clip(env_c * rng.uniform(6.0, 26.0, m) + 2.5 * (rng.random(m) > 0.78), 1.5, 31.0)
    n3 = np.clip(env_c * rng.uniform(4.5, 23.0, m) + 3.0 * (rng.random(m) > 0.82), 1.5, 27.0)
    # Prominent spikes matching reference silhouette
    idx_113 = np.argmin(np.abs(x_cde - 3112))
    idx_128 = np.argmin(np.abs(x_cde - 3128))
    idx_289 = np.argmin(np.abs(x_cde - 3289))
    idx_420 = m - 1
    n2[idx_113] += 14.0
    n3[idx_113] += 12.0
    n2[idx_128] += 10.0
    n3[idx_128] += 9.0
    n2[idx_289] += 22.0
    n1[0:3] = [1.5, 1.5, 2.0]
    n2[0:3] = [4.0, 4.0, 7.0]
    n3[0:3] = [4.0, 4.0, 9.0]
    n1[idx_420] = 8.5
    n2[idx_420] = 16.5
    n3[idx_420] = 19.0
    # Cap total nicely below 59
    tot_c = n1 + n2 + n3
    scale_c = np.where(tot_c > 57.0, 57.0 / tot_c, 1.0)
    n1, n2, n3 = n1 * scale_c, n2 * scale_c, n3 * scale_c

    # Panel d: STF-style index (0..1)
    base_d = (
        0.52
        + 0.36 * np.exp(-((x_cde - 2955) / 28.0) ** 2)
        - 0.25 * np.exp(-((x_cde - 3112) / 48.0) ** 2)
        + 0.28 * np.exp(-((x_cde - 3232) / 26.0) ** 2)
        + 0.16 * np.exp(-((x_cde - 3328) / 24.0) ** 2)
        - 0.22 * np.exp(-((x_cde - 3422) / 18.0) ** 2)
    )
    y_d = np.clip(base_d + rng.normal(0, 0.16, m), 0.04, 0.85)
    y_d[:4] = [0.89, 0.72, 0.55, 0.70]
    y_d[-3:] = [0.35, 0.28, 0.19]

    # Panel e: upright stacked (bottom S2 navy, mid S3 teal, top S1 green)
    env_e = np.clip(
        0.58
        + 0.65 * np.exp(-((x_cde - 3222) / 48.0) ** 2)
        + 0.58 * np.exp(-((x_cde - 3340) / 55.0) ** 2)
        + 0.46 * np.exp(-((x_cde - 3042) / 24.0) ** 2)
        - 0.22 * np.exp(-((x_cde - 3122) / 38.0) ** 2),
        0.28, 1.28,
    )
    s2 = np.clip(env_e * rng.uniform(0.6, 10.5, m), 0.0, 15.0)
    s3 = np.clip(env_e * rng.uniform(4.0, 24.0, m), 1.0, 30.0)
    s1 = np.clip(env_e * rng.uniform(5.5, 27.0, m), 2.5, 32.0)
    # Prominent troughs & peaks like reference
    s1[0:4] = [38.0, 15.0, 21.0, 14.0]
    s3[0:4] = [2.5, 1.0, 3.5, 25.0]
    s2[0:4] = [1.5, 0.5, 2.0, 9.0]
    idx_228 = np.argmin(np.abs(x_cde - 3228))
    idx_165 = np.argmin(np.abs(x_cde - 3164))
    idx_295 = np.argmin(np.abs(x_cde - 3295))
    s1[idx_228] += 18.0
    s1[idx_165] += 18.0
    s3[idx_295] += 18.0
    tot_e = s1 + s2 + s3
    scale_e = np.where(tot_e > 59.0, 59.0 / tot_e, 1.0)
    s1, s2, s3 = s1 * scale_e, s2 * scale_e, s3 * scale_e

    # Panel f: isotope series (2900 - 3500) + obliquity sinusoid
    x_f = np.linspace(2900, 3500, 620)
    iso_base = (
        3.38
        + 0.16 * np.sin((x_f - 2915) / 14.0)
        + 0.12 * np.cos((x_f - 2950) / 7.2)
        + 0.42 * np.exp(-((x_f - 3138) / 8.5) ** 2)   # K2
        - 0.40 * np.exp(-((x_f - 3202) / 10.0) ** 2)  # K5c
        + 0.36 * np.exp(-((x_f - 3227) / 8.0) ** 2)   # K6
        - 0.34 * np.exp(-((x_f - 3246) / 8.0) ** 2)   # M1
        + 1.04 * np.exp(-((x_f - 3297) / 11.5) ** 2)  # M2 glacial peak
        - 0.36 * np.exp(-((x_f - 3333) / 10.0) ** 2)  # G1
        + 0.42 * np.exp(-((x_f - 3386) / 10.5) ** 2)  # G4
        - 0.28 * np.exp(-((x_f - 3440) / 14.0) ** 2)
    )
    iso_noise = np.convolve(rng.normal(0, 0.16, len(x_f) + 2), [0.22, 0.56, 0.22], mode="valid")
    y_iso = np.clip(iso_base + iso_noise, 2.75, 4.46)

    # Obliquity (41 ka period with realistic beat modulation)
    phase_obl = 2.0 * np.pi * (x_f - 2953.0) / 41.0
    amp_obl = (
        0.54
        + 0.22 * np.cos(2.0 * np.pi * (x_f - 2960.0) / 380.0)
        - 0.18 * np.exp(-((x_f - 3205.0) / 55.0) ** 2)
        - 0.16 * np.exp(-((x_f - 3418.0) / 32.0) ** 2)
    )
    y_obl = 23.22 + amp_obl * np.cos(phase_obl)

    return {
        "a1": (x_a1, y_a1),
        "a2": (x_a2, y_a2),
        "a3": (x_a3, y_a3),
        "a4": (x_a4, y_a4),
        "b_pts": (x_b, y_b),
        "b_fit": (x_b_eval, y_b_loess, y_b_ci),
        "x_cde": x_cde,
        "c_stack": (n1, n2, n3),
        "d": y_d,
        "e_stack": (s2, s3, s1),  # bottom to top
        "f_iso": (x_f, y_iso),
        "f_obl": (x_f, y_obl),
    }


def _draw_inset_map(fig: plt.Figure, rect: list[float], cols: dict[str, str]):
    """Draw Southern Africa ocean/coastline inset map in panel a right margin."""
    ax_m = fig.add_axes(rect, zorder=6)
    lon_min, lon_max = 5.0, 38.0
    lat_min, lat_max = -47.5, -24.5

    # Synthetic bathymetry / ocean color field (shallow near coast, deep south)
    gx, gy = np.meshgrid(np.linspace(lon_min, lon_max, 180), np.linspace(lat_min, lat_max, 120))
    # Approximate distance south of African landmass + deep SW basin
    lat_coast = -34.2 + 0.08 * (gx - 22.0) + 0.012 * (gx - 21.0) ** 2
    dist_south = np.clip((lat_coast - gy) / 14.0, 0.0, 1.0)
    basin_w = 0.28 * np.exp(-((gx - 11.0) / 8.0) ** 2) * np.exp(-((gy + 37.5) / 8.5) ** 2)
    shelf_ne = -0.35 * np.exp(-((gx - 31.0) / 7.5) ** 2) * np.exp(-((gy + 30.5) / 6.5) ** 2)
    bathy = np.clip(1.0 - (0.85 * dist_south + basin_w + shelf_ne), 0.0, 1.0)

    cmap_ocean = _get_ocean_cmap()
    ax_m.imshow(
        bathy,
        extent=[lon_min, lon_max, lat_min, lat_max],
        origin="lower",
        aspect="auto",
        cmap=cmap_ocean,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=1,
    )

    # Coastline polygons from geo_world_110m
    if SA_POLYS:
        for ring in SA_POLYS:
            poly = Polygon(
                ring,
                closed=True,
                facecolor=cols["map_land"],
                edgecolor=cols["map_edge"],
                linewidth=0.55,
                zorder=3,
            )
            ax_m.add_patch(poly)

    # Flow paths (AC/ARC + AL eddies)
    flow_x = np.array([34.5, 31.0, 27.5, 23.0, 18.8, 17.0, 18.2, 22.5, 28.0, 34.0, 37.5])
    flow_y = np.array([-27.8, -31.8, -34.2, -36.8, -39.0, -39.2, -37.8, -37.5, -36.5, -35.8, -35.2])
    t_orig = np.linspace(0, 1, len(flow_x))
    t_fine = np.linspace(0, 1, 90)
    fx = np.interp(t_fine, t_orig, flow_x)
    fy = np.interp(t_fine, t_orig, flow_y)
    # Smooth with moving average
    k = np.ones(7) / 7.0
    fx = np.convolve(np.pad(fx, 3, mode="edge"), k, mode="valid")
    fy = np.convolve(np.pad(fy, 3, mode="edge"), k, mode="valid")
    ax_m.plot(fx, fy, color=cols["map_flow"], lw=1.25, zorder=4)

    # Small schematic eddies (northwest drift)
    for ex, ey, er in [(11.8, -35.4, 1.05), (8.2, -33.2, 0.90), (6.5, -31.4, 0.72)]:
        th = np.linspace(0.2, 1.85 * np.pi, 40)
        ax_m.plot(ex + er * np.cos(th), ey + er * 0.8 * np.sin(th),
                  color=cols["map_flow"], lw=0.95, zorder=4)

    # Southern eastward current arrow
    ax_m.annotate(
        "",
        xy=(37.0, -44.2),
        xytext=(6.0, -44.2),
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.55, mutation_scale=9.5),
        zorder=5,
    )
    ax_m.text(20.5, -45.2, "环流 F", color="#FFFFFF", fontsize=5.6, fontweight="bold", ha="center", va="top", zorder=6)
    ax_m.text(30.4, -34.2, "C1", color=cols["map_flow"], fontsize=5.5, fontweight="bold", ha="center", va="bottom", zorder=6)
    ax_m.text(34.0, -37.1, "C2", color=cols["map_flow"], fontsize=5.5, fontweight="bold", ha="center", va="center", zorder=6)
    ax_m.text(8.2, -37.0, "涡旋", color=cols["map_flow"], fontsize=5.1, fontweight="bold", ha="center", va="top", zorder=6)

    # Stations A1..A4
    ax_m.scatter([33.2], [-27.8], s=14, color="#111111", zorder=6)
    ax_m.text(32.1, -27.7, "A1", fontsize=5.6, fontweight="bold", color="#111111", ha="right", va="center", zorder=7)

    ax_m.scatter([15.2], [-33.6], s=16, color="#111111", zorder=6)
    ax_m.text(14.3, -33.0, "A2", fontsize=5.6, fontweight="bold", color="#111111", ha="right", va="bottom", zorder=7)

    ax_m.scatter([24.9], [-40.4], s=30, marker="*", color="#111111", zorder=6)
    ax_m.text(26.2, -40.2, "A3", fontsize=5.6, fontweight="bold", color="#111111", ha="left", va="center", zorder=7)

    ax_m.scatter([8.5], [-41.8], s=14, color="#111111", zorder=6)
    ax_m.text(9.6, -40.8, "A4", fontsize=5.6, fontweight="bold", color="#111111", ha="left", va="bottom", zorder=7)

    ax_m.set_xlim(lon_min, lon_max)
    ax_m.set_ylim(lat_min, lat_max)
    ax_m.set_xticks([])
    ax_m.set_yticks([])
    for sp in ax_m.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.45)
        sp.set_color("#8A8A8A")


def main():
    cols = _get_colors()
    data = _generate_data()

    # Exact aspect ratio 1532 / 2216 = 0.6913
    fig = plt.figure(figsize=(7.66, 11.08), facecolor="#FFFFFF")

    x0 = 0.082
    w_main = 0.690  # right edge = 0.772
    xlim = (2900.0, 3500.0)
    xticks = [2900, 3000, 3100, 3200, 3300, 3400, 3500]
    xtick_labels = [f"{t:,}" for t in xticks]

    # Exact vertical boxes (top to bottom)
    pos_a = [x0, 0.702, w_main, 0.250]  # 0.702 .. 0.952
    pos_b = [x0, 0.530, w_main, 0.156]  # 0.530 .. 0.686
    pos_c = [x0, 0.417, w_main, 0.097]  # 0.417 .. 0.514
    pos_d = [x0, 0.296, w_main, 0.107]  # 0.296 .. 0.403
    pos_e = [x0, 0.206, w_main, 0.080]  # 0.206 .. 0.286
    pos_f = [x0, 0.052, w_main, 0.142]  # 0.052 .. 0.194

    # Continuous vertical backdrop highlight bands spanning panels a -> f seamlessly
    ax_bg = fig.add_axes([x0, pos_f[1], w_main, (pos_a[1] + pos_a[3]) - pos_f[1]], zorder=0)
    ax_bg.set_xlim(*xlim)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.add_patch(Rectangle((3196.0, 0.0), 9.0, 1.0, facecolor=cols["band_p1"], edgecolor="none", alpha=0.88))
    ax_bg.add_patch(Rectangle((3276.0, 0.0), 34.0, 1.0, facecolor=cols["band_p2"], edgecolor="none", alpha=0.85))

    def _style_clean(ax, left=True, right=False, top=False, bottom=False):
        ax.set_facecolor("none")
        ax.spines["left"].set_visible(left)
        ax.spines["right"].set_visible(right)
        ax.spines["top"].set_visible(top)
        ax.spines["bottom"].set_visible(bottom)
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#1A1A1A")
        ax.tick_params(
            axis="both",
            which="major",
            labelsize=8.2,
            length=3.5,
            width=0.8,
            color="#1A1A1A",
            direction="out",
        )

    # ---------------- Panel a ----------------
    ax_a = fig.add_axes(pos_a, zorder=2)
    _style_clean(ax_a, left=True, top=True)
    ax_a.set_xlim(*xlim)
    ax_a.set_ylim(4.2, 36.4)
    ax_a.set_yticks([5, 10, 15, 20, 25, 30, 35])
    ax_a.set_xticks(xticks)
    ax_a.set_xticklabels(xtick_labels)
    ax_a.xaxis.tick_top()
    ax_a.xaxis.set_label_position("top")
    ax_a.set_xlabel("时间 (ka)", fontsize=9.8, labelpad=6)
    ax_a.set_ylabel("表层指标 (°C)", fontsize=9.6, labelpad=5)

    # Top horizontal phase bars
    ax_a.add_patch(Rectangle((3000.0, 34.45), 275.0, 1.85, facecolor=cols["band_p1"], edgecolor="none", zorder=1))
    ax_a.add_patch(Rectangle((3276.0, 34.45), 34.0, 1.85, facecolor=cols["band_p2"], edgecolor="none", zorder=1))
    ax_a.text(3137.5, 35.38, "高值期 P1", ha="center", va="center", fontsize=8.3, color="#1A1A1A", zorder=3)
    ax_a.text(3293.0, 35.38, "P2", ha="center", va="center", fontsize=8.0, color="#1A1A1A", zorder=3)

    ax_a.plot(*data["a1"], color=cols["a_s1"], marker="o", ms=3.8, lw=1.7, zorder=4)
    ax_a.plot(*data["a2"], color=cols["a_s2"], marker="^", ms=4.0, lw=1.55, zorder=3)
    ax_a.plot(*data["a3"], color=cols["a_s3"], lw=1.55, zorder=5)
    ax_a.plot(*data["a4"], color=cols["a_s4"], marker="^", ms=4.0, lw=1.55, zorder=3)

    ax_a.text(2908, 33.9, "a", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Right-side 1 s.d. calibration error bar diagram (just outside spine)
    ax_err = fig.add_axes([0.774, pos_a[1], 0.032, pos_a[3]], zorder=4)
    ax_err.set_xlim(0, 1)
    ax_err.set_ylim(4.2, 36.4)
    ax_err.axis("off")
    # Pale green long error bar (A1 proxy)
    ax_err.plot([0.64, 0.64], [22.4, 34.8], color=cols["a_s1"], lw=2.3, solid_capstyle="butt")
    # Teal/cyan error bar (A2/A3 proxy) with horizontal black bar
    ax_err.plot([0.64, 0.64], [26.8, 31.3], color=cols["a_s2"], lw=5.2, solid_capstyle="butt")
    ax_err.plot([0.64, 0.64], [27.3, 30.8], color=cols["a_s3"], lw=2.2, solid_capstyle="butt")
    ax_err.plot([0.15, 0.92], [29.0, 29.0], color="#111111", lw=1.3)
    ax_err.text(0.45, 34.5, "1倍标准差\n标定误差", fontsize=7.0, ha="right", va="center", color="#1A1A1A",
                linespacing=1.18, transform=ax_err.transData)

    # Panel a right-margin legends (Proxy & Site)
    h_proxy = [
        Line2D([0], [0], color="#111111", marker="o", linestyle="none", ms=4.2, label="指标 M1"),
        Line2D([0], [0], color="#111111", marker="^", linestyle="none", ms=4.4, label="指标 M2"),
    ]
    leg_p = fig.legend(
        handles=h_proxy,
        title="代理指标",
        loc="upper left",
        bbox_to_anchor=(0.818, 0.972),
        frameon=False,
        fontsize=7.3,
        title_fontsize=7.9,
        handlelength=1.1,
        handletextpad=0.45,
        labelspacing=0.25,
    )
    leg_p._legend_box.align = "left"

    h_site = [
        Line2D([0], [0], color=cols["a_s1"], lw=2.0, label="站点 A1 (文献 1)"),
        Line2D([0], [0], color=cols["a_s2"], lw=2.0, label="站点 A2 (文献 2)"),
        Line2D([0], [0], color=cols["a_s3"], lw=2.0, label="站点 A3 (本研究)"),
        Line2D([0], [0], color=cols["a_s4"], lw=2.0, label="站点 A4 (文献 3)"),
    ]
    leg_s = fig.legend(
        handles=h_site,
        title="观测站点",
        loc="upper left",
        bbox_to_anchor=(0.818, 0.916),
        frameon=False,
        fontsize=6.9,
        title_fontsize=7.9,
        handlelength=1.4,
        handletextpad=0.48,
        labelspacing=0.42,
    )
    leg_s._legend_box.align = "left"

    # Inset map below panel a site legend (zero overlap with all 4 site entries)
    _draw_inset_map(fig, [0.812, 0.703, 0.148, 0.088], cols)

    # ---------------- Panel b ----------------
    ax_b = fig.add_axes(pos_b, zorder=2)
    _style_clean(ax_b, left=True)
    ax_b.set_xlim(*xlim)
    ax_b.set_ylim(0.2, 10.6)
    ax_b.set_yticks([0.0, 2.5, 5.0, 7.5, 10.0])
    ax_b.set_xticks([])
    ax_b.set_ylabel("比值 Ti/Al", fontsize=9.6, labelpad=5)

    xb, yb = data["b_pts"]
    xbf, ybf, cib = data["b_fit"]
    ax_b.scatter(xb, yb, s=4.0, marker="s", color=cols["b_pts"], alpha=0.46, linewidths=0, zorder=2)
    ax_b.fill_between(xbf, ybf - cib, ybf + cib, color=cols["b_ci"], alpha=0.35, edgecolor="none", zorder=3)
    ax_b.plot(xbf, ybf, color=cols["b_line"], lw=1.6, zorder=4)
    ax_b.text(2908, 9.5, "b", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Panel b legend (stacked patch+line tuple for exact CI ribbon centering)
    h_b = [
        Line2D([0], [0], color=cols["b_pts"], marker="s", linestyle="none", ms=2.8, alpha=0.72, label="站点 A2 (文献 2)"),
        (
            Patch(facecolor=cols["b_ci"], edgecolor="none", alpha=0.45),
            Line2D([0], [0], color=cols["b_line"], lw=1.9),
        ),
    ]
    fig.legend(
        handles=h_b,
        labels=["站点 A2 (文献 2)", "局部回归 (跨度=0.1)\n含 95% 置信区间"],
        loc="center left",
        bbox_to_anchor=(0.790, pos_b[1] + pos_b[3] * 0.50),
        frameon=False,
        fontsize=7.3,
        handlelength=1.6,
        handletextpad=0.55,
        labelspacing=0.9,
    )

    # ---------------- Panel c (inverted stacked area) ----------------
    ax_c = fig.add_axes(pos_c, zorder=2)
    _style_clean(ax_c, left=True)
    ax_c.set_xlim(*xlim)
    ax_c.set_ylim(58.0, 0.0)  # inverted: 0 at top, 50 near bottom
    ax_c.set_yticks([0, 25, 50])
    ax_c.set_xticks([])
    ax_c.set_ylabel("占比 (%)", fontsize=9.6, labelpad=8)

    x_cde = data["x_cde"]
    n1, n2, n3 = data["c_stack"]
    ax_c.stackplot(x_cde, n1, n2, n3, colors=[cols["n1"], cols["n2"], cols["n3"]], edgecolor="none", zorder=3)
    ax_c.text(2908, 12.0, "c", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ---------------- Panel d (index line + internal vertical double arrows) ----------------
    ax_d = fig.add_axes(pos_d, zorder=2)
    _style_clean(ax_d, left=True)
    ax_d.set_xlim(*xlim)
    ax_d.set_ylim(-0.04, 1.06)
    ax_d.set_yticks([0.0, 0.5, 1.0])
    ax_d.set_xticks([])
    ax_d.set_ylabel("锋面指数", fontsize=9.6, labelpad=6)

    ax_d.plot(x_cde, data["d"], color=cols["d_line"], lw=1.45, zorder=3)
    ax_d.text(2908, 0.87, "d", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Internal vertical double-headed arrows (well clear of x_cde=[2955, 3423])
    arrow_kw = dict(arrowstyle="<|-|>", color=cols["d_line"], lw=1.4, mutation_scale=8.5)
    ax_d.add_patch(FancyArrowPatch((2938, 0.08), (2938, 0.88), **arrow_kw, zorder=4))
    ax_d.text(2938, 0.94, "弱", ha="center", va="bottom", fontsize=7.6, color=cols["d_line"])
    ax_d.text(2938, 0.49, "流路", ha="center", va="center", fontsize=6.8, color=cols["d_line"],
              bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.9))
    ax_d.text(2938, 0.04, "强", ha="center", va="top", fontsize=7.6, color=cols["d_line"])

    ax_d.add_patch(FancyArrowPatch((3452, 0.08), (3452, 0.88), **arrow_kw, zorder=4))
    ax_d.text(3452, 0.94, "北移", ha="center", va="bottom", fontsize=7.6, color=cols["d_line"])
    ax_d.text(3452, 0.49, "锋面", ha="center", va="center", fontsize=6.8, color=cols["d_line"],
              bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.9))
    ax_d.text(3452, 0.04, "南移", ha="center", va="top", fontsize=7.6, color=cols["d_line"])

    # Grouped legend for Panels c & e (placed to the right of panels c and d)
    ax_leg_ce = fig.add_axes([0.785, 0.305, 0.200, 0.190], zorder=5)
    ax_leg_ce.set_xlim(0, 1)
    ax_leg_ce.set_ylim(0, 1)
    ax_leg_ce.axis("off")

    north_items = [(cols["n1"], "分量 N1"), (cols["n2"], "分量 N2"), (cols["n3"], "分量 N3")]
    south_items = [(cols["s1"], "分量 S1"), (cols["s2"], "分量 S2"), (cols["s3"], "分量 S3")]

    y_positions_n = [0.81, 0.68, 0.55]
    y_positions_s = [0.39, 0.26, 0.13]
    for (c_hex, lbl), yp in zip(north_items, y_positions_n):
        ax_leg_ce.add_patch(Rectangle((0.18, yp - 0.046), 0.125, 0.092, facecolor=c_hex, edgecolor="none"))
        ax_leg_ce.text(0.35, yp, lbl, fontsize=7.9, va="center", ha="left", color="#1A1A1A")
    for (c_hex, lbl), yp in zip(south_items, y_positions_s):
        ax_leg_ce.add_patch(Rectangle((0.18, yp - 0.046), 0.125, 0.092, facecolor=c_hex, edgecolor="none"))
        ax_leg_ce.text(0.35, yp, lbl, fontsize=7.9, va="center", ha="left", color="#1A1A1A")

    # Clean thin brackets on the left side of North/South groups
    ax_leg_ce.plot([0.14, 0.11, 0.11, 0.14], [0.855, 0.855, 0.505, 0.505], color="#3A3A3A", lw=0.7)
    ax_leg_ce.text(0.08, 0.68, "北侧\n特征组", fontsize=7.0, ha="right", va="center", color="#1A1A1A", linespacing=1.18)

    ax_leg_ce.plot([0.14, 0.11, 0.11, 0.14], [0.435, 0.435, 0.085, 0.085], color="#3A3A3A", lw=0.7)
    ax_leg_ce.text(0.08, 0.26, "南侧\n特征组", fontsize=7.0, ha="right", va="center", color="#1A1A1A", linespacing=1.18)

    # ---------------- Panel e (upright stacked area, right y-axis) ----------------
    ax_e = fig.add_axes(pos_e, zorder=2)
    _style_clean(ax_e, left=False, right=True)
    ax_e.set_xlim(*xlim)
    ax_e.set_ylim(0.0, 56.0)
    ax_e.yaxis.tick_right()
    ax_e.yaxis.set_label_position("right")
    ax_e.set_yticks([0, 25, 50])
    ax_e.set_xticks([])
    ax_e.set_ylabel("占比 (%)", fontsize=9.6, labelpad=6)

    s2, s3, s1 = data["e_stack"]
    ax_e.stackplot(x_cde, s2, s3, s1, colors=[cols["s2"], cols["s3"], cols["s1"]], edgecolor="none", zorder=3)
    ax_e.text(2908, 44.5, "e", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ---------------- Panel f (dual y-axis) ----------------
    ax_f = fig.add_axes(pos_f, zorder=2)
    _style_clean(ax_f, left=True, bottom=True)
    ax_f.set_xlim(*xlim)
    ax_f.set_ylim(4.65, 2.42)  # inverted isotope scale with headroom for M2 label
    ax_f.set_yticks([2.5, 3.0, 3.5, 4.0, 4.5])
    ax_f.set_xticks(xticks)
    ax_f.set_xticklabels(xtick_labels)
    ax_f.set_xlabel("时间 (ka)", fontsize=9.8, labelpad=6)
    ax_f.set_ylabel(r"同位素 $\delta^{18}\mathrm{O}_{\mathrm{bf}}$ (‰)", fontsize=9.5, labelpad=5)

    ax_f2 = ax_f.twinx()
    ax_f2.set_facecolor("none")
    ax_f2.spines["top"].set_visible(False)
    ax_f2.spines["left"].set_visible(False)
    ax_f2.spines["bottom"].set_visible(False)
    ax_f2.spines["right"].set_visible(True)
    ax_f2.spines["right"].set_linewidth(0.85)
    ax_f2.spines["right"].set_color("#1A1A1A")
    ax_f2.set_ylim(22.28, 24.16)
    ax_f2.set_yticks([22.4, 23.2, 24.0])
    ax_f2.tick_params(axis="y", labelsize=8.2, length=3.5, width=0.8, color="#1A1A1A", direction="out")
    ax_f2.set_ylabel("倾角 (°)", fontsize=9.5, color=cols["f_obl"], rotation=270, labelpad=13)

    xf, y_iso = data["f_iso"]
    _, y_obl = data["f_obl"]
    ax_f.plot(xf, y_iso, color=cols["f_iso"], lw=1.18, zorder=4)
    ax_f2.plot(xf, y_obl, color=cols["f_obl"], lw=1.22, zorder=3)

    ax_f.text(2908, 2.66, "f", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Stage annotations (placed clearly above peaks / below troughs with subtle halo)
    stage_notes = [
        (3138, 4.04, "K2", "center", "top"),
        (3202, 2.81, "K5c", "center", "bottom"),
        (3224, 3.86, "K6", "center", "top"),
        (3246, 2.84, "M1", "center", "bottom"),
        (3297, 4.46, "M2", "center", "top"),
        (3333, 2.84, "G1", "center", "bottom"),
        (3386, 3.92, "G4", "center", "top"),
    ]
    for sx, sy, stxt, ha, va in stage_notes:
        ax_f.text(
            sx, sy, stxt, fontsize=7.1, ha=ha, va=va, color="#1A1A1A", zorder=6,
            bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.68),
        )

    # Panel f right-margin legend (far enough right to stay clear of 倾角 (°) label)
    h_f = [
        Line2D([0], [0], color=cols["f_iso"], lw=1.8, label="基准序列\n(文献 4)"),
        Line2D([0], [0], color=cols["f_obl"], lw=1.8, label="倾角序列\n(文献 5)"),
    ]
    fig.legend(
        handles=h_f,
        loc="center left",
        bbox_to_anchor=(0.840, pos_f[1] + pos_f[3] * 0.54),
        frameon=False,
        fontsize=7.3,
        handlelength=1.4,
        handletextpad=0.5,
        labelspacing=0.85,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
