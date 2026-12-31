# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.colors as mcolors
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
from scipy.interpolate import splprep, splev
from scipy.optimize import least_squares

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


def _fit_camera(cube_verts_3d: np.ndarray, cube_verts_2d: np.ndarray):
    """Fit a true pinhole 3D->2D camera matching the reference cube corners."""
    def project_params(params, pts):
        azim, elev, dist, focal, cx, cy = params
        ca, sa = np.cos(azim), np.sin(azim)
        ce, se = np.cos(elev), np.sin(elev)
        cam_pos = dist * np.array([ce * ca, ce * sa, se])
        forward = -cam_pos / np.linalg.norm(cam_pos)
        world_up = np.array([0.0, 0.0, 1.0])
        right = np.cross(forward, world_up)
        right /= np.linalg.norm(right)
        up = np.cross(right, forward)

        rel = pts - cam_pos
        x_c = rel @ right
        y_c = rel @ up
        z_c = rel @ forward  # positive in front of camera
        u = cx + focal * (x_c / z_c)
        v = cy - focal * (y_c / z_c)
        return np.column_stack([u, v]), z_c, cam_pos, right, up, forward

    x0 = np.array([np.deg2rad(-47.0), np.deg2rad(19.0), 6.2, 1000.0, 298.0, 312.0])
    res = least_squares(
        lambda p: (project_params(p, cube_verts_3d)[0] - cube_verts_2d).ravel(),
        x0,
        method="trf",
    )
    params = res.x
    azim, elev, dist, focal, cx, cy = params
    ca, sa = np.cos(azim), np.sin(azim)
    ce, se = np.cos(elev), np.sin(elev)
    cam_pos = dist * np.array([ce * ca, ce * sa, se])
    forward = -cam_pos / np.linalg.norm(cam_pos)
    right = np.cross(forward, np.array([0.0, 0.0, 1.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)

    def proj(pts):
        rel = np.atleast_2d(pts) - cam_pos
        x_c = rel @ right
        y_c = rel @ up
        z_c = rel @ forward
        u = cx + focal * (x_c / z_c)
        v = cy - focal * (y_c / z_c)
        return np.column_stack([u, v]), z_c

    return proj, cam_pos, right, up, forward


def _unproject_to_plane(proj, cam_pos, right, up, forward, uv_2d, depth_z):
    """Map 2D screen coordinates back to 3D points at given camera-space depths."""
    # Solve projection equation for each point using exact 3D ray intersection
    pts_3d = np.zeros((len(uv_2d), 3))
    # Estimate focal, cx, cy from unit basis projections
    p0, z0 = proj(cam_pos + forward * 1.0)
    px, _ = proj(cam_pos + forward * 1.0 + right * 0.1)
    py, _ = proj(cam_pos + forward * 1.0 + up * 0.1)
    cx, cy = p0[0]
    focal = (px[0, 0] - cx) / 0.1
    focal_y = -(py[0, 1] - cy) / 0.1
    f = 0.5 * (focal + focal_y)

    for i, (u, v) in enumerate(uv_2d):
        zc = depth_z[i]
        xc = (u - cx) * zc / f
        yc = -(v - cy) * zc / f
        pts_3d[i] = cam_pos + xc * right + yc * up + zc * forward
    return pts_3d


def _build_tube_mesh(centerline: np.ndarray, radius: float, n_phi: int = 28):
    """Construct a smooth closed tubular surface mesh using parallel-transport framing."""
    n_u = len(centerline)
    # Periodic tangent
    tangents = np.roll(centerline, -1, axis=0) - np.roll(centerline, 1, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1, keepdims=True) + 1e-12

    # Parallel transport frame (Bishop frame) to prevent twist
    ref = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(tangents[0], ref)) > 0.9:
        ref = np.array([1.0, 0.0, 0.0])
    n0 = np.cross(tangents[0], ref)
    n0 /= np.linalg.norm(n0)
    normals = np.zeros_like(centerline)
    binormals = np.zeros_like(centerline)
    normals[0] = n0
    binormals[0] = np.cross(tangents[0], n0)

    for i in range(1, n_u):
        v = np.cross(tangents[i - 1], tangents[i])
        c = np.dot(tangents[i - 1], tangents[i])
        s = np.linalg.norm(v)
        if s < 1e-8:
            normals[i] = normals[i - 1]
        else:
            axis = v / s
            angle = np.arctan2(s, c)
            # Rodrigues rotation
            k = axis
            n_prev = normals[i - 1]
            normals[i] = (
                n_prev * np.cos(angle)
                + np.cross(k, n_prev) * np.sin(angle)
                + k * np.dot(k, n_prev) * (1.0 - np.cos(angle))
            )
            normals[i] /= np.linalg.norm(normals[i])
        binormals[i] = np.cross(tangents[i], normals[i])

    # Close loop holonomy twist smoothly
    dot_close = np.clip(np.dot(normals[-1], normals[0]), -1.0, 1.0)
    cross_close = np.cross(normals[-1], normals[0])
    sign = 1.0 if np.dot(cross_close, tangents[0]) >= 0 else -1.0
    twist = sign * np.arccos(dot_close)
    angles_fix = np.linspace(0.0, twist, n_u, endpoint=False)
    for i in range(n_u):
        af = angles_fix[i]
        n_new = normals[i] * np.cos(af) + binormals[i] * np.sin(af)
        b_new = np.cross(tangents[i], n_new)
        normals[i] = n_new
        binormals[i] = b_new

    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)
    cos_p = np.cos(phi)[None, :, None]
    sin_p = np.sin(phi)[None, :, None]
    surf_normals = cos_p * normals[:, None, :] + sin_p * binormals[:, None, :]
    verts = centerline[:, None, :] + radius * surf_normals
    return verts, surf_normals


