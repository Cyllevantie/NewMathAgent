import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return colormap, recolor flag, and discrete accent colors."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolored = bool(env_cmap or env_pal or env_custom)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        cmap = LinearSegmentedColormap.from_list("nma_pal_cmap", pal[:min(len(pal), 7)], N=256)
    else:
        # Exact reference pastel gray -> cool sage -> olive-khaki -> peach -> rose-lavender colormap
        stops = [
            (0.00, "#F6F7F7"),
            (0.11, "#D2D7D8"),
            (0.24, "#C1C9C8"),
            (0.38, "#B7BCAC"),
            (0.50, "#BDB08F"),
            (0.62, "#D2B68F"),
            (0.74, "#E6B49B"),
            (0.86, "#EBB1B7"),
            (1.00, "#E1B6DA"),
        ]
        cmap = LinearSegmentedColormap.from_list("moho_ref", stops, N=256)

    if recolored:
        c_ridge_dark = np.array(cmap(0.12)[:3]) * 0.42
        c_ridge_mid = np.array(cmap(0.38)[:3]) * 0.62
        c_ridge_light = np.array(cmap(0.58)[:3]) * 0.78
        c_accent_pink = np.array(cmap(0.85)[:3]) * 0.85
        c_block = 0.75 * np.array(cmap(0.18)[:3]) + 0.25 * np.array([0.82, 0.84, 0.85])
    else:
        c_ridge_dark = np.array([0x3E, 0x34, 0x18]) / 255.0
        c_ridge_mid = np.array([0x5D, 0x52, 0x2F]) / 255.0
        c_ridge_light = np.array([0x8C, 0x80, 0x61]) / 255.0
        c_accent_pink = np.array([0xB9, 0x68, 0x6E]) / 255.0
        c_block = np.array([0xD4, 0xD8, 0xD7]) / 255.0

    return cmap, recolored, {
        "ridge_dark": c_ridge_dark,
        "ridge_mid": c_ridge_mid,
        "ridge_light": c_ridge_light,
        "accent": c_accent_pink,
        "block": c_block,
    }


def _make_camera(panel_center_x=0.50, panel_center_y=0.595):
    """True pinhole perspective camera matching reference 3D box orientation."""
    # World coords: (x in [0,1000], z in [0,1000], y_up = -depth in [-170, 20])
    target = np.array([500.0, 495.0, -58.0])
    cam_pos = np.array([2520.0, -1100.0, 910.0])

    forward = target - cam_pos
    forward /= np.linalg.norm(forward)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)

    # Focal scaling mapped into axes coordinates [0, 1] x [0, 1] — matched 1:1 to reference box span
    focal = 2.42

    def project(pts):
        """pts: (..., 3) -> (xy (..., 2), depth (...,))"""
        rel = pts - cam_pos
        xc = np.tensordot(rel, right, axes=([-1], [0]))
        yc = np.tensordot(rel, up, axes=([-1], [0]))
        zc = np.tensordot(rel, forward, axes=([-1], [0]))
        zc_safe = np.maximum(zc, 10.0)
        sx = panel_center_x + focal * (xc / zc_safe) * 0.62
        sy = panel_center_y + focal * (yc / zc_safe) * 0.96
        return np.stack([sx, sy], axis=-1), zc

    return project, cam_pos, forward, right, up


def _trench_z_curve(x, stage=0):
    """Curved orogenic/subduction suture centerline z(x) in [0, 1000]."""
    # Matches reference orientation:
    #   Back-right tip near (x=460, z=910) -> closer to R than B
    #   Sweeps smoothly down-left toward syntaxis elbow around (x=725, z=275)
    #   Front diving edge exits at (x=1000, z=245..265), well LEFT of z=500!
    shift = 0.0 if stage == 0 else 18.0
    w = 1.0 / (1.0 + np.exp(-(x - 715.0) / 48.0))
    # Upper-right diagonal sweeping from (x=460, z=910) down-left to (x=715, z=290)
    z_diag = 290.0 + (715.0 - x) * 2.18
    # Front plunging elbow curving gently left-to-front (staying well left of z=500!)
    z_front = 252.0 + 48.0 * np.exp(-((x - 715.0) / 110.0) ** 2) - 18.0 * np.clip((x - 780.0) / 220.0, 0.0, 1.0) + shift * 0.6
    z_smooth = (1.0 - w) * z_diag + w * z_front
    z_smooth += 7.0 * np.sin((x - 460.0) / 55.0)
    return np.clip(z_smooth, 175.0, 965.0)


