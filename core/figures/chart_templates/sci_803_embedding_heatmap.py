# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle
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


def _luminance(hex_color):
    c = matplotlib.colors.to_rgb(hex_color)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _text_color_for(bg_hex):
    return "#FFFFFF" if _luminance(bg_hex) < 0.43 else "#111111"


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Reference exact colors (default mode)
    cluster_colors = {
        "B": "#F26E2B",
        "i": "#0824F4",
        "A": "#A3192F",
        "C": "#12F7FC",
        "E": "#F2179D",
        "F": "#A938F6",
        "D": "#7D7D7D",
    }
    stage_colors = {
        "all": "#7D7D7D",
        "70": "#7B245B",
        "79": "#DF3744",
        "88": "#F2B18B",
    }
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 9:
            pal = (pal * ((9 // max(len(pal), 1)) + 1))[:9]
        cluster_colors = {
            "B": pal[0],
            "i": pal[1],
            "A": pal[2],
            "C": pal[3],
            "E": pal[4],
            "F": pal[5],
            "D": "#7F848C",
        }
        stage_colors = {
            "all": "#858990",
            "70": pal[2],
            "79": pal[0],
            "88": pal[4],
        }
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    elif has_pal:
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
            "recolor_spec", ["#1B2038", stage_colors["70"], cluster_colors["C"], stage_colors["88"], "#FFF6B3"]
        )
    else:
        cmap = plt.get_cmap("viridis")

    return cluster_colors, stage_colors, cmap


def _sample_blob_sdf(rng, ellipses, n_pts, bounds, hole_ellipses=None, edge_jitter=0.0022,
                     core_density_frac=0.84, sparse_halo_n=0, halo_sigma=0.004):
    """Sample razor-sharp dense UMAP-island points inside a union of rotated ellipses.

    Produces solid Nature-style ink-blot clusters with crisp organic silhouettes.
    """
    x0, x1, y0, y1 = bounds
    out = []
    batch = max(2000, n_pts * 4)
    needed = int(round(n_pts * core_density_frac))
    while needed > 0:
        xs = rng.uniform(x0, x1, size=batch)
        ys = rng.uniform(y0, y1, size=batch)
        inside = np.zeros(batch, dtype=bool)
        for cx, cy, rx, ry, ang in ellipses:
            th = np.deg2rad(ang)
            ct, st = np.cos(th), np.sin(th)
            dx = xs - cx
            dy = ys - cy
            u = (dx * ct + dy * st) / rx
            v = (-dx * st + dy * ct) / ry
            inside |= (u * u + v * v) <= 1.0
        if hole_ellipses:
            for cx, cy, rx, ry, ang in hole_ellipses:
                th = np.deg2rad(ang)
                ct, st = np.cos(th), np.sin(th)
                dx = xs - cx
                dy = ys - cy
                u = (dx * ct + dy * st) / rx
                v = (-dx * st + dy * ct) / ry
                inside &= (u * u + v * v) > 1.0
        pts = np.column_stack([xs[inside], ys[inside]])
        if len(pts) == 0:
            break
        # Add subtle organic edge jitter so silhouette looks authentically clustered
        pts += rng.normal(0.0, edge_jitter, size=pts.shape)
        take = min(len(pts), needed)
        out.append(pts[:take])
        needed -= take

    # Add a few slightly tighter interior points for crisp solid fill
    rem = n_pts - sum(len(a) for a in out)
    if rem > 0 and out:
        base = np.vstack(out)
        idx = rng.integers(0, len(base), size=rem)
        pts = base[idx] + rng.normal(0.0, edge_jitter * 0.45, size=(rem, 2))
        out.append(pts)

    if sparse_halo_n > 0 and out:
        base = np.vstack(out)
        idx = rng.integers(0, len(base), size=sparse_halo_n)
        halo = base[idx] + rng.normal(0.0, halo_sigma, size=(sparse_halo_n, 2))
        out.append(halo)

    return np.vstack(out)


def _harmonic_burst(spec, t0, t1, f_base, f_slope, f_curve, n_harm, amp, bw, rng,
                    harm_weights=None, noise_amt=0.18, y_env_lo=0.06, y_env_hi=0.92):
    H, W = spec.shape
    c0 = max(0, int(round(t0 * W)))
    c1 = min(W, int(round(t1 * W)))
    if c1 <= c0:
        return
    u = np.linspace(0.0, 1.0, c1 - c0)
    v = np.linspace(0.0, 1.0, H)[:, None]

    # Smooth window with sharper onset/offset like real acoustic syllables
    t_env = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.45
    t_env *= 0.88 + 0.12 * rng.random(c1 - c0)
    band = np.zeros((H, c1 - c0), dtype=float)

    for k in range(1, n_harm + 1):
        fk = f_base * k + f_slope * k * u + f_curve * (u - 0.45) ** 2 * k
        w = harm_weights[k - 1] if harm_weights is not None and k - 1 < len(harm_weights) else (1.0 / (k ** 0.25))
        sigma = bw * (1.0 + 0.08 * k)
        band += w * np.exp(-0.5 * ((v - fk[None, :]) / sigma) ** 2)

    # Vertical envelope
    v_env = np.exp(-0.5 * ((v - 0.5 * (y_env_lo + y_env_hi)) / (0.55 * (y_env_hi - y_env_lo))) ** 4)
    burst = amp * band * v_env * t_env[None, :]

    # Add realistic STFT multiplicative texture
    tex = rng.gamma(shape=2.8, scale=1.0 / 2.8, size=burst.shape)
    tex = gaussian_filter(tex, sigma=(0.8, 0.7))
    burst *= (1.0 - noise_amt) + noise_amt * tex * 1.15
    spec[:, c0:c1] = np.maximum(spec[:, c0:c1], burst)


def _noisy_burst(spec, t0, t1, y_lo, y_hi, amp, rng, streaks=5, vertical_bias=True):
    H, W = spec.shape
    c0 = max(0, int(round(t0 * W)))
    c1 = min(W, int(round(t1 * W)))
    r0 = max(0, int(round(y_lo * H)))
    r1 = min(H, int(round(y_hi * H)))
    if c1 <= c0 or r1 <= r0:
        return
    u = np.linspace(0.0, 1.0, c1 - c0)[None, :]
    v = np.linspace(0.0, 1.0, r1 - r0)[:, None]
    env = (np.sin(np.pi * u) ** 0.45) * (np.sin(np.pi * v) ** 0.55)
    raw = np.abs(rng.normal(size=(r1 - r0, c1 - c0)))
    sig = (1.6, 0.7) if vertical_bias else (0.7, 1.8)
    tex = gaussian_filter(raw, sigma=sig)
    tex = tex / (np.percentile(tex, 96) + 1e-8)

    if streaks > 0:
        stripe = 0.5 + 0.5 * np.sin(2 * np.pi * streaks * v + rng.uniform(0, 2 * np.pi))
        tex = 0.62 * tex + 0.38 * stripe * tex

    patch = amp * env * (tex ** 1.15)
    spec[r0:r1, c0:c1] = np.maximum(spec[r0:r1, c0:c1], patch)


def _make_strip_spectrogram(rng):
    H, W = 128, 340
    spec = np.clip(rng.normal(0.025, 0.014, size=(H, W)), 0.0, 0.09)
    spec = gaussian_filter(spec, sigma=(0.6, 0.7))

    # Segment positions (t0, t1) matching reference rhythm
    segs = {
        "i1": (0.015, 0.088),
        "i2": (0.132, 0.198),
        "i3": (0.242, 0.298),
        "A": (0.385, 0.448),
        "B": (0.468, 0.514),
        "C": (0.532, 0.586),
        "D": (0.606, 0.774),
        "E": (0.805, 0.870),
        "F": (0.896, 0.985),
    }

    # Three faint rising introductory pulses: i, i, i
    for k, key in enumerate(("i1", "i2", "i3")):
        t0, t1 = segs[key]
        _harmonic_burst(
            spec, t0, t1,
            f_base=0.11 + 0.008 * k, f_slope=0.025, f_curve=-0.04,
            n_harm=5, amp=0.38 + 0.04 * k, bw=0.014, rng=rng,
            harm_weights=[0.95, 0.75, 0.55, 0.38, 0.25], noise_amt=0.45,
            y_env_lo=0.04, y_env_hi=0.58,
        )

    # A: delicate rising harmonic stack
    _harmonic_burst(
        spec, *segs["A"],
        f_base=0.095, f_slope=0.032, f_curve=-0.05,
        n_harm=7, amp=0.58, bw=0.014, rng=rng,
        harm_weights=[0.9, 0.85, 0.72, 0.65, 0.52, 0.38, 0.28], noise_amt=0.42,
        y_env_lo=0.04, y_env_hi=0.72,
    )

    # B: narrow dense broadband vertical bar
    _noisy_burst(spec, *segs["B"], 0.05, 0.78, amp=0.92, rng=rng, streaks=7, vertical_bias=True)
    _harmonic_burst(
        spec, segs["B"][0] + 0.004, segs["B"][1] - 0.004,
        f_base=0.085, f_slope=-0.01, f_curve=0.02,
        n_harm=7, amp=0.68, bw=0.015, rng=rng,
        harm_weights=[0.7, 0.9, 0.95, 0.88, 0.75, 0.65, 0.4], noise_amt=0.48,
        y_env_lo=0.06, y_env_hi=0.74,
    )

    # C: sharp harmonic comb
    _harmonic_burst(
        spec, *segs["C"],
        f_base=0.092, f_slope=-0.018, f_curve=-0.01,
        n_harm=8, amp=0.88, bw=0.015, rng=rng,
        harm_weights=[0.78, 0.88, 0.95, 0.92, 0.88, 0.78, 0.68, 0.55], noise_amt=0.32,
        y_env_lo=0.05, y_env_hi=0.80,
    )

    # D: complex wide burst with bright mottled yellow core and fine speckled halo
    d0, d1 = segs["D"]
    _noisy_burst(spec, d0 + 0.008, d0 + 0.070, 0.06, 0.78, amp=0.62, rng=rng, streaks=6, vertical_bias=True)
    _noisy_burst(spec, d0 + 0.052, d0 + 0.130, 0.14, 0.88, amp=1.28, rng=rng, streaks=10, vertical_bias=False)
    _noisy_burst(spec, d0 + 0.066, d0 + 0.114, 0.24, 0.78, amp=1.45, rng=rng, streaks=7, vertical_bias=True)
    _noisy_burst(spec, d0 + 0.105, d1 - 0.006, 0.08, 0.80, amp=0.82, rng=rng, streaks=7, vertical_bias=True)
    _harmonic_burst(
        spec, d0 + 0.058, d0 + 0.125,
        f_base=0.125, f_slope=-0.015, f_curve=-0.02,
        n_harm=6, amp=0.86, bw=0.018, rng=rng,
        harm_weights=[0.7, 0.98, 1.05, 1.02, 0.85, 0.62], noise_amt=0.62,
        y_env_lo=0.14, y_env_hi=0.88,
    )

    # E: bright arched harmonic stack
    _harmonic_burst(
        spec, *segs["E"],
        f_base=0.108, f_slope=0.01, f_curve=-0.065,
        n_harm=8, amp=1.08, bw=0.016, rng=rng,
        harm_weights=[0.75, 0.92, 1.05, 1.02, 1.00, 0.90, 0.78, 0.56], noise_amt=0.40,
        y_env_lo=0.06, y_env_hi=0.84,
    )

    # F: wide bright harmonic stack with intense upper-mid core
    _harmonic_burst(
        spec, *segs["F"],
        f_base=0.095, f_slope=-0.022, f_curve=-0.04,
        n_harm=9, amp=1.18, bw=0.018, rng=rng,
        harm_weights=[0.72, 0.85, 0.98, 1.08, 1.12, 1.06, 0.94, 0.76, 0.52], noise_amt=0.38,
        y_env_lo=0.06, y_env_hi=0.88,
    )
    _noisy_burst(spec, segs["F"][0] + 0.010, segs["F"][1] - 0.012, 0.34, 0.78, amp=0.98, rng=rng, streaks=6, vertical_bias=False)

    # Add fine realistic STFT speckle grain across entire strip
    grain = gaussian_filter(rng.gamma(1.6, 1.0 / 1.6, size=(H, W)), sigma=(0.35, 0.45))
    spec = spec * (0.68 + 0.38 * grain)
    spec = gaussian_filter(spec, sigma=(0.32, 0.32))
    return np.clip(spec / 0.88, 0.0, 1.0), segs


def _stft_texture(rng, H, W, sigma_h=(0.55, 2.2), sigma_v=(2.1, 0.65), sigma_fine=(0.45, 0.55)):
    """Multi-scale anisotropic STFT texture resembling real broadband-harmonic vocalizations."""
    n1 = gaussian_filter(rng.normal(size=(H, W)), sigma=sigma_h)
    n2 = gaussian_filter(rng.normal(size=(H, W)), sigma=sigma_v)
    n3 = gaussian_filter(rng.normal(size=(H, W)), sigma=sigma_fine)
    n1 = (n1 - n1.mean()) / (n1.std() + 1e-8)
    n2 = (n2 - n2.mean()) / (n2.std() + 1e-8)
    n3 = (n3 - n3.mean()) / (n3.std() + 1e-8)
    tex = 0.46 * n1 + 0.34 * n2 + 0.20 * n3
    tex = np.clip(0.50 + 0.42 * tex, 0.0, 1.35)
    # Sharpen pockets & dark fissures like real spectrogram interference
    fissure = np.clip(0.55 + 0.60 * n1, 0.08, 1.25)
    return tex * fissure


def _make_d_zoom_spec(rng, stage):
    """Generate crisp, asymmetric, realistically mottled STFT spectrograms of type D."""
    H, W = 128, 120
    u = np.linspace(0.0, 1.0, W)[None, :]
    v = np.linspace(0.0, 1.0, H)[:, None]

    spec = np.clip(rng.normal(0.018, 0.010, size=(H, W)), 0.0, 0.055)
    tex_a = _stft_texture(rng, H, W, sigma_h=(0.55, 2.3), sigma_v=(2.0, 0.65))
    tex_b = _stft_texture(rng, H, W, sigma_h=(0.45, 1.4), sigma_v=(1.4, 0.55))

    def _ell(cx, cy, rx, ry):
        return np.exp(-0.5 * (((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2))

    # Irregular broken horizontal harmonic ridges (not smooth cosine bars!)
    ridge_freq = np.sin(2 * np.pi * (12.5 * v + 0.045 * np.sin(2 * np.pi * 2.1 * u)))
    ridges = np.clip(0.46 + 0.58 * ridge_freq, 0.08, 1.0)

    if stage == "70":
        # Early stage: looser mottled horizontal bands + two irregular lower blobs
        env = (
            1.10 * _ell(0.48, 0.71, 0.21, 0.14)
            + 0.72 * _ell(0.32, 0.56, 0.12, 0.14)
            + 0.88 * _ell(0.35, 0.27, 0.095, 0.16)
            + 0.82 * _ell(0.65, 0.26, 0.11, 0.11)
            + 0.45 * _ell(0.75, 0.18, 0.075, 0.08)
            + 0.48 * _ell(0.48, 0.88, 0.19, 0.06)
        )
        # Asymmetric dark notch separating left & right lower patches
        notch = 1.0 - 0.80 * _ell(0.51, 0.24, 0.065, 0.16)
        patch = env * notch * (0.48 * tex_a + 0.52 * tex_b) * (0.35 + 0.65 * ridges)
        # Bright fragmented yellow flecks in upper-center
        flecks = 1.15 * _ell(0.50, 0.68, 0.11, 0.08) * np.clip(tex_b - 0.28, 0.0, 1.2)
        spec += 1.05 * patch + flecks
    elif stage == "79":
        # Middle stage: crisp vertical left edge + intense asymmetric yellow core
        env = (
            1.28 * _ell(0.51, 0.71, 0.14, 0.13)
            + 0.82 * _ell(0.31, 0.60, 0.075, 0.18)
            + 0.76 * _ell(0.33, 0.28, 0.070, 0.15)
            + 0.68 * _ell(0.66, 0.57, 0.085, 0.12)
            + 0.62 * _ell(0.71, 0.28, 0.085, 0.13)
            + 0.44 * _ell(0.47, 0.87, 0.16, 0.055)
        )
        notch = 1.0 - 0.82 * _ell(0.51, 0.25, 0.08, 0.18)
        patch = env * notch * (0.50 * tex_a + 0.50 * tex_b) * (0.38 + 0.62 * ridges)
        core_flecks = 1.38 * _ell(0.51, 0.71, 0.10, 0.09) * np.clip(tex_b - 0.18, 0.0, 1.3)
        spec += 1.02 * patch + core_flecks
    else:
        # Mature stage 88: sharpest tall mottled column, vivid bright upper core, clean flanks
        env = (
            1.35 * _ell(0.49, 0.73, 0.145, 0.125)
            + 0.88 * _ell(0.33, 0.63, 0.075, 0.15)
            + 0.82 * _ell(0.67, 0.58, 0.08, 0.12)
            + 0.74 * _ell(0.39, 0.28, 0.068, 0.15)
            + 0.64 * _ell(0.69, 0.29, 0.075, 0.12)
            + 0.48 * _ell(0.49, 0.88, 0.16, 0.055)
            + 0.42 * _ell(0.28, 0.42, 0.055, 0.09)
        )
        notch = 1.0 - 0.85 * _ell(0.55, 0.26, 0.075, 0.18)
        patch = env * notch * (0.52 * tex_a + 0.48 * tex_b) * (0.42 + 0.58 * ridges)
        core_flecks = 1.48 * _ell(0.49, 0.74, 0.11, 0.09) * np.clip(tex_b - 0.15, 0.0, 1.35)
        spec += 1.02 * patch + core_flecks

    # Clean dark outer borders matching reference thumbnail framing
    margin_mask = (
        np.clip((u - 0.08) / 0.09, 0, 1)
        * np.clip((0.92 - u) / 0.09, 0, 1)
        * np.clip((v - 0.03) / 0.06, 0, 1)
        * np.clip((0.96 - v) / 0.06, 0, 1)
    )
    spec = spec * (0.08 + 0.92 * margin_mask)
    # Contrast punch so yellow core pops sharply against deep purple background
    spec = np.power(np.clip(spec / 1.15, 0.0, 1.0), 0.92)
    spec = gaussian_filter(spec, sigma=(0.35, 0.35))
    return np.clip(spec, 0.0, 1.0)


def _generate_panel_d_clusters(rng):
    # Crisp solid UMAP islands matching the exact reference silhouettes (normalized figure coords)
    # Cluster B (orange, left-middle with narrow horizontal tail pointing right toward i)
    b_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.138, 0.470, 0.025, 0.041, 8),
            (0.119, 0.472, 0.015, 0.028, -10),
            (0.156, 0.470, 0.018, 0.027, -18),
            (0.172, 0.461, 0.013, 0.008, -22),
            (0.181, 0.455, 0.008, 0.005, -24),
        ],
        n_pts=2400, bounds=(0.10, 0.195, 0.42, 0.525), edge_jitter=0.0014,
    )

    # Cluster i (vivid blue, right of B, elongated up-right with tiny bottom wisp)
    i_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.228, 0.464, 0.020, 0.028, -28),
            (0.240, 0.494, 0.014, 0.030, -18),
            (0.207, 0.452, 0.015, 0.014, -8),
            (0.191, 0.456, 0.010, 0.006, -12),
            (0.221, 0.428, 0.006, 0.018, 22),
            (0.233, 0.432, 0.008, 0.016, -24),
        ],
        n_pts=2100, bounds=(0.178, 0.265, 0.405, 0.545), edge_jitter=0.0014,
        sparse_halo_n=28, halo_sigma=0.0045,
    )

    # Cluster A (deep burgundy, bell/pear below i)
    a_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.228, 0.294, 0.027, 0.062, -6),
            (0.219, 0.258, 0.022, 0.038, 12),
            (0.243, 0.262, 0.020, 0.036, -12),
            (0.235, 0.354, 0.016, 0.030, -6),
            (0.214, 0.340, 0.014, 0.026, 20),
            (0.236, 0.234, 0.019, 0.018, -8),
        ],
        n_pts=3400, bounds=(0.190, 0.275, 0.205, 0.396), edge_jitter=0.0015,
    )

    # Cluster C (bright cyan, upper-right rounded tilted kidney blob)
    c_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.371, 0.770, 0.028, 0.056, -14),
            (0.383, 0.790, 0.022, 0.038, -28),
            (0.358, 0.742, 0.017, 0.032, 16),
            (0.389, 0.748, 0.016, 0.026, 12),
        ],
        n_pts=3200, bounds=(0.332, 0.415, 0.706, 0.840), edge_jitter=0.0015,
    )

    # Cluster E (hot pink, crescent below C with crisp separation gap)
    e_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.384, 0.656, 0.031, 0.038, -8),
            (0.355, 0.635, 0.019, 0.018, 12),
            (0.404, 0.660, 0.019, 0.034, 18),
            (0.382, 0.686, 0.018, 0.016, -8),
            (0.401, 0.692, 0.010, 0.012, 15),
        ],
        n_pts=2800, bounds=(0.330, 0.432, 0.606, 0.708), edge_jitter=0.0015,
        sparse_halo_n=14, halo_sigma=0.0055,
    )
    e_stray = np.array([
        [0.354, 0.710], [0.361, 0.708], [0.344, 0.682], [0.339, 0.664],
        [0.348, 0.692], [0.372, 0.712], [0.400, 0.706], [0.358, 0.700],
    ])
    e_pts = np.vstack([e_pts, e_stray])

    # Cluster F (bright purple, lower-right pear/ghost)
    f_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.376, 0.214, 0.026, 0.056, 4),
            (0.375, 0.272, 0.016, 0.032, 8),
            (0.355, 0.172, 0.016, 0.022, -16),
            (0.391, 0.176, 0.018, 0.030, 14),
            (0.339, 0.168, 0.011, 0.014, 12),
        ],
        n_pts=2800, bounds=(0.322, 0.420, 0.140, 0.312), edge_jitter=0.0015,
        sparse_halo_n=14, halo_sigma=0.0040,
    )

    # Cluster D (medium gray, strictly centered inside the dashed callout box!)
    d_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.464, 0.422, 0.029, 0.035, 12),
            (0.456, 0.448, 0.020, 0.030, -18),
            (0.478, 0.444, 0.017, 0.025, 22),
            (0.474, 0.472, 0.010, 0.016, 12),
            (0.439, 0.415, 0.012, 0.011, -12),
            (0.445, 0.402, 0.013, 0.011, 12),
        ],
        hole_ellipses=[(0.478, 0.434, 0.0042, 0.0052, 0)],
        n_pts=3000, bounds=(0.424, 0.502, 0.376, 0.500), edge_jitter=0.0012,
    )

    return {"B": b_pts, "i": i_pts, "A": a_pts, "C": c_pts, "E": e_pts, "F": f_pts, "D": d_pts}


