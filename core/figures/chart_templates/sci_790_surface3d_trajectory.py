# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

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


def _resolve_colors():
    """Return colormap and discrete colors, honoring theme recolor env vars."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(cmap_env or pal_env or cust_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        if pal_env or cust_env:
            pal = get_palette("auto")
            accent_red = pal[0]
            cloud_gray = pal[2] if len(pal) > 2 else pal[-1]
        else:
            accent_red = cmap(0.75)
            cloud_gray = cmap(0.32)
        return cmap, accent_red, cloud_gray, recolor

    if pal_env or cust_env:
        pal = get_palette("auto")
        base_cols = [pal[i % len(pal)] for i in range(max(4, min(len(pal), 6)))]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", base_cols, N=256)
        accent_red = pal[0]
        cloud_gray = pal[2] if len(pal) > 2 else pal[1]
        return cmap, accent_red, cloud_gray, recolor

    # Exact reference colors: hot-like progression (#0B0403 -> #482B27 -> #CC2619 -> #ED9C4C -> #F8E561 -> #FFFFF4)
    hot_stops = [
        (0.00, "#0A0403"),
        (0.14, "#2A0A06"),
        (0.30, "#7C0D08"),
        (0.45, "#CC2619"),
        (0.62, "#ED8424"),
        (0.79, "#F8DF3A"),
        (0.92, "#FCF398"),
        (1.00, "#FFFFF6"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_hot", hot_stops, N=256)
    return cmap, "#C02218", "#898381", False


def _trilinear_project(u, v, w, corners):
    """Map normalized box coordinates (u, v, w) in [0, 1]^3 to 2D figure coords."""
    c000, c100, c001, c101, c010, c110, c011, c111 = corners
    u = np.asarray(u)[..., None]
    v = np.asarray(v)[..., None]
    w = np.asarray(w)[..., None]
    return (
        (1 - u) * (1 - v) * (1 - w) * c000
        + u * (1 - v) * (1 - w) * c100
        + (1 - u) * (1 - v) * w * c001
        + u * (1 - v) * w * c101
        + (1 - u) * v * (1 - w) * c010
        + u * v * (1 - w) * c110
        + (1 - u) * v * w * c011
        + u * v * w * c111
    )


def _draw_double_arrow(ax, p0, p1, color="#151515", lw=1.05, head_len=9.0, head_w=4.2, zorder=5):
    arrow = FancyArrowPatch(
        p0,
        p1,
        arrowstyle=f"<|-|>,head_length={head_len},head_width={head_w}",
        mutation_scale=1.0,
        color=color,
        linewidth=lw,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arrow)


def _build_local_trajectories(rng, n_steps=1600, t_max=1.8):
    """Synthesize articulated dual-branch kinematic traces in normalized local box coords."""
    t = np.linspace(0.0, t_max, n_steps)
    freq = 9.2  # ~16.5 oscillation cycles over 1.8 s
    # Smooth slight frequency/amplitude modulation so traces form organic multi-loop clouds
    phase = 2.0 * np.pi * freq * t + 0.16 * np.sin(2.0 * np.pi * 0.75 * t)
    env = 0.90 + 0.10 * np.sin(2.0 * np.pi * 1.15 * t + 0.4)

    # Outer gray trajectories: multiple spanwise & chordwise markers on both sides
    # Rounder, fuller owl-wing sweeping ovoids with organic cycle-to-cycle spread
    outer_specs = [
        # (span_base, span_amp, z_amp, z_bias, y_amp, phase_lag, harmonic_amp, tilt_scale, alpha, lw)
        (0.175, 0.095, 0.098, -0.015, 0.12, 0.00, 0.014, 0.22, 0.44, 0.56),
        (0.155, 0.088, 0.092, -0.024, 0.11, 0.22, 0.012, 0.18, 0.42, 0.52),
        (0.138, 0.080, 0.084, -0.012, 0.10, -0.20, 0.010, 0.25, 0.40, 0.50),
        (0.118, 0.072, 0.076, -0.032, 0.09, 0.38, 0.010, 0.15, 0.38, 0.48),
        (0.185, 0.086, 0.090, 0.004, 0.13, -0.35, 0.016, 0.28, 0.34, 0.48),
        (0.160, 0.078, 0.086, -0.042, 0.10, 0.52, 0.012, 0.12, 0.36, 0.48),
        (0.145, 0.096, 0.082, -0.028, 0.11, -0.58, 0.010, -0.10, 0.34, 0.46),
    ]

    outer_traces = []
    for side in (-1.0, 1.0):
        for sb, sa, za, zb, ya, plag, hamp, tscale, alpha, lw in outer_specs:
            # Smooth cycle-to-cycle modulation for natural motion-capture ribbon spread
            noise_x = np.convolve(rng.normal(0, 0.024, n_steps), np.ones(17) / 17.0, mode="same")
            noise_z = np.convolve(rng.normal(0, 0.024, n_steps), np.ones(17) / 17.0, mode="same")
            amp_mod = 0.86 + 0.22 * np.sin(2.0 * np.pi * 1.15 * t + side * 0.9 + plag * 2.5)
            drift_x = 0.018 * np.sin(2.0 * np.pi * 1.55 * t + side * 0.7 + plag * 3.0)
            drift_z = 0.015 * np.cos(2.0 * np.pi * 1.35 * t + plag * 2.0)
            ph = phase + plag + side * 0.06 * np.sin(2.0 * np.pi * 0.9 * t)
            ex = sa * env * amp_mod * np.cos(ph) + hamp * np.sin(2 * ph)
            ez = za * env * amp_mod * np.sin(ph) - hamp * 0.65 * np.cos(2 * ph)
            tilt = -side * tscale
            x = side * sb + (ex * np.cos(tilt) - ez * np.sin(tilt)) + side * drift_x + noise_x
            y = ya * env * np.sin(ph - 0.35) + 0.025 * np.cos(2 * ph)
            z = zb + (ex * np.sin(tilt) + ez * np.cos(tilt)) + drift_z + noise_z
            outer_traces.append((x, y, z, alpha, lw))

    # Tight central root node drift cloud
    root_x = 0.013 * np.sin(phase + 0.4) + np.convolve(rng.normal(0, 0.009, n_steps), np.ones(15) / 15.0, mode="same")
    root_y = 0.020 * np.cos(phase)
    root_z = -0.048 + 0.016 * np.sin(2 * phase) + np.convolve(rng.normal(0, 0.010, n_steps), np.ones(15) / 15.0, mode="same")
    outer_traces.append((root_x, root_y, root_z, 0.55, 0.50))

    # Inner red rings: rounder, plump dual-node loops ("双侧节点")
    inner_traces = []
    ring_specs = [
        # (span_base, x_amp, z_amp, z_bias, y_amp, phase_lag, alpha, lw)
        (0.094, 0.064, 0.060, -0.005, 0.075, 0.00, 0.72, 0.66),
        (0.088, 0.058, 0.055, -0.012, 0.068, 0.30, 0.64, 0.56),
    ]
    for side in (-1.0, 1.0):
        for sb, sa, za, zb, ya, plag, alpha, lw in ring_specs:
            nx = np.convolve(rng.normal(0, 0.014, n_steps), np.ones(15) / 15.0, mode="same")
            nz = np.convolve(rng.normal(0, 0.014, n_steps), np.ones(15) / 15.0, mode="same")
            drift_r = 0.010 * np.sin(2.0 * np.pi * 1.15 * t + side * 0.6 + plag)
            drift_z = 0.009 * np.cos(2.0 * np.pi * 0.95 * t + plag)
            ph = phase + plag
            rmod = 0.88 + 0.16 * np.sin(2.0 * np.pi * 0.85 * t + side * 0.4)
            ex = sa * rmod * np.cos(ph)
            ez = za * rmod * np.sin(ph)
            tilt = side * 0.20
            x = side * (sb + drift_r) + (ex * np.cos(tilt) - ez * np.sin(tilt)) + nx
            y = ya * np.sin(ph + 0.2)
            z = zb + (ex * np.sin(tilt) + ez * np.cos(tilt)) + drift_z + nz
            inner_traces.append((x, y, z, alpha, lw))

    return t, phase, outer_traces, inner_traces


def _build_global_trajectories(rng, n_steps=1650, t_max=1.8):
    """Synthesize sweeping 3D arched trajectory colored by time in normalized global box coords."""
    t = np.linspace(0.0, t_max, n_steps)
    s = t / t_max  # 0 -> 1

    # Smooth, tall, fuller arched center-of-mass path matching reference C-curve
    # Starts at back-bottom-center-left -> sweeps right & up steeply -> broad high apex -> descends left-front
    s_ctrl = np.array([0.00, 0.14, 0.30, 0.48, 0.66, 0.84, 1.00])
    u_ctrl = np.array([0.52, 0.72, 0.79, 0.68, 0.46, 0.25, 0.23])
    w_ctrl = np.array([0.13, 0.22, 0.44, 0.66, 0.70, 0.53, 0.31])
    v_ctrl = np.array([0.82, 0.72, 0.58, 0.44, 0.31, 0.18, 0.10])
    # Cubic-smoothed interpolation via polyfit/interp
    from scipy.interpolate import make_interp_spline
    u_spine = make_interp_spline(s_ctrl, u_ctrl, k=3)(s)
    w_spine = make_interp_spline(s_ctrl, w_ctrl, k=3)(s)
    v_spine = make_interp_spline(s_ctrl, v_ctrl, k=3)(s)

    # Tangent orientation along the arc for orienting local wing loops
    du = np.gradient(u_spine)
    dw = np.gradient(w_spine)
    ang = np.arctan2(dw, du)  # angle of motion in (u, w) plane

    # Multi-marker oscillating loops sweeping around the spine (bolder & fuller loops matching ref)
    freq = 9.4  # ~17 vivid loops along the arch
    phase = 2.0 * np.pi * freq * t

    marker_specs = [
        # (radial_u, radial_w, radial_v, phase_off, lw, harmonic)
        (0.145, 0.135, 0.048, 0.00, 1.40, 0.030),
        (0.122, 0.114, 0.040, 0.68, 1.28, 0.025),
        (0.098, 0.092, 0.034, 1.42, 1.18, 0.020),
        (0.134, 0.124, 0.046, 2.25, 1.25, 0.028),
        (0.078, 0.074, 0.028, 3.12, 1.10, 0.018),
    ]

    all_curves = []
    for side in (-1.0, 1.0):
        for ru, rw, rv, poff, lw, harm in marker_specs:
            # Smooth modulation so loops look genuinely experimental and dense
            jitter_u = np.convolve(rng.normal(0, 0.013, n_steps), np.ones(11) / 11.0, mode="same")
            jitter_w = np.convolve(rng.normal(0, 0.014, n_steps), np.ones(11) / 11.0, mode="same")
            mod = 0.80 + 0.25 * np.sin(2.0 * np.pi * 2.2 * t + poff + side * 0.6)
            ph = phase + poff + side * 0.48

            # Local ellipse offset oriented relative to arc normal
            lx = side * ru * mod * (0.40 + 0.68 * np.cos(ph)) + harm * np.sin(2 * ph)
            lz = rw * mod * np.sin(ph) + harm * 0.9 * np.cos(2 * ph)
            ly = rv * mod * np.sin(ph - 0.5)

            # Rotate slightly with the curve tangent for natural 3D twisting
            rot = 0.42 * ang - 0.30
            du_off = lx * np.cos(rot) - lz * np.sin(rot) + jitter_u
            dw_off = lx * np.sin(rot) + lz * np.cos(rot) + jitter_w
            dv_off = ly

            # Keep slightly tighter near the dark bottom tail, fuller along the bright upper arch
            scale = 0.62 + 0.44 * np.sin(np.pi * (0.08 + 0.84 * s))
            u = np.clip(u_spine + du_off * scale, 0.03, 0.97)
            v = np.clip(v_spine + dv_off * scale, 0.03, 0.97)
            w = np.clip(w_spine + dw_off * scale, 0.03, 0.96)
            all_curves.append((u, v, w, lw))

    return t, s, (u_spine, v_spine, w_spine), all_curves


def _draw_global_pose(ax, proj_fn, u0, v0, w0):
    """Draw the crisp black articulated V-shaped pose at the front-left end of the left trajectory."""
    # Central lower tip, two crisp V-shaped swept articulated arms matching reference
    pts_local = {
        "base": (0.000, -0.008, -0.070),
        "mid_l": (-0.018, 0.000, -0.010),
        "mid_r": (0.018, 0.000, -0.010),
        "elbow_l": (-0.068, 0.005, 0.046),
        "elbow_r": (0.068, 0.005, 0.046),
        "tip_l": (-0.128, 0.012, 0.058),
        "tip_r": (0.124, 0.012, 0.072),
        "rear_l": (-0.095, 0.018, 0.040),
        "rear_r": (0.090, 0.018, 0.048),
        "neck": (0.000, 0.000, -0.028),
    }
    P = {}
    for k, (du, dv, dw) in pts_local.items():
        P[k] = proj_fn(u0 + du, v0 + dv, w0 + dw)

    segs = [
        ("base", "mid_l"), ("mid_l", "elbow_l"), ("elbow_l", "tip_l"),
        ("tip_l", "rear_l"), ("rear_l", "mid_l"), ("mid_l", "neck"),
        ("base", "mid_r"), ("mid_r", "elbow_r"), ("elbow_r", "tip_r"),
        ("tip_r", "rear_r"), ("rear_r", "mid_r"), ("mid_r", "neck"),
        ("base", "neck"),
    ]
    for a, b in segs:
        ax.plot([P[a][0], P[b][0]], [P[a][1], P[b][1]], color="#111111", lw=1.75,
                solid_capstyle="round", solid_joinstyle="round", zorder=8)


def _draw_local_pose(ax, proj_fn):
    """Draw the crisp black articulated wireframe pose inside the right local box."""
    # Center near (u=0.50, v=0.44, w=0.50) in normalized right-box coords
    def pt(x, y, z):
        return proj_fn(0.50 + x / 0.60, 0.44 + y / 0.60, 0.47 + z / 0.50)

    # Small inverted nose/marker triangle below center
    tri = np.array([
        pt(-0.011, 0.0, -0.042),
        pt(0.011, 0.0, -0.042),
        pt(0.000, 0.0, -0.058),
        pt(-0.011, 0.0, -0.042),
    ])
    ax.plot(tri[:, 0], tri[:, 1], color="#111111", lw=1.15, zorder=8)

    # Wider, flatter swept wing wireframe matching reference pose
    nodes = {
        "root": pt(0.002, 0.00, 0.000),
        "tail": pt(0.004, -0.04, -0.012),
        "l_sh": pt(-0.024, 0.01, 0.018),
        "l_wr": pt(-0.072, 0.02, 0.048),
        "l_tip": pt(-0.215, 0.04, 0.036),
        "l_mid1": pt(-0.132, 0.02, 0.050),
        "l_mid2": pt(-0.112, -0.02, 0.028),
        "l_in": pt(-0.036, -0.03, -0.004),
        "r_sh": pt(0.026, 0.01, 0.022),
        "r_wr": pt(0.076, 0.01, 0.058),
        "r_tip": pt(0.214, -0.03, 0.088),
        "r_mid1": pt(0.138, -0.01, 0.068),
        "r_mid2": pt(0.118, -0.04, 0.036),
        "r_in": pt(0.038, -0.03, -0.002),
    }
    edges = [
        ("root", "l_sh"), ("l_sh", "l_wr"), ("l_wr", "l_mid1"), ("l_mid1", "l_tip"),
        ("l_tip", "l_mid2"), ("l_mid2", "l_wr"), ("l_mid2", "l_in"), ("l_in", "root"),
        ("l_sh", "l_in"), ("l_wr", "l_in"), ("root", "tail"),
        ("root", "r_sh"), ("r_sh", "r_wr"), ("r_wr", "r_mid1"), ("r_mid1", "r_tip"),
        ("r_tip", "r_mid2"), ("r_mid2", "r_wr"), ("r_mid2", "r_in"), ("r_in", "root"),
        ("r_sh", "r_in"), ("r_wr", "r_in"), ("r_tip", "r_sh"),
        ("l_sh", "tail"), ("r_sh", "tail"),
    ]
    for a, b in edges:
        pa, pb = nodes[a], nodes[b]
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#111111", lw=1.05,
                solid_capstyle="round", solid_joinstyle="round", zorder=7)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, accent_red, cloud_gray, is_recolor = _resolve_colors()
    rng = np.random.default_rng(42)

    # Exact aspect ratio matching reference image (1656 x 794, AR = 2.086)
    fig = plt.figure(figsize=(10.43, 5.00), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible corner anchors to lock exact AR under bbox_inches="tight"
    ax.plot([0.001, 0.999], [0.002, 0.998], color="#FEFEFE", lw=0.3, alpha=0.05, zorder=0)

    # ------------------------------------------------------------------
    # LEFT PANEL: Global frame 3D wireframe box & time-colored trajectory
    # ------------------------------------------------------------------
    left_corners = [
        np.array([0.092, 0.258]),  # c000: front bottom-left
        np.array([0.354, 0.250]),  # c100: front bottom-right
        np.array([0.092, 0.722]),  # c001: front top-left
        np.array([0.354, 0.758]),  # c101: front top-right
        np.array([0.194, 0.148]),  # c010: back bottom-left
        np.array([0.413, 0.172]),  # c110: back bottom-right
        np.array([0.194, 0.600]),  # c011: back top-left
        np.array([0.413, 0.626]),  # c111: back top-right
    ]

    def proj_left(u, v, w):
        return _trilinear_project(u, v, w, left_corners)

    # Visible edges of the left cuboid (matching reference: front face + right & bottom receding faces)
    c = left_corners
    left_edges = [
        (c[0], c[2], 1.05),  # front-left vertical
        (c[2], c[3], 1.05),  # front-top horizontal
        (c[3], c[1], 0.95),  # front-right vertical
        (c[1], c[0], 0.95),  # front-bottom horizontal
        (c[0], c[4], 1.05),  # bottom-left receding
        (c[4], c[5], 1.05),  # bottom-back horizontal
        (c[5], c[7], 1.05),  # back-right vertical
        (c[7], c[3], 1.05),  # top-right receding
        (c[1], c[5], 0.90),  # bottom-right receding
    ]
    for p0, p1, lw in left_edges:
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#333333", lw=lw, zorder=2)

    # Generate and render global trajectories with smooth colormap along time
    t_g, s_g, (u_sp, v_sp, w_sp), global_curves = _build_global_trajectories(rng, n_steps=1650, t_max=1.8)

    # Draw the colored looping trajectories via LineCollection per curve (fast, crisp, exact z-order by time)
    seg_chunks = []
    col_chunks = []
    lw_chunks = []
    for u, v, w, lw in global_curves:
        pts = proj_left(u, v, w)
        segs = np.stack([pts[:-1], pts[1:]], axis=1)
        seg_chunks.append(segs)
        col_chunks.append(cmap(s_g[:-1]))
        lw_chunks.append(np.full(len(segs), lw))

    all_segs = np.concatenate(seg_chunks, axis=0)
    all_cols = np.concatenate(col_chunks, axis=0)
    all_lws = np.concatenate(lw_chunks, axis=0)
    # Sort segments by time index so later (front-left yellow/cream) sweeps naturally overlay earlier dark sweeps
    n_per = len(s_g) - 1
    order = np.argsort(np.tile(np.arange(n_per), len(global_curves)), kind="stable")
    lc = LineCollection(all_segs[order], colors=all_cols[order], linewidths=all_lws[order],
                        capstyle="round", joinstyle="round", zorder=4)
    ax.add_collection(lc)

    # Subtle central spine trajectory line threading cleanly through the loops
    sp_pts = proj_left(u_sp, v_sp, w_sp)
    sp_segs = np.stack([sp_pts[:-1], sp_pts[1:]], axis=1)
    # Brighter gray/white spine against dark tail, subtle dark-gray spine inside yellow/cream section
    sp_cols = np.zeros((len(sp_segs), 4))
    for i, sv in enumerate(s_g[:-1]):
        if is_recolor:
            sp_cols[i] = (1.0, 1.0, 1.0, 0.72) if sv < 0.72 else (0.25, 0.25, 0.25, 0.55)
        else:
            if sv < 0.28:
                sp_cols[i] = (0.72, 0.68, 0.66, 0.78)
            elif sv < 0.78:
                sp_cols[i] = (1.0, 0.99, 0.95, 0.85)
            else:
                sp_cols[i] = (0.55, 0.55, 0.55, 0.68)
    ax.add_collection(LineCollection(sp_segs, colors=sp_cols, linewidths=1.15, zorder=6))

    # Crisp black articulated pose at the end of the trajectory (front-left)
    _draw_global_pose(ax, proj_left, u_sp[-1], v_sp[-1], w_sp[-1])

    # Dimension arrows & labels on left cuboid
    # 1m vertical (upper half of left front edge)
    _draw_double_arrow(ax, (0.072, 0.722), (0.072, 0.455), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.044, 0.588, "1m", rotation=90, ha="center", va="center", fontsize=17.5, color="#151515")

    # 3m diagonal (parallel to bottom-left receding edge)
    _draw_double_arrow(ax, (0.088, 0.232), (0.168, 0.146), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.090, 0.156, "3m", rotation=-48, ha="center", va="center", fontsize=17.5, color="#151515")

    # 1m horizontal (bottom-right)
    _draw_double_arrow(ax, (0.252, 0.132), (0.413, 0.132), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.333, 0.076, "1m", ha="center", va="center", fontsize=17.5, color="#151515")

    # ------------------------------------------------------------------
    # CENTER COLORBAR: 时间 (s)
    # ------------------------------------------------------------------
    cb_x, cb_y, cb_w, cb_h = 0.432, 0.146, 0.017, 0.626
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    ax.imshow(
        grad,
        origin="lower",
        aspect="auto",
        cmap=cmap,
        extent=(cb_x, cb_x + cb_w, cb_y, cb_y + cb_h),
        zorder=4,
    )
    ax.add_patch(Rectangle((cb_x, cb_y), cb_w, cb_h, fill=False, edgecolor="#111111", linewidth=1.05, zorder=5))
    ax.text(cb_x + cb_w + 0.009, cb_y + cb_h - 0.004, "1.8", ha="left", va="center", fontsize=18.5, color="#151515")
    ax.text(cb_x + cb_w + 0.009, cb_y + 0.004, "0", ha="left", va="center", fontsize=18.5, color="#151515")
    ax.text(cb_x + cb_w + 0.036, cb_y + cb_h * 0.50, "时间 (s)", rotation=270, ha="center", va="center",
            fontsize=18.5, color="#151515")

    # ------------------------------------------------------------------
    # RIGHT PANEL: Local / Body frame cube & dual-node butterfly traces
    # ------------------------------------------------------------------
    right_corners = [
        np.array([0.598, 0.205]),  # c000: front bottom-left
        np.array([0.868, 0.162]),  # c100: front bottom-right
        np.array([0.598, 0.665]),  # c001: front top-left
        np.array([0.868, 0.658]),  # c101: front top-right (not drawn)
        np.array([0.658, 0.305]),  # c010: back bottom-left (hidden)
        np.array([0.946, 0.298]),  # c110: back bottom-right
        np.array([0.658, 0.768]),  # c011: back top-left
        np.array([0.946, 0.785]),  # c111: back top-right
    ]

    def proj_right(u, v, w):
        return _trilinear_project(u, v, w, right_corners)

    # Outer crisp 6-edge silhouette matching the clean open white cube in reference
    rc = right_corners
    right_poly = np.array([rc[0], rc[2], rc[6], rc[7], rc[5], rc[1], rc[0]])
    ax.plot(right_poly[:, 0], right_poly[:, 1], color="#1A1A1A", lw=1.50,
            solid_joinstyle="miter", zorder=2)

    # Synthesize and render local trajectories
    _, _, outer_traces, inner_traces = _build_local_trajectories(rng, n_steps=1650, t_max=1.8)

    # Outer wispy gray (or recolor-tinted) clouds
    for x, y, z, alpha, lw in outer_traces:
        u = 0.50 + x / 0.60
        v = 0.44 + y / 0.60
        w = 0.47 + z / 0.50
        pts = proj_right(u, v, w)
        ax.plot(pts[:, 0], pts[:, 1], color=cloud_gray, lw=lw, alpha=alpha,
                solid_capstyle="round", solid_joinstyle="round", zorder=3)

    # Inner crisp red (or recolor-accent) rings for the dual key nodes ("双侧节点")
    for x, y, z, alpha, lw in inner_traces:
        u = 0.50 + x / 0.60
        v = 0.44 + y / 0.60
        w = 0.47 + z / 0.50
        pts = proj_right(u, v, w)
        ax.plot(pts[:, 0], pts[:, 1], color=accent_red, lw=lw, alpha=alpha,
                solid_capstyle="round", solid_joinstyle="round", zorder=5)

    # Black wireframe articulated skeleton on top
    _draw_local_pose(ax, proj_right)

    # Desensitized red annotation pointing to both inner rings
    label_pos = (0.686, 0.254)
    ax.text(label_pos[0], label_pos[1], "双侧节点", ha="center", va="center",
            fontsize=17.0, color=accent_red, zorder=9)
    # Left arrow into left red ring
    ax.add_patch(FancyArrowPatch(
        (0.676, 0.292), (0.692, 0.376),
        arrowstyle="-|>,head_length=7.5,head_width=3.8",
        color=accent_red, linewidth=1.45, zorder=9,
    ))
    # Right arrow into right red ring
    ax.add_patch(FancyArrowPatch(
        (0.696, 0.292), (0.785, 0.365),
        arrowstyle="-|>,head_length=7.5,head_width=3.8",
        color=accent_red, linewidth=1.45, zorder=9,
    ))

    # Dimension arrows & labels on right cuboid
    # 50cm vertical (left edge)
    _draw_double_arrow(ax, (0.580, 0.658), (0.580, 0.212), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.553, 0.435, "50cm", rotation=90, ha="center", va="center", fontsize=17.5, color="#151515")

    # 60cm horizontal-ish (bottom front edge)
    _draw_double_arrow(ax, (0.598, 0.172), (0.862, 0.130), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.728, 0.082, "60cm", ha="center", va="center", fontsize=17.5, color="#151515")

    # 60cm diagonal (bottom right receding edge)
    _draw_double_arrow(ax, (0.892, 0.155), (0.966, 0.292), lw=1.15, head_len=9.0, head_w=4.2)
    ax.text(0.955, 0.194, "60cm", rotation=61, ha="center", va="center", fontsize=17.5, color="#151515")

    # ------------------------------------------------------------------
    # TOP BRIDGE: "全局  →  本体" & curved dashed transfer arrow
    # ------------------------------------------------------------------
    ax.text(0.415, 0.908, "全局", ha="center", va="center", fontsize=19.0, color="#151515", zorder=9)
    ax.add_patch(FancyArrowPatch(
        (0.470, 0.908), (0.528, 0.908),
        arrowstyle="-|>,head_length=7.5,head_width=4.0",
        color="#151515", linewidth=1.35, zorder=9,
    ))
    ax.text(0.585, 0.908, "本体", ha="center", va="center", fontsize=19.0, color="#151515", zorder=9)

    curved_bridge = FancyArrowPatch(
        (0.354, 0.720),
        (0.665, 0.708),
        connectionstyle="arc3,rad=-0.48",
        arrowstyle="-|>,head_length=9.0,head_width=4.6",
        linestyle=(0, (6, 5)),
        linewidth=1.25,
        color="#1A1A1A",
        zorder=8,
    )
    ax.add_patch(curved_bridge)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