def _shade_colors(base_rgb, normals, cam_pos, centers, shininess=18.0, spec_strength=0.14, ambient=0.58):
    """Smooth ParaView-style two-light Lambert + soft Blinn-Phong shading."""
    light1 = np.array([0.48, -0.35, 0.80])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([-0.55, 0.45, 0.70])
    light2 /= np.linalg.norm(light2)

    view = cam_pos - centers
    view_norm = np.linalg.norm(view, axis=-1, keepdims=True)
    view = view / np.maximum(view_norm, 1e-6)

    # Flip normals to face camera for clean double-sided shading
    ndv = np.sum(normals * view, axis=-1, keepdims=True)
    n = np.where(ndv < 0.0, -normals, normals)

    diff1 = np.clip(np.sum(n * light1, axis=-1, keepdims=True), 0.0, 1.0)
    diff2 = np.clip(np.sum(n * light2, axis=-1, keepdims=True), 0.0, 1.0)

    hvec = light1 + view
    hvec /= np.maximum(np.linalg.norm(hvec, axis=-1, keepdims=True), 1e-6)
    spec = np.clip(np.sum(n * hvec, axis=-1, keepdims=True), 0.0, 1.0) ** shininess

    intensity = ambient + 0.36 * diff1 + 0.14 * diff2
    rgb = base_rgb * intensity + spec_strength * spec
    return np.clip(rgb, 0.0, 1.0)


def _grid_to_quads(X, Z, Y, values, cmap, norm, cam_pos, project,
                   alpha=1.0, ambient=0.60, spec=0.12, tint_rgb=None, tint_mix=0.0):
    """Convert structured (nu, nv) surface grid into depth-sortable quads."""
    pts = np.stack([X, Z, Y], axis=-1)
    # Quad corners
    p00 = pts[:-1, :-1]
    p10 = pts[1:, :-1]
    p11 = pts[1:, 1:]
    p01 = pts[:-1, 1:]

    quads_3d = np.stack([p00, p10, p11, p01], axis=2)  # (nu-1, nv-1, 4, 3)
    centers = quads_3d.mean(axis=2)

    # Surface normals
    e1 = p10 - p00
    e2 = p01 - p00
    nrm = np.cross(e1, e2)
    nrm_len = np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = nrm / np.maximum(nrm_len, 1e-6)

    v_quad = 0.25 * (values[:-1, :-1] + values[1:, :-1] + values[1:, 1:] + values[:-1, 1:])
    rgba = cmap(norm(v_quad))
    base_rgb = rgba[..., :3]
    if tint_rgb is not None and tint_mix > 0.0:
        base_rgb = (1.0 - tint_mix) * base_rgb + tint_mix * tint_rgb

    rgb = _shade_colors(base_rgb, nrm, cam_pos, centers, spec_strength=spec, ambient=ambient)
    xy, depth = project(quads_3d)
    z_order = depth.mean(axis=2)

    n_q = xy.shape[0] * xy.shape[1]
    verts_2d = xy.reshape(n_q, 4, 2)
    colors = np.concatenate([rgb.reshape(n_q, 3), np.full((n_q, 1), alpha)], axis=1)
    depths = z_order.reshape(n_q)
    return verts_2d, colors, depths