def _shade_color(base_rgb: np.ndarray, ndotl: np.ndarray, ndotv: np.ndarray, spec: np.ndarray):
    """Luminous warm amber-glass Phong shading matching Nature Physics aesthetics."""
    ambient = 0.86
    diffuse = 0.19 * np.clip(ndotl, 0.0, 1.0)
    rim = 0.12 * (1.0 - np.clip(ndotv, 0.0, 1.0)) ** 1.7
    shade = np.clip(ambient + diffuse - rim, 0.62, 1.08)[..., None]
    rgb = base_rgb * shade + (0.16 * spec[..., None]) * np.array([1.0, 0.96, 0.88])
    return np.clip(rgb, 0.0, 1.0)


def _rasterize_opaque_layer(polys, facecolors, W: int, H: int, dpi: int = 240):
    """Render quads into an offscreen RGBA buffer with zero seam artifacts."""
    fig_off = Figure(figsize=(W / 100.0, H / 100.0), dpi=dpi)
    canvas = FigureCanvasAgg(fig_off)
    ax_off = fig_off.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_off.set_xlim(0.0, float(W))
    ax_off.set_ylim(float(H), 0.0)
    ax_off.set_aspect("equal")
    ax_off.axis("off")
    fig_off.patch.set_alpha(0.0)
    ax_off.patch.set_alpha(0.0)
    if polys:
        opaque_colors = [(c[0], c[1], c[2], 1.0) for c in facecolors]
        pc = PolyCollection(
            polys,
            facecolors=opaque_colors,
            edgecolors=opaque_colors,
            linewidths=0.45,
            antialiaseds=True,
        )
        ax_off.add_collection(pc)
    canvas.draw()
    buf = np.asarray(canvas.buffer_rgba()).copy()
    return buf