def _generate_panel_e_cloud(rng):
    """Build the tightly contoured hollow-ring manifold of cluster D in panel e."""
    # Gray background cloud ("全部") - strictly bounded in [0.538, 0.852] x [0.145, 0.708]
    all_pts = _sample_blob_sdf(
        rng,
        ellipses=[
            # Lower massive basin
            (0.654, 0.278, 0.068, 0.105, 18),
            (0.630, 0.214, 0.056, 0.056, -16),
            (0.716, 0.274, 0.062, 0.088, -22),
            (0.586, 0.248, 0.044, 0.056, -30),
            (0.582, 0.338, 0.032, 0.062, -16),
            (0.648, 0.390, 0.048, 0.046, 12),
            # Upper curved arch
            (0.718, 0.642, 0.038, 0.056, 18),
            (0.672, 0.592, 0.042, 0.054, -26),
            (0.634, 0.494, 0.036, 0.054, 16),
            (0.768, 0.558, 0.048, 0.052, -18),
            (0.812, 0.496, 0.038, 0.064, -26),
            (0.816, 0.402, 0.032, 0.062, 12),
            (0.778, 0.326, 0.040, 0.050, 16),
        ],
        hole_ellipses=[
            (0.718, 0.468, 0.031, 0.036, -14),
            (0.668, 0.506, 0.022, 0.028, 12),
            (0.768, 0.422, 0.017, 0.023, -10),
        ],
        n_pts=8800, bounds=(0.538, 0.854, 0.145, 0.708), edge_jitter=0.0020,
    )
    # Sparse bridge wisps inside the upper central valley for organic topology
    bridge = _sample_blob_sdf(
        rng,
        ellipses=[(0.714, 0.478, 0.030, 0.038, 0), (0.670, 0.500, 0.024, 0.028, 0)],
        n_pts=140, bounds=(0.640, 0.750, 0.435, 0.535), edge_jitter=0.0022,
    )
    all_pts = np.vstack([all_pts, bridge])

    # Stage 70 (deep plum): tightly hugs the bottom-left crescent rim
    s70 = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.562, 0.258, 0.020, 0.052, 28),
            (0.590, 0.194, 0.030, 0.026, -34),
            (0.553, 0.294, 0.014, 0.030, 12),
            (0.622, 0.168, 0.024, 0.018, -16),
        ],
        n_pts=240, bounds=(0.538, 0.654, 0.148, 0.340), edge_jitter=0.0018,
    )
    s70 = np.vstack([s70, np.array([[0.576, 0.302], [0.608, 0.256], [0.654, 0.250], [0.620, 0.232]])])

    # Stage 79 (crimson red): concentrated in lower-right lobe + sparse upward wisps
    s79 = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.766, 0.312, 0.030, 0.044, -14),
            (0.734, 0.336, 0.020, 0.030, 20),
            (0.790, 0.340, 0.018, 0.034, -16),
            (0.752, 0.268, 0.018, 0.022, 12),
        ],
        n_pts=220, bounds=(0.708, 0.818, 0.240, 0.388), edge_jitter=0.0020,
    )
    s79 = np.vstack([s79, np.array([
        [0.720, 0.365], [0.715, 0.398], [0.763, 0.468], [0.758, 0.495],
        [0.722, 0.422], [0.785, 0.410], [0.738, 0.244], [0.772, 0.238],
        [0.742, 0.478], [0.768, 0.456], [0.728, 0.285], [0.788, 0.278],
    ])])

    # Stage 88 (warm peach): upper-left arch & right wing strictly contoured
    s88 = _sample_blob_sdf(
        rng,
        ellipses=[
            (0.676, 0.590, 0.034, 0.044, -30),
            (0.724, 0.614, 0.028, 0.028, 12),
            (0.766, 0.544, 0.040, 0.042, -24),
            (0.810, 0.508, 0.034, 0.048, -24),
            (0.824, 0.448, 0.024, 0.052, 10),
            (0.824, 0.388, 0.019, 0.036, 18),
            (0.726, 0.538, 0.022, 0.030, 14),
            (0.656, 0.556, 0.018, 0.028, 18),
        ],
        hole_ellipses=[(0.726, 0.486, 0.028, 0.036, -12)],
        n_pts=980, bounds=(0.630, 0.854, 0.340, 0.654), edge_jitter=0.0020,
    )
    s88_scatter = np.array([
        [0.732, 0.442], [0.752, 0.420], [0.762, 0.398], [0.742, 0.376],
        [0.720, 0.365], [0.706, 0.382], [0.718, 0.415], [0.774, 0.432],
        [0.746, 0.456], [0.785, 0.370], [0.796, 0.352], [0.760, 0.354],
        [0.692, 0.518], [0.680, 0.495], [0.748, 0.335], [0.725, 0.348],
    ])
    s88 = np.vstack([s88, s88_scatter])

    all_pts = np.vstack([all_pts, s70[::2], s79[::2], s88[::2]])
    return all_pts, s70, s79, s88


