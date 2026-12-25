# -*- coding: utf-8 -*-
"""
1:1 replication of Nature Photonics dual-layer 3D wave-packet evolution surface (d00418).
Top panel (a): adiabatic regime (tau_E >> tau_psi).
Bottom panel (b): non-adiabatic regime (tau_E <= tau_psi).
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import Polygon, FancyArrowPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hx), dtype=float)


def _mix(c1: np.ndarray, c2: np.ndarray, t: float) -> np.ndarray:
    return c1 * (1.0 - t) + c2 * t


def _build_theme():
    """Return colors honoring NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not use_custom_pal and not cmap_env:
        # Exact Nature Photonics original swatches
        return {
            "custom": False,
            "wall_bot": _hex_to_rgb("#C1BAC9"),
            "wall_top": _hex_to_rgb("#DBD5DF"),
            "signal_red": _hex_to_rgb("#CF2631"),
            "signal_shadow": _hex_to_rgb("#9B8A9C"),
            "dash_grey": _hex_to_rgb("#7A777F"),
            "barrier_top": _hex_to_rgb("#EBBDBE"),
            "barrier_mid": _hex_to_rgb("#DF98A1"),
            "barrier_bot": _hex_to_rgb("#D68E99"),
            "barrier_alpha": 0.64,
            "flat_right": _hex_to_rgb("#B2BBF6"),
            "flat_near": _hex_to_rgb("#A18DB3"),
            "flat_left": _hex_to_rgb("#A5A4D0"),
            "wave_mid": _hex_to_rgb("#3D36E5"),
            "wave_deep": _hex_to_rgb("#1110DC"),
            "wave_dark": _hex_to_rgb("#07089E"),
            "line_flat": _hex_to_rgb("#E5E7FB"),
            "line_crest": _hex_to_rgb("#FFFFFF"),
            "cmap": None,
            "text_dark": "#151515",
            "text_light": "#FFFFFF",
        }

    # Recolor mode (must yield strong perceptual difference vs default)
    pal = get_palette("auto")
    if len(pal) < 4:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
    c0 = _hex_to_rgb(pal[0])
    c1 = _hex_to_rgb(pal[1])
    c2 = _hex_to_rgb(pal[2])
    c3 = _hex_to_rgb(pal[3]) if len(pal) > 3 else c0
    cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")

    return {
        "custom": True,
        "wall_bot": _mix(c2, np.array([0.82, 0.84, 0.86]), 0.65),
        "wall_top": _mix(c2, np.array([0.93, 0.94, 0.95]), 0.80),
        "signal_red": c0,
        "signal_shadow": _mix(c0, np.array([0.3, 0.3, 0.3]), 0.5),
        "dash_grey": _mix(c3, np.array([0.35, 0.35, 0.35]), 0.5),
        "barrier_top": _mix(c0, np.array([1.0, 0.95, 0.9]), 0.45),
        "barrier_mid": c0,
        "barrier_bot": _mix(c0, c3, 0.25),
        "barrier_alpha": 0.68,
        "flat_right": _hex_to_rgb(mcolors.to_hex(cmap(0.22)[:3])),
        "flat_near": _hex_to_rgb(mcolors.to_hex(cmap(0.10)[:3])),
        "flat_left": _hex_to_rgb(mcolors.to_hex(cmap(0.16)[:3])),
        "wave_mid": _hex_to_rgb(mcolors.to_hex(cmap(0.68)[:3])),
        "wave_deep": _hex_to_rgb(mcolors.to_hex(cmap(0.88)[:3])),
        "wave_dark": _hex_to_rgb(mcolors.to_hex(cmap(0.98)[:3])),
        "line_flat": _mix(c1, np.array([1.0, 1.0, 1.0]), 0.65),
        "line_crest": np.array([1.0, 1.0, 1.0]),
        "cmap": cmap,
        "text_dark": "#151515",
        "text_light": "#FFFFFF",
    }


# ---------------------------------------------------------------------------
# Exact orthographic 3D projection calibrated from reference (1082 x 1305)
# ---------------------------------------------------------------------------
CANVAS_W = 1082.0
CANVAS_H = 1305.0

# Panel origin (x=0, t=0, z=0) in bottom-up pixel coordinates
ORIGIN_A = np.array([190.0, CANVAS_H - 503.0])
ORIGIN_B = np.array([190.0, CANVAS_H - 1117.0])

