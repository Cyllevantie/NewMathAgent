# -*- coding: utf-8 -*-
"""
d00248: Nature Geoscience Fig. 2 1:1 复刻
三维岩石圈碰撞演化数值模拟四阶段块体剖面 (a-d) 与水平切片构造演化 (e-h)
纯 Python / NumPy / SciPy / Matplotlib 独立实现，支持主题换色钩子。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color helpers & theme recolor hook
# ---------------------------------------------------------------------------
def _hex_to_rgb01(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32) / 255.0


def _build_colors():
    """Return composition palette dict + right-panel colormap flag."""
    # Exact Nature Geoscience sampled palette
    orig = {
        2:  "#D2E286",  # pale yellow-green (sediment / proto-plateau cover)
        5:  "#8E5110",  # warm ochre-brown (upper crust)
        6:  "#58191B",  # dark maroon (middle/lower crust marker)
        7:  "#4B291B",  # dark umber (weak crustal layer)
        8:  "#5F6008",  # olive green (mafic/oceanic crust)
        12: "#2CB897",  # teal-cyan (suture zone)
        9:  "#3955A4",  # royal blue (lithospheric mantle)
        10: "#6C5185",  # muted purple (lower lithospheric slab / asthenosphere)
    }
    orig_top_bg = "#A96E24"
    orig_slice_bg = "#B29432"
    orig_slice_edge = "#8C5418"
    orig_intender = "#7E594C"
    orig_band_dark = "#6A4B3C"

    use_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // len(pal)) + 1))[:8]
        keys = [2, 5, 6, 7, 8, 12, 9, 10]
        comp = {k: pal[i] for i, k in enumerate(keys)}
        top_bg = pal[1]
    else:
        comp = dict(orig)
        top_bg = orig_top_bg

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        slice_cm = cm
        use_slice_cm = True
    else:
        slice_cm = None
        use_slice_cm = False

    return {
        "comp": comp,
        "comp_rgb": {k: _hex_to_rgb01(v) for k, v in comp.items()},
        "top_bg": _hex_to_rgb01(top_bg),
        "slice_bg": _hex_to_rgb01(orig_slice_bg),
        "slice_edge": _hex_to_rgb01(orig_slice_edge),
        "intender": _hex_to_rgb01(orig_intender),
        "band_dark": _hex_to_rgb01(orig_band_dark),
        "slice_cm": slice_cm,
        "use_slice_cm": use_slice_cm,
        "use_pal": use_pal,
    }


# ---------------------------------------------------------------------------
# Fast multi-scale smooth noise (pure numpy + scipy)
# ---------------------------------------------------------------------------
def _fbm(shape, scales, weights, seed=0):
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, dtype=np.float32)
    for sc, wt in zip(scales, weights):
        n = rng.standard_normal(shape).astype(np.float32)
        if sc > 0:
            n = gaussian_filter(n, sigma=sc, mode="reflect")
        std = n.std()
        if std > 1e-6:
            n /= std
        out += wt * n
    out = (out - out.min()) / (out.max() - out.min() + 1e-6)
    return out


# ---------------------------------------------------------------------------
# 3D Block Projection Utilities (exact oblique weak-perspective)
# ---------------------------------------------------------------------------
def _make_projector():
    """
    Domain normalized coords:
      u in [0, 1]: z from 100 (front corner, 0) to 900 (left corner, 1)
      v in [0, 1]: x from 100 (front corner, 0) to 900 (right corner, 1)
      w in [0, 1]: height from bottom y=200 (0) to top surface y=0 (1)
    Returns screen coordinates (sx, sy) calibrated to Nature Geoscience Fig. 2.
    """
    # Calibrated corners on top surface (w=1)
    p00 = np.array([0.625, 0.255], dtype=np.float64)   # front corner (u=0,v=0)
    eu = np.array([-0.555, 0.365], dtype=np.float64)   # toward z=900 (left)
    ev = np.array([0.335, 0.365], dtype=np.float64)    # toward x=900 (right)
    ew = np.array([0.0, 0.235], dtype=np.float64)      # vertical up (y=200 -> y=0)

    def project(u, v, w):
        u = np.asarray(u, dtype=np.float64)
        v = np.asarray(v, dtype=np.float64)
        w = np.asarray(w, dtype=np.float64)
        # Subtle weak perspective receding toward back corner (u=1, v=1)
        depth = 0.08 * (u + v) + 0.05 * u * v
        scale = 1.0 / (1.0 + depth)
        cx, cy = 0.48, 0.56
        x0 = p00[0] + u * eu[0] + v * ev[0]
        y0 = p00[1] + u * eu[1] + v * ev[1] - (1.0 - w) * ew[1]
        sx = cx + (x0 - cx) * scale
        sy = cy + (y0 - cy) * scale
        # Slight upward shift of top-back keeps vertical framing balanced
        sy = sy + 0.02 * (u * v)
        return sx, sy

    return project


def _render_warped_face(ax, img_rgb, u_grid, v_grid, w_grid, project, zorder=2, alpha=1.0):
    """
    Render an (H, W, 3) RGB texture onto a curved or planar 3D face via pcolormesh
    with Gouraud/flat quad coloring (exact perspective + curved topography edge!).
    """
    H, W, _ = img_rgb.shape
    # Build node coordinates (H+1, W+1)
    sx, sy = project(u_grid, v_grid, w_grid)
    # pcolormesh takes RGB via facecolors flattened for (H, W) quads
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(img_rgb, 0.0, 1.0)
    rgba[..., 3] = alpha
    # Dummy Z required by pcolormesh shape check, overridden by facecolors
    mesh = ax.pcolormesh(
        sx, sy, np.zeros((H, W), dtype=np.float32),
        shading="flat",
        edgecolors="none",
        linewidth=0.0,
        antialiased=False,
        zorder=zorder,
        rasterized=True,
    )
    mesh.set_array(None)
    mesh.set_facecolors(rgba.reshape(-1, 4))
    return mesh


# ---------------------------------------------------------------------------
# Procedural 3D Geological Textures for stages a (3 Myr), b (9), c (15), d (30)
# ---------------------------------------------------------------------------
def _compute_topo_grid(U, V, stage):
    """Surface topography offset dy_norm (positive = uplift, negative = trench basin)."""
    # Indenter/front depression near small u, small v
    front_dist = np.hypot((U - 0.14) / 0.24, (V - 0.28) / 0.30)
    if stage == 0:  # 3 Myr
        uplift = 0.045 * np.exp(-((U - 0.40) / 0.35) ** 2 - ((V - 0.42) / 0.45) ** 2)
        trench = -0.055 * np.exp(-((U - 0.18) / 0.11) ** 2) * np.exp(-((V - 0.35) / 0.42) ** 2)
        return uplift + trench
    elif stage == 1:  # 9 Myr
        uplift = 0.075 * np.exp(-((U - 0.46) / 0.34) ** 2 - ((V - 0.48) / 0.46) ** 2)
        trench = -0.080 * np.exp(-((U - 0.28) / 0.12) ** 2 - ((V - 0.22) / 0.34) ** 2)
        notch = -0.060 * np.exp(-front_dist ** 2)
        return uplift + trench + 0.4 * notch
    elif stage == 2:  # 15 Myr
        uplift = 0.100 * np.exp(-((U - 0.56) / 0.38) ** 2 - ((V - 0.52) / 0.50) ** 2)
        trench = -0.100 * np.exp(-((U - 0.40) / 0.16) ** 2 - ((V - 0.18) / 0.30) ** 2)
        return uplift + trench
    else:  # 30 Myr
        uplift = 0.120 * np.exp(-((U - 0.60) / 0.42) ** 2 - ((V - 0.55) / 0.52) ** 2)
        trench = -0.095 * np.exp(-((U - 0.46) / 0.20) ** 2 - ((V - 0.16) / 0.28) ** 2)
        return uplift + trench


def _top_texture(H, W, stage, pal, seed):
    """Build granular top-surface lithospheric texture (u along rows 0->1, v along cols 0->1)."""
    rng = np.random.default_rng(seed)
    c = pal["comp_rgb"]
    u = np.linspace(0.0, 1.0, H)[:, None]  # z: 0=front (100), 1=left (900)
    v = np.linspace(0.0, 1.0, W)[None, :]  # x: 0=front (100), 1=right (900)

    n_coarse = _fbm((H, W), [10.0, 4.0], [0.65, 0.35], seed=seed + 1)
    n_fine = _fbm((H, W), [2.0, 0.9], [0.55, 0.45], seed=seed + 2)
    speck = rng.random((H, W), dtype=np.float32)

    # Base upper crust ochre-brown
    base = np.broadcast_to(pal["top_bg"], (H, W, 3)).copy()
    if not pal["use_pal"]:
        warm_brown = _hex_to_rgb01("#9B5B1B")
        dark_brown = _hex_to_rgb01("#643414")
        pale_green = c[2]
        olive_tan = _hex_to_rgb01("#B7AA4F")
        maroon = c[6]
        suture_col = c[12]
        blue_col = c[9]
    else:
        warm_brown = c[5]
        dark_brown = c[7]
        pale_green = c[2]
        olive_tan = c[8]
        maroon = c[6]
        suture_col = c[12]
        blue_col = c[9]

    # Gentle mottling across top surface
    mix_br = np.clip((n_coarse - 0.35) * 1.6, 0.0, 1.0)[..., None]
    img = base * (1.0 - mix_br * 0.45) + warm_brown * (mix_br * 0.45)

    # Subtle organic upland mottling in back-center region (replaces sharp rectangle)
    back_patch = np.exp(-((u - 0.80) / 0.16) ** 2 - ((v - 0.42) / 0.22) ** 2) * (0.55 + 0.45 * n_coarse)
    if stage == 0:
        bp_w = np.clip(back_patch * 0.42, 0.0, 0.55)[..., None]
        img = img * (1.0 - bp_w) + dark_brown * bp_w
    else:
        bp_w = np.clip(back_patch * (0.35 + 0.08 * stage), 0.0, 0.65)[..., None]
        col_bp = olive_tan if stage == 1 else pale_green
        img = img * (1.0 - bp_w) + col_bp * bp_w

    # Curved concentric fold bands (parallel to colliding front)
    cu, cv = 0.10 + 0.09 * stage, 0.12 + 0.04 * stage
    du = (u - cu) * (1.15 - 0.1 * stage)
    dv = (v - cv) * (0.90 + 0.08 * stage)
    rad = np.hypot(du * 1.05, np.maximum(dv, 0.0) * 0.68) + 0.03 * np.sin(v * 7.0) + 0.025 * (n_coarse - 0.5)

    # Sweeping light yellow-green proto-plateau / foreland belts
    band_centers = [
        (0.24, 0.055, pale_green, 0.85),
        (0.36, 0.032, maroon, 0.70),
        (0.47, 0.052, pale_green if stage >= 1 else olive_tan, 0.78),
        (0.60, 0.030, olive_tan, 0.55),
        (0.75, 0.042, pale_green if stage >= 2 else warm_brown, 0.65),
    ]
    for rc, rw, col_b, wt in band_centers:
        rc_s = rc + 0.04 * stage
        m = np.exp(-((rad - rc_s) / rw) ** 2) * (0.65 + 0.5 * (speck > 0.25))
        m *= (u > 0.06) & (v > 0.04)
        if stage == 0:
            # In 3 Myr, proto-plateau concentrated near front-right & mid
            m *= np.clip((0.55 - np.abs(v - 0.55)) * 2.2, 0.15, 1.0)
        img = img * (1.0 - (m * wt)[..., None]) + col_b * ((m * wt)[..., None])

    # Specific prominent pale-green plateau growth patches per stage
    if stage == 0:
        p1 = np.exp(-((u - 0.18) / 0.10) ** 2 - ((v - 0.72) / 0.19) ** 2)
        p2 = np.exp(-((u - 0.30) / 0.08) ** 2 - ((v - 0.55) / 0.16) ** 2)
        pm = np.clip(p1 + 0.7 * p2, 0.0, 1.0)
        # stippled appearance
        mask_sp = (speck < pm * 0.92) & (pm > 0.18)
        img[mask_sp] = pale_green
    elif stage == 1:
        p1 = np.exp(-((u - 0.22) / 0.11) ** 2 - ((v - 0.50) / 0.34) ** 2)
        p2 = np.exp(-((u - 0.38) / 0.12) ** 2 - ((v - 0.28) / 0.20) ** 2)
        pm = np.clip(p1 + 0.85 * p2, 0.0, 1.0)
        mask_sp = (speck < pm * 0.88) & (pm > 0.20)
        img[mask_sp] = pale_green
    elif stage == 2:
        p1 = np.exp(-((u - 0.30) / 0.16) ** 2 - ((v - 0.54) / 0.36) ** 2)
        p2 = np.exp(-((u - 0.58) / 0.16) ** 2 - ((v - 0.30) / 0.26) ** 2)
        p3 = np.exp(-((u - 0.78) / 0.12) ** 2 - ((v - 0.58) / 0.28) ** 2)
        pm = np.clip(p1 + 0.9 * p2 + 0.75 * p3, 0.0, 1.0)
        mask_sp = (speck < pm * 0.90) & (pm > 0.16)
        img[mask_sp] = pale_green
    else:
        p1 = np.exp(-((u - 0.34) / 0.20) ** 2 - ((v - 0.58) / 0.38) ** 2)
        p2 = np.exp(-((u - 0.64) / 0.22) ** 2 - ((v - 0.34) / 0.34) ** 2)
        p3 = np.exp(-((u - 0.84) / 0.14) ** 2 - ((v - 0.66) / 0.32) ** 2)
        pm = np.clip(p1 + 0.95 * p2 + 0.85 * p3, 0.0, 1.0)
        mask_sp = (speck < pm * 0.92) & (pm > 0.14)
        img[mask_sp] = pale_green

    # Dramatic dark maroon/brown curved thrust & strike-slip ribbons sweeping organically
    if stage >= 1:
        n_ribs = 3 + stage
        for k in range(n_ribs):
            off = 0.09 + 0.055 * k + 0.04 * stage
            rib_u = (
                off
                + 0.22 * (v - 0.42) ** 2
                + 0.055 * np.sin(v * 8.5 + k * 1.4)
                + 0.075 * (n_coarse - 0.5)
                + 0.035 * (n_fine - 0.5)
            )
            d = np.abs(u - rib_u)
            edge_fade = np.clip((v - 0.06) / 0.10, 0.0, 1.0) * np.clip((0.92 - v) / 0.12, 0.0, 1.0)
            w_rib = (0.011 + 0.005 * (k % 2)) * (0.65 + 0.55 * n_coarse)
            m = np.exp(-(d / np.maximum(w_rib, 0.005)) ** 2) * edge_fade * (0.55 + 0.45 * (speck > 0.20))
            col_r = maroon if (k % 2 == 0) else dark_brown
            img = img * (1.0 - (m * 0.85)[..., None]) + col_r * ((m * 0.85)[..., None])

    # Organic curved syntaxis shear belts (replacing straight stick-like lines in 15 and 30 Myr)
    if stage >= 2:
        for k in range(2 + stage):
            v_center = 0.22 + 0.15 * k
            v_warp = (
                v_center
                + 0.16 * np.maximum(u - 0.30, 0.0) ** 1.6 * (1.0 if k % 2 == 0 else -0.6)
                + 0.065 * np.sin(u * 7.5 + k * 1.9)
                + 0.08 * (n_coarse - 0.5)
                + 0.03 * (n_fine - 0.5)
            )
            line_d = np.abs(v - v_warp)
            span_fade = np.clip((u - 0.08) / 0.12, 0.0, 1.0) * np.clip((0.88 - u) / 0.18, 0.0, 1.0)
            w_sc = (0.016 + 0.007 * (k % 2)) * (0.7 + 0.6 * n_coarse)
            m_sc = np.exp(-(line_d / np.maximum(w_sc, 0.006)) ** 2) * span_fade
            m_sc *= (speck > 0.18)
            col_sc = maroon if (k % 2 == 0) else dark_brown
            img = img * (1.0 - (m_sc * 0.80)[..., None]) + col_sc * ((m_sc * 0.80)[..., None])
            # Stippled pale-green flank adjacent to shear belt
            m_yel = np.exp(-((line_d - w_sc * 1.8) / 0.018) ** 2) * span_fade * (speck > 0.38)
            img = img * (1.0 - (m_yel * 0.65)[..., None]) + pale_green * ((m_yel * 0.65)[..., None])

    # Small cyan suture hint along right-front fold margin in 3 & 9 Myr
    if stage <= 1:
        sm = (np.abs(u - (0.14 + 0.06 * stage) - 0.12 * np.sin(v * 6.0)) < 0.009) & (v > 0.16) & (v < 0.48)
        img[sm] = suture_col
        # Subtle blue glimpse of subducting front corner in 3 Myr
        bm = (u < 0.04) & (v > 0.25) & (v < 0.55)
        img[bm] = blue_col

    # High-frequency crisp stippled mineral grain texture (signature of Fig. 2!)
    grain_pale = (speck > 0.86) & (n_fine > 0.56)
    grain_dark = (speck < 0.12) & (n_fine < 0.46)
    img[grain_pale] = img[grain_pale] * 0.4 + pale_green * 0.6
    img[grain_dark] = img[grain_dark] * 0.45 + dark_brown * 0.55

    # Directional hillshade from topography gradient
    topo = _compute_topo_grid(u, v, stage)
    du_t, dv_t = np.gradient(topo)
    shade = np.clip(1.0 + 3.8 * (dv_t - 0.8 * du_t), 0.78, 1.18)[..., None]
    img = np.clip(img * shade, 0.0, 1.0)
    return img


def _left_face_texture(H, W, stage, pal, seed):
    """
    Front-left face (x = 100):
      rows (0..H): w from 0 (bottom y=200) to 1 (top surface y=0)
      cols (0..W): u from 0 (front corner z=100) to 1 (left corner z=900)
    """
    c = pal["comp_rgb"]
    w = np.linspace(0.0, 1.0, H)[:, None]  # 0 bottom, 1 top
    u = np.linspace(0.0, 1.0, W)[None, :]  # 0 front-right edge (z=100), 1 far-left (z=900)
    n = _fbm((H, W), [6.0, 2.5], [0.6, 0.4], seed=seed + 10)

    blue = c[9]
    purple = c[10]
    suture = c[12]
    crust5 = c[5]
    crust6 = c[6]
    crust7 = c[7]
    crust8 = c[8]
    crust2 = c[2]

    # Base lithospheric mantle (royal blue)
    img = np.broadcast_to(blue, (H, W, 3)).copy()

    # Purple lower slab / asthenosphere advancing along the bottom
    if stage == 0:  # 3 Myr
        slab_top = 0.08 + 0.16 * np.clip(1.0 - u / 0.36, 0.0, 1.0) ** 1.3 + 0.02 * (n - 0.5)
        slab_mask = (w < slab_top) & (u < 0.38)
        # tiny right-corner purple rise
        img[slab_mask] = purple
    elif stage == 1:  # 9 Myr
        slab_top = 0.06 + 0.22 * np.clip(1.0 - u / 0.44, 0.0, 1.0) ** 1.1 + 0.02 * (n - 0.5)
        slab_mask = (w < slab_top) & (u < 0.48)
        img[slab_mask] = purple
    elif stage == 2:  # 15 Myr
        slab_top = 0.24 - 0.18 * u + 0.06 * np.exp(-((u - 0.20) / 0.18) ** 2) + 0.02 * (n - 0.5)
        img[w < slab_top] = purple
    else:  # 30 Myr
        slab_top = 0.20 - 0.12 * u + 0.04 * np.sin(u * 5.0) + 0.02 * (n - 0.5)
        img[w < slab_top] = purple

    # Subducted teal suture wedge (prominent in 3 Myr, thinning/diving in 9 Myr)
    if stage == 0:
        # Diagonally plunging teal suture from (u=0.22,w=0.45) to (u=0.33,w=0.14)
        su_center = 0.23 + 0.14 * (0.45 - w) / 0.35 + 0.015 * np.sin(w * 20.0)
        s_mask = (np.abs(u - su_center) < (0.028 * np.clip((w - 0.12) / 0.25, 0.25, 1.0))) & (w > 0.11) & (w < 0.52)
        img[s_mask] = suture
        # Thin trailing blue/purple margin beneath suture
        m_sub = (u < su_center - 0.02) & (w < 0.48) & (w > 0.22)
        img[m_sub] = img[m_sub] * 0.4 + blue * 0.6
    elif stage == 1:
        # Deeply bent thin suture tail
        su_center = 0.26 + 0.26 * np.clip((0.55 - w) / 0.45, 0.0, 1.0) ** 1.1
        s_mask = (np.abs(u - su_center) < 0.011) & (w > 0.16) & (w < 0.55)
        img[s_mask] = suture

    # Upper crust base depth (changes sharply at fold nose / steep slab / flattened slab)
    if stage == 0:  # 3 Myr: crust dips down sharply near u=0.22..0.34
        c_bot = 0.72 + 0.04 * (u - 0.5) - 0.18 * np.exp(-((u - 0.28) / 0.08) ** 2) + 0.02 * (n - 0.5)
    elif stage == 1:  # 9 Myr: thickened folded thrust stack around u=0.26..0.52
        c_bot = 0.74 - 0.24 * np.exp(-((u - 0.38) / 0.11) ** 2) + 0.03 * np.sin(u * 14.0) + 0.02 * (n - 0.5)
    elif stage == 2:  # 15 Myr: steep plunging lithospheric root around u=0.64!
        c_bot = 0.70 - 0.34 * np.exp(-((u - 0.64) / 0.055) ** 2) - 0.06 * np.exp(-((u - 0.35) / 0.14) ** 2)
    else:  # 30 Myr: slab flattening (crustal/mantle ribbon folds leftward at u=0.72..0.95)
        c_bot = 0.68 - 0.10 * np.exp(-((u - 0.55) / 0.25) ** 2) - 0.32 * np.exp(-((u - 0.90) / 0.08) ** 2)

    crust_mask = w > c_bot
    # Normalized depth within crust: 0=base, 1=top
    cw = np.clip((w - c_bot) / np.maximum(1.0 - c_bot, 0.05), 0.0, 1.0)
    # Layered rock bands inside crust (2, 5, 6, 7, 8)
    layer_field = cw + 0.10 * np.sin(u * (12.0 + 5.0 * stage) + cw * 6.0) + 0.05 * (n - 0.5)
    img[crust_mask] = crust5
    img[crust_mask & (layer_field > 0.20) & (layer_field < 0.36)] = crust6
    img[crust_mask & (layer_field > 0.36) & (layer_field < 0.52)] = crust7
    img[crust_mask & (layer_field > 0.52) & (layer_field < 0.66)] = crust8
    img[crust_mask & (layer_field > 0.80)] = crust5
    img[crust_mask & (layer_field > 0.88) & (u > 0.15) & (u < 0.75)] = crust2

    # Folded crustal nappe / subducted brown tongue curling down into mantle
    if stage == 0:
        t_u = 0.28 + 0.09 * np.sin((w - 0.45) * 9.0)
        tm = (np.abs(u - t_u) < 0.038) & (w > 0.48) & (w < 0.76)
        img[tm] = crust5
        tm_in = (np.abs(u - t_u) < 0.018) & (w > 0.50) & (w < 0.75)
        img[tm_in] = crust6
    elif stage == 1:
        t_u = 0.39 + 0.07 * np.cos((w - 0.50) * 10.0)
        tm = (np.abs(u - t_u) < 0.045) & (w > 0.46) & (w < 0.78)
        img[tm] = crust5
        tm_in = (np.abs(u - t_u) < 0.020) & (w > 0.48) & (w < 0.76)
        img[tm_in] = crust7
    elif stage == 2:
        # Steep slab root
        t_u = 0.64 + 0.05 * (0.68 - w)
        tm = (np.abs(u - t_u) < 0.028 * np.clip((w - 0.25) / 0.4, 0.35, 1.0)) & (w > 0.32) & (w < 0.72)
        img[tm] = crust5
        tm_in = (np.abs(u - t_u) < 0.013) & (w > 0.34) & (w < 0.70)
        img[tm_in] = crust6
    else:
        # Flattened leftward-rolling mantle/crustal fold under left edge
        fold_c = 0.42 + 0.14 * np.sin((u - 0.68) * 11.0)
        fm = (np.abs(w - fold_c) < 0.065) & (u > 0.68) & (u < 0.96)
        img[fm] = crust5
        fm2 = (np.abs(w - fold_c) < 0.032) & (u > 0.70) & (u < 0.94)
        img[fm2] = crust6
        # Second steep folded blue tongue
        bt = (w > 0.36) & (w < 0.66) & (u > 0.80) & (u < 0.92) & (np.abs((w - 0.50) - 0.8 * (u - 0.86)) < 0.05)
        img[bt] = purple

    # Slight face lighting (slightly cooler/darker than top surface)
    img = np.clip(img * 0.92, 0.0, 1.0)
    return img


def _right_face_texture(H, W, stage, pal, seed):
    """
    Front-right face (z = 100):
      rows (0..H): w from 0 (bottom y=200) to 1 (top surface y=0)
      cols (0..W): v from 0 (front corner x=100) to 1 (far-right x=900)
    """
    c = pal["comp_rgb"]
    w = np.linspace(0.0, 1.0, H)[:, None]
    v = np.linspace(0.0, 1.0, W)[None, :]
    n = _fbm((H, W), [6.0, 2.5], [0.6, 0.4], seed=seed + 20)

    blue = c[9]
    purple = c[10]
    suture = c[12]
    crust5 = c[5]
    crust6 = c[6]
    crust7 = c[7]
    crust8 = c[8]
    crust2 = c[2]

    img = np.broadcast_to(blue, (H, W, 3)).copy()

    # Purple lower slab slopes up toward far-right (v -> 1)
    if stage == 0:
        slab_top = 0.09 + 0.16 * np.clip((v - 0.18) / 0.82, 0.0, 1.0) ** 1.3 + 0.015 * (n - 0.5)
    elif stage == 1:
        slab_top = 0.12 + 0.18 * np.clip((v - 0.05) / 0.95, 0.0, 1.0) ** 1.2 + 0.015 * (n - 0.5)
    elif stage == 2:
        slab_top = 0.24 + 0.12 * v + 0.02 * (n - 0.5)
    else:
        slab_top = 0.22 + 0.15 * np.clip((v - 0.10) / 0.90, 0.0, 1.0) ** 0.9 + 0.02 * (n - 0.5)
    img[w < slab_top] = purple

    # Thin crustal layers near top surface
    if stage == 0:
        c_bot = 0.74 - 0.08 * np.exp(-((v - 0.55) / 0.14) ** 2) + 0.02 * (n - 0.5)
    elif stage == 1:
        c_bot = 0.73 - 0.10 * np.exp(-((v - 0.46) / 0.18) ** 2) + 0.02 * (n - 0.5)
    elif stage == 2:
        c_bot = 0.72 - 0.06 * np.sin(v * 6.0) + 0.02 * (n - 0.5)
    else:
        c_bot = 0.70 - 0.14 * np.exp(-((v - 0.45) / 0.22) ** 2) + 0.02 * (n - 0.5)

    cm = w > c_bot
    cw = np.clip((w - c_bot) / np.maximum(1.0 - c_bot, 0.05), 0.0, 1.0)
    lf = cw + 0.08 * np.sin(v * 11.0 + cw * 5.0) + 0.04 * (n - 0.5)
    img[cm] = crust5
    img[cm & (lf > 0.22) & (lf < 0.40)] = crust6
    img[cm & (lf > 0.40) & (lf < 0.56)] = crust7
    img[cm & (lf > 0.56) & (lf < 0.72)] = crust8
    img[cm & (lf > 0.85) & (v < 0.65)] = crust2

    # Tiny cyan suture hint on right face near v=0.52 (3 Myr) or v=0.58 (9 Myr)
    if stage == 0:
        sm = (np.abs(v - 0.56 + 0.15 * (0.72 - w)) < 0.012) & (w > 0.58) & (w < 0.75)
        img[sm] = suture
    elif stage == 1:
        sm = (np.abs(v - 0.62 + 0.12 * (0.70 - w)) < 0.009) & (w > 0.56) & (w < 0.72)
        img[sm] = suture

    # Subtle shade difference vs left face for crisp 3D corner readability
    img = np.clip(img * 1.02, 0.0, 1.0)
    return img


# ---------------------------------------------------------------------------
# Draw one complete 3D cutaway panel (a, b, c, or d)
# ---------------------------------------------------------------------------
def _draw_3d_panel(ax, stage, letter, title, time_label, pal, seed):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    project = _make_projector()

    # Grid resolutions (crisp, fast, publication quality)
    nu_t, nv_t = 150, 150
    nu_f, nw_f = 140, 72
    nv_r, nw_r = 140, 72

    # 1. Front-left face (x=100, v=0)
    ug = np.linspace(0.0, 1.0, nu_f + 1)[None, :]
    wg = np.linspace(0.0, 1.0, nw_f + 1)[:, None]
    topo_l = _compute_topo_grid(ug, np.zeros_like(ug), stage)
    U_l = np.broadcast_to(ug, (nw_f + 1, nu_f + 1))
    V_l = np.zeros_like(U_l)
    W_l = wg * (1.0 + topo_l)
    img_l = _left_face_texture(nw_f, nu_f, stage, pal, seed)
    _render_warped_face(ax, img_l, U_l, V_l, W_l, project, zorder=2)

    # 2. Front-right face (z=100, u=0)
    vg = np.linspace(0.0, 1.0, nv_r + 1)[None, :]
    wgr = np.linspace(0.0, 1.0, nw_r + 1)[:, None]
    topo_r = _compute_topo_grid(np.zeros_like(vg), vg, stage)
    V_r = np.broadcast_to(vg, (nw_r + 1, nv_r + 1))
    U_r = np.zeros_like(V_r)
    W_r = wgr * (1.0 + topo_r)
    img_r = _right_face_texture(nw_r, nv_r, stage, pal, seed)
    _render_warped_face(ax, img_r, U_r, V_r, W_r, project, zorder=2)

    # 3. Top surface (y ≈ 0 + topo)
    ut = np.linspace(0.0, 1.0, nu_t + 1)[:, None]
    vt = np.linspace(0.0, 1.0, nv_t + 1)[None, :]
    topo_t = _compute_topo_grid(ut, vt, stage)
    U_t = np.broadcast_to(ut, (nu_t + 1, nv_t + 1))
    V_t = np.broadcast_to(vt, (nu_t + 1, nv_t + 1))
    W_t = 1.0 + topo_t
    img_t = _top_texture(nu_t, nv_t, stage, pal, seed)
    _render_warped_face(ax, img_t, U_t, V_t, W_t, project, zorder=3)

    # Thin crisp dark edge lines along the cutaway silhouette
    edge_kw = dict(color="#2A2420", lw=0.45, alpha=0.55, zorder=4)
    for (us, vs, ws) in [
        (np.zeros(2), np.zeros(2), np.array([0.0, 1.0 + _compute_topo_grid(0.0, 0.0, stage)])),
        (np.ones(2), np.zeros(2), np.array([0.0, 1.0 + _compute_topo_grid(1.0, 0.0, stage)])),
        (np.zeros(2), np.ones(2), np.array([0.0, 1.0 + _compute_topo_grid(0.0, 1.0, stage)])),
    ]:
        sx, sy = project(us, vs, ws)
        ax.plot(sx, sy, **edge_kw)

    # Dashed black cross-section reference lines across top surface
    u_line = np.linspace(0.0, 1.0, 50)
    v_cross = 0.44
    t_line = _compute_topo_grid(u_line, np.full_like(u_line, v_cross), stage)
    sx, sy = project(u_line, np.full_like(u_line, v_cross), 1.0 + t_line + 0.004)
    ax.plot(sx, sy, color="#111111", ls="--", lw=1.35, zorder=5)

    v_line = np.linspace(0.0, 1.0, 50)
    u_cross = 0.46 + 0.03 * stage
    t_line2 = _compute_topo_grid(np.full_like(v_line, u_cross), v_line, stage)
    sx2, sy2 = project(np.full_like(v_line, u_cross), v_line, 1.0 + t_line2 + 0.004)
    ax.plot(sx2, sy2, color="#111111", ls="--", lw=1.35, zorder=5)

    # 3D Axes ticks & labels (y on left vertical edge, z on front-left bottom, x on front-right bottom)
    tick_kw = dict(color="#222222", lw=0.75, zorder=6)
    lbl_kw = dict(fontsize=7.0, color="#222222", zorder=7)

    # y (km) vertical axis at u=1, v=0
    for y_val, w_val in [(50, 0.72), (150, 0.25)]:
        sx0, sy0 = project(1.0, 0.0, w_val)
        ax.plot([sx0 - 0.015, sx0], [sy0, sy0], **tick_kw)
        ax.text(sx0 - 0.020, sy0, f"{y_val}", ha="right", va="center", **lbl_kw)
    sxy, syy = project(1.0, 0.0, 0.90)
    ax.text(sxy - 0.022, syy + 0.04, "y (km)", ha="right", va="center", fontsize=7.6, color="#1F1F1F", zorder=7)

    # z (km) along front-left bottom edge (v=0, w=0)
    for z_val, u_val in [(900, 1.0), (500, 0.5), (100, 0.0)]:
        sx0, sy0 = project(u_val, 0.0, 0.0)
        ax.plot([sx0, sx0 - 0.008], [sy0, sy0 - 0.018], **tick_kw)
        dx_t = -0.024 if z_val == 100 else -0.012
        ax.text(sx0 + dx_t, sy0 - 0.028, f"{z_val}", ha="right", va="top", **lbl_kw)
    sxz, syz = project(0.55, 0.0, 0.0)
    ax.text(sxz - 0.055, syz - 0.070, "z (km)", ha="center", va="top", rotation=-29, fontsize=7.8, color="#1F1F1F", zorder=7)

    # x (km) along front-right bottom edge (u=0, w=0)
    for x_val, v_val in [(100, 0.0), (500, 0.5), (900, 1.0)]:
        sx0, sy0 = project(0.0, v_val, 0.0)
        ax.plot([sx0, sx0 + 0.010], [sy0, sy0 - 0.016], **tick_kw)
        dx_t = 0.026 if x_val == 100 else 0.014
        ax.text(sx0 + dx_t, sy0 - 0.026, f"{x_val}", ha="left", va="top", **lbl_kw)
    sxx, syx = project(0.0, 0.52, 0.0)
    ax.text(sxx + 0.068, syx - 0.055, "x (km)", ha="center", va="top", rotation=40, fontsize=7.8, color="#1F1F1F", zorder=7)

    # North arrow at upper-left corner of top edge
    ax.annotate(
        "", xy=(0.24, 0.875), xytext=(0.355, 0.775),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.25),
        zorder=8,
    )
    ax.text(0.220, 0.865, "N", ha="right", va="center", fontsize=8.0, fontweight="bold", color="#111111", zorder=8)

    # Panel letter, title, and Myr timestamp
    ax.text(0.002, 0.962, letter, ha="left", va="top", fontsize=11.5, fontweight="bold", color="#111111", zorder=9)
    ax.text(0.082, 0.954, title, ha="left", va="top", fontsize=9.0, color="#111111", zorder=9)
    ax.text(0.755, 0.954, time_label, ha="center", va="top", fontsize=8.8, color="#111111", zorder=9)

    # Stage-specific geological annotations inside 3D block
    white_kw = dict(color="#FFFFFF", fontsize=7.0, fontweight="bold", zorder=9)
    if stage == 0:  # a: 3 Myr
        ax.text(*project(0.48, 0.24, 1.03), "雏形高原", ha="center", va="center", rotation=-24,
                color="#FFFFFF", fontsize=6.9, fontweight="bold", zorder=9)
        ax.text(*project(0.46, 0.0, 0.87), "地壳层", ha="center", va="center", rotation=-24,
                color="#FFFFFF", fontsize=6.4, fontweight="bold", zorder=9)
        ax.text(*project(0.68, 0.0, 0.36), "上盘岩石圈地幔", ha="center", va="center", rotation=-24,
                color="#FFFFFF", fontsize=6.9, fontweight="bold", zorder=9)
        ax.text(*project(0.0, 0.44, 0.34), "俯冲板块", ha="center", va="center", rotation=38,
                color="#FFFFFF", fontsize=6.9, fontweight="bold", zorder=9)
        # Sutures with two thin white arrows
        sx_lb, sy_lb = project(0.14, 0.0, 0.08)
        sx_s1, sy_s1 = project(0.28, 0.0, 0.24)
        sx_s2, sy_s2 = project(0.0, 0.56, 0.62)
        ax.text(sx_lb + 0.08, sy_lb - 0.005, "缝合带", ha="left", va="center", **white_kw)
        ax.annotate("", xy=(sx_s1 + 0.01, sy_s1), xytext=(sx_lb + 0.075, sy_lb + 0.005),
                    arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=0.85), zorder=9)
        ax.annotate("", xy=(sx_s2, sy_s2 - 0.015), xytext=(sx_lb + 0.145, sy_lb + 0.028),
                    arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=0.85), zorder=9)
        # India arrow on right face
        sx_i1, sy_i1 = project(0.0, 0.46, 0.44)
        sx_i2, sy_i2 = project(0.0, 0.69, 0.62)
        ax.annotate("", xy=(sx_i2, sy_i2), xytext=(sx_i1, sy_i1),
                    arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=0.95), zorder=9)

    elif stage == 1:  # b: 9 Myr
        # White dashed curved new lithospheric shear zone on left face
        us_sh = 0.66 + 0.08 * np.sin(np.linspace(0, np.pi, 30))
        ws_sh = np.linspace(0.26, 0.62, 30)
        sx_sh, sy_sh = project(us_sh, np.zeros_like(us_sh), ws_sh)
        ax.plot(sx_sh, sy_sh, color="#FFFFFF", ls="--", lw=1.1, zorder=8)
        ax.text(*project(0.83, 0.0, 0.42), "新岩石圈\n剪切带", ha="center", va="center", rotation=-14,
                fontsize=6.4, fontweight="bold", color="#FFFFFF", zorder=9)
        sx_p, sy_p = project(0.46, 0.24, 1.03)
        ax.text(sx_p, sy_p, "背驮盆地", ha="center", va="center", rotation=26, fontsize=6.5,
                fontweight="bold", color="#FFFFFF", zorder=9)
        sx_f, sy_f = project(0.16, 0.30, 1.02)
        ax.text(sx_f, sy_f, "前陆盆地", ha="center", va="center", rotation=32, fontsize=6.5,
                fontweight="bold", color="#FFFFFF", zorder=9)
        ax.text(*project(0.32, 0.0, 0.27), "推进板块", ha="center", va="center", rotation=40,
                fontsize=6.7, fontweight="bold", color="#FFFFFF", zorder=9)
        ax.text(*project(0.0, 0.56, 0.36), "俯冲板块", ha="center", va="center", rotation=36,
                fontsize=6.7, fontweight="bold", color="#FFFFFF", zorder=9)

    elif stage == 2:  # c: 15 Myr
        ax.text(*project(0.48, 0.0, 0.38), "陡倾板片形态", ha="center", va="center", rotation=-22, **white_kw)

    else:  # d: 30.0 Myr
        ax.text(*project(0.68, 0.0, 0.46), "板片平坦化", ha="center", va="center", rotation=-14, **white_kw)


# ---------------------------------------------------------------------------
# Procedural 2D Horizontal Slice Panels (e: 9 Myr, f: 12, g: 21, h: 30)
# ---------------------------------------------------------------------------
def _draw_slice_panel(ax, stage, time_label, pal, seed, show_xlabel=False):
    """
    Domain: x in [100, 800], z in [100, 750].
    """
    nx, nz = 240, 220
    xs = np.linspace(100.0, 800.0, nx)
    zs = np.linspace(100.0, 750.0, nz)
    X, Z = np.meshgrid(xs, zs)

    n1 = _fbm((nz, nx), [12.0, 4.0], [0.65, 0.35], seed=seed + 100)
    n2 = _fbm((nz, nx), [3.5, 1.2], [0.60, 0.40], seed=seed + 101)

    # Indenter front geometry z_ind(x) & corner x_c
    if stage == 0:  # 9 Myr
        x_c = 378.0
        z_front = 182.0 - 0.032 * (X - 100.0)
        in_ind = (X < x_c + 20.0 * np.exp(-((Z - 175.0) / 45.0) ** 2)) & (Z < z_front + 5.0)
        # Drop down steeply at corner
        corner_curve = 180.0 - 80.0 * np.clip((X - 340.0) / 55.0, 0.0, 1.0) ** 2
        in_ind = (Z < np.minimum(z_front, corner_curve)) & (X < 405.0)
    elif stage == 1:  # 12 Myr
        x_c = 382.0
        z_front = 232.0 - 0.055 * (X - 100.0)
        # Syntaxis arch pushing up to z=315 at x=375
        arch = 230.0 + 86.0 * np.exp(-((X - 365.0) / 36.0) ** 2)
        in_ind = ((X < 330.0) & (Z < z_front)) | ((X >= 330.0) & (X < 425.0) & (Z < arch))
        # Narrow notch on right of arch
        in_ind &= ~(np.hypot((X - 405.0) / 14.0, (Z - 190.0) / 90.0) < 1.0)
    elif stage == 2:  # 21 Myr
        x_c = 365.0
        z_front = 318.0 - 0.068 * (X - 100.0)
        arch = 310.0 + 135.0 * np.exp(-((X - 360.0) / 34.0) ** 2)
        in_ind = ((X < 328.0) & (Z < z_front)) | ((X >= 328.0) & (X < 408.0) & (Z < arch))
    else:  # 30 Myr
        x_c = 365.0
        z_front = 285.0 - 0.145 * (X - 100.0)
        arch = 265.0 + 230.0 * np.exp(-((X - 362.0) / 48.0) ** 2)
        in_ind = ((X < 325.0) & (Z < z_front)) | ((X >= 325.0) & (X < 428.0) & (Z < arch))

    # Sweeping horizontal-to-gently-curving upper-plate fold bands (matching Fig. 2 e-h)
    x_bend = np.maximum(X - (195.0 - 10.0 * stage), 0.0) / (250.0 - 8.0 * stage)
    z_curve = Z + (68.0 + 14.0 * stage) * (x_bend ** 2.15) - 22.0 * np.sin((X - 100.0) * 0.011)
    r_fold = (z_curve - (185.0 + 60.0 * stage)) / 500.0 + 0.032 * (n1 - 0.5)

    # Scalar value in [0, 1]
    val = np.full((nz, nx), 0.58, dtype=np.float32)
    # Rightward transition to darker warm olive-brown
    right_ramp = np.clip((X - (540.0 - 38.0 * stage)) / 240.0, 0.0, 1.0)
    val = val - 0.14 * right_ramp + 0.07 * (n1 - 0.5) + 0.04 * (n2 - 0.5)

    # Dark horizontal/curved fold stripes above the indenter
    if stage == 0:
        band_pos = [0.06, 0.15, 0.24, 0.35, 0.49, 0.65, 0.84]
        band_w = 0.022
    elif stage == 1:
        band_pos = [0.06, 0.18, 0.31, 0.46, 0.63, 0.82]
        band_w = 0.025
    elif stage == 2:
        band_pos = [0.06, 0.18, 0.30, 0.43, 0.57, 0.72]
        band_w = 0.027
    else:
        band_pos = [0.05, 0.17, 0.30, 0.44, 0.60, 0.77]
        band_w = 0.030

    band_mask = np.zeros((nz, nx), dtype=np.float32)
    for bp in band_pos:
        fade_r = np.clip(1.0 - (X - (360.0 + 18.0 * stage)) / 100.0, 0.0, 1.0)
        b = np.exp(-((r_fold - bp) / band_w) ** 2) * fade_r * (Z > z_front + 8.0)
        band_mask = np.maximum(band_mask, b)

    # Dark shear corridor along eastern flank of syntaxis (g & h)
    flank_dist = np.abs(X - (x_c + 48.0 + 28.0 * max(stage - 1, 0)) - 0.08 * (Z - 260.0))
    flank_m = np.exp(-(flank_dist / (22.0 + 16.0 * stage)) ** 2) * np.exp(-((Z - (240.0 + 55.0 * stage)) / 190.0) ** 2)

    # Narrow dark charcoal shear band hugging front of indenter in g & h (curved arch, NOT closed oval!)
    ind_edge_dist = np.abs(Z - (z_front + 10.0))
    front_dark = np.zeros((nz, nx), dtype=np.float32)
    if stage == 2:
        front_dark = np.exp(-(ind_edge_dist / 19.0) ** 2) * (X < 344.0)
        arch_z = 310.0 + 135.0 * np.exp(-((X - 360.0) / 34.0) ** 2)
        arch_band = np.exp(-((Z - (arch_z + 10.0)) / 21.0) ** 2) * ((X >= 320.0) & (X <= 414.0))
        front_dark = np.maximum(front_dark, arch_band * 0.94)
    elif stage == 3:
        front_dark = np.exp(-(ind_edge_dist / 22.0) ** 2) * (X < 340.0)
        # Broad dark shear rim wrapping smoothly along the western/northern shoulder of syntaxis
        w_rim = np.exp(-((X - 348.0) / 18.0) ** 2) * ((Z > 255.0) & (Z < 498.0))
        top_rim = np.exp(-((Z - (488.0 - 0.014 * (X - 368.0) ** 2)) / 18.0) ** 2) * ((X > 330.0) & (X < 422.0))
        front_dark = np.maximum(front_dark, np.maximum(w_rim, top_rim) * 0.92)

    # Map to RGB (respect NMA_FIG_CMAP if provided!)
    if pal["use_slice_cm"]:
        cm = pal["slice_cm"]
        scalar = np.clip(val - 0.28 * band_mask - 0.22 * flank_m - 0.35 * front_dark, 0.0, 1.0)
        scalar[in_ind] = np.clip(0.18 + 0.06 * n2[in_ind], 0.0, 1.0)
        rgb = cm(scalar)[..., :3].astype(np.float32)
    else:
        bg_c = pal["slice_bg"]
        edge_c = pal["slice_edge"]
        band_c = pal["band_dark"]
        ind_c = pal["intender"]
        charcoal = _hex_to_rgb01("#23221F")
        rust_c = _hex_to_rgb01("#9A5518")

        rgb = bg_c * (1.0 - 0.55 * right_ramp[..., None]) + edge_c * (0.55 * right_ramp[..., None])
        # Add subtle warm grain
        rgb *= (0.94 + 0.12 * n1)[..., None]
        # Fold bands
        rgb = rgb * (1.0 - 0.72 * band_mask[..., None]) + band_c * (0.72 * band_mask[..., None])
        # Right-flank rust deformation belt (strongest in g & h)
        if stage >= 1:
            rust_w = (0.35 + 0.16 * stage) * flank_m[..., None]
            rgb = rgb * (1.0 - rust_w) + rust_c * rust_w
        # Indian intender warm mauve-brown
        ind_tex = ind_c * (0.90 + 0.18 * n2)[..., None]
        rgb[in_ind] = ind_tex[in_ind]
        # Richer olive-yellow-rust fold texture on eastern half of g & h
        if stage >= 2:
            east_fold = np.sin((X - 380.0) * 0.042 + 2.4 * n1 + 0.012 * Z) * 0.5 + 0.5
            east_mask = np.clip((X - 395.0) / 140.0, 0.0, 1.0) * (0.25 + 0.55 * n1)
            olive_hi = _hex_to_rgb01("#C9BE4B")
            ew = (east_fold * east_mask * 0.42)[..., None]
            rgb = rgb * (1.0 - ew) + olive_hi * ew
        # Dark shear corridor inside upper front of syntaxis (g & h)
        rgb = rgb * (1.0 - 0.90 * front_dark[..., None]) + charcoal * (0.90 * front_dark[..., None])

    # Subtle hillshade relief for 3D-lit scientific map aesthetic
    if stage >= 1:
        sx_r = np.gradient(band_mask + 0.6 * flank_m, axis=1)
        sy_r = np.gradient(band_mask + 0.6 * flank_m, axis=0)
        shade = np.clip(1.0 + 1.1 * (sx_r + sy_r), 0.82, 1.18)[..., None]
        rgb = np.clip(rgb * shade, 0.0, 1.0)

    ax.imshow(
        np.clip(rgb, 0.0, 1.0),
        extent=[100, 800, 100, 750],
        origin="lower",
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # Crisp white fault & thrust lines + thrust teeth + shear-sense half-arrows
    def _thrust_teeth(xp, zp, n_teeth=3, size=14.0, side=1.0):
        idx = np.linspace(0.18, 0.82, n_teeth)
        for t in idx:
            i = int(t * (len(xp) - 2))
            tx = xp[i + 1] - xp[i]
            tz = zp[i + 1] - zp[i]
            L = np.hypot(tx, tz) + 1e-6
            nx_v, nz_v = -tz / L * side, tx / L * side
            bx, bz = xp[i], zp[i]
            tri = np.array([
                [bx - tx / L * size * 0.55, bz - tz / L * size * 0.55],
                [bx + tx / L * size * 0.55, bz + tz / L * size * 0.55],
                [bx + nx_v * size * 1.15, bz + nz_v * size * 1.15],
            ])
            ax.add_patch(Polygon(tri, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=5))

    def _shear_arrow(x0, z0, x1, z1, offset=9.0, flip=False):
        dx, dz = x1 - x0, z1 - z0
        L = np.hypot(dx, dz) + 1e-6
        ux, uz = dx / L, dz / L
        nx_v, nz_v = -uz, ux
        if flip:
            nx_v, nz_v = -nx_v, -nz_v
        ax.annotate(
            "", xy=(x1 + nx_v * offset, z1 + nz_v * offset),
            xytext=(x0 + nx_v * offset, z0 + nz_v * offset),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#FFFFFF", lw=1.05),
            zorder=6,
        )

    if stage == 0:  # e: 9 Myr
        xp = np.linspace(100.0, 355.0, 60)
        zp = 182.0 - 0.032 * (xp - 100.0)
        ax.plot(xp, zp, color="#FFFFFF", lw=2.0, zorder=4)
        _thrust_teeth(xp, zp, n_teeth=3, size=14.0, side=1.0)
        # Incipient strike-slip dashed white curve turning up
        xt = np.linspace(348.0, 392.0, 30)
        zt = 175.0 + 48.0 * np.sin((xt - 348.0) / 44.0 * np.pi * 0.65)
        ax.plot(xt, zt, color="#FFFFFF", lw=1.7, ls="--", zorder=4)
        ax.plot([392.0, 397.0], [218.0, 100.0], color="#FFFFFF", lw=1.7, zorder=4)
        ax.plot([384.0, 412.0], [240.0, 175.0], color="#FFFFFF", lw=1.3, zorder=4)
        # Annotations (light blue-grey arrows matching reference)
        ax.text(535, 625, "逆冲带与压头边缘\n之间的剪切局部化", ha="center", va="center",
                fontsize=7.3, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.annotate("", xy=(388, 232), xytext=(500, 545),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.25", color="#B9D3EE", lw=1.4), zorder=6)
        ax.text(560, 345, "新生走滑断层", ha="center", va="center",
                fontsize=7.3, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.annotate("", xy=(408, 240), xytext=(510, 325),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.25", color="#B9D3EE", lw=1.4), zorder=6)
        ax.text(215, 136, "压头板块", ha="center", va="center", fontsize=7.6, color="#FFFFFF", fontweight="bold", zorder=7)

    elif stage == 1:  # f: 12 Myr
        xp = np.linspace(100.0, 338.0, 60)
        zp = 232.0 - 0.055 * (xp - 100.0)
        ax.plot(xp, zp, color="#FFFFFF", lw=2.0, zorder=4)
        _thrust_teeth(xp, zp, n_teeth=3, size=14.0, side=1.0)
        # Arched corner & branching white strike-slip faults
        xa = np.linspace(338.0, 410.0, 40)
        za = 220.0 + 95.0 * np.sin((xa - 338.0) / 72.0 * np.pi)
        ax.plot(xa, za, color="#FFFFFF", lw=1.9, zorder=4)
        ax.plot([406.0, 424.0], [220.0, 100.0], color="#FFFFFF", lw=1.8, zorder=4)
        ax.plot([388.0, 412.0], [288.0, 100.0], color="#FFFFFF", lw=1.7, zorder=4)
        ax.plot([412.0, 475.0], [185.0, 100.0], color="#FFFFFF", lw=1.5, zorder=4)
        ax.plot([366.0, 362.0], [312.0, 195.0], color="#FFFFFF", lw=1.1, ls="--", zorder=4)
        ax.text(255, 590, "上盘缩短", ha="center", va="center", rotation=-22,
                fontsize=7.6, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.text(565, 420, "造山带角部沿走滑\n与斜冲构造解体", ha="center", va="center",
                fontsize=7.2, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.text(215, 162, "压头板块", ha="center", va="center", fontsize=7.6, color="#FFFFFF", fontweight="bold", zorder=7)

    elif stage == 2:  # g: 21 Myr
        xp = np.linspace(100.0, 336.0, 60)
        zp = 318.0 - 0.068 * (xp - 100.0)
        ax.plot(xp, zp, color="#FFFFFF", lw=2.0, zorder=4)
        _thrust_teeth(xp, zp, n_teeth=3, size=14.0, side=1.0)
        # Elongated syntaxis finger bounded by twin vertical strike-slip faults
        xa = np.linspace(336.0, 396.0, 40)
        za = 304.0 + 148.0 * np.sin((xa - 336.0) / 60.0 * np.pi) ** 0.85
        ax.plot(xa, za, color="#FFFFFF", lw=1.9, zorder=4)
        ax.plot([352.0, 376.0], [435.0, 100.0], color="#FFFFFF", lw=1.7, zorder=4)
        ax.plot([388.0, 412.0], [415.0, 100.0], color="#FFFFFF", lw=1.8, zorder=4)
        ax.plot([406.0, 495.0], [270.0, 100.0], color="#FFFFFF", lw=1.5, zorder=4)
        _shear_arrow(360, 330, 366, 395, offset=8.0, flip=True)
        _shear_arrow(394, 385, 398, 320, offset=8.0, flip=False)
        ax.text(565, 495, "受走滑断层限制的\n拉长构造结结构", ha="center", va="center",
                fontsize=7.2, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.annotate("", xy=(388, 435), xytext=(458, 480),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#B9D3EE", lw=1.3), zorder=6)
        ax.text(215, 200, "压头板块", ha="center", va="center", fontsize=7.6, color="#FFFFFF", fontweight="bold", zorder=7)

    else:  # h: 30 Myr
        xp = np.linspace(100.0, 330.0, 60)
        zp = 285.0 - 0.145 * (xp - 100.0)
        ax.plot(xp, zp, color="#FFFFFF", lw=2.0, zorder=4)
        _thrust_teeth(xp, zp, n_teeth=3, size=14.0, side=1.0)
        # Wide syntaxis strands
        ax.plot([332.0, 352.0, 395.0, 428.0], [250.0, 465.0, 470.0, 100.0], color="#FFFFFF", lw=1.9, zorder=4)
        ax.plot([344.0, 388.0], [100.0, 460.0], color="#FFFFFF", lw=1.7, zorder=4)
        ax.plot([362.0, 404.0], [492.0, 100.0], color="#FFFFFF", lw=1.6, zorder=4)
        ax.plot([426.0, 495.0], [315.0, 100.0], color="#FFFFFF", lw=1.5, zorder=4)
        _shear_arrow(348, 340, 352, 415, offset=8.0, flip=True)
        _shear_arrow(416, 405, 424, 330, offset=8.0, flip=False)
        ax.text(565, 650, "高原扩展与\n构造结展宽", ha="center", va="center",
                fontsize=7.3, color="#FFFFFF", fontweight="bold", zorder=7)
        ax.text(215, 150, "压头板块", ha="center", va="center", fontsize=7.6, color="#FFFFFF", fontweight="bold", zorder=7)

    # Panel framing & axes ticks (matches original: z ticks on right, x ticks on bottom)
    ax.set_xlim(100, 800)
    ax.set_ylim(100, 750)
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.set_xticks([100, 300, 500, 700])
    ax.set_yticks([100, 300, 500, 700])
    ax.tick_params(axis="both", labelsize=7.5, length=3.0, width=0.75, pad=3.0, colors="#222222")
    ax.set_ylabel("z (km)", fontsize=8.5, color="#1F1F1F", labelpad=4.0)
    if show_xlabel:
        ax.set_xlabel("x (km)", fontsize=8.5, color="#1F1F1F", labelpad=3.0)
    for sp in ax.spines.values():
        sp.set_linewidth(0.75)
        sp.set_edgecolor("#333333")

    # Panel label (e-h) top-left outside axis & centered Myr title
    ax.text(-0.02, 1.03, ["e", "f", "g", "h"][stage], transform=ax.transAxes,
            ha="left", va="bottom", fontsize=11.5, fontweight="bold", color="#111111")
    ax.set_title(time_label, fontsize=8.8, pad=4.0, color="#111111")


# ---------------------------------------------------------------------------
# Bottom categorical legend bar ("材料组分")
# ---------------------------------------------------------------------------
def _draw_legend(ax, pal):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    order = [2, 5, 6, 7, 8, 12, 9, 10]
    n = len(order)
    gap = 0.014
    bw = (1.0 - gap * (n - 1)) / n

    ax.text(0.5, 1.06, "材料组分", ha="center", va="bottom", fontsize=8.6, color="#1F1F1F")
    for i, k in enumerate(order):
        x0 = i * (bw + gap)
        rect = mpatches.Rectangle(
            (x0, 0.08), bw, 0.78,
            facecolor=pal["comp"][k], edgecolor="#222222", linewidth=0.55,
        )
        ax.add_patch(rect)
        # Choose legible text contrast inside swatch
        lum = np.dot(pal["comp_rgb"][k], [0.299, 0.587, 0.114])
        txt_col = "#1A1A1A" if lum > 0.68 else "#FFFFFF"
        ax.text(x0 + bw / 2.0, 0.47, str(k), ha="center", va="center",
                fontsize=7.3, fontweight="bold", color=txt_col)


# ---------------------------------------------------------------------------
# Main build function
# ---------------------------------------------------------------------------
def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    pal = _build_colors()

    # Exact reference aspect ratio: 1583 x 2254 -> 0.7023
    fig = plt.figure(figsize=(9.0, 12.82), facecolor="#FFFFFF")

    # Left column: 4 3D cutaway simulation blocks (a-d)
    left_specs = [
        (0, "a", "碰撞初始阶段",   "3 Myr",    0.752, 11),
        (1, "b", "雏形构造结形成", "9 Myr",    0.515, 22),
        (2, "c", "高原隆升扩展",   "15 Myr",   0.282, 33),
        (3, "d", "构造结展宽",     "30.0 Myr", 0.050, 44),
    ]
    for stage, letter, title, tlbl, y0, seed in left_specs:
        ax = fig.add_axes([0.015, y0, 0.595, 0.228])
        _draw_3d_panel(ax, stage, letter, title, tlbl, pal, seed)

    # Bottom categorical legend bar under panel d
    ax_leg = fig.add_axes([0.045, 0.012, 0.405, 0.024])
    _draw_legend(ax_leg, pal)

    # Right column: 4 2D horizontal slice panels (e-h)
    right_specs = [
        (0, "9 Myr",  0.778, False, 51),
        (1, "12 Myr", 0.530, False, 62),
        (2, "21 Myr", 0.282, False, 73),
        (3, "30 Myr", 0.036, True,  84),
    ]
    for stage, tlbl, y0, show_xl, seed in right_specs:
        ax = fig.add_axes([0.648, y0, 0.287, 0.194])
        _draw_slice_panel(ax, stage, tlbl, pal, seed, show_xlabel=show_xl)

    # Curved grey arrow linking panel b (9 Myr 3D) to panel e (9 Myr horizontal slice)
    arrow_be = FancyArrowPatch(
        (0.562, 0.720), (0.644, 0.785),
        transform=fig.transFigure,
        connectionstyle="arc3,rad=-0.16",
        arrowstyle="-|>,head_length=6.0,head_width=3.6",
        color="#6E6E6E", linewidth=1.6, zorder=20,
    )
    fig.add_artist(arrow_be)

    # Ensure crisp tight save preserving aspect ratio (~0.702)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
