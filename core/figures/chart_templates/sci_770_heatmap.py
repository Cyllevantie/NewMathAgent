# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _value_noise(x: np.ndarray, y: np.ndarray, freq: int, rng: np.random.Generator) -> np.ndarray:
    """Smooth periodic 2D value noise evaluated via quintic interpolation."""
    g = rng.uniform(-1.0, 1.0, size=(freq, freq))
    gx = x * freq
    gy = y * freq
    ix0 = np.floor(gx)
    iy0 = np.floor(gy)
    fx = gx - ix0
    fy = gy - iy0
    ix = np.mod(ix0.astype(np.int32), freq)
    iy = np.mod(iy0.astype(np.int32), freq)
    ix1 = (ix + 1) % freq
    iy1 = (iy + 1) % freq
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    v00 = g[iy, ix]
    v10 = g[iy, ix1]
    v01 = g[iy1, ix]
    v11 = g[iy1, ix1]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def _fbm(x: np.ndarray, y: np.ndarray, freqs, weights, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, dtype=np.float64)
    norm = 0.0
    for f, w in zip(freqs, weights):
        out += w * _value_noise(x, y, f, rng)
        norm += w
    return out / (norm + 1e-12)


def _ribbon_field(
    X: np.ndarray,
    Y: np.ndarray,
    pts: np.ndarray,
    width: float,
    amp: float,
    width_end: float | None = None,
) -> np.ndarray:
    """Smooth glowing filament along a polyline in normalized [0, L] coordinates."""
    best = np.full_like(X, 1e9, dtype=np.float64)
    w_best = np.full_like(X, width, dtype=np.float64)
    n_seg = len(pts) - 1
    for i in range(n_seg):
        p0 = pts[i]
        p1 = pts[i + 1]
        vx = p1[0] - p0[0]
        vy = p1[1] - p0[1]
        seg2 = vx * vx + vy * vy + 1e-12
        t = np.clip(((X - p0[0]) * vx + (Y - p0[1]) * vy) / seg2, 0.0, 1.0)
        dx = X - (p0[0] + t * vx)
        dy = Y - (p0[1] + t * vy)
        d = np.sqrt(dx * dx + dy * dy)
        if width_end is not None:
            frac = (i + t) / n_seg
            w_loc = width * (1.0 - frac) + width_end * frac
        else:
            w_loc = width
        # Smooth soft-min blend by selecting normalized distance
        ratio = d / (w_loc + 1e-12)
        cur_ratio = best / (w_best + 1e-12)
        mask = ratio < cur_ratio
        best = np.where(mask, d, best)
        w_best = np.where(mask, w_loc, w_best)
    return amp * np.exp(-0.5 * (best / (w_best + 1e-12)) ** 2)


