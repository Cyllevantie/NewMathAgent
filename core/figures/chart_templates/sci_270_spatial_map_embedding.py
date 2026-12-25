# -*- coding: utf-8 -*-
"""
1:1 Replication of Nature pseudotime & cyclic phase UMAP trajectory figure (d00270).
All labels localized to Chinese and desensitized to generic dynamical-system terminology.
"""
import base64
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Arc, FancyArrowPatch, Polygon

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Compact 64x56 silhouette masks extracted directly from the reference global manifold insets
_INSET_ALL_B85 = (
    "c-o!NF%H5o3<c01jK~I@fN}&R7#NVk4LAbaft_+Q!c8hMFt$u|sA}xQAh9q|Re7@V>o^7eeyGa&&g^yFW?co"
    "(8tOnvmiMeipS)B-9eJ)*fNx?693LD>S~!+yD;t3$M-A|`iCXeK9<<~di)4$n#<>wmtgr$4n&bEc%tVO8UG9&"
    ")%%f62Pdb@DsB&1L_pp0S%)$(2Y07cgT)S@v^fBdVnRQS5PRCAdt)_Rsvib4Tr{>Ch0hjJ;t^"
)
_INSET_ORAN_B85 = (
    "c-muNpfNZAp_m^)=^s#fAB1LOZ-6TN0Hq5U1}RX0(iKn|>Jx^45Q_0Xj0Ss|i5X6Vz0S=1AM8WM?+}{d|9^-"
    "9_E0`lo`IqM0||}-055YJqy"
)
_INSET_BLUE_B85 = (
    "c-qy?F%Ez*2nEpJV8YlVaFkxmm>$#7&DGI?fE8SwjemK8kPq-#sHeQ9qF^0Xh3q*mW!N;<XeLwK`OKjmQ6b*"
    "L>RDM0wB5a$(h2hC<%`Af(_EL09EJ"
)


def _decode_mask(b85_str, w=64, h=56):
    raw = zlib.decompress(base64.b85decode(b85_str.encode("ascii")))
    bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[: w * h]
    return bits.reshape((h, w)).astype(bool)


def _refine_inset_masks(mask_all, mask_oran, mask_blue):
    """Smooth low-res binary masks and complete the delicate right-side hollow loop."""
    from scipy.ndimage import gaussian_filter, zoom

    # Upsample 4x for razor-sharp smooth Nature silhouette edges
    up = 4
    m_all = gaussian_filter(zoom(mask_all.astype(float), up, order=1), sigma=1.6) > 0.44
    m_or = gaussian_filter(zoom(mask_oran.astype(float), up, order=1), sigma=1.4) > 0.46
    m_bl = gaussian_filter(zoom(mask_blue.astype(float), up, order=1), sigma=1.4) > 0.46

    # Complete the right-hand hollow loop (extending smoothly past the old crop edge)
    hh, ww = m_all.shape
    pad_r = int(0.28 * ww)
    canvas_all = np.zeros((hh, ww + pad_r), dtype=bool)
    canvas_or = np.zeros((hh, ww + pad_r), dtype=bool)
    canvas_bl = np.zeros((hh, ww + pad_r), dtype=bool)
    canvas_all[:, :ww] = m_all
    canvas_or[:, :ww] = m_or
    canvas_bl[:, :ww] = m_bl

    # Draw graceful organic UMAP-like loop matching original reference inset (not a geometric ring)
    yy, xx = np.mgrid[0:hh, 0 : ww + pad_r]
    xn = xx / float(ww + pad_r)
    yn = yy / float(hh)
    # Slightly tilted, pinched organic teardrop loop
    cx_l, cy_l = 0.745, 0.470
    tx_l = (xn - cx_l) * np.cos(0.28) + (yn - cy_l) * np.sin(0.28)
    ty_l = -(xn - cx_l) * np.sin(0.28) + (yn - cy_l) * np.cos(0.28)
    ang = np.arctan2(ty_l, tx_l)
    # Organic radial wobble mimicking real single-cell manifold density
    rx_l = 0.128 * (1.0 + 0.14 * np.cos(ang - 0.5) - 0.08 * np.sin(2.0 * ang) + 0.04 * np.cos(3.0 * ang))
    ry_l = 0.142 * (1.0 + 0.12 * np.sin(ang + 0.4) + 0.06 * np.cos(2.0 * ang))
    rr = np.sqrt((tx_l / rx_l) ** 2 + (ty_l / ry_l) ** 2)
    # Thick crescent along bottom-right, delicate thin arc along top-left, subtle pinch/gap at top
    thickness = 0.22 + 0.18 * np.maximum(0.0, np.sin(ang - 0.35)) - 0.09 * np.maximum(0.0, -np.sin(ang + 0.2))
    rng_m = np.random.default_rng(7)
    wob = gaussian_filter(rng_m.normal(0.0, 0.11, rr.shape), sigma=2.2)
    loop_ring = (rr >= 1.0 - thickness + wob) & (rr <= 1.06 + 0.07 * np.cos(ang - 0.6) + wob)
    loop_ring &= ~((xn < 0.66) & (yn < 0.39))
    # Tiny inner tail/spur peeking inside the left edge of the loop
    spur = ((xn - 0.645) ** 2 / 0.022**2 + (yn - 0.555) ** 2 / 0.011**2 <= 1.0) & (xn + yn * 0.5 < 0.96)
    canvas_all[:, int(ww * 0.80) :] = False
    canvas_bl[:, int(ww * 0.80) :] = False
    canvas_all |= loop_ring | spur
    canvas_bl |= loop_ring
    # Slender curving bridge from main body into top of loop
    bridge_t = np.linspace(0, 1, 70)
    bx = 0.605 + 0.115 * bridge_t
    by = 0.415 - 0.095 * np.sin(bridge_t * np.pi * 0.82)
    for bxi, byi in zip(bx, by):
        r_br = 0.015 + 0.008 * (1.0 - bridge_t[0])
        canvas_all |= ((xn - bxi) ** 2 / (r_br * 1.1) ** 2 + (yn - byi) ** 2 / (r_br * 1.5) ** 2) <= 1.0
        canvas_bl |= ((xn - bxi) ** 2 / (r_br * 1.1) ** 2 + (yn - byi) ** 2 / (r_br * 1.5) ** 2) <= 1.0

    # Ensure highlight masks stay strictly inside total silhouette
    canvas_or &= canvas_all
    canvas_bl &= canvas_all
    # Clean final anti-alias smoothing pass
    canvas_all = gaussian_filter(canvas_all.astype(float), sigma=1.1) > 0.48
    canvas_or = (gaussian_filter(canvas_or.astype(float), sigma=0.9) > 0.48) & canvas_all
    canvas_bl = (gaussian_filter(canvas_bl.astype(float), sigma=0.9) > 0.48) & canvas_all
    return canvas_all, canvas_or, canvas_bl


