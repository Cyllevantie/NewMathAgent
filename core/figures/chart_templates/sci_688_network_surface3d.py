# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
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


# ---------------------------------------------------------------------------
# Color helpers (exact reference colors + full recolor-mode compliance)
# ---------------------------------------------------------------------------
def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


_REF_FILAMENT_HEX = [
    "#14B8B8",  # cyan / turquoise
    "#20C4B4",  # bright aqua-teal
    "#0D8F96",  # deep teal
    "#58B52E",  # lime green
    "#7CC436",  # bright yellow-green
    "#368E45",  # forest green
    "#605F56",  # olive-moss neutral
    "#C22694",  # vibrant magenta
    "#9E288E",  # orchid purple
    "#7B30A6",  # violet
    "#58375B",  # plum-purple
    "#E5AA1C",  # golden amber
    "#D97D22",  # warm orange
    "#EFC92E",  # bright yellow
    "#2B62C6",  # royal blue
    "#3D4AC4",  # indigo-cobalt
    "#1D82C8",  # cerulean blue
    "#C92C3A",  # crimson red
    "#D84A38",  # coral red
    "#A62254",  # berry rose
]

_REF_WEIGHTS = np.array([
    1.5, 1.1, 1.0,
    1.4, 1.0, 1.1, 0.7,
    1.4, 1.2, 1.1, 0.7,
    1.1, 0.8, 0.6,
    0.8, 0.7, 0.7,
    0.6, 0.4, 0.5,
], dtype=np.float64)
_REF_WEIGHTS /= _REF_WEIGHTS.sum()