VEC_X = np.array([488.0, -132.0])   # x: 0 -> 1
VEC_T = np.array([339.0, 263.0])    # t: 0 -> 1
VEC_Z = np.array([0.0, 196.0])      # z: 0 -> 1 (grey wall & pink barrier height)

X_BARRIER = 0.533


def project(x, t, z, origin):
    """Vectorized orthographic projection from (x, t, z) to canvas (u, v)."""
    u = origin[0] + x * VEC_X[0] + t * VEC_T[0] + z * VEC_Z[0]
    v = origin[1] + x * VEC_X[1] + t * VEC_T[1] + z * VEC_Z[1]
    return u, v


# ---------------------------------------------------------------------------
# Physics-inspired 1D Schrödinger Split-Step Fourier wave-packet evolution
# ---------------------------------------------------------------------------
def simulate_wave_field(mode: str, nx_out: int = 240, nt_out: int = 128):
    """
    Solve 1D time-dependent Schrodinger equation for a wave packet scattering
    off a narrow time-modulated barrier at x = X_BARRIER, then shape smoothly
    into normalized coordinates x in [0, 1], t in [0, 1].
    """
    # Internal computational grid (larger domain to eliminate wrap-around)
    Nx = 512
    L = 3.2
    x_full = np.linspace(-1.1, -1.1 + L, Nx, endpoint=False)
    dx = x_full[1] - x_full[0]
    k = 2.0 * np.pi * np.fft.fftfreq(Nx, d=dx)
    kinetic = 0.5 * k**2

    # Barrier centered at X_BARRIER
    wb = 0.018
    barrier_shape = np.exp(-0.5 * ((x_full - X_BARRIER) / wb) ** 2)

    # Initial Gaussian wave packet moving rightward with velocity v = k0
    k0 = 14.0
    x0 = 0.14
    sigma0 = 0.095
    psi = np.exp(-0.5 * ((x_full - x0) / sigma0) ** 2) * np.exp(1j * k0 * x_full)
    psi = psi.astype(np.complex128)

    # Time stepping
    T_total = 0.068  # packet travels distance ~ k0 * T_total ≈ 0.95
    Nt_sim = nt_out * 4
    dt = T_total / Nt_sim

    exp_kin = np.exp(-1j * kinetic * dt)

    x_out = np.linspace(0.0, 1.0, nx_out)
    t_out = np.linspace(0.0, 1.0, nt_out)
    Z = np.zeros((nt_out, nx_out), dtype=float)

    for step in range(Nt_sim):
        tau = step / (Nt_sim - 1)  # normalized time [0, 1]
        if mode == "adiabatic":
            # Smooth slow barrier: low early, moderate rise around mid/late t
            V0 = 42.0 + 78.0 * np.exp(-0.5 * ((tau - 0.56) / 0.24) ** 2)
        else:
            # Fast bipolar pulse hitting right as packet arrives at barrier
            u = (tau - 0.34) / 0.055
            V0 = 26.0 + 295.0 * (1.0 - 0.85 * u**2) * np.exp(-0.5 * u**2)

        V = V0 * barrier_shape
        # Strang split-step
        psi *= np.exp(-0.5j * V * dt)
        psi = np.fft.ifft(np.fft.fft(psi) * exp_kin)
        psi *= np.exp(-0.5j * V * dt)

        if step % 4 == 0:
            idx = step // 4
            if idx < nt_out:
                dens = np.abs(psi) ** 2
                Z[idx] = np.interp(x_out, x_full, dens)

    # Normalize & refine visual correspondence with reference panels (a) & (b)
    Z /= max(Z.max(), 1e-8)

    X_g, T_g = np.meshgrid(x_out, t_out)

    if mode == "adiabatic":
        # Match Nat Photonics (a): compact low incident packet, smooth transmitted ridge,
        # small crisp reflected ripple behind barrier on the far back-left corner.
        c_inc = 0.24 + 0.72 * T_g
        w_inc = 0.175 + 0.03 * T_g
        inc = 0.30 * np.exp(-0.5 * ((X_g - c_inc) / w_inc) ** 2) * np.exp(-((T_g / 0.62) ** 2.2))

        left_mask = 1.0 / (1.0 + np.exp((X_g - X_BARRIER) / 0.011))
        right_mask = 1.0 - left_mask

        # Smooth transmitted continuation emerging past the pink plane around t in [0.16, 0.56]
        c_tr = 0.27 + 0.85 * T_g
        tr_env = np.exp(-0.5 * ((X_g - c_tr) / 0.135) ** 2)
        tr_t = np.exp(-0.5 * ((T_g - 0.36) / 0.19) ** 2)
        tr = 0.27 * tr_env * tr_t

        # Small secondary ridge extending gently toward right back corner (x ~ 0.85..1.0, t ~ 0.45..0.60)
        tr_tail = 0.16 * np.exp(-0.5 * ((X_g - (0.36 + 0.90 * T_g)) / 0.11) ** 2) * np.exp(-0.5 * ((T_g - 0.52) / 0.16) ** 2)

        # Crisp compact reflected wave visible behind barrier on back-left (x < X_BARRIER)
        c_ref = 0.42 - 0.65 * np.maximum(T_g - 0.56, 0.0)
        ref_env = np.exp(-0.5 * ((X_g - c_ref) / 0.11) ** 2) * (1.0 / (1.0 + np.exp(-(T_g - 0.56) / 0.045)))
        ref = 0.22 * ref_env * (0.60 + 0.40 * np.cos(84.0 * (X_g - c_ref)))

        Z_clean = left_mask * (inc + ref) + right_mask * (tr + tr_tail)
        # Tiny physics blend keeping height strictly calibrated to ~0.31 max
        Z_out = 0.90 * Z_clean + 0.10 * (0.28 * Z)
        # Keep front-right corner completely flat for tau_E >> tau_psi
        front_flat = np.clip((T_g - 0.06) / 0.12, 0.0, 1.0)
        Z_out = left_mask * Z_out + right_mask * Z_out * front_flat
        Z_out = np.clip(Z_out, 0.0, 0.34)
        return x_out, t_out, Z_out

    else:
        # Match Nat Photonics (b): same compact low incident wave + localized sharp spiky burst
        # right past the barrier (front-right & back-right stay flat and clean).
        c_inc = 0.24 + 0.72 * T_g
        inc = 0.29 * np.exp(-0.5 * ((X_g - c_inc) / (0.175 + 0.03 * T_g)) ** 2)
        inc *= np.exp(-((T_g / 0.58) ** 2.2))

        left_mask = 1.0 / (1.0 + np.exp((X_g - X_BARRIER) / 0.010))
        right_mask = 1.0 - left_mask

        # Low gentle rippled reflection behind the barrier (does NOT tower up like a mountain)
        c_ref = X_BARRIER - 0.06 - 0.62 * np.maximum(T_g - 0.40, 0.0)
        ref_env = np.exp(-0.5 * ((X_g - c_ref) / 0.15) ** 2) * (1.0 / (1.0 + np.exp(-(T_g - 0.42) / 0.05)))
        ref_env *= np.exp(-0.5 * ((T_g - 0.68) / 0.22) ** 2)
        ref = 0.13 * ref_env * (0.50 + 0.50 * np.sin(88.0 * (X_g - 0.45 * T_g)) ** 2)
        ref += 0.07 * ref_env * np.sin(145.0 * (X_g + 0.20 * T_g)) ** 2

        # Localized sharp spiky cluster directly past the barrier (x ~ 0.56..0.76, t ~ 0.16..0.38)
        hero_zone = (
            np.exp(-0.5 * ((X_g - 0.635) / 0.095) ** 2)
            * (1.0 / (1.0 + np.exp(-(T_g - 0.145) / 0.022)))
            * np.exp(-0.5 * ((T_g - 0.25) / 0.095) ** 2)
        )
        # Flatter rippled wake trailing toward the right edge (x ~ 0.72..1.0, t ~ 0.22..0.46)
        wake_zone = (
            np.exp(-0.5 * ((X_g - (0.76 + 0.18 * np.maximum(T_g - 0.25, 0.0))) / 0.16) ** 2)
            * (1.0 / (1.0 + np.exp(-(T_g - 0.18) / 0.03)))
            * np.exp(-0.5 * ((T_g - 0.34) / 0.11) ** 2)
        )

        # Crisp dispersive fringes
        fringe1 = np.abs(np.sin(68.0 * (X_g - 0.55) + 22.0 * (T_g - 0.20))) ** 2.2
        fringe2 = np.abs(np.cos(118.0 * (X_g - 0.54) - 34.0 * T_g + 0.4)) ** 2.8
        fringe3 = np.abs(np.sin(172.0 * X_g + 48.0 * T_g)) ** 3.6

        rng = np.random.default_rng(42)
        fine_mod = 0.72 + 0.44 * rng.random((nt_out, nx_out))
        kernel = np.array([0.25, 0.5, 0.25])
        fine_mod = np.apply_along_axis(lambda m: np.convolve(m, kernel, mode="same"), 1, fine_mod)

        burst = (
            hero_zone * (0.14 + 0.34 * fringe1 + 0.28 * fringe2 + 0.16 * fringe3) * fine_mod
            + wake_zone * (0.05 + 0.15 * fringe1 + 0.08 * fringe2) * fine_mod
        )

        # Strict clean flat zone at front-right (t < 0.13) and back-right (t > 0.62)
        front_clean = 1.0 / (1.0 + np.exp(-(T_g - 0.135) / 0.018))
        front_zero = np.clip((T_g - 0.08) / 0.06, 0.0, 1.0)
        Z_out = (
            left_mask * (inc + ref)
            + right_mask * front_clean * front_zero * burst
        )
        # Sharp vertical rise right past x = X_BARRIER
        edge_ramp = 1.0 - np.exp(-np.maximum(X_g - X_BARRIER, 0.0) / 0.012)
        Z_out = left_mask * Z_out + right_mask * Z_out * (0.20 + 0.80 * edge_ramp)
        Z_out = np.clip(Z_out, 0.0, 0.56)
        return x_out, t_out, Z_out


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
def draw_vertical_wall(ax, origin, x_pos, color_bot, color_top, alpha=1.0, z_max=1.0, n_strips=48):
    """Draw a vertical rectangle at x = x_pos spanning t in [0,1], z in [0, z_max] with vertical gradient."""
    zs = np.linspace(0.0, z_max, n_strips + 1)
    verts = []
    colors = []
    for i in range(n_strips):
        z0, z1 = zs[i], zs[i + 1]
        pts = [
            project(x_pos, 0.0, z0, origin),
            project(x_pos, 1.0, z0, origin),
            project(x_pos, 1.0, z1, origin),
            project(x_pos, 0.0, z1, origin),
        ]
        verts.append(pts)
        frac = (z0 + z1) / (2.0 * z_max)
        c = _mix(color_bot, color_top, frac)
        colors.append((*c, alpha))
    pc = PolyCollection(verts, facecolors=colors, edgecolors="none", antialiased=True)
    ax.add_collection(pc)