def _build_mhd_field(n: int = 520, domain_max: float = 1.28):
    lin = np.linspace(0.0, domain_max, n)
    X, Y = np.meshgrid(lin, lin)
    xn = X / domain_max
    yn = Y / domain_max

    # Low- and mid-frequency domain warping for natural billowing MHD shear boundaries
    wx1 = _fbm(xn, yn, (3, 6, 12, 24), (1.0, 0.55, 0.3, 0.16), seed=101)
    wy1 = _fbm(xn, yn, (3, 6, 12, 24), (1.0, 0.55, 0.3, 0.16), seed=202)
    wx2 = _fbm(xn + 0.08 * wx1, yn + 0.08 * wy1, (5, 11, 22, 40), (1.0, 0.6, 0.32, 0.18), seed=303)
    wy2 = _fbm(xn + 0.08 * wy1, yn - 0.08 * wx1, (5, 11, 22, 40), (1.0, 0.6, 0.32, 0.18), seed=404)

    # Fine swirl warping for intergranular dark turbulent zones (richer KH curl filaments)
    fine_a = _fbm(xn + 0.135 * wx2, yn + 0.135 * wy2, (12, 24, 46, 82), (1.0, 0.72, 0.48, 0.28), seed=505)
    fine_b = _fbm(xn - 0.125 * wy2 + 0.095 * fine_a, yn + 0.125 * wx2 - 0.095 * fine_a,
                  (16, 32, 60, 96), (1.0, 0.68, 0.42, 0.24), seed=606)

    # Warped coordinates for sharp organic plume edges
    Xw = X + 0.048 * wx1 + 0.022 * wx2
    Yw = Y + 0.048 * wy1 + 0.022 * wy2

    # 1) Upper smooth converging downflow plume mask (matches broad upper bowl in reference)
    # Left wall bows inward near y=0.72..0.95; right wall bows inward near y=0.60..0.92
    left_edge = (
        0.04
        + 0.28 * _smoothstep(1.22, 0.88, Yw)
        + 0.10 * _smoothstep(0.92, 0.56, Yw)
        + 0.045 * np.sin(Yw * 11.0 - 0.8)
    )
    # Bulbous dark-purple left lobe intruding around y in [0.65, 0.94]
    left_lobe = 1.0 - np.exp(-(((Yw - 0.80) / 0.16) ** 2 + ((Xw - 0.14) / 0.18) ** 2))
    right_edge = (
        1.22
        - 0.26 * _smoothstep(1.18, 0.85, Yw)
        - 0.15 * _smoothstep(0.88, 0.56, Yw)
        + 0.045 * np.sin(Yw * 10.0 + 0.6)
    )
    # Bottom of the smooth upper plume slopes gently from (0.36, 0.56) to (0.76, 0.53)
    bot_edge = 0.53 + 0.07 * ((Xw - 0.56) / 0.30) ** 2 + 0.032 * np.sin(Xw * 13.0)

    m_top = (
        _smoothstep(left_edge - 0.04, left_edge + 0.04, Xw)
        * _smoothstep(right_edge + 0.04, right_edge - 0.04, Xw)
        * _smoothstep(bot_edge - 0.04, bot_edge + 0.04, Yw)
    )
    # Carve upper-left dark turbulent lobe strongly up to y~0.94
    m_top *= _smoothstep(0.18, 0.42, left_lobe)
    # Carve upper-right dark turbulent bulge up to y~0.92
    right_bulge = _smoothstep(0.76, 0.92, Xw) * _smoothstep(1.06, 0.86, Yw)
    m_top *= (1.0 - 0.92 * right_bulge)
    # Carve lower-right tip around (0.85, 0.60) smoothly back to open blue-teal bay
    top_center_keep = np.exp(-(((Xw - 0.56) / 0.28) ** 2 + ((Yw - 0.92) / 0.36) ** 2))
    m_top = np.clip(np.maximum(m_top, 0.82 * _smoothstep(0.32, 0.65, top_center_keep)), 0.0, 1.0)
    # Also ensure top-left edge strip near x=0, y>0.97 is bright/laminar
    top_left_corner = _smoothstep(0.18, 0.03, Xw) * _smoothstep(0.95, 1.06, Yw)
    m_top = np.clip(m_top + 0.65 * top_left_corner, 0.0, 1.0)
    # Suppress top-right corner slightly where shear wraps down
    top_right_cut = _smoothstep(0.92, 1.15, Xw) * _smoothstep(0.98, 0.82, Yw)
    m_top *= (1.0 - 0.85 * top_right_cut)

    # Smooth billowy edges of the dark lobes overlapping the top plume
    billow_noise = _fbm(xn + 0.06 * wx1, yn + 0.06 * wy1, (14, 28, 52), (1.0, 0.55, 0.3), seed=707)
    m_top = _smoothstep(0.28, 0.72, m_top + 0.14 * billow_noise * (1.0 - np.abs(2.0 * m_top - 1.0)))

    # 2) Lower-right diagonal smooth teal channel (entering from x=1.28,y=0.35 down-left to x=0.68,y=0.05)
    # Signed coordinate along channel normal
    ang = np.deg2rad(30.0)
    ca, sa = np.cos(ang), np.sin(ang)
    cx0, cy0 = 1.00, 0.21
    u_ch = (Xw - cx0) * ca + (Yw - cy0) * sa
    v_ch = -(Xw - cx0) * sa + (Yw - cy0) * ca
    half_w = 0.105 + 0.055 * _smoothstep(-0.32, 0.18, u_ch)
    m_br = (
        _smoothstep(half_w + 0.035, half_w - 0.03, np.abs(v_ch + 0.015 * np.sin(u_ch * 10.0)))
        * _smoothstep(-0.40, -0.26, u_ch)
        * _smoothstep(0.45, 0.30, u_ch)
    )
    # Widen slightly into bottom edge around x in [0.68, 0.90]
    m_br_foot = np.exp(-(((Xw - 0.74) / 0.12) ** 2 + ((Yw - 0.06) / 0.08) ** 2))
    m_br = np.clip(np.maximum(m_br, 0.85 * m_br_foot), 0.0, 1.0)
    # Carve subtle dark bottom-right corner below the channel
    br_dark_cut = _smoothstep(0.95, 1.15, Xw) * _smoothstep(0.18, 0.04, Yw)
    m_br *= (1.0 - 0.85 * br_dark_cut)

    # 3) Build sharp turbulent filamentary texture for dark intergranular regions
    ridge1 = np.exp(-((np.abs(fine_a) / 0.088) ** 1.18))
    ridge2 = np.exp(-((np.abs(fine_b) / 0.078) ** 1.25))
    swirl_val = 0.56 * ridge1 + 0.44 * ridge2
    # Deep vortex cores remain very dark purple; razor-thin curly shear ridges rise to lavender/slate-blue/teal
    turb_tex = 0.018 + 0.225 * (swirl_val ** 1.25) + 0.055 * np.clip(fine_a + 0.22, 0.0, 1.0) * (1.0 - m_top)
    # Subtle micro-bright teal flecks along strongest shear curls
    turb_tex += 0.09 * (ridge1 * ridge2) ** 1.4
    # Slightly darker in the middle-right & lower-left deep turbulent pockets
    turb_tex *= 0.80 + 0.30 * _fbm(xn, yn, (4, 8), (1.0, 0.5), seed=808)

    # Smooth interior of top plume: slate indigo-blue matching reference (#3C538A) with subtle vertical streaks
    streaks = _fbm(xn * 2.2 + 0.03 * wx1, yn * 0.45 + 0.02 * wy1, (6, 14, 26), (1.0, 0.5, 0.25), seed=909)
    top_tex = (
        0.215
        + 0.085 * _smoothstep(1.22, 0.60, Y)
        + 0.038 * streaks
        - 0.045 * _smoothstep(0.92, 1.28, Y) * np.exp(-((X - 0.58) / 0.30) ** 2)
    )
    # Soft cyan-blue luminous glow along left inner wall and bottom rim of top plume
    top_rim = np.exp(-((Y - (bot_edge + 0.06)) / 0.095) ** 2) * np.exp(-((X - 0.52) / 0.34) ** 2)
    left_glow = np.exp(-((X - (left_edge + 0.05)) / 0.085) ** 2) * _smoothstep(0.45, 0.98, Y)
    top_tex += 0.135 * top_rim + 0.11 * left_glow

    # Smooth interior of lower-right plume: predominantly lush smooth teal-emerald (minimal yellow)
    br_tex = (
        0.46
        + 0.12 * _smoothstep(0.22, -0.22, u_ch)
        + 0.045 * streaks
        + 0.045 * np.exp(-((v_ch + 0.045) / 0.055) ** 2)
    )

    # Blend base regions
    S = turb_tex * (1.0 - m_top) + top_tex * m_top
    S = S * (1.0 - m_br) + br_tex * m_br

    # 4) Sharp luminous shear sheets / magnetic-intensity filaments along boundaries
    Xf = X + 0.026 * wx2 + 0.013 * fine_a
    Yf = Y + 0.026 * wy2 + 0.013 * fine_b

    # (a) Main bright yellow-green diagonal shear core at (0.21, 0.41) -> (0.35, 0.57) (wispy, not blobby)
    rib_main_core = _ribbon_field(
        Xf, Yf,
        np.array([[0.215, 0.41], [0.25, 0.48], [0.30, 0.52], [0.35, 0.57]]),
        width=0.025, amp=0.88, width_end=0.016,
    )
    # Feathered lime-teal halo and rightward wispy branch
    rib_main_halo = _ribbon_field(
        Xf, Yf,
        np.array([[0.21, 0.40], [0.27, 0.49], [0.34, 0.56], [0.43, 0.56], [0.54, 0.55]]),
        width=0.042, amp=0.45, width_end=0.014,
    )
    # (b) Left vertical-curved teal-green shear sheet climbing up the left wall of the top plume
    rib_left_wall = _ribbon_field(
        Xf, Yf,
        np.array([[0.34, 0.57], [0.38, 0.67], [0.36, 0.78], [0.32, 0.89], [0.29, 0.99], [0.34, 1.13], [0.38, 1.28]]),
        width=0.040, amp=0.36, width_end=0.022,
    )
    # Secondary brighter green tongue near (0.30, 0.66..0.82)
    rib_left_tongue = _ribbon_field(
        Xf, Yf,
        np.array([[0.29, 0.56], [0.33, 0.66], [0.32, 0.79]]),
        width=0.022, amp=0.38, width_end=0.015,
    )
    # (c) Lower-left sharp yellow-green trailing tendrils curving down from the core
    rib_tail1 = _ribbon_field(
        Xf, Yf,
        np.array([[0.22, 0.40], [0.195, 0.31], [0.22, 0.22], [0.265, 0.14], [0.30, 0.10]]),
        width=0.010, amp=0.80, width_end=0.009,
    )
    rib_tail2 = _ribbon_field(
        Xf, Yf,
        np.array([[0.29, 0.41], [0.31, 0.32], [0.285, 0.24], [0.295, 0.17]]),
        width=0.013, amp=0.46, width_end=0.009,
    )
    rib_tail3 = _ribbon_field(
        Xf, Yf,
        np.array([[0.34, 0.48], [0.38, 0.43], [0.37, 0.35], [0.35, 0.28]]),
        width=0.011, amp=0.36, width_end=0.008,
    )
    # (d) Top-left bright green/yellow edge flare wrapping around (0.0, 0.98..1.28)
    rib_tl = _ribbon_field(
        Xf, Yf,
        np.array([[0.01, 1.28], [0.02, 1.15], [0.00, 1.03], [0.03, 0.98], [0.11, 0.98]]),
        width=0.020, amp=0.68, width_end=0.011,
    )
    rib_tl_spur = _ribbon_field(
        Xf, Yf,
        np.array([[0.00, 1.06], [0.07, 1.10], [0.11, 1.18]]),
        width=0.018, amp=0.34, width_end=0.012,
    )
    # (e) Right concave shear boundary ribbon (teal-to-lime curving arc)
    rib_right_arc = _ribbon_field(
        Xf, Yf,
        np.array([[0.71, 0.56], [0.76, 0.52], [0.84, 0.55], [0.88, 0.62], [0.83, 0.70], [0.79, 0.76]]),
        width=0.024, amp=0.48, width_end=0.016,
    )
    rib_right_top = _ribbon_field(
        Xf, Yf,
        np.array([[1.10, 1.05], [1.18, 0.98], [1.24, 0.91], [1.28, 0.85]]),
        width=0.030, amp=0.42, width_end=0.024,
    )
    rib_right_corner = _ribbon_field(
        Xf, Yf,
        np.array([[1.27, 0.96], [1.22, 1.02], [1.27, 1.10]]),
        width=0.020, amp=0.52, width_end=0.016,
    )
    # (f) Lower-right channel subtle lime-yellow glint at cusp & gentle rim (keep channel mainly teal!)
    rib_br_cusp = _ribbon_field(
        Xf, Yf,
        np.array([[0.64, 0.055], [0.69, 0.055], [0.725, 0.095]]),
        width=0.016, amp=0.40, width_end=0.013,
    )
    rib_br_rim = _ribbon_field(
        Xf, Yf,
        np.array([[0.84, 0.17], [0.91, 0.235], [1.00, 0.28]]),
        width=0.016, amp=0.22, width_end=0.012,
    )
    rib_br_edge = _ribbon_field(
        Xf, Yf,
        np.array([[1.26, 0.14], [1.24, 0.20], [1.28, 0.28]]),
        width=0.015, amp=0.36, width_end=0.012,
    )
    # (g) Minor faint wisps inside turbulent shear lane for realism
    rib_wisp1 = _ribbon_field(
        Xf, Yf,
        np.array([[0.58, 0.26], [0.60, 0.20], [0.64, 0.18]]),
        width=0.009, amp=0.44, width_end=0.008,
    )
    rib_wisp2 = _ribbon_field(
        Xf, Yf,
        np.array([[0.82, 0.12], [0.85, 0.08], [0.88, 0.02]]),
        width=0.013, amp=0.28, width_end=0.011,
    )
    rib_wisp3 = _ribbon_field(
        Xf, Yf,
        np.array([[0.77, 0.44], [0.81, 0.48]]),
        width=0.011, amp=0.26,
    )

    ribbons = (
        rib_main_core
        + rib_main_halo
        + rib_left_wall
        + rib_left_tongue
        + rib_tail1
        + rib_tail2
        + rib_tail3
        + rib_tl
        + rib_tl_spur
        + rib_right_arc
        + rib_right_top
        + rib_right_corner
        + rib_br_cusp
        + rib_br_rim
        + rib_br_edge
        + rib_wisp1
        + rib_wisp2
        + rib_wisp3
    )
    # Stronger wispy modulation so bright yellow regions feather naturally into filaments
    ribbons *= (0.68 + 0.56 * np.clip(0.5 + 0.9 * fine_a, 0.0, 1.0))

    # Smooth highlight blending avoiding flat clipped yellow blobs
    S = S + ribbons * (1.0 - 0.62 * S)
    # Subtle localized ultra-bright yellow peak at (0.275, 0.495) matching reference
    core_peak = 0.28 * np.exp(-(((Xf - 0.270) / 0.036) ** 2 + ((Yf - 0.495) / 0.045) ** 2))
    S = np.clip(S + core_peak, 0.0, 1.0)
    S = gaussian_filter(S, sigma=0.38)
    S = np.clip(S, 0.0, 1.0)

    # 5) Divergence-free velocity field via blended streamfunction
    # Smooth downward flow in top plume (v ~ (0, -1)), curving gently outward near its base
    vx_top = 0.14 * (X - 0.58) * _smoothstep(1.22, 0.56, Y) + 0.06 * wx1
    vy_top = -1.0 + 0.12 * np.abs(X - 0.58) * _smoothstep(0.92, 0.56, Y)

    # Top-left bright edge jet sweeps steeply down-left
    jet_tl = _smoothstep(0.18, 0.02, X) * _smoothstep(0.92, 1.06, Y)
    vx_top = vx_top * (1.0 - 0.8 * jet_tl) + (-0.52) * jet_tl
    vy_top = vy_top * (1.0 - 0.8 * jet_tl) + (-0.85) * jet_tl

    # Top-right mild inward curl matching upper-right arrows
    tr_curl = _smoothstep(0.95, 1.24, X) * _smoothstep(0.96, 1.26, Y)
    vx_top += -0.28 * tr_curl * (1.0 + 0.6 * wx1)
    vy_top += 0.22 * tr_curl * wx2

    # Smooth diagonal outflow in lower-right channel (pointing down-left ~ -148 deg)
    vx_br = -0.84 + 0.10 * np.sin((Y - 0.2) * 8.0)
    vy_br = -0.54 + 0.10 * np.cos((X - 0.9) * 8.0)

    # Turbulent curl-noise velocity from multi-scale streamfunction (chaotic small-scale eddies)
    psi_turb = (
        0.42 * _fbm(xn + 0.07 * wx1, yn + 0.07 * wy1, (10, 18, 32), (1.0, 0.65, 0.35), seed=1111)
        + 0.58 * _fbm(xn + 0.09 * wx2, yn - 0.09 * wy2, (18, 30, 48), (1.0, 0.72, 0.42), seed=1212)
    )
    psi_turb = gaussian_filter(psi_turb, sigma=1.1)
    dpsi_dy, dpsi_dx = np.gradient(psi_turb, lin, lin)
    vx_t = dpsi_dy
    vy_t = -dpsi_dx
    # Normalize turbulent unit directions gently so every eddy arrow reads sharply
    mag_t = np.hypot(vx_t, vy_t) + 1e-8
    vx_t = vx_t / mag_t
    vy_t = vy_t / mag_t

    # Slight mean shear drift in middle turbulent band (down-left)
    drift_mask = _smoothstep(0.62, 0.25, Y) * _smoothstep(0.25, 0.95, X)
    vx_t = vx_t - 0.20 * drift_mask
    vy_t = vy_t - 0.14 * drift_mask

    # Blend smooth & turbulent velocities
    vx = vx_t * (1.0 - m_top) + vx_top * m_top
    vy = vy_t * (1.0 - m_top) + vy_top * m_top
    vx = vx * (1.0 - m_br) + vx_br * m_br
    vy = vy * (1.0 - m_br) + vy_br * m_br

    # Softly normalize vector magnitude so arrows stay sleek, separated, and crisp everywhere
    speed = np.hypot(vx, vy) + 1e-8
    ux = vx / speed
    uy = vy / speed
    # Keep arrows short and uniform with gentle laminar boost matching the reference darts
    scale_field = 0.80 + 0.17 * np.clip(m_top + 0.8 * m_br, 0.0, 1.0)
    scale_field *= 0.90 + 0.14 * np.tanh(speed * 1.4)
    return X, Y, S, ux * scale_field, uy * scale_field, domain_max


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    has_discrete_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_discrete_override:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("custom_theme_field", pal[:6])
    # Exact viridis-matched anchors aligned with reference swatches
    anchors = [
        (0.00, "#3F0B5A"),
        (0.14, "#4A2A77"),
        (0.28, "#3E4B8A"),
        (0.42, "#31688E"),
        (0.56, "#268A8B"),
        (0.70, "#35B079"),
        (0.84, "#85D04B"),
        (0.94, "#CBE135"),
        (1.00, "#FCE724"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("mhd_ref_viridis", anchors)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    X, Y, S, U, V, domain_max = _build_mhd_field(n=520, domain_max=1.28)
    cmap = _resolve_cmap()

    # Exact square-ish aspect ratio matching reference image (779x790 -> AR=0.986)
    fig = plt.figure(figsize=(6.40, 6.49), dpi=240, facecolor="#FFFFFF")

    # Match exact plot box placement inside the reference canvas
    ax = fig.add_axes([0.190, 0.145, 0.745, 0.745])
    ax.imshow(
        S,
        origin="lower",
        extent=[0.0, domain_max, 0.0, domain_max],
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        aspect="equal",
        zorder=1,
    )

    # White velocity vector grid: 33 x 33 evenly spaced arrows inside the square field
    nq = 33
    # Place arrows slightly inset from the outer border just like the reference
    pad = domain_max * 0.016
    qx_1d = np.linspace(pad, domain_max - pad, nq)
    qy_1d = np.linspace(pad, domain_max - pad, nq)
    QX, QY = np.meshgrid(qx_1d, qy_1d)
    ix = np.rint((QX / domain_max) * (S.shape[1] - 1)).astype(np.int32)
    iy = np.rint((QY / domain_max) * (S.shape[0] - 1)).astype(np.int32)
    QU = U[iy, ix]
    QV = V[iy, ix]

    # High-contrast arrow color (white on dark/standard viridis; dark if background average is very bright)
    mean_rgb = cmap(float(np.mean(S)))[:3]
    mean_lum = 0.2126 * mean_rgb[0] + 0.7152 * mean_rgb[1] + 0.0722 * mean_rgb[2]
    arrow_color = "#1A1A1A" if mean_lum > 0.68 else "#FFFFFF"

    ax.quiver(
        QX,
        QY,
        QU,
        QV,
        color=arrow_color,
        pivot="mid",
        scale=53.0,
        scale_units="width",
        width=0.0024,
        headwidth=3.5,
        headlength=4.4,
        headaxislength=3.7,
        minlength=0.0,
        alpha=0.95,
        zorder=3,
    )

    # Ticks & spines matching Nature style
    ax.set_xlim(0.0, domain_max)
    ax.set_ylim(0.0, domain_max)
    ax.set_xticks([0.0, 0.5, 1.0])
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_xticklabels(["0", "0.5", "1.0"], fontsize=14.5, color="#111111")
    ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=14.5, color="#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.1, pad=7.0, color="#111111")
    for spine in ax.spines.values():
        spine.set_linewidth(1.1)
        spine.set_color("#111111")

    # Chinese-localized, domain-desensitized labels
    ax.set_xlabel("空间尺度 (Mm)", fontsize=15.0, labelpad=10.0, color="#111111")
    ax.set_ylabel("空间尺度 (Mm)", fontsize=15.0, labelpad=11.0, color="#111111")

    # Nature-style bold lowercase panel label 'e' in top-left corner
    fig.text(0.072, 0.905, "e", fontsize=20.5, fontweight="bold", ha="left", va="bottom", color="#000000")

    # Subtle invisible corner anchors to lock exact reference aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.005)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.005)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