def _eval_bezier_chain(pts, n_samples=200):
    """Evaluate a smooth Catmull-Rom-like spline through control points."""
    pts = np.asarray(pts, dtype=float)
    t_orig = np.zeros(len(pts))
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    t_orig[1:] = np.cumsum(d)
    t_orig /= t_orig[-1]
    t_new = np.linspace(0.0, 1.0, n_samples)
    # Piecewise cubic Hermite interpolation via finite-difference tangents
    tang = np.zeros_like(pts)
    tang[0] = (pts[1] - pts[0]) / max(t_orig[1] - t_orig[0], 1e-9)
    tang[-1] = (pts[-1] - pts[-2]) / max(t_orig[-1] - t_orig[-2], 1e-9)
    for i in range(1, len(pts) - 1):
        tang[i] = 0.5 * (
            (pts[i + 1] - pts[i]) / max(t_orig[i + 1] - t_orig[i], 1e-9)
            + (pts[i] - pts[i - 1]) / max(t_orig[i] - t_orig[i - 1], 1e-9)
        )
    out = np.zeros((n_samples, 2))
    idx = np.searchsorted(t_orig, t_new, side="right") - 1
    idx = np.clip(idx, 0, len(pts) - 2)
    h = t_orig[idx + 1] - t_orig[idx]
    s = (t_new - t_orig[idx]) / h
    h00 = 2 * s**3 - 3 * s**2 + 1
    h10 = s**3 - 2 * s**2 + s
    h01 = -2 * s**3 + 3 * s**2
    h11 = s**3 - s**2
    out = (
        h00[:, None] * pts[idx]
        + (h10 * h)[:, None] * tang[idx]
        + h01[:, None] * pts[idx + 1]
        + (h11 * h)[:, None] * tang[idx + 1]
    )
    return out, t_new