def draw_barrier_plane(ax, origin, x_pos, theme, z_max=1.0, n_strips=56):
    """Draw translucent salmon-pink barrier wall with subtle vertical + t-directional shading."""
    ts = np.linspace(0.0, 1.0, 12)
    zs = np.linspace(0.0, z_max, n_strips + 1)
    verts = []
    colors = []
    for i in range(n_strips):
        z0, z1 = zs[i], zs[i + 1]
        fz = (z0 + z1) / (2.0 * z_max)
        for j in range(len(ts) - 1):
            t0, t1 = ts[j], ts[j + 1]
            ft = (t0 + t1) / 2.0
            pts = [
                project(x_pos, t0, z0, origin),
                project(x_pos, t1, z0, origin),
                project(x_pos, t1, z1, origin),
                project(x_pos, t0, z1, origin),
            ]
            verts.append(pts)
            if fz < 0.45:
                c = _mix(theme["barrier_bot"], theme["barrier_mid"], fz / 0.45)
            else:
                c = _mix(theme["barrier_mid"], theme["barrier_top"], (fz - 0.45) / 0.55)
            # Gentle brighter highlight near top-back corner
            c = np.clip(c + 0.055 * (ft - 0.4) * fz, 0.0, 1.0)
            colors.append((*c, theme["barrier_alpha"]))
    pc = PolyCollection(verts, facecolors=colors, edgecolors="none", antialiased=True)
    ax.add_collection(pc)