def _draw_scale_bar(ax, x0, y0, dx, dy, lw=2.2):
    ax.plot([x0, x0], [y0, y0 + dy], color="#FFFFFF", lw=lw, solid_capstyle="projecting", zorder=10)
    ax.plot([x0, x0 + dx], [y0, y0], color="#FFFFFF", lw=lw, solid_capstyle="projecting", zorder=10)


def main():
    rng = np.random.default_rng(20260408)
    cluster_colors, stage_colors, spec_cmap = _resolve_colors()

    # Exact reference aspect ratio: 1456 / 618 = 2.356
    fig = plt.figure(figsize=(11.78, 5.0), facecolor="#FFFFFF")

    # Full-figure canvas axes in normalized [0, 1] x [0, 1] coordinates
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    ax.set_facecolor("#FFFFFF")

    # Tiny white corner anchors to preserve exact figsize AR under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker="o", markersize=0.6, color="#FFFFFF")

    # Panel letters
    ax.text(0.049, 0.875, "d", fontsize=17, fontweight="bold", ha="center", va="center", color="#000000")
    ax.text(0.490, 0.875, "e", fontsize=17, fontweight="bold", ha="center", va="center", color="#000000")

    # ---------- Panel d: Top-left strip spectrogram ----------
    spec_box = [0.101, 0.646, 0.217, 0.194]
    ax_spec = fig.add_axes(spec_box)
    strip_spec, segs = _make_strip_spectrogram(rng)
    ax_spec.imshow(strip_spec, origin="lower", aspect="auto", cmap=spec_cmap, vmin=0.0, vmax=1.0, interpolation="bilinear")
    ax_spec.set_xticks([])
    ax_spec.set_yticks([])
    for sp in ax_spec.spines.values():
        sp.set_visible(False)

    # White segment bars inside top edge + black labels above spectrogram
    label_map = {
        "i1": "i", "i2": "i", "i3": "i",
        "A": "A", "B": "B", "C": "C",
        "D": "D", "E": "E", "F": "F",
    }
    label_pos_x = {}
    for key, (t0, t1) in segs.items():
        H, W = strip_spec.shape
        x_l = t0 * W
        x_r = t1 * W
        ax_spec.plot([x_l, x_r], [H * 0.935, H * 0.935], color="#FFFFFF", lw=3.0, solid_capstyle="butt", zorder=9)
        cx_fig = spec_box[0] + 0.5 * (t0 + t1) * spec_box[2]
        label_pos_x[key] = cx_fig

    # Ensure crisp horizontal clearance for closely spaced A, B, C labels
    label_pos_x["A"] = max(label_pos_x["A"], 0.189)
    label_pos_x["B"] = max(label_pos_x["B"], label_pos_x["A"] + 0.017)
    label_pos_x["C"] = max(label_pos_x["C"], label_pos_x["B"] + 0.017)
    for key, cx_fig in label_pos_x.items():
        ax.text(
            cx_fig, spec_box[1] + spec_box[3] + 0.010, label_map[key],
            fontsize=11.0, fontweight="normal", ha="center", va="bottom", color="#111111",
        )

    # Scale bar in bottom-left of strip spectrogram
    H, W = strip_spec.shape
    _draw_scale_bar(ax_spec, W * 0.018, H * 0.06, W * 0.045, H * 0.135, lw=2.3)

    # ---------- Panel d: UMAP clusters ----------
    clusters = _generate_panel_d_clusters(rng)
    draw_order = ["B", "i", "A", "C", "E", "F", "D"]
    for key in draw_order:
        pts = clusters[key]
        ax.scatter(
            pts[:, 0], pts[:, 1],
            s=8.5, c=cluster_colors[key], edgecolors="none",
            alpha=1.0, linewidths=0, zorder=4 if key != "i" else 5, rasterized=True,
        )

    cluster_label_coords = {
        "B": (0.135, 0.468),
        "i": (0.236, 0.465),
        "A": (0.228, 0.278),
        "C": (0.371, 0.768),
        "E": (0.388, 0.656),
        "F": (0.376, 0.214),
        "D": (0.464, 0.434),
    }
    for key, (lx, ly) in cluster_label_coords.items():
        ax.text(
            lx, ly, key,
            fontsize=11.5, fontweight="normal", ha="center", va="center",
            color=_text_color_for(cluster_colors[key]), zorder=7,
        )

    # Panel d axis L-indicator
    ax.plot([0.105, 0.105, 0.168], [0.305, 0.167, 0.167], color="#000000", lw=2.1, solid_capstyle="butt", solid_joinstyle="miter", zorder=6)
    ax.text(0.1365, 0.146, "UMAP1", fontsize=11.5, ha="center", va="top", color="#111111")
    ax.text(0.095, 0.236, "UMAP2", fontsize=11.5, ha="right", va="center", rotation=90, color="#111111")

    # ---------- Zoom callout dashed box & connector lines ----------
    bx0, by0, bw, bh = 0.415, 0.354, 0.094, 0.168
    rect = Rectangle(
        (bx0, by0), bw, bh,
        fill=False, edgecolor="#000000", linewidth=3.4, linestyle=(0, (1.4, 1.3)), zorder=8,
    )
    ax.add_patch(rect)
    ax.plot([bx0 + bw, 0.640], [by0 + bh, 0.625], color="#000000", lw=3.2, linestyle=(0, (1.4, 1.4)), zorder=8)
    ax.plot([bx0 + bw, 0.544], [by0, 0.254], color="#000000", lw=3.2, linestyle=(0, (1.4, 1.4)), zorder=8)

    # ---------- Panel e: Zoomed manifold scatter ----------
    all_pts, s70, s79, s88 = _generate_panel_e_cloud(rng)

    ax.scatter(all_pts[:, 0], all_pts[:, 1], s=26, c=stage_colors["all"], edgecolors="#6D6D6D", linewidths=0.25, alpha=0.68, zorder=3, rasterized=True)
    ax.scatter(s70[:, 0], s70[:, 1], s=26, c=stage_colors["70"], edgecolors="#59163F", linewidths=0.25, alpha=0.82, zorder=4, rasterized=True)
    ax.scatter(s79[:, 0], s79[:, 1], s=26, c=stage_colors["79"], edgecolors="#AD222E", linewidths=0.25, alpha=0.80, zorder=5, rasterized=True)
    ax.scatter(s88[:, 0], s88[:, 1], s=26, c=stage_colors["88"], edgecolors="#C98A66", linewidths=0.22, alpha=0.88, zorder=6, rasterized=True)

    # Legend in upper-left of panel e (desensitized Chinese labels)
    legend_handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=8.5,
               markerfacecolor=stage_colors["all"], markeredgecolor="#666666", markeredgewidth=0.6, alpha=0.78, label="全部"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=8.5,
               markerfacecolor=stage_colors["70"], markeredgecolor="#59163F", markeredgewidth=0.6, alpha=0.88, label="阶段 70"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=8.5,
               markerfacecolor=stage_colors["79"], markeredgecolor="#AD222E", markeredgewidth=0.6, alpha=0.88, label="阶段 79"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=8.5,
               markerfacecolor=stage_colors["88"], markeredgecolor="#C98A66", markeredgewidth=0.6, alpha=0.92, label="阶段 88"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.514, 0.835),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.62,
        borderaxespad=0.0,
        fontsize=12.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")

    # ---------- Panel e: Three zoom-in spectrograms & arrows ----------
    zoom_specs = [
        ("88", [0.878, 0.625, 0.081, 0.214], (0.763, 0.468), False),
        ("79", [0.878, 0.365, 0.081, 0.214], (0.763, 0.312), False),
        ("70", [0.878, 0.100, 0.081, 0.214], (0.552, 0.286), True),
    ]
    for st_key, box, (px, py), show_scale in zoom_specs:
        ax_z = fig.add_axes(box)
        z_img = _make_d_zoom_spec(rng, st_key)
        ax_z.imshow(z_img, origin="lower", aspect="auto", cmap=spec_cmap, vmin=0.0, vmax=1.0, interpolation="bilinear")
        ax_z.set_xticks([])
        ax_z.set_yticks([])
        for sp in ax_z.spines.values():
            sp.set_visible(False)
        if show_scale:
            hz, wz = z_img.shape
            _draw_scale_bar(ax_z, wz * 0.055, hz * 0.05, wz * 0.23, hz * 0.125, lw=2.2)

        # Highlight anchor point & crisp arrow to left edge of spectrogram
        ax.scatter([px], [py], s=26, c="#000000", edgecolors="none", zorder=11)
        arr = FancyArrowPatch(
            (px, py),
            (box[0] - 0.008, box[1] + 0.5 * box[3]),
            arrowstyle="-|>,head_length=5.5,head_width=2.8",
            linewidth=1.15,
            color="#000000",
            shrinkA=0,
            shrinkB=0,
            zorder=12,
        )
        ax.add_patch(arr)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