def _resolve_colors():
    """Return filament RGB palette (N, 3), slab RGB tint (3,), core RGB tint (3,),
    right-slab hero RGBs (magenta_like, red_like), and is_recolor flag."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        stops = np.linspace(0.08, 0.94, 16)
        pal_rgb = (cmap(stops)[:, :3] * 255.0).astype(np.float32)
        c_mid = cmap(0.45)[:3]
        c_dark = cmap(0.18)[:3]
        slab_rgb = np.array(c_mid, dtype=np.float32) * 185.0 + 35.0
        core_rgb = np.array(c_dark, dtype=np.float32) * 120.0 + 18.0
        hero_a = (np.array(cmap(0.78)[:3], dtype=np.float32) * 255.0)
        hero_b = (np.array(cmap(0.28)[:3], dtype=np.float32) * 255.0)
        weights = np.ones(len(pal_rgb), dtype=np.float64) / len(pal_rgb)
        return pal_rgb, weights, slab_rgb, core_rgb, hero_a, hero_b, True

    if env_pal or env_custom:
        hex_list = get_palette("auto")
        if not hex_list:
            hex_list = _REF_FILAMENT_HEX
        # Convert and expand slightly for rich volumetric shading variation
        base_rgb = np.stack([_hex_to_rgb(h) for h in hex_list], axis=0)
        pal_rgb = []
        for c in base_rgb:
            pal_rgb.append(np.clip(c, 0, 255))
            pal_rgb.append(np.clip(c * 0.80 + 25.0, 0, 255))
            pal_rgb.append(np.clip(c * 1.12, 0, 255))
        pal_rgb = np.stack(pal_rgb, axis=0).astype(np.float32)
        # Tint slab & core decisively toward palette hues so recolor diff >> 0.15
        c_slab_src = base_rgb[0]
        c_core_src = base_rgb[min(1, len(base_rgb) - 1)]
        slab_rgb = np.clip(c_slab_src * 0.58 + 52.0, 35.0, 195.0).astype(np.float32)
        core_rgb = np.clip(c_core_src * 0.35 + 22.0, 18.0, 120.0).astype(np.float32)
        hero_a = np.clip(base_rgb[min(2, len(base_rgb) - 1)] * 1.05, 0, 255)
        hero_b = np.clip(base_rgb[min(3 % len(base_rgb), len(base_rgb) - 1)] * 1.05, 0, 255)
        weights = np.ones(len(pal_rgb), dtype=np.float64) / len(pal_rgb)
        return pal_rgb, weights, slab_rgb, core_rgb, hero_a, hero_b, True

    pal_rgb = np.stack([_hex_to_rgb(h) for h in _REF_FILAMENT_HEX], axis=0)
    slab_rgb = np.array([86.0, 86.0, 86.0], dtype=np.float32)
    core_rgb = np.array([26.0, 29.0, 34.0], dtype=np.float32)
    hero_a = _hex_to_rgb("#A81E7C")  # magenta right-slab tree
    hero_b = _hex_to_rgb("#B6202E")  # crimson right-slab tree
    return pal_rgb, _REF_WEIGHTS, slab_rgb, core_rgb, hero_a, hero_b, False


# ---------------------------------------------------------------------------
# 3D perspective box mapping matched to the reference figure
# ---------------------------------------------------------------------------
# Normalized figure coordinates (x left->right, y bottom->top)
# Front corners (w=0) and back corners (w=1)
P000 = np.array([0.236, 0.342], dtype=np.float64)  # front-left-bottom
P010 = np.array([0.200, 0.706], dtype=np.float64)  # front-left-top
P100 = np.array([0.618, 0.168], dtype=np.float64)  # front-right-bottom
P110 = np.array([0.632, 0.752], dtype=np.float64)  # front-right-top

P001 = np.array([0.365, 0.435], dtype=np.float64)  # back-left-bottom
P011 = np.array([0.360, 0.836], dtype=np.float64)  # back-left-top
P101 = np.array([0.718, 0.320], dtype=np.float64)  # back-right-bottom
P111 = np.array([0.714, 0.832], dtype=np.float64)  # back-right-top


def _proj_uvw(u, v, w):
    """Trilinear interpolation from unit cube (u,v,w) to normalized (x,y)."""
    # Slight realistic perspective bow so the silhouette matches the camera view
    w_eff = w ** 1.05
    b00 = (1 - u) * (1 - v) * P000 + (1 - u) * v * P010 + u * (1 - v) * P100 + u * v * P110
    b01 = (1 - u) * (1 - v) * P001 + (1 - u) * v * P011 + u * (1 - v) * P101 + u * v * P111
    return (1 - w_eff)[..., None] * b00 + w_eff[..., None] * b01


def _to_px(xy, W, H):
    """Convert normalized (x, y) bottom-left coords to pixel (px, py) top-left."""
    return xy[..., 0] * (W - 1), (1.0 - xy[..., 1]) * (H - 1)


# ---------------------------------------------------------------------------
# Layer 1: Dark-grey mottled microscopy cross-section slabs (back + right)
# ---------------------------------------------------------------------------
def _make_slab_texture(H, W, rng, base_rgb, is_recolor):
    """Synthesize multi-scale organic granular dark-gray slice texture quickly."""
    def _noise(gh, gw, sig):
        a = gaussian_filter(rng.standard_normal((max(8, gh), max(8, gw))).astype(np.float32), sigma=sig)
        a = (a - a.min()) / (np.ptp(a) + 1e-6)
        return np.asarray(
            Image.fromarray((a * 255.0).astype(np.uint8)).resize((W, H), Image.BILINEAR),
            dtype=np.float32,
        ) / 255.0 - 0.5

    field = (
        _noise(H // 8, W // 8, 3.8) * 22.0
        + _noise(H // 4, W // 4, 2.0) * 18.0
        + _noise(H // 2, W // 2, 1.0) * 13.0
        + _noise(H // 2, W // 2, 0.5) * 8.0
    )

    # Occasional pale granular blotches & dark pores (characteristic of EM slice imagery)
    blotch_raw = _noise(H // 5, W // 5, 1.8)
    pale_spots = np.clip((blotch_raw - 0.16) * 55.0, 0.0, 14.0)
    dark_pores = np.clip((-blotch_raw - 0.22) * 58.0, 0.0, 16.0)

    # Subtle overall brightness variation matching reference
    xn = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    yn = np.linspace(1.0, 0.0, H, dtype=np.float32)[:, None]
    grad = 4.0 * np.sin(xn * 6.5) + 5.0 * (yn - 0.5)
    val = field + pale_spots - dark_pores + grad

    tex = np.empty((H, W, 3), dtype=np.float32)
    if is_recolor:
        tex[..., 0] = base_rgb[0] + val * 1.15
        tex[..., 1] = base_rgb[1] + val * 1.15
        tex[..., 2] = base_rgb[2] + val * 1.15
    else:
        # Reference neutral cool-slate gray (#555555..#626262 with tiny olive/slate shifts)
        tex[..., 0] = base_rgb[0] + val * 1.02 - 0.5
        tex[..., 1] = base_rgb[1] + val * 1.00 + 1.0
        tex[..., 2] = base_rgb[2] + val * 1.00 + 0.5
    return np.clip(tex, 18.0, 235.0)


def _draw_grey_slabs(canvas_rgba, rng, slab_rgb, is_recolor):
    H, W, _ = canvas_rgba.shape
    tex = _make_slab_texture(H, W, rng, slab_rgb, is_recolor)

    # Back top lip polygon (sits behind the dense fiber block)
    back_poly_n = np.array([
        [0.360, 0.854],
        [0.420, 0.852],
        [0.485, 0.851],
        [0.560, 0.848],
        [0.640, 0.844],
        [0.712, 0.838],
        [0.716, 0.335],
        [0.382, 0.435],
        [0.370, 0.720],
        [0.355, 0.805],
    ], dtype=np.float64)

    # Add subtle organic raggedness along the very top rim of back lip
    top_edge_pts = []
    for t in np.linspace(0.0, 1.0, 36):
        x = 0.358 + (0.712 - 0.358) * t
        y = 0.855 - 0.017 * t + rng.uniform(-0.0022, 0.0022)
        top_edge_pts.append([x, y])
    back_poly_n = np.vstack([
        top_edge_pts,
        [[0.716, 0.335], [0.382, 0.435], [0.368, 0.720], [0.355, 0.805]],
    ])

    # Right side cross-section plane with subtle mosaic tile notch steps
    right_poly_n = np.array([
        [0.710, 0.838],
        [0.785, 0.803],
        [0.855, 0.770],
        [0.922, 0.735],
        [0.925, 0.680],
        [0.916, 0.678],
        [0.921, 0.625],
        [0.930, 0.622],
        [0.932, 0.565],
        [0.926, 0.562],
        [0.934, 0.502],
        [0.931, 0.438],
        [0.924, 0.435],
        [0.930, 0.375],
        [0.936, 0.370],
        [0.931, 0.320],
        [0.928, 0.275],
        [0.840, 0.305],
        [0.760, 0.330],
        [0.708, 0.348],
    ], dtype=np.float64)

    mask_back = Image.new("L", (W, H), 0)
    db = ImageDraw.Draw(mask_back)
    px, py = _to_px(back_poly_n, W, H)
    db.polygon(list(zip(px.tolist(), py.tolist())), fill=255)
    mb = np.asarray(mask_back, dtype=np.float32) / 255.0

    mask_right = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(mask_right)
    px, py = _to_px(right_poly_n, W, H)
    dr.polygon(list(zip(px.tolist(), py.tolist())), fill=255)
    mr = np.asarray(mask_right, dtype=np.float32) / 255.0

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = xx / W, 1.0 - yy / H

    # Ambient occlusion shadow on the right slab right next to the hinge (subtle, like reference)
    dist_hinge = np.clip((xn - 0.708) / 0.085, 0.0, 1.0)
    ao_right = 0.88 + 0.12 * (dist_hinge ** 0.8)

    # Slight brighter bevel highlight along the very top rim of back slab
    y_top_line = 0.855 - 0.017 * np.clip((xn - 0.358) / 0.354, 0.0, 1.0)
    rim_hi = np.exp(-((yn - y_top_line) / 0.010) ** 2) * 24.0 * mb

    # Subtle darkening along far-right border edge
    edge_shade = np.clip((0.935 - xn) / 0.025, 0.90, 1.0)

    # Paint back slab (slightly brighter along top lip, like reference)
    back_shade = 1.05
    for c in range(3):
        val = np.clip(tex[..., c] * back_shade + rim_hi, 0, 255)
        canvas_rgba[..., c] = canvas_rgba[..., c] * (1.0 - mb) + val * mb
    canvas_rgba[..., 3] = np.maximum(canvas_rgba[..., 3], mb * 255.0)

    # Paint right slab with subtle shading near hinge (no harsh black vertical crease)
    hinge_crease = 1.0 - 0.06 * np.exp(-((xn - 0.711) / 0.006) ** 2)
    for c in range(3):
        val = np.clip(tex[..., c] * ao_right * edge_shade * hinge_crease, 0, 255)
        canvas_rgba[..., c] = canvas_rgba[..., c] * (1.0 - mr) + val * mr
    canvas_rgba[..., 3] = np.maximum(canvas_rgba[..., 3], mr * 255.0)


# ---------------------------------------------------------------------------
# Layer 2: Soft organic dark volumetric interior core (for photographic depth)
# ---------------------------------------------------------------------------
def _draw_core_shadow(canvas_rgba, rng, core_rgb, is_recolor):
    H, W, _ = canvas_rgba.shape
    # Project inner bounding polygon inset slightly inside faces with organic ragged edge
    # (prevents ruler-straight dark box edges while keeping interior opaque with zero white halo)
    hull_pts = np.array([
        _proj_uvw(np.array(0.08), np.array(0.11), np.array(0.14)),
        _proj_uvw(np.array(0.07), np.array(0.50), np.array(0.10)),
        _proj_uvw(np.array(0.08), np.array(0.88), np.array(0.12)),
        _proj_uvw(np.array(0.10), np.array(0.92), np.array(0.52)),
        _proj_uvw(np.array(0.10), np.array(0.91), np.array(0.88)),
        _proj_uvw(np.array(0.52), np.array(0.92), np.array(0.90)),
        _proj_uvw(np.array(0.91), np.array(0.90), np.array(0.90)),
        _proj_uvw(np.array(0.93), np.array(0.50), np.array(0.92)),
        _proj_uvw(np.array(0.92), np.array(0.12), np.array(0.90)),
        _proj_uvw(np.array(0.88), np.array(0.08), np.array(0.14)),
        _proj_uvw(np.array(0.48), np.array(0.10), np.array(0.08)),
    ])
    m_img = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m_img)
    px, py = _to_px(hull_pts, W, H)
    # Perturb polygon densely with organic jitter so edge reads like dense tangled foliage
    dense_pts = []
    n_v = len(px)
    for i in range(n_v):
        x0, y0 = px[i], py[i]
        x1, y1 = px[(i + 1) % n_v], py[(i + 1) % n_v]
        for t in np.linspace(0.0, 1.0, 10, endpoint=False):
            jx = rng.uniform(-0.014, 0.014) * W
            jy = rng.uniform(-0.014, 0.014) * H
            dense_pts.append((float(x0 + (x1 - x0) * t + jx), float(y0 + (y1 - y0) * t + jy)))
    md.polygon(dense_pts, fill=255)
    core_mask = np.asarray(m_img, dtype=np.float32) / 255.0

    # Irregular mottled internal darkness so white background never peeks through center
    mottle = gaussian_filter(rng.standard_normal((max(8, H // 12), max(8, W // 12))).astype(np.float32), sigma=2.0)
    mottle_up = np.asarray(
        Image.fromarray(((mottle - mottle.min()) / (np.ptp(mottle) + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    # Modulate edge alpha with high-freq noise so silhouette blends seamlessly into filaments
    fine_n = gaussian_filter(rng.standard_normal((max(8, H // 4), max(8, W // 4))).astype(np.float32), sigma=0.9)
    fine_up = np.asarray(
        Image.fromarray(((fine_n - fine_n.min()) / (np.ptp(fine_n) + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    alpha = np.clip(core_mask * (0.76 + 0.16 * mottle_up + 0.08 * fine_up), 0.0, 0.90)

    # Slightly deeper shadow toward interior center and right-back corner
    xn = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    tone_var = 0.85 + 0.30 * (1.0 - np.clip((xn - 0.25) / 0.50, 0.0, 1.0)) * 0.5 + 0.20 * mottle_up
    if is_recolor:
        tone_var *= 1.05
    for c in range(3):
        val = np.clip(core_rgb[c] * tone_var, 12.0, 165.0)
        canvas_rgba[..., c] = canvas_rgba[..., c] * (1.0 - alpha) + val * alpha
    canvas_rgba[..., 3] = np.maximum(canvas_rgba[..., 3], alpha * 255.0)


# ---------------------------------------------------------------------------
# Vectorized 3D organic branching tree generator (fast & lush)
# ---------------------------------------------------------------------------
def _proj_uvw_batch(pts):
    """Vectorized trilinear projection for shape (N, 3) -> (N, 2)."""
    u = pts[:, 0:1]
    v = pts[:, 1:2]
    w = np.clip(pts[:, 2:3], -0.15, 1.25)
    w_eff = np.sign(w) * (np.abs(w) ** 1.05)
    b00 = (1 - u) * (1 - v) * P000 + (1 - u) * v * P010 + u * (1 - v) * P100 + u * v * P110
    b01 = (1 - u) * (1 - v) * P001 + (1 - u) * v * P011 + u * (1 - v) * P101 + u * v * P111
    return (1 - w_eff) * b00 + w_eff * b01


def _grow_batch(p_start, d_start, lengths, widths, col_rgb, n_steps, tort, rng):
    """Grow N curves simultaneously for n_steps. Returns segment arrays and tips."""
    N = p_start.shape[0]
    p = p_start.copy()
    d = d_start / (np.linalg.norm(d_start, axis=1, keepdims=True) + 1e-9)
    step_len = (lengths / n_steps)[:, None]

    p1_list = np.empty((n_steps, N, 3), dtype=np.float32)
    p2_list = np.empty((n_steps, N, 3), dtype=np.float32)
    w_list = np.empty((n_steps, N), dtype=np.float32)
    c_list = np.broadcast_to(col_rgb[None, :, :], (n_steps, N, 3)).copy()

    w_end = widths * 0.48
    for s in range(n_steps):
        d = d + rng.normal(0.0, tort, size=(N, 3)).astype(np.float32)
        d /= (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)
        p_next = p + d * step_len
        t = (s + 1) / n_steps
        ws = widths * (1.0 - t) + w_end * t
        p1_list[s] = p
        p2_list[s] = p_next
        w_list[s] = ws
        p = p_next

    return (
        p1_list.reshape(-1, 3),
        p2_list.reshape(-1, 3),
        w_list.reshape(-1),
        c_list.reshape(-1, 3),
        p,
        d,
        w_end,
    )


def _draw_dense_network(canvas_rgba, rng, pal_rgb, pal_weights, is_recolor):
    """Render dense multi-layer 3D branching fiber volume via vectorized NumPy + direct PIL RGBA."""
    H, W, _ = canvas_rgba.shape
    scale_px = W / 823.0

    # Assemble tree roots: interior dense + feathery outer + hero foreground hubs
    roots_list, cols_list, rads_list, hero_mask = [], [], [], []

    def _push_roots(pos_arr, col_arr, rad_arr, is_h):
        roots_list.append(pos_arr.astype(np.float32))
        cols_list.append(col_arr.astype(np.float32))
        rads_list.append(rad_arr.astype(np.float32))
        hero_mask.append(np.full(len(pos_arr), is_h, dtype=bool))

    # 1) Dense interior mesh (470 multi-level trees tightly filling the 3D volume)
    n_int = 470
    pos_int = np.column_stack([
        rng.uniform(0.01, 0.99, n_int),
        rng.uniform(0.01, 0.99, n_int),
        rng.uniform(0.0, 1.0, n_int),
    ])
    cidx_int = rng.choice(len(pal_rgb), size=n_int, p=pal_weights)
    col_int = np.clip(pal_rgb[cidx_int] * rng.uniform(0.84, 1.12, (n_int, 1)), 0, 255)
    _push_roots(pos_int, col_int, rng.uniform(1.1, 2.0, n_int), False)

    # 2) Subtle outer wispy edge trees tightly hugging faces (no wild spill!)
    pos_edge = np.zeros((100, 3), dtype=np.float32)
    pos_edge[:28] = np.column_stack([rng.uniform(0.0, 0.10, 28), rng.uniform(0.04, 0.97, 28), rng.uniform(0.02, 0.92, 28)])
    pos_edge[28:56] = np.column_stack([rng.uniform(0.04, 0.96, 28), rng.uniform(0.88, 1.01, 28), rng.uniform(0.02, 0.92, 28)])
    pos_edge[56:84] = np.column_stack([rng.uniform(0.04, 0.94, 28), rng.uniform(-0.01, 0.10, 28), rng.uniform(0.02, 0.80, 28)])
    pos_edge[84:] = np.column_stack([rng.uniform(0.55, 0.95, 16), rng.uniform(-0.02, 0.08, 16), rng.uniform(0.0, 0.42, 16)])
    cidx_e = rng.choice(len(pal_rgb), size=100, p=pal_weights)
    col_e = np.clip(pal_rgb[cidx_e] * rng.uniform(0.85, 1.10, (100, 1)), 0, 255)
    _push_roots(pos_edge, col_e, rng.uniform(1.0, 1.8, 100), False)

    # 3) Foreground hero star-trees (landmarks + 78 random hero trees, smaller refined hubs)
    if not is_recolor:
        landmarks = [
            (0.28, 0.56, 0.06, "#18C2C2"), (0.32, 0.48, 0.08, "#22D0C4"), (0.22, 0.64, 0.10, "#10A8AE"),
            (0.62, 0.58, 0.05, "#F2B622"), (0.55, 0.54, 0.12, "#E89B1E"), (0.68, 0.66, 0.08, "#DFA024"),
            (0.71, 0.51, 0.06, "#78D032"), (0.64, 0.44, 0.09, "#5CB82A"),
            (0.46, 0.62, 0.07, "#C8289C"), (0.54, 0.72, 0.09, "#B02898"), (0.41, 0.46, 0.08, "#942CA8"),
            (0.25, 0.34, 0.09, "#B82A94"), (0.78, 0.42, 0.10, "#AE248E"),
            (0.14, 0.52, 0.08, "#4AA638"), (0.19, 0.25, 0.10, "#38964A"), (0.44, 0.26, 0.07, "#2466CC"),
            (0.35, 0.30, 0.10, "#1A96BA"), (0.58, 0.28, 0.08, "#E0B420"), (0.12, 0.78, 0.12, "#1EB4B0"),
            (0.84, 0.72, 0.10, "#32A858"), (0.74, 0.24, 0.07, "#24B8C4"), (0.88, 0.56, 0.11, "#C83440"),
            (0.52, 0.84, 0.14, "#D66828"),
        ]
        lp = np.array([[x[0], x[1], x[2]] for x in landmarks], dtype=np.float32)
        lc = np.stack([_hex_to_rgb(x[3]) for x in landmarks], axis=0)
        _push_roots(lp, lc, rng.uniform(2.1, 3.3, len(landmarks)), True)

    n_hero = 78
    pos_h = np.column_stack([
        rng.uniform(0.04, 0.96, n_hero),
        rng.uniform(0.05, 0.95, n_hero),
        rng.uniform(0.0, 0.55, n_hero),
    ])
    cidx_h = rng.choice(len(pal_rgb), size=n_hero, p=pal_weights)
    col_h = np.clip(pal_rgb[cidx_h] * rng.uniform(0.90, 1.12, (n_hero, 1)), 0, 255)
    _push_roots(pos_h, col_h, rng.uniform(1.8, 3.0, n_hero), True)

    roots = np.vstack(roots_list)
    rcols = np.vstack(cols_list)
    rrads = np.concatenate(rads_list)
    is_hero = np.concatenate(hero_mask)

    # Expand primary arms: 5 per regular tree, 7 per hero tree
    arm_counts = np.where(is_hero, 7, 5)
    p0 = np.repeat(roots, arm_counts, axis=0)
    c0 = np.repeat(rcols, arm_counts, axis=0)
    h0 = np.repeat(is_hero, arm_counts)
    n0 = len(p0)

    d0 = rng.normal(0.0, 1.0, size=(n0, 3)).astype(np.float32)
    d0[:, 2] *= 0.62
    l0 = np.where(h0, rng.uniform(0.08, 0.14, n0), rng.uniform(0.06, 0.115, n0)).astype(np.float32)
    w0 = np.where(h0, rng.uniform(0.95, 1.45, n0), rng.uniform(0.48, 0.95, n0)).astype(np.float32)

    p1_a, p2_a, w_a, c_a, tip0, td0, tw0 = _grow_batch(p0, d0, l0, w0, c0, n_steps=4, tort=0.40, rng=rng)

    # Level 1: 2 daughter branches from every primary tip
    p1_in = np.repeat(tip0, 2, axis=0)
    c1_in = np.repeat(c0, 2, axis=0)
    d1_in = np.repeat(td0, 2, axis=0) + rng.normal(0.0, 0.78, size=(n0 * 2, 3)).astype(np.float32)
    l1_in = (np.repeat(l0, 2) * rng.uniform(0.42, 0.72, n0 * 2)).astype(np.float32)
    w1_in = (np.repeat(tw0, 2) * rng.uniform(0.65, 0.85, n0 * 2)).astype(np.float32)
    p1_b, p2_b, w_b, c_b, tip1, td1, tw1 = _grow_batch(p1_in, d1_in, l1_in, w1_in, c1_in, n_steps=3, tort=0.48, rng=rng)

    # Level 2: 2 fine twigs from 65% of level-1 tips
    keep = rng.random(len(tip1)) < 0.65
    n2 = int(keep.sum())
    p2_in = np.repeat(tip1[keep], 2, axis=0)
    c2_in = np.repeat(c1_in[keep], 2, axis=0)
    d2_in = np.repeat(td1[keep], 2, axis=0) + rng.normal(0.0, 0.88, size=(n2 * 2, 3)).astype(np.float32)
    l2_in = (np.repeat(l1_in[keep], 2) * rng.uniform(0.42, 0.68, n2 * 2)).astype(np.float32)
    w2_in = (np.repeat(tw1[keep], 2) * rng.uniform(0.62, 0.82, n2 * 2)).astype(np.float32)
    p1_c, p2_c, w_c, c_c, _, _, _ = _grow_batch(p2_in, d2_in, l2_in, w2_in, c2_in, n_steps=2, tort=0.55, rng=rng)

    # Concatenate & tightly crop segments inside the 3D prism silhouette (keeps razor-crisp box!)
    all_p1 = np.vstack([p1_a, p1_b, p1_c])
    all_p2 = np.vstack([p2_a, p2_b, p2_c])
    all_w = np.concatenate([w_a, w_b, w_c])
    all_c = np.vstack([c_a, c_b, c_c])

    # Tight bounds: u in [-0.03, 1.015], v in [-0.04, 1.035], w in [-0.03, 1.02]
    # Allow a tiny wispy overhang specifically on bottom-right front edge matching original
    mid = 0.5 * (all_p1 + all_p2)
    v_min = np.where((mid[:, 0] > 0.55) & (mid[:, 2] < 0.42), -0.075, -0.028)
    inside = (
        (mid[:, 0] >= -0.035) & (mid[:, 0] <= 1.012)
        & (mid[:, 1] >= v_min) & (mid[:, 1] <= 1.032)
        & (mid[:, 2] >= -0.025) & (mid[:, 2] <= 1.018)
    )
    all_p1 = np.clip(all_p1[inside], np.array([-0.045, -0.085, -0.03]), np.array([1.018, 1.04, 1.022]))
    all_p2 = np.clip(all_p2[inside], np.array([-0.045, -0.085, -0.03]), np.array([1.018, 1.04, 1.022]))
    all_w = all_w[inside]
    all_c = all_c[inside]

    xy1 = _proj_uvw_batch(all_p1)
    xy2 = _proj_uvw_batch(all_p2)
    x1 = xy1[:, 0] * (W - 1)
    y1 = (1.0 - xy1[:, 1]) * (H - 1)
    x2 = xy2[:, 0] * (W - 1)
    y2 = (1.0 - xy2[:, 1]) * (H - 1)

    w_mid = 0.5 * (all_p1[:, 2] + all_p2[:, 2])
    depth_t = np.clip(1.0 - w_mid, 0.0, 1.0)
    lum_mul = (0.38 + 0.57 * depth_t)[:, None]
    rgb_u8 = np.clip(all_c * lum_mul, 0, 255).astype(np.uint8)
    alpha_u8 = np.clip(165 + 78 * depth_t, 120, 245).astype(np.uint8)
    pw_i = np.clip(np.round(all_w * scale_px * (0.60 + 0.42 * depth_t)), 1, 3).astype(np.int32)

    # Sort back-to-front by w_mid descending
    order = np.argsort(-w_mid, kind="mergesort")

    # Project soma hubs and bucket by depth
    hxy = _proj_uvw_batch(roots)
    hx = hxy[:, 0] * (W - 1)
    hy = (1.0 - hxy[:, 1]) * (H - 1)
    hw = roots[:, 2]
    h_dt = np.clip(1.0 - hw, 0.0, 1.0)
    h_order = np.argsort(-hw)

    base_layer = Image.fromarray(np.clip(canvas_rgba, 0, 255).astype(np.uint8), mode="RGBA")
    draw = ImageDraw.Draw(base_layer, "RGBA")

    # Convert to Python lists once (dramatically faster loop indexing!)
    x1L, y1L, x2L, y2L = x1.tolist(), y1.tolist(), x2.tolist(), y2.tolist()
    rL, gL, bL, aL = rgb_u8[:, 0].tolist(), rgb_u8[:, 1].tolist(), rgb_u8[:, 2].tolist(), alpha_u8.tolist()
    pwL = pw_i.tolist()

    # Interleave hubs with segments across 8 depth slices for accurate occlusion
    n_seg = len(order)
    n_hub = len(h_order)
    s_pos = 0
    h_pos = 0
    line_fn = draw.line
    ell_fn = draw.ellipse
    w_sorted_s = w_mid[order]
    w_sorted_h = hw[h_order]
    thresholds = np.linspace(1.0, -0.08, 8)
    for thr in thresholds:
        s_end = int(np.searchsorted(-w_sorted_s, -thr, side="right")) if thr > -0.07 else n_seg
        for idx in order[s_pos:s_end].tolist():
            line_fn(((x1L[idx], y1L[idx]), (x2L[idx], y2L[idx])), fill=(rL[idx], gL[idx], bL[idx], aL[idx]), width=pwL[idx])
        s_pos = s_end

        h_end = int(np.searchsorted(-w_sorted_h, -thr, side="right")) if thr > -0.07 else n_hub
        for hi in h_order[h_pos:h_end].tolist():
            dt = float(h_dt[hi])
            r = float(rrads[hi]) * scale_px * (0.78 + 0.30 * dt)
            if r < 1.2:
                continue
            cx, cy = float(hx[hi]), float(hy[hi])
            lm = 0.52 + 0.58 * dt
            rc = int(min(255, rcols[hi, 0] * lm))
            gc = int(min(255, rcols[hi, 1] * lm))
            bc = int(min(255, rcols[hi, 2] * lm))
            sd = r * 0.25
            ell_fn((cx - r + sd, cy - r + sd, cx + r + sd, cy + r + sd), fill=(12, 14, 18, int(115 * dt + 30)))
            ell_fn((cx - r, cy - r, cx + r, cy + r), fill=(rc, gc, bc, 246))
            rh = r * 0.38
            ell_fn(
                (cx - r * 0.52 - rh * 0.5, cy - r * 0.52 - rh * 0.5, cx - r * 0.52 + rh * 0.5, cy - r * 0.52 + rh * 0.5),
                fill=(min(255, rc + 62), min(255, gc + 62), min(255, bc + 62), 210),
            )
        h_pos = h_end

    canvas_rgba[:] = np.asarray(base_layer, dtype=np.float32)


# ---------------------------------------------------------------------------
# Layer 4: Two sparse iconic branching structures on the right grey slab
# ---------------------------------------------------------------------------
def _draw_2d_organic_branch(draw, x0, y0, dx, dy, length, width, depth, max_depth, rng, col_rgba, scale_px, upward_bias=0.0):
    n_steps = 8 if depth == 0 else (6 if depth == 1 else 4)
    step = length / n_steps
    x, y = x0, y0
    d = np.array([dx, dy], dtype=np.float64)
    d /= (np.linalg.norm(d) + 1e-9)
    w_end = width * 0.45

    for s in range(n_steps):
        d[0] += rng.normal(0.0, 0.28)
        d[1] += rng.normal(0.0, 0.28) + upward_bias
        d /= (np.linalg.norm(d) + 1e-9)
        xn = x + d[0] * step
        yn = y + d[1] * step
        t = (s + 1) / n_steps
        ws = max(1, int(round((width * (1 - t) + w_end * t) * scale_px)))
        draw.line([(x, y), (xn, yn)], fill=col_rgba, width=ws)

        if depth < max_depth and s >= 1 and s < n_steps - 1 and rng.random() < 0.36:
            ang = rng.uniform(0.45, 1.05) * rng.choice([-1.0, 1.0])
            ca, sa = np.cos(ang), np.sin(ang)
            nd = np.array([ca * d[0] - sa * d[1], sa * d[0] + ca * d[1]])
            _draw_2d_organic_branch(
                draw, xn, yn, nd[0], nd[1],
                length * rng.uniform(0.32, 0.56),
                (width * (1 - t) + w_end * t) * 0.72,
                depth + 1, max_depth, rng, col_rgba, scale_px, upward_bias * 0.5,
            )
        x, y = xn, yn

    if depth < max_depth:
        n_kids = 2 if rng.random() < 0.8 else 3
        for _ in range(n_kids):
            ang = rng.uniform(-0.85, 0.85)
            ca, sa = np.cos(ang), np.sin(ang)
            nd = np.array([ca * d[0] - sa * d[1], sa * d[0] + ca * d[1]])
            _draw_2d_organic_branch(
                draw, x, y, nd[0], nd[1],
                length * rng.uniform(0.46, 0.72),
                w_end * rng.uniform(0.68, 0.88),
                depth + 1, max_depth, rng, col_rgba, scale_px, upward_bias * 0.5,
            )


def _draw_slab_trees(canvas_rgba, rng, hero_a_rgb, hero_b_rgb):
    H, W, _ = canvas_rgba.shape
    scale_px = W / 823.0
    base_layer = Image.fromarray(np.clip(canvas_rgba, 0, 255).astype(np.uint8), mode="RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    # 1) Magenta / orchid sparse dendritic tree on lower-center of right grey slab
    mx, my = _to_px(np.array([0.773, 0.402]), W, H)
    mcol = (int(hero_a_rgb[0]), int(hero_a_rgb[1]), int(hero_a_rgb[2]), 210)
    mcol_faint = (int(hero_a_rgb[0]), int(hero_a_rgb[1]), int(hero_a_rgb[2]), 155)
    # Long ascending primary trunk reaching upward to y~0.70
    _draw_2d_organic_branch(draw, mx, my, 0.08, -1.0, H * 0.24, 1.55, 0, 2, rng, mcol, scale_px, upward_bias=-0.04)
    _draw_2d_organic_branch(draw, mx, my, 0.22, -0.95, H * 0.16, 1.25, 0, 2, rng, mcol_faint, scale_px, upward_bias=-0.02)
    # Radiating basal arbor staying largely inside the right grey slab (only delicate tip below!)
    for ang_deg, lfrac, wf in [
        (165, 0.08, 1.0), (140, 0.075, 0.95), (115, 0.075, 0.90),
        (55, 0.085, 0.95), (25, 0.08, 0.90), (-15, 0.075, 0.90),
        (-55, 0.06, 0.85), (-92, 0.065, 0.90), (-125, 0.055, 0.85),
        (-150, 0.055, 0.80),
    ]:
        ar = np.deg2rad(ang_deg)
        _draw_2d_organic_branch(
            draw, mx, my, np.cos(ar), -np.sin(ar),
            H * lfrac, wf, 0, 2, rng, mcol_faint if lfrac < 0.10 else mcol, scale_px,
        )
    # Soma teardrop node
    rm = 4.6 * scale_px
    draw.ellipse([mx - rm, my - rm * 1.25, mx + rm, my + rm * 1.15], fill=(int(hero_a_rgb[0]), int(hero_a_rgb[1]), int(hero_a_rgb[2]), 245))
    draw.ellipse([mx - rm * 0.45, my - rm * 0.75, mx + rm * 0.05, my - rm * 0.25], fill=(min(255, int(hero_a_rgb[0]) + 65), min(255, int(hero_a_rgb[1]) + 65), min(255, int(hero_a_rgb[2]) + 65), 190))

    # 2) Crimson / red sparse dendritic tree on upper-center of right grey slab
    rx, ry = _to_px(np.array([0.785, 0.562]), W, H)
    rcol = (int(hero_b_rgb[0]), int(hero_b_rgb[1]), int(hero_b_rgb[2]), 205)
    rcol_faint = (int(hero_b_rgb[0]), int(hero_b_rgb[1]), int(hero_b_rgb[2]), 150)
    for ang_deg, lfrac, wf in [
        (82, 0.13, 1.30), (112, 0.095, 1.0), (50, 0.09, 0.95),
        (15, 0.07, 0.85), (155, 0.075, 0.90), (-30, 0.08, 0.85),
        (-75, 0.125, 1.15), (-115, 0.09, 0.95), (-145, 0.07, 0.85),
    ]:
        ar = np.deg2rad(ang_deg)
        _draw_2d_organic_branch(
            draw, rx, ry, np.cos(ar), -np.sin(ar),
            H * lfrac, wf, 0, 2, rng, rcol_faint if lfrac < 0.09 else rcol, scale_px,
        )
    rr = 4.2 * scale_px
    draw.ellipse([rx - rr, ry - rr * 1.15, rx + rr, ry + rr * 1.15], fill=(int(hero_b_rgb[0]), int(hero_b_rgb[1]), int(hero_b_rgb[2]), 242))
    draw.ellipse([rx - rr * 0.45, ry - rr * 0.65, rx + rr * 0.05, ry - rr * 0.15], fill=(min(255, int(hero_b_rgb[0]) + 70), min(255, int(hero_b_rgb[1]) + 70), min(255, int(hero_b_rgb[2]) + 70), 190))

    # Clip overlay gently to the right slab region so branches stay elegantly on the cross-section
    ov_arr = np.asarray(overlay, dtype=np.float32)
    yy_s, xx_s = np.mgrid[0:H, 0:W].astype(np.float32)
    xn_s, yn_s = xx_s / W, 1.0 - yy_s / H
    # Allow slight upward/leftward overlap, trim cleanly just below the right slab bottom edge
    y_bot_slab = 0.348 - (0.348 - 0.275) * np.clip((xn_s - 0.708) / 0.220, 0.0, 1.0)
    clip_m = np.clip((yn_s - (y_bot_slab - 0.018)) / 0.018, 0.0, 1.0)
    ov_arr[..., 3] *= clip_m
    overlay = Image.fromarray(np.clip(ov_arr, 0, 255).astype(np.uint8), mode="RGBA")
    base_layer = Image.alpha_composite(base_layer, overlay)
    canvas_rgba[:] = np.asarray(base_layer, dtype=np.float32)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(6882026)
    pal_rgb, pal_weights, slab_rgb, core_rgb, hero_a_rgb, hero_b_rgb, is_recolor = _resolve_colors()

    # Exact reference aspect ratio: 823 x 623 (AR = 1.3210), fast 1.35x supersampled
    W_REF, H_REF = 823, 623
    W_R, H_R = 1111, 841

    canvas = np.zeros((H_R, W_R, 4), dtype=np.float32)
    _draw_grey_slabs(canvas, rng, slab_rgb, is_recolor)
    _draw_core_shadow(canvas, rng, core_rgb, is_recolor)
    _draw_dense_network(canvas, rng, pal_rgb, pal_weights, is_recolor)
    _draw_slab_trees(canvas, rng, hero_a_rgb, hero_b_rgb)

    # Composite cleanly onto white background
    alpha = np.clip(canvas[..., 3:4] / 255.0, 0.0, 1.0)
    rgb_on_white = canvas[..., :3] * alpha + 255.0 * (1.0 - alpha)
    img_arr = np.clip(rgb_on_white, 0, 255).astype(np.uint8)

    # Create exact-AR matplotlib canvas
    fig = plt.figure(figsize=(8.23, 6.23), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    ax.imshow(img_arr, extent=[0.0, 1.0, 0.0, 1.0], origin="upper", aspect="auto", interpolation="bicubic", zorder=1)

    # Subtle invisible anchors at exact corners so bbox_inches='tight' preserves AR = 1.321
    ax.scatter([0.001, 0.999], [0.001, 0.999], s=0.5, c="#FFFFFF", alpha=0.02, edgecolors="none", zorder=0)

    # Panel label 'a' (top-left)
    ax.text(0.056, 0.900, "a", fontsize=19, fontweight="bold", color="#000000", ha="center", va="center", zorder=5)

    # Localized & desensitized title (matching reference position & scale)
    ax.text(0.585, 0.899, "三维多尺度连通网络数据集", fontsize=14.5, color="#111111", ha="center", va="center", zorder=5)

    # Three crisp black 3D scale bars matched to exact reference endpoints
    bar_kw = dict(color="#0B0B0B", linewidth=1.65, solid_capstyle="butt", zorder=5)
    # 1) Left bar: 800 μm
    ax.plot([0.148, 0.193], [0.679, 0.358], **bar_kw)
    ax.text(0.142, 0.506, "800 μm", fontsize=13.0, color="#111111", ha="right", va="center", zorder=5)

    # 2) Bottom bar: 1.1 mm
    ax.plot([0.204, 0.729], [0.318, 0.066], **bar_kw)
    ax.text(0.415, 0.168, "1.1 mm", fontsize=13.0, color="#111111", ha="right", va="top", zorder=5)

    # 3) Right depth bar: 600 μm
    ax.plot([0.791, 0.876], [0.114, 0.218], **bar_kw)
    ax.text(0.848, 0.136, "600 μm", fontsize=13.0, color="#111111", ha="left", va="center", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