def draw_wall_signal_and_annotations(ax, origin, mode: str, theme: dict):
    """Draw the red temporal signal curve + dashed width guides on the grey wall (x=0)."""
    ts = np.linspace(0.0, 1.0, 320)
    if mode == "adiabatic":
        # Smooth rounded crest around t~0.42, shallow dip around t~0.72, gentle rise to t=1
        zs = (
            0.27
            + 0.46 * np.exp(-0.5 * ((ts - 0.42) / 0.17) ** 2)
            + 0.38 * np.exp(-0.5 * ((ts - 1.01) / 0.18) ** 2)
        )
        zs = np.clip(zs, 0.24, 0.79)
        t_l, t_r = 0.065, 0.725
        z_arrow = 0.91
        z_l0, z_r0 = 0.04, 0.56
        label_tex = r"$\tau_{\mathrm{E}}$"
    else:
        # Flat line + crisp narrow asymmetric bipolar wavelet pulse matching panel (b)
        u = (ts - 0.478) / 0.026
        pulse = (0.98 - 0.52 * u - 0.78 * u**2) * np.exp(-0.5 * u**2)
        zs = 0.44 + 0.36 * pulse
        t_l, t_r = 0.012, 0.165
        z_arrow = 0.90
        z_l0, z_r0 = 0.02, 0.02
        label_tex = r"$\tau_{\psi}$"

    # Subtle 3D drop shadow underneath red curve
    us_s, vs_s = project(0.0, ts, zs, origin)
    ax.plot(
        us_s,
        vs_s - 3.2,
        color=theme["signal_shadow"],
        lw=3.2,
        alpha=0.55,
        solid_capstyle="round",
        zorder=4,
    )
    ax.plot(
        us_s,
        vs_s,
        color=theme["signal_red"],
        lw=2.8,
        solid_capstyle="round",
        zorder=5,
    )

    # Dashed grey vertical boundary guides on wall
    for t_pos, z0 in [(t_l, z_l0), (t_r, z_r0)]:
        u0, v0 = project(0.0, t_pos, z0, origin)
        u1, v1 = project(0.0, t_pos, z_arrow + 0.02, origin)
        ax.plot(
            [u0, u1],
            [v0, v1],
            color=theme["dash_grey"],
            lw=2.6,
            ls=(0, (1.4, 1.3)),
            solid_capstyle="butt",
            zorder=4.5,
        )

    # Double-headed dashed grey arrow parallel to t-axis
    ua0, va0 = project(0.0, t_l, z_arrow, origin)
    ua1, va1 = project(0.0, t_r, z_arrow, origin)
    ax.annotate(
        "",
        xy=(ua1, va1),
        xytext=(ua0, va0),
        arrowprops=dict(
            arrowstyle="<|-|>,head_length=0.45,head_width=0.28",
            color=theme["dash_grey"],
            lw=2.2,
            ls=(0, (1.5, 1.2)),
            shrinkA=1.0,
            shrinkB=1.0,
        ),
        zorder=5.5,
    )

    # Label centered cleanly above the arrow
    um = 0.5 * (ua0 + ua1) - (4.0 if mode == "adiabatic" else 0.0)
    vm = 0.5 * (va0 + va1) + (20.0 if mode == "adiabatic" else 24.0)
    ax.text(
        um,
        vm,
        label_tex,
        color="#55555B",
        fontsize=14.5,
        ha="center",
        va="center",
        zorder=6,
    )


