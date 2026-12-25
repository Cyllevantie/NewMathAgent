import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(h), dtype=float)


def _get_color_scheme():
    """Return reference colors by default, or recolored palette/cmap when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolored = bool(pal_env or custom_env or cmap_env)

    if not recolored:
        # Exact reference Nature palette
        ext_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_ext",
            [
                (0.00, "#2E54A0"),  # deep royal blue
                (0.28, "#4A68AA"),  # mid blue
                (0.46, "#69668C"),  # muted slate-violet
                (0.55, "#8E4A36"),  # warm transition
                (0.70, "#B83505"),  # burnt orange-red
                (1.00, "#CE3B00"),  # vivid vermilion-orange
            ],
        )
        int_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_int",
            [
                (0.00, "#7AA4B8"),  # shaded cyan-slate
                (0.22, "#A6D6E4"),  # bright cool ice blue
                (0.45, "#D2EBF0"),  # pale mist cyan
                (0.58, "#EADED8"),  # soft neutral pearl
                (0.75, "#F9BEA3"),  # warm peach
                (1.00, "#FFC8AB"),  # bright apricot-peach
            ],
        )
        return {
            "ext_cmap": ext_cmap,
            "int_cmap": int_cmap,
            "arrow_fill": "#818485",
            "arrow_edge": "#141414",
            "arrow_text": "#FFFFFF",
            "rim_color": "#4E4E4E",
            "axis_color": "#0A0A0A",
            "label_color": "#0A0A0A",
            "recolored": False,
        }

    # Theme recolor mode
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        ext_cmap = base_cmap
        c_arr = base_cmap(np.linspace(0.08, 0.92, 6))
        c_light = c_arr.copy()
        c_light[:, :3] = 0.42 + 0.54 * c_arr[:, :3]
        int_cmap = mcolors.LinearSegmentedColormap.from_list("theme_int", c_light[:, :3])
    else:
        pal = get_palette("auto")
        c0 = _hex_to_rgb(pal[0])
        c1 = _hex_to_rgb(pal[1 % len(pal)])
        cm = 0.5 * (c0 + c1)
        ext_cmap = mcolors.LinearSegmentedColormap.from_list("theme_ext", [c0, cm, c1])
        int_cmap = mcolors.LinearSegmentedColormap.from_list(
            "theme_int",
            [0.35 + 0.60 * c0, 0.65 + 0.30 * cm, 0.35 + 0.60 * c1],
        )

    pal = get_palette("auto")
    arrow_fill = pal[2 % len(pal)] if pal else "#4A6399"
    return {
        "ext_cmap": ext_cmap,
        "int_cmap": int_cmap,
        "arrow_fill": arrow_fill,
        "arrow_edge": "#141414",
        "arrow_text": "#FFFFFF",
        "rim_color": "#404040",
        "axis_color": "#0A0A0A",
        "label_color": "#0A0A0A",
        "recolored": True,
    }


def _make_camera(elev_deg=35.0, azim_deg=45.0, dist=5.4, target=(0.0, 0.0, 1.15)):
    """Build exact right-handed perspective camera.
    With azim=45 deg: +kx points down-left, +ky points down-right, +E points up.
    """
    elev = np.deg2rad(elev_deg)
    azim = np.deg2rad(azim_deg)
    target = np.asarray(target, dtype=float)
    cam_dir = np.array([
        np.cos(elev) * np.cos(azim),
        np.cos(elev) * np.sin(azim),
        np.sin(elev),
    ])
    cam_pos = target + dist * cam_dir
    forward = -cam_dir
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)

    def project(pts):
        pts = np.asarray(pts, dtype=float)
        rel = pts - cam_pos
        z_cam = rel @ forward  # positive in front of camera
        x_cam = rel @ right
        y_cam = rel @ up
        scale = dist / np.maximum(z_cam, 1e-4)
        return x_cam * scale, y_cam * scale, z_cam

    return project, cam_pos, cam_dir


def _outer_energy(kx, ky):
    """Tall sleek lower (outer) cup with smooth oval rim and two subtle asymmetric bottom lobes."""
    q = kx - 0.14 * ky
    r2 = kx ** 2 + ky ** 2
    e_kin = 3.05 * r2 - 0.14 * (kx * ky)
    loc = np.exp(-0.55 * r2)
    split = 1.08 * np.sqrt((q) ** 2 + 0.08 ** 2) * loc
    asym = 0.25 * q * loc  # lowers left (+kx) red lobe relative to right (-kx) blue lobe
    return e_kin - split - asym + 0.28


def _inner_energy(kx, ky):
    """Upper (inner) band elongated along ky (tilted ~10:30 to 4:30), strictly nested inside outer."""
    phi = np.deg2rad(9.0)
    u = kx * np.cos(phi) - ky * np.sin(phi)
    v = kx * np.sin(phi) + ky * np.cos(phi)
    e_ell = 8.10 * u ** 2 + 3.05 * v ** 2 + 0.72
    return np.maximum(e_ell, _outer_energy(kx, ky) + 0.16)


def _solve_outer_rmax(theta, e_max=2.85):
    """Exact polar boundary r_max(theta) where E_outer(kx, ky) = e_max."""
    ct = np.cos(theta)
    st = np.sin(theta)
    lo = np.full_like(theta, 0.05)
    hi = np.full_like(theta, 1.55)
    for _ in range(38):
        mid = 0.5 * (lo + hi)
        e = _outer_energy(mid * ct, mid * st)
        lo = np.where(e < e_max, mid, lo)
        hi = np.where(e >= e_max, mid, hi)
    return 0.5 * (lo + hi)


def _solve_inner_rmax(theta, e_max=2.85):
    """Exact polar boundary r_max(theta) where E_inner(kx, ky) = e_max."""
    ct = np.cos(theta)
    st = np.sin(theta)
    lo = np.full_like(theta, 0.04)
    hi = np.full_like(theta, 1.25)
    for _ in range(38):
        mid = 0.5 * (lo + hi)
        e = _inner_energy(mid * ct, mid * st)
        lo = np.where(e < e_max, mid, lo)
        hi = np.where(e >= e_max, mid, hi)
    return 0.5 * (lo + hi)


def _build_surface_quads(kx, ky, ez, spin, scheme, cam_pos, is_inner=False):
    """Convert structured (nr, nt) surface grid into depth-sorted shaded quads."""
    nu, nv = kx.shape
    pts = np.stack([kx, ky, ez], axis=-1)

    # Smooth vertex normals via finite differences
    dp_dr = np.gradient(pts, axis=0)
    dp_dt = np.gradient(pts, axis=1)
    n_vert = np.cross(dp_dr, dp_dt)
    n_norm = np.linalg.norm(n_vert, axis=-1, keepdims=True)
    n_vert = n_vert / np.maximum(n_norm, 1e-8)

    # Ensure outward normal points radially away from z-axis
    radial = np.stack([kx, ky, np.zeros_like(ez)], axis=-1)
    flip_sign = np.where(np.sum(n_vert * radial, axis=-1, keepdims=True) < 0.0, -1.0, 1.0)
    n_vert *= flip_sign

    # Quad vertices and centers
    q_pts = np.stack([
        pts[:-1, :-1],
        pts[1:, :-1],
        pts[1:, 1:],
        pts[:-1, 1:],
    ], axis=2)  # (nu-1, nv-1, 4, 3)
    q_center = q_pts.mean(axis=2)
    q_norm = (n_vert[:-1, :-1] + n_vert[1:, :-1] + n_vert[1:, 1:] + n_vert[:-1, 1:])
    q_norm /= np.maximum(np.linalg.norm(q_norm, axis=-1, keepdims=True), 1e-8)
    q_spin = 0.25 * (spin[:-1, :-1] + spin[1:, :-1] + spin[1:, 1:] + spin[:-1, 1:])

    # View vector from quad center to camera
    view = cam_pos - q_center
    view /= np.maximum(np.linalg.norm(view, axis=-1, keepdims=True), 1e-8)
    facing = np.sum(q_norm * view, axis=-1)  # >0: exterior visible; <0: interior visible

    # Two-sided shading (FaceForm style matching Nature 3D band plots)
    n_vis = np.where(facing[..., None] >= 0.0, q_norm, -q_norm)
    light_dir = np.array([-0.38, -0.18, 0.91])
    light_dir /= np.linalg.norm(light_dir)
    light2 = np.array([0.55, 0.72, 0.42])
    light2 /= np.linalg.norm(light2)

    diff1 = np.clip(np.sum(n_vis * light_dir, axis=-1), 0.0, 1.0)
    diff2 = np.clip(np.sum(n_vis * light2, axis=-1), 0.0, 1.0)
    half_v = light_dir + view
    half_v /= np.maximum(np.linalg.norm(half_v, axis=-1, keepdims=True), 1e-8)
    spec = np.clip(np.sum(n_vis * half_v, axis=-1), 0.0, 1.0) ** 26

    # Back-side / interior lighting with gentle ambient occlusion deeper inside cup
    depth_ao = np.clip(0.76 + 0.24 * (q_center[..., 2] / 2.2), 0.72, 1.02)

    # Sample base RGB for exterior and interior
    ext_rgb = scheme["ext_cmap"](np.clip(q_spin, 0.0, 1.0))[..., :3]
    int_rgb = scheme["int_cmap"](np.clip(q_spin, 0.0, 1.0))[..., :3]

    # Exterior illumination: rich saturated color with crisp rim highlight
    ext_lit = ext_rgb * (0.56 + 0.34 * diff1[..., None] + 0.24 * diff2[..., None])
    ext_lit += 0.14 * spec[..., None]

    # Interior illumination: bright pastel concave shading, darker toward right-back wall
    int_grad = np.clip(0.76 + 0.24 * diff1[..., None] + 0.16 * diff2[..., None], 0.64, 1.10)
    int_lit = int_rgb * int_grad * depth_ao[..., None]
    if is_inner:
        int_lit *= 0.96 + 0.06 * diff2[..., None]
    int_lit += 0.08 * spec[..., None]

    # Smooth blend across grazing silhouette to prevent harsh transition
    mask_ext = np.clip((facing + 0.02) / 0.06, 0.0, 1.0)[..., None]
    rgb = np.clip(mask_ext * ext_lit + (1.0 - mask_ext) * int_lit, 0.0, 1.0)

    return (
        q_pts.reshape(-1, 4, 3),
        q_center.reshape(-1, 3),
        rgb.reshape(-1, 3),
        facing.reshape(-1),
    )


def _draw_arrow_2d(ax, p0, p1, lw=1.45, color="#0A0A0A", head_len=0.042, head_w=0.0155, zorder=50):
    """Draw crisp solid-head 2D arrow matching Nature vector style."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = np.hypot(dx, dy)
    if L < 1e-6:
        return
    ux, uy = dx / L, dy / L
    # Shaft ends inside the base of arrowhead
    xs, ys = x1 - ux * head_len * 0.85, y1 - uy * head_len * 0.85
    ax.plot([x0, xs], [y0, ys], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    px, py = -uy, ux
    tri = np.array([
        [x1, y1],
        [x1 - ux * head_len + px * head_w, y1 - uy * head_len + py * head_w],
        [x1 - ux * head_len - px * head_w, y1 - uy * head_len - py * head_w],
    ])
    ax.add_patch(mpatches.Polygon(tri, closed=True, facecolor=color, edgecolor="none", zorder=zorder + 1))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    scheme = _get_color_scheme()

    # Exact aspect ratio matching reference 530x610 (AR = 0.869)
    fig = plt.figure(figsize=(5.3, 6.1), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible exact-corner anchors so bbox_inches="tight" preserves 530:610 AR exactly
    ax.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0, lw=0.0)

    # ------------------------------------------------------------------
    # 1. Left grey pentagonal arrow badge with rotated "$m_z \neq 0$"
    # ------------------------------------------------------------------
    arrow_poly = np.array([
        [0.075, 0.344],
        [0.145, 0.344],
        [0.206, 0.539],
        [0.145, 0.734],
        [0.075, 0.734],
    ])
    ax.add_patch(
        mpatches.Polygon(
            arrow_poly,
            closed=True,
            facecolor=scheme["arrow_fill"],
            edgecolor=scheme["arrow_edge"],
            linewidth=1.35,
            joinstyle="miter",
            zorder=5,
        )
    )
    ax.text(
        0.123,
        0.539,
        r"$m_z \neq 0$",
        rotation=90,
        ha="center",
        va="center",
        fontsize=17,
        color=scheme["arrow_text"],
        zorder=6,
    )

    # ------------------------------------------------------------------
    # 2. Panel label "e"
    # ------------------------------------------------------------------
    ax.text(
        0.335,
        0.922,
        "e",
        ha="center",
        va="center",
        fontsize=25,
        fontweight="bold",
        color=scheme["label_color"],
        zorder=90,
    )

    # ------------------------------------------------------------------
    # 3. 3D camera setup mapping world coords into figure [0..1] coords
    # ------------------------------------------------------------------
    e_max = 2.95
    project, cam_pos, cam_dir = _make_camera(
        elev_deg=42.5,
        azim_deg=45.0,
        dist=6.60,
        target=(0.0, 0.0, 1.32),
    )

    # Map projected camera coords to figure canvas coords (keeping exact isotropy)
    cx_fig, cy_fig = 0.642, 0.500
    fig_ar = 5.3 / 6.1  # width / height
    scale_y = 0.190
    scale_x = scale_y / fig_ar

    def to_fig(pts3):
        px, py, zc = project(pts3)
        return cx_fig + px * scale_x, cy_fig + py * scale_y, zc

    # ------------------------------------------------------------------
    # 4. Generate exact constant-energy-cut meshes for both bands
    # ------------------------------------------------------------------
    nt = 200
    nr = 58
    theta = np.linspace(0.0, 2.0 * np.pi, nt, endpoint=True)
    # Denser near r=0 for super smooth bottom lobe curvature
    s = np.linspace(0.0, 1.0, nr) ** 0.85

    # Outer band (lower energy E_-)
    r_max_out = _solve_outer_rmax(theta, e_max=e_max)
    R_out = s[:, None] * r_max_out[None, :]
    T_out = np.broadcast_to(theta[None, :], R_out.shape)
    kx_out = R_out * np.cos(T_out)
    ky_out = R_out * np.sin(T_out)
    ez_out = _outer_energy(kx_out, ky_out)
    # Spin texture: outer is warm red/peach on +kx side, cool blue/cyan on -kx side
    spin_out = 0.5 + 0.5 * np.tanh(3.9 * (kx_out - 0.14 * ky_out + 0.07))

    # Inner band (upper energy E_+)
    r_max_in = _solve_inner_rmax(theta, e_max=e_max)
    R_in = s[:, None] * r_max_in[None, :]
    T_in = np.broadcast_to(theta[None, :], R_in.shape)
    kx_in = R_in * np.cos(T_in)
    ky_in = R_in * np.sin(T_in)
    ez_in = _inner_energy(kx_in, ky_in)
    # Spin texture: exact opposite polarity on inner band (blue on +kx, peach on -kx)
    spin_in = 0.5 - 0.5 * np.tanh(4.3 * (kx_in - 0.14 * ky_in + 0.06))

    q_pts_o, q_ctr_o, rgb_o, _ = _build_surface_quads(kx_out, ky_out, ez_out, spin_out, scheme, cam_pos, is_inner=False)
    q_pts_i, q_ctr_i, rgb_i, _ = _build_surface_quads(kx_in, ky_in, ez_in, spin_in, scheme, cam_pos, is_inner=True)

    # Combine all quads for exact global painter's-algorithm depth sorting
    all_pts = np.concatenate([q_pts_o, q_pts_i], axis=0)
    all_ctr = np.concatenate([q_ctr_o, q_ctr_i], axis=0)
    all_rgb = np.concatenate([rgb_o, rgb_i], axis=0)

    # Project vertices and centers
    vx, vy, _ = to_fig(all_pts.reshape(-1, 3))
    polys_2d = np.stack([vx.reshape(-1, 4), vy.reshape(-1, 4)], axis=-1)
    _, _, cz = to_fig(all_ctr)

    # Exact geometric plane splitting back vs front relative to vertical E-axis:
    # With azim=45 deg, camera line-of-sight direction projected onto (kx, ky) is (+1, +1).
    # Therefore (kx + ky) <= 0 lies strictly BEHIND the E-axis at EVERY height z!
    is_back = (all_ctr[:, 0] + all_ctr[:, 1]) <= 0.0

    # Rim curves at exact E = e_max
    rim_out_3d = np.stack([kx_out[-1], ky_out[-1], ez_out[-1]], axis=-1)
    rim_in_3d = np.stack([kx_in[-1], ky_in[-1], ez_in[-1]], axis=-1)
    ro_x, ro_y, _ = to_fig(rim_out_3d)
    ri_x, ri_y, _ = to_fig(rim_in_3d)
    ro_back = (rim_out_3d[:, 0] + rim_out_3d[:, 1]) <= 0.0
    ri_back = (rim_in_3d[:, 0] + rim_in_3d[:, 1]) <= 0.0

    # 3D key axis points
    k_stub = 0.98
    k_tip = 1.24
    e_top = 3.92
    e_bot = -0.35

    ax_o = to_fig(np.array([0.0, 0.0, 0.0]))
    kx_neg = to_fig(np.array([-k_stub, 0.0, 0.0]))
    kx_pos = to_fig(np.array([k_tip, 0.0, 0.0]))
    ky_neg = to_fig(np.array([0.0, -k_stub, 0.0]))
    ky_pos = to_fig(np.array([0.0, k_tip, 0.0]))
    e_top_p = to_fig(np.array([0.0, 0.0, e_top]))
    e_bot_p = to_fig(np.array([0.0, 0.0, e_bot]))

    # Layer 1: Background k_x / k_y stubs & bottom E stub (behind surfaces)
    ax.plot([kx_neg[0], ax_o[0]], [kx_neg[1], ax_o[1]], color=scheme["axis_color"], lw=1.45, zorder=10)
    ax.plot([ky_neg[0], ax_o[0]], [ky_neg[1], ax_o[1]], color=scheme["axis_color"], lw=1.45, zorder=10)
    ax.plot([e_bot_p[0], ax_o[0]], [e_bot_p[1], ax_o[1]], color=scheme["axis_color"], lw=1.45, zorder=12)

    # Layer 2: Back halves of both cups (kx + ky <= 0), sorted back-to-front
    back_idx = np.where(is_back)[0]
    back_order = back_idx[np.argsort(-cz[back_idx])]
    pc_back = PolyCollection(
        polys_2d[back_order],
        facecolors=all_rgb[back_order],
        edgecolors=all_rgb[back_order],
        linewidths=0.45,
        antialiased=True,
        zorder=20,
    )
    ax.add_collection(pc_back)

    # Layer 3: Back rim segments (behind vertical E-axis)
    def _plot_rim_half(rx, ry, mask_back, draw_back=True, lw=1.8, zorder=22):
        n = len(rx)
        for j in range(n - 1):
            is_b = bool(mask_back[j] and mask_back[j + 1])
            if is_b == draw_back:
                ax.plot(
                    [rx[j], rx[j + 1]],
                    [ry[j], ry[j + 1]],
                    color=scheme["rim_color"],
                    lw=lw,
                    solid_capstyle="round",
                    zorder=zorder,
                )

    _plot_rim_half(ro_x, ro_y, ro_back, draw_back=True, lw=2.1, zorder=23)
    _plot_rim_half(ri_x, ri_y, ri_back, draw_back=True, lw=1.85, zorder=24)

    # Layer 4: Vertical E-axis rising inside the inner cup, in front of back rims!
    _draw_arrow_2d(
        ax,
        (ax_o[0], ax_o[1]),
        (e_top_p[0], e_top_p[1]),
        lw=1.50,
        color=scheme["axis_color"],
        head_len=0.050,
        head_w=0.0155,
        zorder=28,
    )

    # Layer 5: Front halves of both cups (kx + ky > 0), sorted back-to-front
    # Note: strictly occludes lower E-axis behind inner & outer front walls!
    front_idx = np.where(~is_back)[0]
    front_order = front_idx[np.argsort(-cz[front_idx])]
    pc_front = PolyCollection(
        polys_2d[front_order],
        facecolors=all_rgb[front_order],
        edgecolors=all_rgb[front_order],
        linewidths=0.45,
        antialiased=True,
        zorder=35,
    )
    ax.add_collection(pc_front)

    # Layer 6: Front rim arcs cleanly over front surface edges
    _plot_rim_half(ri_x, ri_y, ri_back, draw_back=False, lw=1.85, zorder=40)
    _plot_rim_half(ro_x, ro_y, ro_back, draw_back=False, lw=2.1, zorder=42)

    # Layer 7: Foreground kx, ky axis arrows extending out from beneath the lobes
    _draw_arrow_2d(
        ax,
        (ax_o[0], ax_o[1]),
        (kx_pos[0], kx_pos[1]),
        lw=1.45,
        color=scheme["axis_color"],
        head_len=0.042,
        head_w=0.014,
        zorder=11,
    )
    _draw_arrow_2d(
        ax,
        (ax_o[0], ax_o[1]),
        (ky_pos[0], ky_pos[1]),
        lw=1.45,
        color=scheme["axis_color"],
        head_len=0.042,
        head_w=0.014,
        zorder=11,
    )

    # Axis & caption labels
    ax.text(
        e_top_p[0] - 0.036,
        e_top_p[1] - 0.010,
        r"$E$",
        ha="right",
        va="center",
        fontsize=19,
        color=scheme["label_color"],
        zorder=90,
    )
    ax.text(
        kx_pos[0] - 0.012,
        kx_pos[1] + 0.036,
        r"$k_x$",
        ha="right",
        va="center",
        fontsize=18.5,
        color=scheme["label_color"],
        zorder=90,
    )
    ax.text(
        ky_pos[0] + 0.012,
        ky_pos[1] + 0.036,
        r"$k_y$",
        ha="left",
        va="center",
        fontsize=18.5,
        color=scheme["label_color"],
        zorder=90,
    )
    ax.text(
        0.642,
        0.095,
        r"$m_z = 0.01$",
        ha="center",
        va="center",
        fontsize=18.5,
        color=scheme["label_color"],
        zorder=90,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