def _build_colormaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_disc = bool(pal_env or custom_env)
    recolor_cmap = bool(cmap_env)

    if recolor_disc or recolor_cmap:
        pal = get_palette("auto") if recolor_disc else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        if len(pal) < 4:
            pal = list(pal) + ["#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        if recolor_cmap:
            base_cmap = plt.get_cmap(cmap_env)
            cmap_a = base_cmap
            cmap_b = base_cmap.reversed() if hasattr(base_cmap, "reversed") else base_cmap
            phase_stops = [base_cmap(x) for x in [0.05, 0.25, 0.50, 0.72, 0.92, 0.70, 0.40, 0.15, 0.05]]
            phase_cmap = LinearSegmentedColormap.from_list("phase_recolor", phase_stops, N=512)
        else:
            cmap_a = LinearSegmentedColormap.from_list("a_recolor", [pal[0], pal[2], pal[3]], N=256)
            cmap_b = LinearSegmentedColormap.from_list("b_recolor", [pal[1], pal[3], pal[0]], N=256)
            phase_stops = [pal[3 % len(pal)], pal[0], pal[4 % len(pal)], pal[2], pal[1], pal[3 % len(pal)]]
            phase_cmap = LinearSegmentedColormap.from_list("phase_recolor", phase_stops, N=512)
        inset_gray = "#94A3B8"
        inset_a_col = pal[0]
        inset_b_col = pal[1]
    else:
        # Exact reference colors sampled from lib1_04049_p01.png
        cmap_a = LinearSegmentedColormap.from_list(
            "pseudo_a",
            [
                (0.00, "#F3931E"),
                (0.28, "#F7A331"),
                (0.37, "#F7A93E"),
                (0.42, "#976496"),
                (0.58, "#B47AB5"),
                (0.75, "#D99CD8"),
                (0.92, "#E7A3E3"),
                (1.00, "#EFAEE6"),
            ],
            N=512,
        )
        cmap_b = LinearSegmentedColormap.from_list(
            "pseudo_b",
            [
                (0.00, "#00893E"),
                (0.22, "#009446"),
                (0.34, "#14A054"),
                (0.38, "#88B6DC"),
                (0.56, "#7BA8D3"),
                (0.70, "#5C83BC"),
                (0.84, "#3A5CA3"),
                (1.00, "#213A85"),
            ],
            N=512,
        )
        # Cyclic phase wheel: 0.0=bottom (G1/G0 blue-violet) -> clockwise to left (S magenta)
        # -> top (peach/yellow) -> right (G2/M lime/green) -> back to bottom (teal/blue-violet)
        phase_cmap = LinearSegmentedColormap.from_list(
            "phase_wheel",
            [
                (0.00, "#4B36E0"),  # bottom: deep indigo-violet
                (0.08, "#5A33E4"),  # bottom-left
                (0.16, "#7B2CE4"),  # violet
                (0.24, "#C53DD2"),  # purple-magenta
                (0.31, "#EE5AC4"),  # magenta-pink (left-top transition)
                (0.39, "#F4B0A4"),  # peach-salmon (top-left)
                (0.48, "#EDE55E"),  # yellow (top)
                (0.58, "#C6E331"),  # chartreuse (top-right)
                (0.67, "#82D12B"),  # lime green
                (0.76, "#36B442"),  # emerald green (right)
                (0.85, "#2C79C4"),  # cerulean blue (bottom-right)
                (0.93, "#3A46DA"),  # indigo
                (1.00, "#4B36E0"),  # wrap back to bottom
            ],
            N=512,
        )
        inset_gray = "#7F7F7F"
        inset_a_col = "#F7A12D"
        inset_b_col = "#7298C6"

    return cmap_a, cmap_b, phase_cmap, inset_gray, inset_a_col, inset_b_col


def _generate_panel_a(rng):
    """Synthesize Panel a (upper-left & lower-left) UMAP points, pseudotime, phase, and trajectory."""
    # 1. Main bottom-left tilted oval cluster (orange in top, blue-violet in bottom)
    n_oval = 3600
    ang = rng.uniform(0, 2 * np.pi, n_oval)
    rad = np.sqrt(rng.uniform(0.0, 1.0, n_oval)) ** 0.92
    # Slightly flattened top-left, bulging bottom-left and right
    rx = 0.146 * (1.0 + 0.06 * np.cos(ang - 0.5) - 0.08 * np.sin(2 * ang))
    ry = 0.072 * (1.0 + 0.10 * np.sin(ang + 0.3))
    ox = rad * rx * np.cos(ang)
    oy = rad * ry * np.sin(ang)
    # Slight upward-right tilt ~10 deg
    th = np.deg2rad(10.0)
    x_oval = 0.236 + ox * np.cos(th) - oy * np.sin(th)
    y_oval = 0.496 + ox * np.sin(th) + oy * np.cos(th)
    # Add organic jitter & slightly feather boundary
    x_oval += rng.normal(0, 0.004, n_oval)
    y_oval += rng.normal(0, 0.0035, n_oval)
    # Carve slight inward curve at top-left shoulder to mimic original
    mask_carve = ~((x_oval < 0.13) & (y_oval > 0.545))
    x_oval, y_oval = x_oval[mask_carve], y_oval[mask_carve]
    # Add tiny stray sub-cluster below bottom-right of oval
    x_stray = 0.338 + rng.normal(0, 0.004, 12)
    y_stray = 0.421 + rng.normal(0, 0.003, 12)
    # A couple points connecting slightly lower right
    x_stray = np.concatenate([x_stray, [0.344, 0.347, 0.335, 0.300, 0.303]])
    y_stray = np.concatenate([y_stray, [0.425, 0.418, 0.416, 0.440, 0.436]])

    # Pseudotime for oval (0.0 -> 0.34, firmly in orange band)
    t_oval = np.clip(0.05 + 0.28 * ((y_oval - 0.42) / 0.15) + rng.normal(0, 0.04, len(y_oval)), 0.0, 0.34)
    # Phase for oval (mostly G1/G0 around 0.0 +/- noise, with ~3% scattered green/magenta)
    p_oval = (rng.normal(0.02, 0.045, len(y_oval))) % 1.0
    speck = rng.random(len(y_oval)) < 0.022
    p_oval[speck] = rng.uniform(0.28, 0.78, speck.sum())

    t_stray = rng.uniform(0.05, 0.30, len(x_stray))
    p_stray = np.concatenate([
        rng.normal(0.02, 0.03, 12) % 1.0,
        np.array([0.65, 0.72, 0.30, 0.32, 0.68]),
    ])

    # 2. Rising neck & sweeping upper arch to curled right tip (kept cleanly clear of central wheel)
    ctrl = [
        (0.222, 0.564),
        (0.234, 0.606),
        (0.260, 0.653),
        (0.300, 0.690),
        (0.348, 0.715),
        (0.394, 0.720),
        (0.428, 0.692),
        (0.432, 0.656),
        (0.409, 0.648),
    ]
    curve, s_curve = _eval_bezier_chain(ctrl, n_samples=400)
    # Normals along spline
    tang = np.gradient(curve, axis=0)
    tnorm = np.linalg.norm(tang, axis=1, keepdims=True)
    normals = np.hstack([-tang[:, 1:2], tang[:, 0:1]]) / np.maximum(tnorm, 1e-9)

    n_bridge = 920
    # Denser in lower bridge (0..0.38) and right curled tip (0.78..1.0), sparser across upper peak
    u_raw = rng.random(n_bridge)
    s_pts = np.where(
        u_raw < 0.62,
        rng.beta(1.5, 2.2, n_bridge) * 0.48,
        np.where(
            u_raw < 0.78,
            0.48 + rng.random(n_bridge) * 0.30,
            0.76 + rng.beta(1.8, 1.4, n_bridge) * 0.24,
        ),
    )
    s_pts = np.clip(s_pts, 0.0, 1.0)
    idx = np.clip((s_pts * (len(curve) - 1)).astype(int), 0, len(curve) - 1)
    # Width profile: wider at base, narrowing smoothly along arch, flaring slightly at curled tip
    w_prof = 0.025 * np.exp(-5.0 * s_pts) + 0.0055 + 0.013 * np.exp(-((s_pts - 0.90) / 0.12) ** 2)
    off = rng.normal(0.0, 0.72, n_bridge) * w_prof
    # Extra subtle trailing dots underneath the lower bridge
    x_br = curve[idx, 0] + normals[idx, 0] * off
    y_br = curve[idx, 1] + normals[idx, 1] * off
    # Add a few wisps below the neck
    n_wisp = 75
    s_w = rng.uniform(0.08, 0.38, n_wisp)
    iw = (s_w * (len(curve) - 1)).astype(int)
    xw = curve[iw, 0] + rng.uniform(0.010, 0.045, n_wisp)
    yw = curve[iw, 1] - rng.uniform(0.008, 0.036, n_wisp)
    x_br = np.concatenate([x_br, xw])
    y_br = np.concatenate([y_br, yw])
    s_br = np.concatenate([s_pts, s_w])

    # Pseudotime along bridge: base starts purple-orange (~0.33..0.44), arch is pink-lavender (0.65..1.0)
    t_br = np.clip(0.39 + 0.62 * s_br + rng.normal(0, 0.03, len(s_br)), 0.38, 1.0)
    # Lower edge of the bridge still carries orange dots like in the reference
    orange_edge = (s_br < 0.14) & (rng.random(len(s_br)) < 0.42)
    t_br[orange_edge] = rng.uniform(0.18, 0.33, orange_edge.sum())
    # Sparse orange/gold dots tucked right into the curled tip (matches reference!)
    tip_orange = (s_br > 0.86) & (rng.random(len(s_br)) < 0.12)
    t_br[tip_orange] = rng.uniform(0.12, 0.30, tip_orange.sum())

    # Phase along bridge: magenta (0.30) -> peach (0.40) -> yellow (0.50) -> lime (0.66) -> green/blue (0.80..0.95)
    p_br = (0.28 + 0.48 * np.power(s_br, 0.92) + rng.normal(0, 0.025, len(s_br))) % 1.0
    # Slight deeper blue-green dots right at the very inner tip
    tip_blue = (s_br > 0.90) & (rng.random(len(s_br)) < 0.25)
    p_br[tip_blue] = rng.uniform(0.78, 0.94, tip_blue.sum())
    # Transition dots at very base of bridge still violet/pink
    base_vio = (s_br < 0.07) & (rng.random(len(s_br)) < 0.45)
    p_br[base_vio] = rng.normal(0.03, 0.04, base_vio.sum()) % 1.0

    # Combine all Panel a points
    x_all = np.concatenate([x_oval, x_stray, x_br])
    y_all = np.concatenate([y_oval, y_stray, y_br])
    t_all = np.concatenate([t_oval, t_stray, t_br])
    p_all = np.concatenate([p_oval, p_stray, p_br])

    # Jagged MST-like trajectory polyline inside Panel a
    traj_a = np.array([
        [0.210, 0.517],
        [0.238, 0.525],
        [0.223, 0.538],
        [0.244, 0.544],
        [0.228, 0.556],
        [0.206, 0.551],
        [0.211, 0.566],
        [0.222, 0.578],
        [0.216, 0.594],
        [0.235, 0.608],
        [0.230, 0.625],
        [0.253, 0.640],
        [0.250, 0.654],
        [0.272, 0.672],
        [0.286, 0.681],
        [0.308, 0.695],
        [0.334, 0.708],
        [0.359, 0.718],
        [0.382, 0.723],
        [0.402, 0.721],
        [0.419, 0.710],
        [0.430, 0.695],
        [0.433, 0.674],
        [0.427, 0.655],
        [0.417, 0.651],
        [0.408, 0.658],
    ])
    return x_all, y_all, t_all, p_all, traj_a


def _generate_panel_b(rng):
    """Synthesize Panel b (upper-right & lower-right) UMAP points, pseudotime, phase, and trajectory."""
    # 1. Bottom-left dense emerald-green rounded cluster
    n_green = 3000
    ang = rng.uniform(0, 2 * np.pi, n_green)
    rad = np.sqrt(rng.uniform(0.0, 1.0, n_green)) ** 0.90
    # Slight pear/oval shape matching reference
    rx = 0.072 * (1.0 - 0.08 * np.sin(ang) + 0.05 * np.cos(2 * ang))
    ry = 0.082 * (1.0 + 0.06 * np.sin(ang - 0.4))
    gx = rad * rx * np.cos(ang)
    gy = rad * ry * np.sin(ang)
    x_gr = 0.654 + gx + rng.normal(0, 0.0028, n_green)
    y_gr = 0.506 + gy + rng.normal(0, 0.0032, n_green)

    t_gr = np.clip(0.05 + 0.25 * ((y_gr - 0.42) / 0.16) + rng.normal(0, 0.035, n_green), 0.0, 0.34)
    p_gr = (rng.normal(0.02, 0.042, n_green)) % 1.0
    sp = rng.random(n_green) < 0.020
    p_gr[sp] = rng.uniform(0.28, 0.78, sp.sum())

    # 2. High sweeping arch & descending right ribbon
    ctrl_b = [
        (0.658, 0.578),
        (0.678, 0.625),
        (0.708, 0.676),
        (0.735, 0.708),
        (0.762, 0.692),
        (0.792, 0.716),
        (0.836, 0.702),
        (0.878, 0.658),
        (0.904, 0.594),
        (0.916, 0.525),
        (0.918, 0.470),
    ]
    curve_b, _ = _eval_bezier_chain(ctrl_b, n_samples=450)
    tang = np.gradient(curve_b, axis=0)
    tnorm = np.linalg.norm(tang, axis=1, keepdims=True)
    normals = np.hstack([-tang[:, 1:2], tang[:, 0:1]]) / np.maximum(tnorm, 1e-9)

    n_arch = 1280
    u_r = rng.random(n_arch)
    # Denser along the right descending arm (0.65..1.0) and rising neck (0..0.32)
    s_b = np.where(
        u_r < 0.30,
        rng.random(n_arch) * 0.32,
        np.where(u_r < 0.52, 0.32 + rng.random(n_arch) * 0.33, 0.65 + rng.random(n_arch) * 0.35),
    )
    idx = np.clip((s_b * (len(curve_b) - 1)).astype(int), 0, len(curve_b) - 1)
    # Narrow arch across top, widening noticeably on the descending right arm
    w_b = 0.0085 + 0.011 * np.exp(-((s_b - 0.85) / 0.19) ** 2) + 0.006 * np.exp(-((s_b - 0.05) / 0.10) ** 2)
    off = rng.normal(0.0, 0.76, n_arch) * w_b
    x_ar = curve_b[idx, 0] + normals[idx, 0] * off
    y_ar = curve_b[idx, 1] + normals[idx, 1] * off

    t_ar = np.clip(0.39 + 0.48 * s_b + rng.normal(0, 0.028, n_arch), 0.38, 0.89)
    # Slight green edge where neck leaves green cluster
    gr_edge = (s_b < 0.07) & (rng.random(n_arch) < 0.35)
    t_ar[gr_edge] = rng.uniform(0.10, 0.30, gr_edge.sum())

    # Phase along arch: neck is magenta (0.28..0.36) -> peach (0.40..0.46) -> yellow-green (0.50..0.62)
    # -> quick lime/green transition -> blue-violet down the right descending arm (matching reference!)
    p_ar = np.zeros(n_arch)
    for k in range(n_arch):
        sv = s_b[k]
        if sv < 0.14:
            p_ar[k] = 0.27 + 0.10 * (sv / 0.14)
        elif sv < 0.30:
            p_ar[k] = 0.37 + 0.13 * ((sv - 0.14) / 0.16)
        elif sv < 0.54:
            p_ar[k] = 0.50 + 0.12 * ((sv - 0.30) / 0.24)
        elif sv < 0.64:
            p_ar[k] = 0.62 + 0.24 * ((sv - 0.54) / 0.10)
        else:
            p_ar[k] = 0.88 + 0.14 * ((sv - 0.64) / 0.36)
    p_ar = (p_ar + rng.normal(0, 0.030, n_arch)) % 1.0
    # Subtle green/yellow speckles along upper-mid right descending arm
    arm_sp = (s_b > 0.56) & (s_b < 0.88) & (rng.random(n_arch) < 0.11)
    p_ar[arm_sp] = rng.uniform(0.55, 0.78, arm_sp.sum())

    # 3. Bottom-right flared dark-blue triangular base with left-trailing tail
    n_base = 1150
    u_x = rng.beta(2.2, 1.5, n_base)
    x_ba = 0.835 + u_x * 0.118 + rng.normal(0, 0.004, n_base)
    # Height envelope flares wider toward center-right, tapers sharply into left tail
    h_env = 0.008 + 0.068 * np.power(np.sin(np.clip(u_x, 0, 1) * np.pi * 0.88), 1.35)
    y_bot = 0.431 + 0.006 * np.cos((u_x - 0.5) * np.pi)
    y_ba = y_bot + rng.beta(1.2, 1.4, n_base) * h_env + rng.normal(0, 0.0025, n_base)
    # Add sparse thin horizontal tail extending left to 0.798
    n_tail = 40
    xt = rng.uniform(0.798, 0.842, n_tail)
    yt = 0.432 + rng.normal(0, 0.0022, n_tail)
    x_ba = np.concatenate([x_ba, xt])
    y_ba = np.concatenate([y_ba, yt])

    t_ba = np.clip(0.84 + 0.16 * (1.0 - (y_ba - 0.43) / 0.08) + rng.normal(0, 0.04, len(x_ba)), 0.78, 1.0)
    # Phase in base: mostly deep blue-violet (G1/G0 ~0.0), with subtle green/teal/pink speckles on inner-left
    p_ba = (rng.normal(0.01, 0.045, len(x_ba))) % 1.0
    left_sp = ((x_ba < 0.90) & (rng.random(len(x_ba)) < 0.14)) | (rng.random(len(x_ba)) < 0.045)
    p_ba[left_sp] = rng.choice([0.30, 0.58, 0.68, 0.76, 0.86], size=left_sp.sum()) + rng.normal(0, 0.03, left_sp.sum())
    p_ba %= 1.0

    x_all = np.concatenate([x_gr, x_ar, x_ba])
    y_all = np.concatenate([y_gr, y_ar, y_ba])
    t_all = np.concatenate([t_gr, t_ar, t_ba])
    p_all = np.concatenate([p_gr, p_ar, p_ba])

    # Jagged MST-like trajectory polyline inside Panel b
    traj_b = np.array([
        [0.654, 0.517],
        [0.662, 0.532],
        [0.656, 0.549],
        [0.666, 0.562],
        [0.658, 0.580],
        [0.674, 0.602],
        [0.679, 0.623],
        [0.695, 0.646],
        [0.706, 0.668],
        [0.720, 0.694],
        [0.734, 0.710],
        [0.752, 0.691],
        [0.769, 0.698],
        [0.790, 0.718],
        [0.818, 0.710],
        [0.848, 0.692],
        [0.876, 0.662],
        [0.896, 0.624],
        [0.903, 0.592],
        [0.909, 0.556],
        [0.916, 0.522],
        [0.931, 0.492],
        [0.915, 0.484],
        [0.932, 0.467],
        [0.914, 0.452],
        [0.901, 0.442],
        [0.890, 0.446],
    ])
    return x_all, y_all, t_all, p_all, traj_b


def _draw_inset(ax, x0, y0, width, height, mask_all, mask_hl, gray_col, hl_col):
    """Render the small global manifold silhouette inset with highlighted cluster."""
    h, w = mask_all.shape
    rgba = np.zeros((h, w, 4), dtype=float)
    r_g, g_g, b_g = to_rgb(gray_col)
    r_h, g_h, b_h = to_rgb(hl_col)
    rgba[mask_all] = [r_g, g_g, b_g, 1.0]
    rgba[mask_hl] = [r_h, g_h, b_h, 1.0]
    ax.imshow(
        rgba,
        extent=[x0, x0 + width, y0, y0 + height],
        origin="upper",
        interpolation="bilinear",
        zorder=2,
        aspect="auto",
    )


def _draw_trajectory(ax, traj, dy=0.0):
    """Draw white-haloed crisp black trajectory line ending in a bold solid arrowhead."""
    tx = traj[:, 0]
    ty = traj[:, 1] + dy
    # Draw white halo underneath for crisp contrast over dark dots
    ax.plot(tx[:-1], ty[:-1], color="#FFFFFF", lw=2.5, solid_capstyle="round", solid_joinstyle="round", zorder=5)
    ax.plot(tx[:-1], ty[:-1], color="#111111", lw=1.25, solid_capstyle="round", solid_joinstyle="round", zorder=6)
    # Sharp black arrowhead at the last segment
    arrow = FancyArrowPatch(
        (tx[-2], ty[-2]),
        (tx[-1], ty[-1]),
        arrowstyle="-|>,head_length=8.2,head_width=5.8",
        color="#111111",
        lw=1.3,
        mutation_scale=1.0,
        shrinkA=0,
        shrinkB=0,
        zorder=7,
    )
    ax.add_patch(arrow)


def _draw_phase_wheel(fig, cx, cy, r_x, aspect_wh, phase_cmap):
    """Draw the circular cyclic phase wheel with clockwise arrows and desensitized Chinese labels."""
    # Dedicated square inset axes so the ring is mathematically a perfect circle
    # r_x is radius in figure-width fraction
    side_w = r_x * 2.55
    side_h = side_w * aspect_wh
    w_ax = fig.add_axes([cx - side_w / 2.0, cy - side_h / 2.0, side_w, side_h])
    w_ax.set_xlim(-1.45, 1.45)
    w_ax.set_ylim(-1.45, 1.45)
    w_ax.set_aspect("equal")
    w_ax.axis("off")

    # High-resolution annular gradient image
    grid = np.linspace(-1.0, 1.0, 320)
    xx, yy = np.meshgrid(grid, grid)
    rr = np.sqrt(xx**2 + yy**2)
    # Angle in [0, 1) starting at bottom (-pi/2) going CLOCKWISE
    # math angle: -pi/2 is bottom, pi is left, pi/2 is top, 0 is right
    ang_math = np.arctan2(yy, xx)  # (-pi, pi]
    # clockwise distance from -pi/2: ((-pi/2) - ang_math) / (2*pi) mod 1
    phase_val = ((-np.pi / 2.0 - ang_math) / (2.0 * np.pi)) % 1.0
    rgba = phase_cmap(phase_val)
    ring_mask = (rr >= 0.44) & (rr <= 0.80)
    # Anti-aliased soft edge
    alpha = np.clip((rr - 0.42) / 0.03, 0.0, 1.0) * np.clip((0.82 - rr) / 0.03, 0.0, 1.0)
    rgba[..., 3] = alpha
    rgba[~((rr >= 0.41) & (rr <= 0.83)), 3] = 0.0
    w_ax.imshow(rgba, extent=[-1.0, 1.0, -1.0, 1.0], origin="lower", interpolation="bilinear", zorder=2)

    # Subtle outer clockwise curved arrows around the ring (Nature cell-cycle wheel style)
    r_arr = 0.90
    # Upper-right main arc: from ~105 deg (near top-left) clockwise to ~-62 deg (near bottom-right)
    th_main = np.deg2rad(np.linspace(112, -55, 180))
    w_ax.plot(r_arr * np.cos(th_main), r_arr * np.sin(th_main), color="#111111", lw=1.7, solid_capstyle="round", zorder=4)
    # Arrowhead at -55 deg pointing clockwise (tangent = (sin(th), -cos(th)))
    th_end = np.deg2rad(-55)
    th_prev = np.deg2rad(-48)
    arr_head = FancyArrowPatch(
        (r_arr * np.cos(th_prev), r_arr * np.sin(th_prev)),
        (r_arr * np.cos(th_end), r_arr * np.sin(th_end)),
        arrowstyle="-|>,head_length=5.5,head_width=3.6",
        color="#111111",
        lw=1.3,
        mutation_scale=1.0,
        zorder=5,
    )
    w_ax.add_patch(arr_head)

    # Lower-left complementary arc: from ~232 deg clockwise up to ~150 deg
    th_sub = np.deg2rad(np.linspace(235, 152, 120))
    w_ax.plot(r_arr * np.cos(th_sub), r_arr * np.sin(th_sub), color="#111111", lw=1.45, solid_capstyle="round", zorder=4)

    # Clean Chinese phase labels positioned generously outside the arrows
    w_ax.text(-0.78, 0.88, "过渡", ha="right", va="bottom", fontsize=11.5, color="#111111", fontweight="normal")
    w_ax.text(0.84, 0.68, "峰值", ha="left", va="center", fontsize=11.5, color="#111111", fontweight="normal")
    w_ax.text(0.0, -1.04, "稳态/\n基线", ha="center", va="top", fontsize=11.5, color="#111111", linespacing=1.08)


def main():
    rng = np.random.default_rng(20260401)
    fig_w, fig_h = 9.42, 8.28
    aspect_wh = fig_w / fig_h

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    # Keep bounding box pinned cleanly to exact canvas aspect ratio
    ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0.1)

    cmap_a, cmap_b, phase_cmap, inset_gray, inset_a_col, inset_b_col = _build_colormaps()

    # Decode & smooth global manifold inset masks (with completed hollow right loop)
    raw_all = _decode_mask(_INSET_ALL_B85, 64, 56)
    raw_oran = _decode_mask(_INSET_ORAN_B85, 64, 56)
    raw_blue = _decode_mask(_INSET_BLUE_B85, 64, 56)
    mask_all, mask_oran, mask_blue = _refine_inset_masks(raw_all, raw_oran, raw_blue)

    # Draw upper-left global manifold insets (widened proportionally for completed right loop)
    _draw_inset(ax, 0.044, 0.642, 0.220, 0.172, mask_all, mask_oran, inset_gray, inset_a_col)
    _draw_inset(ax, 0.492, 0.642, 0.220, 0.172, mask_all, mask_blue, inset_gray, inset_b_col)

    # Generate panel points
    xa, ya, ta, pa, traj_a = _generate_panel_a(rng)
    xb, yb, tb, pb, traj_b = _generate_panel_b(rng)

    # Vertical shift between top row (pseudotime) and bottom row (phase)
    dy_row_a = -0.396
    dy_row_b = -0.386

    # --- Row 1: Pseudotime (伪时序) ---
    ax.scatter(xa, ya, c=ta, cmap=cmap_a, vmin=0.0, vmax=1.0, s=4.4, linewidths=0, marker="o", alpha=0.95, zorder=3)
    ax.scatter(xb, yb, c=tb, cmap=cmap_b, vmin=0.0, vmax=1.0, s=4.4, linewidths=0, marker="o", alpha=0.95, zorder=3)
    _draw_trajectory(ax, traj_a, dy=0.0)
    _draw_trajectory(ax, traj_b, dy=0.0)

    # --- Row 2: Phase (周期相位) ---
    ax.scatter(xa, ya + dy_row_a, c=pa, cmap=phase_cmap, vmin=0.0, vmax=1.0, s=4.4, linewidths=0, marker="o", alpha=0.95, zorder=3)
    ax.scatter(xb, yb + dy_row_b, c=pb, cmap=phase_cmap, vmin=0.0, vmax=1.0, s=4.4, linewidths=0, marker="o", alpha=0.95, zorder=3)

    # --- Center Circular Phase Wheel (clean white clearance from both bottom plots) ---
    _draw_phase_wheel(fig, cx=0.506, cy=0.352, r_x=0.056, aspect_wh=aspect_wh, phase_cmap=phase_cmap)

    # --- Typography: Panel Letters, Titles, Row Labels ---
    ax.text(0.041, 0.942, "a", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")
    ax.text(0.492, 0.942, "b", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")

    ax.text(0.270, 0.922, "活跃扩增源头簇", fontsize=14, fontweight="normal", ha="center", va="center", color="#111111")
    ax.text(
        0.742, 0.908, "稳态演化分化簇\n多分支响应群",
        fontsize=14, fontweight="normal", ha="center", va="center",
        color="#111111", linespacing=1.22,
    )

    ax.text(0.050, 0.560, "伪时序", fontsize=13.5, ha="center", va="center", rotation=90, color="#111111")
    ax.text(0.050, 0.195, "周期相位", fontsize=13.5, ha="center", va="center", rotation=90, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