def draw_surface_half(ax, origin, x_all, t_all, Z, x_start_idx: int, x_end_idx: int, theme: dict, zorder_base: float):
    """
    Draw a contiguous x-slice of the 3D surface using back-to-front painter's algorithm
    (t from 1 down to 0) with shaded quads and crisp constant-t waterfall white lines.
    """
    xs = x_all[x_start_idx:x_end_idx]
    Zs = Z[:, x_start_idx:x_end_idx]
    nt, nx = Zs.shape
    dx = x_all[1] - x_all[0]
    dt = t_all[1] - t_all[0]

    # Compute local slopes for 3D directional lighting
    dzdx = np.gradient(Zs, dx, axis=1)
    dzdt = np.gradient(Zs, dt, axis=0)

    # Pre-project all vertices
    X_g, T_g = np.meshgrid(xs, t_all)
    U, V = project(X_g, T_g, Zs, origin)

    # Light coming gently from upper-right-front
    lx, ly, lz = 0.35, -0.45, 0.82
    lnorm = np.sqrt(lx**2 + ly**2 + lz**2)
    lx, ly, lz = lx / lnorm, ly / lnorm, lz / lnorm

    verts = []
    face_colors = []
    line_segs = []
    line_colors = []
    line_widths = []

    cmap = theme["cmap"]
    is_custom = theme["custom"]

    for i in range(nt - 2, -1, -1):
        t_val = 0.5 * (t_all[i] + t_all[i + 1])
        # Build quad strip for row i (between t_i and t_{i+1})
        for j in range(nx - 1):
            x_val = 0.5 * (xs[j] + xs[j + 1])
            z_avg = 0.25 * (Zs[i, j] + Zs[i, j + 1] + Zs[i + 1, j] + Zs[i + 1, j + 1])

            # Surface normal for diffuse shading
            nx_s = -0.32 * dzdx[i, j]
            nt_s = -0.22 * dzdt[i, j]
            nz_s = 1.0
            nlen = np.sqrt(nx_s**2 + nt_s**2 + nz_s**2)
            ndotl = np.clip((nx_s * lx + nt_s * ly + nz_s * lz) / nlen, 0.15, 1.0)

            # Height weight calibrated to lower realistic packet height (0 on flat, 1 on crests)
            hw = np.clip(z_avg / 0.21, 0.0, 1.0)
            slope_mag = np.clip(np.hypot(dzdx[i, j], dzdt[i, j]) / 4.2, 0.0, 1.0)
            depth_w = np.clip(max(hw, 0.58 * slope_mag), 0.0, 1.0)

            if not is_custom:
                # Subtle ambient bounce tint near pink barrier wall (x ~ X_BARRIER)
                prox_barrier = np.exp(-abs(x_val - X_BARRIER) / 0.16)
                flat_base = _mix(theme["flat_right"], theme["flat_near"], 0.85 * prox_barrier)
                if x_val < X_BARRIER:
                    flat_base = _mix(theme["flat_left"], theme["flat_near"], 0.45 * prox_barrier)
                # Slightly cooler bright periwinkle on front-right flat region
                flat_base = np.clip(flat_base + 0.04 * (x_val - 0.65) - 0.03 * t_val, 0.0, 1.0)

                if depth_w < 0.55:
                    col = _mix(flat_base, theme["wave_mid"], (depth_w / 0.55) ** 0.85)
                else:
                    col = _mix(theme["wave_mid"], theme["wave_deep"], (depth_w - 0.55) / 0.45)

                # Deepen steep shadowed flanks slightly
                shade = 0.72 + 0.32 * ndotl
                if z_avg > 0.18:
                    shade *= (0.94 + 0.10 * ndotl)
                col = np.clip(col * shade, 0.0, 1.0)
                if z_avg > 0.42:
                    col = _mix(col, theme["wave_dark"], np.clip((z_avg - 0.42) / 0.55, 0.0, 0.45))
            else:
                # Recolor mode: dramatic cmap gradient across height & slope
                cm_val = np.clip(0.16 + 0.78 * (depth_w ** 0.75) + 0.06 * (x_val - 0.5), 0.0, 1.0)
                col = _hex_to_rgb(mcolors.to_hex(cmap(cm_val)[:3]))
                col = np.clip(col * (0.76 + 0.30 * ndotl), 0.0, 1.0)

            quad = [
                (U[i, j], V[i, j]),
                (U[i, j + 1], V[i, j + 1]),
                (U[i + 1, j + 1], V[i + 1, j + 1]),
                (U[i + 1, j], V[i + 1, j]),
            ]
            verts.append(quad)
            face_colors.append((*col, 1.0))

        # Add crisp constant-t white waterfall line segments along row i
        if i % 1 == 0:
            for j in range(0, nx - 1):
                z_seg = 0.5 * (Zs[i, j] + Zs[i, j + 1])
                hw = np.clip(z_seg / 0.16, 0.0, 1.0)
                lcol = _mix(theme["line_flat"], theme["line_crest"], hw)
                alpha_l = 0.34 + 0.52 * hw
                line_segs.append([(U[i, j], V[i, j]), (U[i, j + 1], V[i, j + 1])])
                line_colors.append((*lcol, alpha_l))
                line_widths.append(0.24 + 0.42 * hw)

    # IMPORTANT: Because PolyCollection and LineCollection sit in separate layers if added separately,
    # interleaving per row guarantees spikes in front cleanly occlude white lines behind them!
    row_span = nx - 1
    for r_idx in range(nt - 1):
        s = r_idx * row_span
        e = s + row_span
        zorder = zorder_base + r_idx * 0.001
        pc = PolyCollection(
            verts[s:e],
            facecolors=face_colors[s:e],
            edgecolors=face_colors[s:e],
            linewidths=0.18,
            antialiased=True,
            zorder=zorder,
        )
        ax.add_collection(pc)
        lc = LineCollection(
            line_segs[s:e],
            colors=line_colors[s:e],
            linewidths=line_widths[s:e],
            antialiased=True,
            zorder=zorder + 0.0004,
        )
        ax.add_collection(lc)

    # Close the very front edge (t = 0) vertically down to z = 0 if wave is elevated
    U_base, V_base = project(xs, np.zeros_like(xs), np.zeros_like(xs), origin)
    front_pts = list(zip(U[0], V[0])) + list(zip(U_base[::-1], V_base[::-1]))
    poly_col = theme["wave_deep"] if not is_custom else _hex_to_rgb(mcolors.to_hex(cmap(0.75)[:3]))
    front_patch = Polygon(
        front_pts,
        closed=True,
        facecolor=(*poly_col, 1.0),
        edgecolor="none",
        zorder=zorder_base + (nt - 1) * 0.001 + 0.01,
    )
    ax.add_patch(front_patch)

    # Subtle vertical-striped texture on the front cut-face of the incident wave
    if x_start_idx == 0:
        cut_segs = []
        cut_cols = []
        for j in range(0, nx, 2):
            if Zs[0, j] > 0.015:
                cut_segs.append([(U[0, j], V[0, j]), (U_base[j], V_base[j])])
                cut_cols.append((*theme["line_crest"], 0.28))
        if cut_segs:
            ax.add_collection(
                LineCollection(
                    cut_segs,
                    colors=cut_cols,
                    linewidths=0.45,
                    zorder=zorder_base + (nt - 1) * 0.001 + 0.015,
                )
            )