def _draw_3d_sphere_dot(ax, x, y, r_px, base_rgb, alpha=1.0, zorder=5):
    """Draw a tiny glossy 3D red sphere marker."""
    circle_bg = plt.Circle((x, y), r_px, facecolor=base_rgb, edgecolor="none", alpha=alpha, zorder=zorder)
    ax.add_patch(circle_bg)
    # Subtle inner highlight for 3D spherical feel
    hi_rgb = np.clip(base_rgb * 1.15 + 0.22, 0.0, 1.0)
    hi = plt.Circle(
        (x - r_px * 0.28, y - r_px * 0.28),
        r_px * 0.36,
        facecolor=hi_rgb,
        edgecolor="none",
        alpha=alpha * 0.55,
        zorder=zorder + 0.05,
    )
    ax.add_patch(hi)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor support
    _pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    _cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    _cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(_pal_env or _cust_env)
    use_cmap = bool(_cmap_env)

    if use_cmap:
        cmap = plt.get_cmap(_cmap_env)
        dot_rgb = np.array(mcolors.to_rgb(cmap(0.12)))
        line_rgb = np.clip(dot_rgb * 0.85 + 0.15, 0.0, 1.0)
        tube_base_default = None
    elif use_recolor:
        pal = get_palette("auto")
        tube_rgb_hex = pal[0]
        dot_rgb_hex = pal[1] if len(pal) > 1 else pal[0]
        if dot_rgb_hex.lower() == tube_rgb_hex.lower() and len(pal) > 2:
            dot_rgb_hex = pal[2]
        tube_base_default = np.array(mcolors.to_rgb(tube_rgb_hex))
        dot_rgb = np.array(mcolors.to_rgb(dot_rgb_hex))
        line_rgb = np.clip(dot_rgb * 0.82 + 0.18, 0.0, 1.0)
        cmap = None
    else:
        # Exact reference swatches: luminous warm golden-amber tube (#F7C17C / #F0B46A) + vivid red (#E01808)
        tube_base_default = np.array(mcolors.to_rgb("#F4B86E"))
        dot_rgb = np.array(mcolors.to_rgb("#DC1707"))
        line_rgb = np.array(mcolors.to_rgb("#F45D4E"))
        cmap = None

    # Exact bounding cube vertices in 3D [-1, 1]^3 and reference 2D pixel coords (578 x 607)
    cube_3d = np.array([
        [-1.0, -1.0, -1.0],  # 0 left_bot
        [ 1.0, -1.0, -1.0],  # 1 front_bot
        [ 1.0,  1.0, -1.0],  # 2 right_bot
        [-1.0,  1.0, -1.0],  # 3 back_bot
        [-1.0, -1.0,  1.0],  # 4 left_top
        [ 1.0, -1.0,  1.0],  # 5 front_top
        [ 1.0,  1.0,  1.0],  # 6 right_top
        [-1.0,  1.0,  1.0],  # 7 back_top
    ])
    cube_2d_ref = np.array([
        [ 81.0, 437.0],  # left_bot
        [315.0, 544.0],  # front_bot
        [522.0, 434.0],  # right_bot
        [293.0, 348.0],  # back_bot
        [ 68.0, 138.0],  # left_top
        [315.0, 189.0],  # front_top
        [534.0, 159.0],  # right_top
        [291.0,  97.0],  # back_top
    ])
    proj, cam_pos, right, up, forward = _fit_camera(cube_3d, cube_2d_ref)
    cube_2d, cube_z = proj(cube_3d)
    d_center = float(np.mean(cube_z))

    # Closed 3D ring control points (2D image coordinates traced from reference + physical camera-space depth)
    ring_uv_ctrl = np.array([
        [182.0, 314.0],  # left-inner turn (behind pinch)
        [224.0, 278.0],  # rising left-top
        [262.0, 250.0],  # near 9
        [312.0, 238.0],  # near 10
        [360.0, 238.0],  # near 11
        [404.0, 252.0],  # near 12
        [436.0, 284.0],  # near 13
        [447.0, 320.0],  # near 14 (rightmost)
        [426.0, 357.0],  # near 15
        [384.0, 376.0],  # bottom-right
        [324.0, 369.0],  # bottom-center
        [258.0, 349.0],  # bottom-left-mid
        [204.0, 331.0],  # approaching pinch
        [168.0, 316.0],  # left outer bend
        [158.0, 307.0],  # extreme left apex (sleek rounded turn)
        [170.0, 301.0],  # looping cleanly into upper arm
    ])
    # Depth offset relative to cube center (negative = closer to camera, positive = farther away)
    ring_dz = np.array([
        +0.30,  # 0 left-inner (slightly back)
        +0.42,  # 1 rising left-top
        +0.48,  # 2 near 9
        +0.44,  # 3 near 10
        +0.32,  # 4 near 11
        +0.12,  # 5 near 12
        -0.12,  # 6 near 13
        -0.28,  # 7 near 14
        -0.36,  # 8 near 15
        -0.34,  # 9 bottom-right
        -0.18,  # 10 bottom-center
        +0.02,  # 11 bottom-left-mid
        +0.18,  # 12 approaching pinch
        +0.04,  # 13 outer bend (curves toward viewer!)
        -0.14,  # 14 extreme left apex
        +0.04,  # 15 looping into upper arm
    ])
    ring_ctrl_3d = _unproject_to_plane(proj, cam_pos, right, up, forward, ring_uv_ctrl, d_center + ring_dz)

    # Smooth periodic cubic spline along the closed ring
    tck, _ = splprep(ring_ctrl_3d.T, s=0.0, per=True, k=3)
    n_u = 200
    u_eval = np.linspace(0.0, 1.0, n_u, endpoint=False)
    centerline = np.column_stack(splev(u_eval, tck))

    # Build 3D tubular mesh
    n_phi = 36
    tube_radius = 0.125
    verts_3d, norms_3d = _build_tube_mesh(centerline, radius=tube_radius, n_phi=n_phi)

    # Exact 25 trajectory points (0..15 labeled, 16..24 unlabeled) from reference image
    pts_uv = np.array([
        [397.7, 168.9],  # 0
        [237.3, 163.7],  # 1
        [227.4, 193.4],  # 2
        [154.3, 225.9],  # 3
        [157.1, 283.1],  # 4
        [ 98.7, 245.1],  # 5
        [ 98.7, 279.9],  # 6
        [133.0, 344.3],  # 7
        [205.2, 299.9],  # 8
        [254.3, 246.9],  # 9
        [309.5, 236.0],  # 10
        [353.3, 237.7],  # 11
        [405.5, 247.7],  # 12
        [445.0, 284.0],  # 13
        [458.9, 317.2],  # 14
        [436.0, 364.0],  # 15
        [389.6, 394.8],  # 16
        [373.5, 356.0],  # 17
        [307.8, 365.5],  # 18
        [249.2, 347.7],  # 19
        [219.1, 335.6],  # 20
        [163.5, 346.3],  # 21
        [159.6, 331.9],  # 22
        [166.7, 311.2],  # 23
        [193.5, 282.8],  # 24
    ])
    # Depth relative to cube center for accurate occlusion layering vs. tube faces
    pts_dz = np.array([
        -0.30,  # 0 (front-upper-right, outside)
        +0.25,  # 1 (outside)
        +0.22,  # 2 (outside)
        +0.15,  # 3 (outside)
        +0.08,  # 4 (outside)
        +0.02,  # 5 (outside)
        +0.00,  # 6 (outside)
        -0.08,  # 7 (outside)
        -0.25,  # 8 (in front of left pinch)
        +0.34,  # 9 (top of tube)
        +0.30,  # 10 (embedded in upper tube)
        +0.32,  # 11 (embedded in upper tube)
        +0.15,  # 12 (embedded in right-upper tube)
        -0.10,  # 13 (embedded in right tube)
        -0.26,  # 14 (embedded in right tube)
        -0.40,  # 15 (front-right bottom of tube)
        -0.55,  # 16 (outside below tube, bright crisp)
        -0.52,  # 17 (front of bottom tube)
        -0.35,  # 18 (front of bottom tube)
        -0.16,  # 19 (front of bottom tube)
        +0.18,  # 20 (slightly inside translucent tube!)
        -0.35,  # 21 (front/outside bottom-left)
        -0.38,  # 22 (front/outside)
        -0.32,  # 23 (front/outside)
        +0.35,  # 24 (behind left upper bend)
    ])
    # Exact order of trajectory line segments
    # Notice in the reference image: 0->1->2->3->4->5->6->7->8->9->10->11->12->13->14->15->16->17->18->19->20->21->22->23->24
    # Wait: check 7->22->23->24 vs 7->8! Look closely at reference:
    # 7 connects to 22 (159.6,331.9) -> 23 (166.7,311.2) -> 24 (193.5,282.8); AND 8 (205.2,299.9) connects to 9!
    # Also 21 (163.5,346.3) connects up to 22 (159.6,331.9)!
    # Let's check linear sequence 0..24:
    # 7->22->23->24 is visually continuous around the pinch!
    traj_edges = [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7),
        (7, 22), (22, 23), (23, 24),
        (23, 8), (8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14), (14, 15),
        (15, 16), (16, 17), (17, 18), (18, 19), (19, 20), (20, 21), (21, 22),
    ]

    # Create figure with exact reference aspect ratio (578 x 607 -> AR = 0.9522)
    fig = plt.figure(figsize=(5.78, 6.07), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 578.0)
    ax.set_ylim(607.0, 0.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.plot([0.5, 577.5], [0.5, 606.5], marker=".", markersize=0.1, linestyle="none", color="#FFFFFF", alpha=0.01)

    # 1. Draw back cube edges behind the tube and trajectory
    back_edges = [(3, 0), (3, 2), (3, 7)]
    for i, j in back_edges:
        ax.plot(
            [cube_2d[i, 0], cube_2d[j, 0]],
            [cube_2d[i, 1], cube_2d[j, 1]],
            color="#000000", linewidth=0.72, solid_capstyle="round", zorder=1.0,
        )

    # 2. Project all tube quads & compute depth + Phong lighting
    flat_verts = verts_3d.reshape(-1, 3)
    flat_2d, flat_z = proj(flat_verts)
    quad_2d = flat_2d.reshape(n_u, n_phi, 2)
    quad_z = flat_z.reshape(n_u, n_phi)
    quad_3d = verts_3d
    quad_n3 = norms_3d

    # Lighting directions (top-left-front key light + soft camera fill)
    light_dir = np.array([-0.38, -0.52, 0.76])
    light_dir /= np.linalg.norm(light_dir)

    polys_back, colors_back, depths_back = [], [], []
    polys_front, colors_front, depths_front = [], [], []
    for iu in range(n_u):
        iu_next = (iu + 1) % n_u
        u_frac = iu / n_u
        base_u = np.array(mcolors.to_rgb(cmap(u_frac))) if cmap is not None else tube_base_default
        for ip in range(n_phi):
            ip_next = (ip + 1) % n_phi
            p_quad = np.array([
                quad_2d[iu, ip],
                quad_2d[iu_next, ip],
                quad_2d[iu_next, ip_next],
                quad_2d[iu, ip_next],
            ])
            center_3d = 0.25 * (
                quad_3d[iu, ip] + quad_3d[iu_next, ip] + quad_3d[iu_next, ip_next] + quad_3d[iu, ip_next]
            )
            n_avg = 0.25 * (
                quad_n3[iu, ip] + quad_n3[iu_next, ip] + quad_n3[iu_next, ip_next] + quad_n3[iu, ip_next]
            )
            n_avg /= np.linalg.norm(n_avg) + 1e-12
            view_dir = cam_pos - center_3d
            view_dir /= np.linalg.norm(view_dir) + 1e-12
            ndotv = float(np.dot(n_avg, view_dir))
            z_avg = 0.25 * (
                quad_z[iu, ip] + quad_z[iu_next, ip] + quad_z[iu_next, ip_next] + quad_z[iu, ip_next]
            )

            # Flip normal for back-facing translucent interior shell
            n_eff = n_avg if ndotv >= 0 else -n_avg
            ndotv_eff = abs(ndotv)
            ndotl = float(np.dot(n_eff, light_dir))
            half_vec = light_dir + view_dir
            half_vec /= np.linalg.norm(half_vec) + 1e-12
            spec = float(max(np.dot(n_eff, half_vec), 0.0) ** 14)

            rgb = _shade_color(base_u, np.array(ndotl), np.array(ndotv_eff), np.array(spec))
            if ndotv < 0:
                # Subtle deeper warm inner tone on back faces
                rgb = np.clip(rgb * 0.88, 0.0, 1.0)
                polys_back.append(p_quad)
                colors_back.append((float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0))
                depths_back.append(z_avg)
            else:
                # Luminous smooth translucent outer wall
                polys_front.append(p_quad)
                colors_front.append((float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0))
                depths_front.append(z_avg)

    # Sort back faces far -> near and rasterize into seamless offscreen buffer
    order_b = np.argsort(depths_back)[::-1]
    buf_back = _rasterize_opaque_layer(
        [polys_back[k] for k in order_b],
        [colors_back[k] for k in order_b],
        578, 607, dpi=240,
    )
    ax.imshow(
        buf_back, extent=(0.0, 578.0, 607.0, 0.0),
        interpolation="bilinear", alpha=0.40, zorder=2.0,
    )

    # 3. Trajectory segments & dots stratified into behind-tube / embedded / front-of-tube
    embedded_idx = {9, 10, 11, 12, 13, 14, 15, 20, 24}
    for a, b in traj_edges:
        is_back = (a in embedded_idx) or (b in embedded_idx)
        z_line = 2.6 if is_back else 4.2
        alpha_l = 0.72 if is_back else 0.76
        ax.plot(
            [pts_uv[a, 0], pts_uv[b, 0]],
            [pts_uv[a, 1], pts_uv[b, 1]],
            color=line_rgb, linewidth=0.95, alpha=alpha_l, solid_capstyle="round", zorder=z_line,
        )

    for idx in sorted(embedded_idx):
        _draw_3d_sphere_dot(ax, pts_uv[idx, 0], pts_uv[idx, 1], 4.2, dot_rgb, alpha=0.98, zorder=2.8)

    # Sort front faces far -> near and rasterize into seamless offscreen buffer
    order_f = np.argsort(depths_front)[::-1]
    buf_front = _rasterize_opaque_layer(
        [polys_front[k] for k in order_f],
        [colors_front[k] for k in order_f],
        578, 607, dpi=240,
    )
    ax.imshow(
        buf_front, extent=(0.0, 578.0, 607.0, 0.0),
        interpolation="bilinear", alpha=0.44, zorder=3.2,
    )

    # Unoccluded front/outer red sphere dots
    for idx in range(len(pts_uv)):
        if idx not in embedded_idx:
            _draw_3d_sphere_dot(ax, pts_uv[idx, 0], pts_uv[idx, 1], 4.2, dot_rgb, alpha=1.0, zorder=4.5)

    # 4. Draw front & outer cube wireframe edges
    front_edges = [
        (0, 1), (1, 2),  # bottom front
        (4, 5), (5, 6), (6, 7), (7, 4),  # top face
        (0, 4), (1, 5), (2, 6),  # left, front, right verticals
    ]
    for i, j in front_edges:
        ax.plot(
            [cube_2d[i, 0], cube_2d[j, 0]],
            [cube_2d[i, 1], cube_2d[j, 1]],
            color="#000000", linewidth=0.80, solid_capstyle="round", zorder=6.0,
        )

    # 5. Number labels 0..15 positioned cleanly beside each point (zero overlaps)
    label_offsets = {
        0:  (  6.0,  -8.0),
        1:  (  6.5,  -6.0),
        2:  (  6.5,  -5.5),
        3:  (  6.5,  -5.0),
        4:  (  6.0,  -6.5),
        5:  (  6.5,  -4.5),
        6:  (  6.5,  -4.5),
        7:  (  5.5,  -5.5),
        8:  (  6.5,  -5.0),
        9:  (  5.0,  -7.5),
        10: ( -1.0, -11.5),
        11: (  0.5, -11.5),
        12: (  3.5, -10.5),
        13: (  4.5,  -8.0),
        14: (  6.0,  -4.0),
        15: (  6.5,  -4.0),
    }
    for idx, (dx, dy) in label_offsets.items():
        ax.text(
            pts_uv[idx, 0] + dx,
            pts_uv[idx, 1] + dy,
            str(idx),
            fontsize=11.0,
            color="#000000",
            ha="left" if idx not in (10, 11) else "center",
            va="center",
            zorder=7.0,
        )

    # 6. Tick labels (-1, 1) and axis labels (sin θ, sin φ1, sin φ2)
    # Left vertical axis: sin θ
    ax.text(59.0, 140.0, "1", fontsize=11.5, color="#000000", ha="right", va="center", zorder=7.0)
    ax.text(72.0, 444.0, r"$-1$", fontsize=11.5, color="#000000", ha="right", va="center", zorder=7.0)
    ax.text(
        52.0, 290.0, r"$\sin\theta$",
        fontsize=14.8, color="#000000", ha="center", va="center", rotation=92.5, zorder=7.0,
    )

    # Front-left bottom edge: sin φ1
    ax.text(306.0, 558.0, "1", fontsize=11.5, color="#000000", ha="right", va="center", zorder=7.0)
    ax.text(
        180.0, 510.0, r"$\sin\phi_1$",
        fontsize=14.8, color="#000000", ha="center", va="center", rotation=-26.5, zorder=7.0,
    )

    # Front-right bottom edge: sin φ2
    ax.text(333.0, 558.0, r"$-1$", fontsize=11.5, color="#000000", ha="left", va="center", zorder=7.0)
    ax.text(529.0, 456.0, "1", fontsize=11.5, color="#000000", ha="left", va="center", zorder=7.0)
    ax.text(
        443.0, 508.0, r"$\sin\phi_2$",
        fontsize=14.8, color="#000000", ha="center", va="center", rotation=28.0, zorder=7.0,
    )

    # 7. Top-left bold subfigure panel label 'b'
    ax.text(
        41.0, 56.0, "b",
        fontsize=22.5, fontweight="bold", color="#000000",
        ha="left", va="center", zorder=8.0,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