def _render_panel(ax, stage, cmap, recolored, colors_dict, title_text, label_char, callout_lines):
    """Render one complete 3D subduction evolution panel."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    project, cam_pos, _, _, _ = _make_camera(panel_center_x=0.495, panel_center_y=0.610)
    norm = Normalize(vmin=18.0, vmax=146.0)

    # Box dimensions
    X0, X1 = 0.0, 1000.0
    Z0, Z1 = 0.0, 1000.0
    Y_TOP, Y_BOT = 0.0, -148.0

    # --- 1. Back/hidden bounding box edges ---
    corners = np.array([
        [X0, Z0, Y_TOP],  # 0: L top
        [X1, Z0, Y_TOP],  # 1: F top
        [X1, Z1, Y_TOP],  # 2: R top
        [X0, Z1, Y_TOP],  # 3: B top
        [X0, Z0, Y_BOT],  # 4: L bot
        [X1, Z0, Y_BOT],  # 5: F bot
        [X1, Z1, Y_BOT],  # 6: R bot
        [X0, Z1, Y_BOT],  # 7: B bot
    ])
    c_xy, _ = project(corners)

    back_edges = [(0, 3), (3, 2), (3, 7), (4, 7), (7, 6)]
    for i, j in back_edges:
        ax.plot([c_xy[i, 0], c_xy[j, 0]], [c_xy[i, 1], c_xy[j, 1]],
                color="#C2C7C7", lw=0.45, linestyle="-", zorder=1)

    # --- 2. Overriding translucent lithospheric block (single seamless quads -> zero mesh seams!) ---
    z_end_front = float(_trench_z_curve(965.0, stage=stage)) - 14.0
    lwall_3d = np.array([[[0.0, 0.0, -32.0], [965.0, 0.0, -32.0],
                          [965.0, 0.0, -108.0], [0.0, 0.0, -108.0]]])
    v_lwall, lw_d = project(lwall_3d)
    c_lwall = np.array([[colors_dict["block"][0] * 0.94, colors_dict["block"][1] * 0.95, colors_dict["block"][2] * 0.95, 0.62]])
    d_lwall = np.array([lw_d.mean()])

    fwall_3d = np.array([[[965.0, 0.0, -32.0], [965.0, z_end_front, -32.0],
                          [965.0, z_end_front, -108.0], [965.0, 0.0, -108.0]]])
    v_fwall, fw_d = project(fwall_3d)
    c_fwall = np.array([[colors_dict["block"][0] * 0.88, colors_dict["block"][1] * 0.89, colors_dict["block"][2] * 0.90, 0.56]])
    d_fwall = np.array([fw_d.mean()])

    bbot_3d = np.array([[[0.0, 0.0, -108.0], [965.0, 0.0, -108.0],
                         [965.0, z_end_front, -108.0], [0.0, float(_trench_z_curve(0.0, stage=stage)), -108.0]]])
    v_bbot, bb_d = project(bbot_3d)
    c_bbot = np.array([[colors_dict["block"][0] * 0.96, colors_dict["block"][1] * 0.96, colors_dict["block"][2] * 0.97, 0.25]])
    d_bbot = np.array([bb_d.mean()])

    # If recolored, tint the translucent overriding block subtly with the active cmap
    if recolored:
        for carr in (c_lwall, c_fwall, c_bbot):
            carr[:, :3] = 0.70 * np.array(cmap(0.18)[:3]) + 0.30 * carr[:, :3]

    # --- 3. Main Moho Interface Sheet + Deep Plunging Front-Left Slab ---
    nx, nz = 92, 92
    xs = np.linspace(0.0, 1000.0, nx)
    zs = np.linspace(0.0, 1000.0, nz)
    X, Z = np.meshgrid(xs, zs, indexing="ij")

    z_tr = _trench_z_curve(X, stage=stage)
    dist = Z - z_tr  # > 0 on subducting/right side, < 0 on overriding/left side

    # Gentle background Moho depth ~ 34 km
    D = np.full_like(X, 34.0)

    # Broad flattening/arching of the right/front slab (especially pronounced between x=550..1000, z=250..850)
    front_weight = np.clip((X - 380.0) / 620.0, 0.0, 1.0) ** 1.45
    lat_env = np.exp(-((Z - 470.0) / 420.0) ** 2)
    if stage == 0:
        arch_depth = 46.0 * front_weight * lat_env
        edge_drop = 20.0 * np.clip((X - 660.0) / 340.0, 0.0, 1.0) ** 1.75 * np.clip(1.0 - (Z - 490.0) / 560.0, 0.0, 1.0)
    else:
        arch_depth = 52.0 * front_weight * np.exp(-((Z - 460.0) / 435.0) ** 2)
        edge_drop = 26.0 * np.clip((X - 635.0) / 365.0, 0.0, 1.0) ** 1.60 * np.clip(1.0 - (Z - 500.0) / 550.0, 0.0, 1.0)

    # Right/subducting side ramp
    right_mask = 1.0 / (1.0 + np.exp(-(dist + 6.0) / 14.0))
    D = D + right_mask * (arch_depth + edge_drop)

    # Smooth plunging elbow & keel hugging the front-left trench corner (stays left of z=460)
    keel_x = np.clip((X - 620.0) / 380.0, 0.0, 1.0) ** 1.25
    keel_z = np.exp(-((dist - 18.0) / 135.0) ** 2)
    keel_extra = (82.0 if stage == 0 else 96.0) * keel_x * keel_z
    D = D + right_mask * keel_extra

    # Broad warm olive depression immediately along the back-middle trench (x=440..730)
    mid_trench = np.exp(-((dist - 22.0) / 86.0) ** 2) * np.exp(-((X - 620.0) / 240.0) ** 2)
    D = D + right_mask * 32.0 * mid_trench

    # Subtle tectonic ridge/fold undulation along the plunging zone
    D += right_mask * 2.0 * np.sin(X / 28.0 + Z / 42.0) * keel_x * keel_z

    # Very subtle back-left shallow plateau (rigid indenter block in upper-left)
    plate_mask = (
        (X >= 75.0) & (X <= 430.0) & (Z >= 135.0) & (Z <= 475.0)
    ).astype(float)
    D = D - 2.0 * plate_mask

    # Map depth to vertical world coordinate (top surface near y = -32, plunging to -168+)
    Y_surf = -D * 0.96

    v_surf, c_surf, d_surf = _grid_to_quads(
        X, Z, Y_surf, D, cmap, norm, cam_pos, project,
        alpha=0.92, ambient=0.63, spec=0.14
    )

    # --- 4. Solid Curved Diving Slab Apron (ONE continuous smooth ParaView-style waterfall ribbon, ZERO cross-planes!) ---
    # Sweeps seamlessly from the elbow (x=680) forward-downward to the front bottom keel (x=1000..1030)
    # Left wall = dark olive-brown outer rim, top/front face = smooth khaki-brown -> warm salmon -> rose-pink keel
    ns_u, ns_v = 56, 30
    s_u = np.linspace(0.0, 1.0, ns_u)  # lateral across slab width: 0 = trench outer edge, 1 = right inner edge
    s_v = np.linspace(0.0, 1.0, ns_v)  # along plunge: 0 = elbow hinge (shallow), 1 = deepest front bottom keel
    SU, SV = np.meshgrid(s_u, s_v, indexing="ij")

    # Smooth progress along X from elbow (685) down past front box edge (1015 / 1045)
    x_end = 1005.0 if stage == 0 else 1042.0
    x_lip = 685.0 + (x_end - 685.0) * (SV ** 0.92) + 22.0 * np.sin(SU * np.pi) * SV

    # Lateral span: follows trench curve cleanly on left (SU=0), widens gently to ~235 km on right (SU=1)
    # In stage 1 (30 Myr), slab front is slightly straighter and wider
    z_tr_lip = _trench_z_curve(np.minimum(x_lip, 1000.0), stage=stage)
    w_slab = 155.0 + (85.0 if stage == 0 else 105.0) * (SV ** 0.72)
    z_lip = z_tr_lip - 6.0 + SU * w_slab

    # Smooth curved depth profile:
    #   Along plunge (SV): drops from shallow olive hinge (~42 km) to deep rose-pink keel (~146 / 160 km)
    #   Across width (SU): deepest along left-center spine, gently rising into the broad curved right sheet
    spine_curve = 1.0 - 0.52 * (SU ** 1.55)
    d_base = 38.0 + (108.0 if stage == 0 else 122.0) * (SV ** 0.88) * spine_curve
    # Subtle rounded side curl at very left edge (SU -> 0) and gentle ridge banding
    d_curl = 18.0 * np.exp(-(SU / 0.14) ** 2) * SV
    d_bands = 3.2 * np.sin(SV * 18.0 + SU * 2.5) * np.sin(SV * np.pi) * (1.0 - 0.4 * SU)
    D_lip = d_base + d_curl + d_bands
    Y_lip = -D_lip * 0.96

    # Render the main thick curved slab apron (opaque-ish like ParaView solid shaded mesh)
    v_lip, c_lip, d_lip = _grid_to_quads(
        x_lip, z_lip, Y_lip, D_lip, cmap, norm, cam_pos, project,
        alpha=0.96, ambient=0.58, spec=0.14
    )

    # Rich olive-brown upper-wall shading so the curved front block has authentic reference depth & warmth
    upper_olive = (1.0 - np.clip((D_lip[:-1, :-1] - 102.0) / 38.0, 0.0, 1.0)) * np.clip((D_lip[:-1, :-1] - 48.0) / 28.0, 0.0, 1.0)
    olive_w = (0.58 * upper_olive * (1.0 - 0.35 * SU[:-1, :-1])).reshape(-1, 1)
    c_lip[:, :3] = np.clip(
        c_lip[:, :3] * (1.0 - olive_w) + colors_dict["ridge_mid"][None, :] * olive_w,
        0.0, 1.0
    )

    # Smooth curved inner vertical skirt sealing the bottom edge cleanly (NO perpendicular card!)
    sk_u = np.linspace(0.0, 1.0, ns_u)
    sk_t = np.linspace(0.0, 1.0, 8)
    SKU, SKT = np.meshgrid(sk_u, sk_t, indexing="ij")
    x_sk = x_lip[:, -1][:, None] * np.ones_like(SKT)
    z_sk = z_lip[:, -1][:, None] * np.ones_like(SKT)
    D_sk_top = np.clip(D_lip[:, -1][:, None] - 18.0, 36.0, 150.0)
    D_sk_bot = D_lip[:, -1][:, None] + 10.0 * np.sin(SKU * np.pi)
    D_sk = D_sk_top + (D_sk_bot - D_sk_top) * SKT
    Y_sk = -D_sk * 0.96

    v_cap, c_cap, d_cap = _grid_to_quads(
        x_sk, z_sk, Y_sk, D_sk, cmap, norm, cam_pos, project,
        alpha=0.92, ambient=0.52, spec=0.10,
        tint_rgb=colors_dict["ridge_dark"], tint_mix=0.28
    )

    # --- 5. Rugged Dark Olive-Brown Folded Ridge / Suture Zone ---
    rng = np.random.default_rng(1024 + stage * 77)
    rx = np.linspace(445.0, 995.0, 145)
    rv = np.linspace(-1.0, 1.0, 9)
    RX, RV = np.meshgrid(rx, rv, indexing="ij")
    z_r_center = _trench_z_curve(np.minimum(RX, 1000.0), stage=stage)

    w_ridge = np.where(RX > 690.0, 12.0 + 16.0 * ((RX - 690.0) / 305.0), 8.0 + 7.0 * np.exp(-((RX - 545.0) / 80.0) ** 2))
    if stage == 1:
        w_ridge *= 1.12
    RZ = z_r_center + RV * w_ridge

    noise1 = np.sin(RX * 0.17 + RV * 2.1) * np.cos(RX * 0.08 - RV * 1.4)
    noise2 = rng.normal(0.0, 1.0, RX.shape)
    env_r = 1.0 - np.abs(RV) ** 1.6
    keel_r = np.clip((RX - 660.0) / 335.0, 0.0, 1.0) ** 1.15
    D_r_base = 34.0 + (74.0 if stage == 0 else 86.0) * keel_r
    D_ridge = D_r_base + env_r * (6.5 * noise1 + 4.0 * noise2)
    tip_poke = 13.0 * np.exp(-((RX - 510.0) / 58.0) ** 2) * env_r
    Y_ridge = -D_ridge * 0.96 + tip_poke

    ridge_t = np.clip((D_ridge - 30.0) / 95.0, 0.0, 1.0)
    v_ridge, c_ridge, d_ridge = _grid_to_quads(
        RX, RZ, Y_ridge, 30.0 + ridge_t * 90.0, cmap, norm, cam_pos, project,
        alpha=0.96, ambient=0.52, spec=0.10,
        tint_rgb=colors_dict["ridge_mid"], tint_mix=0.72
    )
    shade_jit = 0.62 + 0.58 * (0.5 + 0.5 * noise1[:-1, :-1].reshape(-1))
    c_ridge[:, :3] = np.clip(c_ridge[:, :3] * shade_jit[:, None], 0.0, 1.0)

    # Small reddish-pink/olive faceted shards poking along the upper-right suture tip
    shard_polys = []
    shard_cols = []
    shard_depths = []
    for k in range(22):
        sx0 = rng.uniform(455.0, 585.0)
        sz0 = float(_trench_z_curve(sx0, stage=stage)) + rng.uniform(-16.0, 18.0)
        sy0 = -36.0 + rng.uniform(-6.0, 2.0)
        h_s = rng.uniform(10.0, 24.0)
        w_s = rng.uniform(8.0, 18.0)
        ang = rng.uniform(-0.8, 0.8)
        tri = np.array([
            [sx0 - w_s, sz0 - 0.5 * w_s, sy0],
            [sx0 + w_s, sz0 + 0.5 * w_s, sy0 - 3.0],
            [sx0 + w_s * np.sin(ang), sz0 + w_s * np.cos(ang), sy0 + h_s],
        ])
        txy, tdp = project(tri)
        shard_polys.append(txy)
        use_accent = (k % 3 == 0)
        col_base = colors_dict["accent"] if use_accent else (
            colors_dict["ridge_dark"] if k % 2 == 0 else colors_dict["ridge_light"]
        )
        col_var = np.clip(col_base * rng.uniform(0.85, 1.15), 0.0, 1.0)
        shard_cols.append(np.append(col_var, 0.92))
        shard_depths.append(tdp.mean())

    # Combine all geometry with painter's depth sort (far -> near)
    all_verts = np.concatenate([v_bbot, v_lwall, v_fwall, v_surf, v_lip, v_cap, v_ridge], axis=0)
    all_cols = np.concatenate([c_bbot, c_lwall, c_fwall, c_surf, c_lip, c_cap, c_ridge], axis=0)
    all_depths = np.concatenate([d_bbot, d_lwall, d_fwall, d_surf, d_lip, d_cap, d_ridge], axis=0)

    order = np.argsort(all_depths)[::-1]
    pc = PolyCollection(all_verts[order], facecolors=all_cols[order], edgecolors="face",
                        linewidths=0.25, antialiaseds=True, zorder=2, rasterized=True)
    ax.add_collection(pc)

    # Shards on top of upper-right suture tip
    if shard_polys:
        s_ord = np.argsort(shard_depths)[::-1]
        spc = PolyCollection(
            [shard_polys[i] for i in s_ord],
            facecolors=[shard_cols[i] for i in s_ord],
            edgecolors="none", antialiaseds=True, zorder=3
        )
        ax.add_collection(spc)

    # --- 6. Subtle crisp rectangular block outline on the back-left plateau ---
    rect_pts = np.array([
        [75.0, 135.0, -30.5],
        [430.0, 135.0, -30.5],
        [430.0, 475.0, -30.5],
        [75.0, 475.0, -30.5],
        [75.0, 135.0, -30.5],
    ])
    r_xy, _ = project(rect_pts)
    ax.plot(r_xy[:3, 0], r_xy[:3, 1], color="#A8AEAE", lw=0.55, zorder=4, alpha=0.60)
    ax.plot(r_xy[2:4, 0], r_xy[2:4, 1], color="#6E7474", lw=0.70, zorder=4, alpha=0.75)

    # Subtle translucent front-left box contour line
    bl_edge = np.array([[0.0, 0.0, -108.0], [965.0, 0.0, -108.0], [965.0, z_end_front, -108.0]])
    bl_xy, _ = project(bl_edge)
    ax.plot(bl_xy[:, 0], bl_xy[:, 1], color="#E5E8E8", lw=0.65, zorder=4, alpha=0.55)

    # --- 7. Foreground visible bounding box wireframe edges ---
    front_edges = [(0, 1), (1, 2), (0, 4), (1, 5), (2, 6), (4, 5), (5, 6)]
    for i, j in front_edges:
        ax.plot([c_xy[i, 0], c_xy[j, 0]], [c_xy[i, 1], c_xy[j, 1]],
                color="#7B8080", lw=0.50, zorder=5)

    # --- 8. Axis ticks ('500') and axis labels ('x (km)', 'z (km)') ---
    # x = 500 tick along edge L_bot (4) -> F_bot (5)
    p_x500 = np.array([[500.0, 0.0, Y_BOT], [500.0, -24.0, Y_BOT]])
    px_xy, _ = project(p_x500)
    ax.plot(px_xy[:, 0], px_xy[:, 1], color="#333333", lw=0.85, zorder=6)
    ax.text(px_xy[1, 0] - 0.012, px_xy[1, 1] - 0.008, "500",
            fontsize=11.0, ha="right", va="center", color="#1A1A1A", zorder=7)

    p_xlbl = np.array([[645.0, -82.0, Y_BOT]])
    xl_xy, _ = project(p_xlbl)
    ax.text(xl_xy[0, 0] - 0.010, xl_xy[0, 1] - 0.020, "$x$ (km)",
            fontsize=12.0, ha="right", va="top", color="#1A1A1A", zorder=7)

    # z = 500 tick along edge F_bot (5) -> R_bot (6)
    p_z500 = np.array([[X1, 500.0, Y_BOT], [X1 + 28.0, 500.0, Y_BOT]])
    pz_xy, _ = project(p_z500)
    ax.plot(pz_xy[:, 0], pz_xy[:, 1], color="#333333", lw=0.85, zorder=6)
    ax.text(pz_xy[1, 0] + 0.012, pz_xy[1, 1] - 0.020, "500",
            fontsize=11.0, ha="left", va="top", color="#1A1A1A", zorder=7)

    p_zlbl = np.array([[X1 + 78.0, 310.0, Y_BOT]])
    zl_xy, _ = project(p_zlbl)
    ax.text(zl_xy[0, 0] - 0.015, zl_xy[0, 1] - 0.025, "$z$ (km)",
            fontsize=12.0, ha="right", va="top", color="#1A1A1A", zorder=7)

    # --- 9. Panel letter ('l' / 'm') & time label ---
    ax.text(0.055, 0.935, label_char, fontsize=21, fontweight="bold",
            ha="left", va="top", color="#111111", zorder=8)
    ax.text(0.255, 0.908, title_text, fontsize=12.5, fontweight="normal",
            ha="center", va="top", color="#1F1F1F", zorder=8)

    # --- 10. Pointer line & descriptive annotation ---
    p_anchor = np.array([[885.0, 560.0 if stage == 0 else 535.0, -56.0 if stage == 0 else -62.0]])
    anc_xy, _ = project(p_anchor)
    text_x = 0.822 if stage == 0 else 0.835
    text_y = 0.258 if stage == 0 else 0.292
    line_end_x = 0.802 if stage == 0 else 0.790
    line_end_y = 0.274 if stage == 0 else 0.308

    ax.plot([anc_xy[0, 0], line_end_x], [anc_xy[0, 1], line_end_y],
            color="#111111", lw=1.25, zorder=8)
    ax.text(text_x, text_y, callout_lines, fontsize=10.2,
            ha="center" if stage == 0 else "left", va="top",
            linespacing=1.25, color="#1A1A1A", zorder=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, recolored, colors_dict = _resolve_theme()

    # Exact target aspect ratio: 1535 / 563 = 2.7265
    fig = plt.figure(figsize=(12.27, 4.50), facecolor="#FFFFFF")
    # Invisible full-bleed white border guard to preserve exact aspect ratio under bbox_inches='tight'
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#FFFFFF", edgecolor="none"))

    # Left panel (l: 24 Myr)
    ax_l = fig.add_axes([0.012, 0.06, 0.478, 0.91])
    _render_panel(
        ax_l, stage=0, cmap=cmap, recolored=recolored, colors_dict=colors_dict,
        title_text="24 百万年", label_char="l",
        callout_lines="俯冲板片整体\n趋于平缓"
    )

    # Right panel (m: 30 Myr)
    ax_m = fig.add_axes([0.482, 0.06, 0.496, 0.91])
    _render_panel(
        ax_m, stage=1, cmap=cmap, recolored=recolored, colors_dict=colors_dict,
        title_text="30 百万年", label_char="m",
        callout_lines="平直型俯冲板片"
    )

    # Centered horizontal colorbar at bottom
    cax = fig.add_axes([0.344, 0.105, 0.350, 0.036])
    grad = np.linspace(0.0, 1.0, 512).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[18.0, 146.0, 0.0, 1.0], origin="lower")
    cax.set_yticks([])
    cax.set_xticks([30, 80, 130])
    cax.set_xticklabels(["30", "80", "130"], fontsize=10.5, color="#1F1F1F")
    cax.tick_params(axis="x", length=4.5, width=0.8, pad=4, color="#222222")
    for spine in cax.spines.values():
        spine.set_visible(False)
    cax.set_title("界面深度 (km)", fontsize=12.0, color="#1A1A1A", pad=8)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