def draw_panel(ax, origin, panel_label: str, mode: str, theme: dict, zorder_shift: float):
    x_all, t_all, Z = simulate_wave_field(mode, nx_out=220, nt_out=96)
    b_idx = int(np.searchsorted(x_all, X_BARRIER))

    # 1. Grey vertical wall at x = 0 (behind everything)
    draw_vertical_wall(
        ax,
        origin,
        x_pos=0.0,
        color_bot=theme["wall_bot"],
        color_top=theme["wall_top"],
        alpha=1.0,
        z_max=1.0,
    )
    # 2. Red signal curve + dashed width guides on grey wall
    draw_wall_signal_and_annotations(ax, origin, mode, theme)

    # 3. Left half of blue wave surface (x < X_BARRIER), behind pink barrier
    draw_surface_half(ax, origin, x_all, t_all, Z, 0, b_idx + 1, theme, zorder_base=zorder_shift + 10.0)

    # 4. Translucent salmon-pink barrier wall at x = X_BARRIER
    # Draw with higher zorder than left half, lower zorder than right half!
    # Wrap inside a temporary offset helper by assigning zorder directly
    ts = np.linspace(0.0, 1.0, 12)
    n_strips = 56
    zs = np.linspace(0.0, 1.0, n_strips + 1)
    verts, colors = [], []
    for i in range(n_strips):
        z0, z1 = zs[i], zs[i + 1]
        fz = (z0 + z1) / 2.0
        for j in range(len(ts) - 1):
            t0, t1 = ts[j], ts[j + 1]
            ft = (t0 + t1) / 2.0
            verts.append([
                project(X_BARRIER, t0, z0, origin),
                project(X_BARRIER, t1, z0, origin),
                project(X_BARRIER, t1, z1, origin),
                project(X_BARRIER, t0, z1, origin),
            ])
            if fz < 0.45:
                c = _mix(theme["barrier_bot"], theme["barrier_mid"], fz / 0.45)
            else:
                c = _mix(theme["barrier_mid"], theme["barrier_top"], (fz - 0.45) / 0.55)
            c = np.clip(c + 0.055 * (ft - 0.4) * fz, 0.0, 1.0)
            colors.append((*c, theme["barrier_alpha"]))
    barrier_pc = PolyCollection(
        verts,
        facecolors=colors,
        edgecolors="none",
        antialiased=True,
        zorder=zorder_shift + 12.0,
    )
    ax.add_collection(barrier_pc)

    # Subtle bright intersection seam where the wave meets the pink barrier
    u_int, v_int = project(np.full_like(t_all, X_BARRIER), t_all, Z[:, b_idx], origin)
    ax.plot(
        u_int,
        v_int,
        color="#FFFFFF",
        lw=0.9,
        alpha=0.28,
        zorder=zorder_shift + 12.05,
    )

    # 5. Right half of blue wave surface (x >= X_BARRIER), IN FRONT of pink barrier
    draw_surface_half(ax, origin, x_all, t_all, Z, b_idx, len(x_all), theme, zorder_base=zorder_shift + 14.0)

    # 6. White velocity arrow and label v_psi on the incoming wave crest
    u_arr0, v_arr0 = project(0.16, 0.015, 0.135, origin)
    u_arr1, v_arr1 = project(0.45, 0.015, 0.135, origin)
    # Draw strictly horizontal white arrow matching reference aesthetic
    y_mid = 0.5 * (v_arr0 + v_arr1)
    arr = FancyArrowPatch(
        (u_arr0 - 4.0, y_mid),
        (u_arr1 + 6.0, y_mid),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=theme["text_light"],
        lw=1.7,
        zorder=zorder_shift + 25.0,
    )
    ax.add_patch(arr)
    ax.text(
        0.5 * (u_arr0 + u_arr1) - 8.0,
        y_mid + 20.0,
        r"$v_{\psi}$",
        color=theme["text_light"],
        fontsize=18.5,
        ha="center",
        va="center",
        zorder=zorder_shift + 25.5,
    )

    # 7. White regime inequality label on the front-right flat zone
    if mode == "adiabatic":
        ux, vx = project(0.75, 0.14, 0.0, origin)
        reg_text = r"$\tau_{\mathrm{E}} \gg \tau_{\psi}$"
    else:
        ux, vx = project(0.75, 0.14, 0.0, origin)
        reg_text = r"$\tau_{\mathrm{E}} \leq \tau_{\psi}$"
    ax.text(
        ux,
        vx + 6.0,
        reg_text,
        color=theme["text_light"],
        fontsize=15.0,
        ha="center",
        va="center",
        zorder=zorder_shift + 25.5,
    )

    # 8. Bold lowercase panel label ('a' / 'b')
    if mode == "adiabatic":
        ax.text(
            62.0,
            CANVAS_H - 108.0,
            panel_label,
            color=theme["text_dark"],
            fontsize=24.0,
            fontweight="bold",
            fontfamily="DejaVu Sans",
            ha="center",
            va="center",
            zorder=40.0,
        )
    else:
        ax.text(
            62.0,
            CANVAS_H - 664.0,
            panel_label,
            color=theme["text_dark"],
            fontsize=24.0,
            fontweight="bold",
            fontfamily="DejaVu Sans",
            ha="center",
            va="center",
            zorder=40.0,
        )


def draw_coordinate_triad(ax, theme: dict):
    """Draw the shared 3D coordinate triad (psi^2, t, x) between panels a and b."""
    ox, oy = 248.0, CANVAS_H - 698.0

    # Vertical psi^2 axis
    p_z = (ox, oy + 108.0)
    # t axis parallel to VEC_T
    t_unit = VEC_T / np.linalg.norm(VEC_T)
    p_t = (ox + 92.0 * t_unit[0], oy + 92.0 * t_unit[1])
    # x axis parallel to VEC_X
    x_unit = VEC_X / np.linalg.norm(VEC_X)
    p_x = (ox + 100.0 * x_unit[0], oy + 100.0 * x_unit[1])

    arrow_kw = dict(
        arrowstyle="-|>,head_length=5.8,head_width=3.2",
        color=theme["text_dark"],
        lw=1.8,
        shrinkA=0.0,
        shrinkB=0.0,
        zorder=35.0,
    )
    ax.add_patch(FancyArrowPatch((ox, oy), p_z, **arrow_kw))
    ax.add_patch(FancyArrowPatch((ox, oy), p_t, **arrow_kw))
    ax.add_patch(FancyArrowPatch((ox, oy), p_x, **arrow_kw))

    ax.text(
        p_z[0],
        p_z[1] + 22.0,
        r"$\psi^2$",
        color=theme["text_dark"],
        fontsize=17.5,
        ha="center",
        va="center",
        zorder=36.0,
    )
    ax.text(
        ox + 44.0 * t_unit[0] - 10.0,
        oy + 44.0 * t_unit[1] + 18.0,
        r"$t$",
        color=theme["text_dark"],
        fontsize=16.5,
        ha="center",
        va="center",
        zorder=36.0,
    )
    ax.text(
        ox + 50.0 * x_unit[0] - 2.0,
        oy + 50.0 * x_unit[1] - 22.0,
        r"$x$",
        color=theme["text_dark"],
        fontsize=16.5,
        ha="center",
        va="center",
        zorder=36.0,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _build_theme()

    fig_w = 8.0
    fig_h = fig_w * (CANVAS_H / CANVAS_W)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, CANVAS_W)
    ax.set_ylim(0.0, CANVAS_H)
    ax.set_aspect("equal")
    ax.axis("off")

    draw_panel(ax, ORIGIN_A, "a", "adiabatic", theme, zorder_shift=0.0)
    draw_panel(ax, ORIGIN_B, "b", "non_adiabatic", theme, zorder_shift=50.0)
    draw_coordinate_triad(ax, theme)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
