# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Polygon, Rectangle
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _blend_rgb(c, target, t):
    return np.clip((1.0 - t) * np.asarray(c, dtype=float) + t * np.asarray(target, dtype=float), 0.0, 1.0)


def _get_theme_config():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or cust_env)
    recolor_cmap = bool(cmap_env)

    # Exact periodic rainbow colormap matching source figure (blue -> magenta -> red -> yellow -> green -> cyan -> blue)
    ring_stops = [
        (0.00, "#0A96EC"),
        (0.16, "#2040EE"),
        (0.32, "#B01AE0"),
        (0.48, "#EF1E28"),
        (0.64, "#F6DC10"),
        (0.82, "#24D430"),
        (1.00, "#0A96EC"),
    ]
    bar_stops = [
        (0.00, "#0B9EEB"),
        (0.18, "#2246EE"),
        (0.36, "#BC1BD8"),
        (0.54, "#F01E28"),
        (0.76, "#F5DE14"),
        (1.00, "#24D22E"),
    ]
    default_ring_cmap = LinearSegmentedColormap.from_list("wave_ring", ring_stops)
    default_bar_cmap = LinearSegmentedColormap.from_list("wave_bar", bar_stops)

    cfg = {
        "k_color": _hex_to_rgb("#35DF2E"),
        "k_label": "#26C820",
        "s_color": _hex_to_rgb("#E81F1A"),
        "s_label": "#E01B16",
        "r_color": _hex_to_rgb("#1C46DF"),
        "r_label": "#183DD4",
        "surf_base": np.array([0.92, 0.92, 0.93]),
        "surf_cmap": None,
        "ring_cmap": default_ring_cmap,
        "bar_cmap": default_bar_cmap,
        "grid_color": "#5C5C60",
        "z_label": "#6C6C72",
        "recolor_mode": recolor_discrete or recolor_cmap,
    }

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = ["#2A9D8F", "#E76F51", "#264653", "#E9C46A"]
        c0 = _hex_to_rgb(pal[0])
        c1 = _hex_to_rgb(pal[1 % len(pal)])
        c2 = _hex_to_rgb(pal[2 % len(pal)])
        c3 = _hex_to_rgb(pal[3 % len(pal)])
        cfg["k_color"] = c0
        cfg["k_label"] = pal[0]
        cfg["s_color"] = c1
        cfg["s_label"] = pal[1 % len(pal)]
        cfg["r_color"] = c2
        cfg["r_label"] = pal[2 % len(pal)]
        cfg["surf_base"] = _blend_rgb(c0, [1.0, 1.0, 1.0], 0.32)
        if not recolor_cmap:
            rc = LinearSegmentedColormap.from_list(
                "pal_ring",
                [c2, c0, c3, c1, c2],
            )
            bc = LinearSegmentedColormap.from_list(
                "pal_bar",
                [c2, c0, c3, c1],
            )
            cfg["ring_cmap"] = rc
            cfg["bar_cmap"] = bc
            cfg["surf_cmap"] = LinearSegmentedColormap.from_list(
                "pal_surf",
                [_blend_rgb(c2, [0.15, 0.15, 0.2], 0.15), _blend_rgb(c0, [1.0, 1.0, 1.0], 0.35), _blend_rgb(c3, [1.0, 1.0, 1.0], 0.55)],
            )

    if recolor_cmap:
        cm = plt.get_cmap(cmap_env)
        cfg["ring_cmap"] = cm
        cfg["bar_cmap"] = cm
        cfg["surf_cmap"] = cm
        if not recolor_discrete:
            cfg["k_color"] = np.array(cm(0.75)[:3])
            cfg["s_color"] = np.array(cm(0.25)[:3])
            cfg["r_color"] = np.array(cm(0.50)[:3])
            cfg["k_label"] = matplotlib.colors.to_hex(cfg["k_color"])
            cfg["s_label"] = matplotlib.colors.to_hex(cfg["s_color"])
            cfg["r_label"] = matplotlib.colors.to_hex(cfg["r_color"])

    return cfg


class Camera3D:
    """Right-handed perspective camera projecting 3D points to 2D panel coordinates."""

    def __init__(self, eye, target=(0.0, 0.0, 0.0), up=(0.0, 0.0, 1.0),
                 fov_dist=11.0, scale=1.0, offset=(0.0, 0.0), roll_deg=0.0):
        self.eye = np.asarray(eye, dtype=float)
        self.target = np.asarray(target, dtype=float)
        self.fov_dist = float(fov_dist)
        self.scale = float(scale)
        self.offset = np.asarray(offset, dtype=float)

        fwd = self.target - self.eye
        fwd = fwd / np.linalg.norm(fwd)
        up_v = np.asarray(up, dtype=float)
        right = np.cross(fwd, up_v)
        right = right / np.linalg.norm(right)
        up_o = np.cross(right, fwd)
        up_o = up_o / np.linalg.norm(up_o)

        if abs(roll_deg) > 1e-6:
            th = np.deg2rad(roll_deg)
            c, s = np.cos(th), np.sin(th)
            right_r = c * right + s * up_o
            up_r = -s * right + c * up_o
            right, up_o = right_r, up_r

        self.fwd = fwd
        self.right = right
        self.up = up_o

    def project(self, pts):
        pts = np.asarray(pts, dtype=float)
        orig_shape = pts.shape[:-1]
        p = pts.reshape(-1, 3) - self.eye
        depth = p @ self.fwd
        xr = p @ self.right
        yu = p @ self.up
        persp = self.fov_dist / np.clip(depth, 0.4, None)
        sx = xr * persp * self.scale + self.offset[0]
        sy = yu * persp * self.scale + self.offset[1]
        return sx.reshape(orig_shape), sy.reshape(orig_shape), depth.reshape(orig_shape)


def _is_in_front_of_surface(pts, cam, surf_fn, xlim, ylim, n_steps=26, eps=0.055):
    """Ray-march from eye to each 3D point to test visibility against z = surf_fn(x, y)."""
    pts = np.asarray(pts, dtype=float)
    orig_shape = pts.shape[:-1]
    p = pts.reshape(-1, 3)
    ts = np.linspace(0.08, 0.985, n_steps)
    occluded = np.zeros(len(p), dtype=bool)
    x0, x1 = xlim
    y0, y1 = ylim
    for t in ts:
        q = cam.eye[None, :] + t * (p - cam.eye[None, :])
        inside = (q[:, 0] >= x0) & (q[:, 0] <= x1) & (q[:, 1] >= y0) & (q[:, 1] <= y1)
        if not np.any(inside):
            continue
        zq = surf_fn(q[inside, 0], q[inside, 1])
        # Ray passes under surface while moving toward point -> occluded by surface
        hit = q[inside, 2] < (zq - eps)
        if np.any(hit):
            idx = np.nonzero(inside)[0][hit]
            occluded[idx] = True
    return (~occluded).reshape(orig_shape)


def _build_surface_collections(X, Y, Z, cam, cfg, light_dir, alpha=0.80,
                               ambient=0.52, diffuse=0.44, spec_pow=18.0, spec_gain=0.14):
    sx, sy, depth = cam.project(np.stack([X, Y, Z], axis=-1))

    # Vertex normals via central differences
    dx_x = np.gradient(X, axis=0)
    dx_y = np.gradient(Y, axis=0)
    dx_z = np.gradient(Z, axis=0)
    dy_x = np.gradient(X, axis=1)
    dy_y = np.gradient(Y, axis=1)
    dy_z = np.gradient(Z, axis=1)
    tu = np.stack([dx_x, dx_y, dx_z], axis=-1)
    tv = np.stack([dy_x, dy_y, dy_z], axis=-1)
    nrm = np.cross(tu, tv)
    nlen = np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = nrm / np.clip(nlen, 1e-8, None)
    # Ensure upward orientation
    flip = nrm[..., 2] < 0
    nrm[flip] *= -1.0

    # Average quad properties
    nv = 0.25 * (nrm[:-1, :-1] + nrm[1:, :-1] + nrm[:-1, 1:] + nrm[1:, 1:])
    nv /= np.clip(np.linalg.norm(nv, axis=-1, keepdims=True), 1e-8, None)
    qc = 0.25 * (
        np.stack([X[:-1, :-1], Y[:-1, :-1], Z[:-1, :-1]], axis=-1)
        + np.stack([X[1:, :-1], Y[1:, :-1], Z[1:, :-1]], axis=-1)
        + np.stack([X[:-1, 1:], Y[:-1, 1:], Z[:-1, 1:]], axis=-1)
        + np.stack([X[1:, 1:], Y[1:, 1:], Z[1:, 1:]], axis=-1)
    )
    qd = 0.25 * (depth[:-1, :-1] + depth[1:, :-1] + depth[:-1, 1:] + depth[1:, 1:])

    ld = np.asarray(light_dir, dtype=float)
    ld = ld / np.linalg.norm(ld)
    vdir = cam.eye[None, None, :] - qc
    vdir /= np.clip(np.linalg.norm(vdir, axis=-1, keepdims=True), 1e-8, None)

    ndotl = np.clip(np.sum(nv * ld[None, None, :], axis=-1), 0.0, 1.0)
    # Secondary soft fill light from opposite side for rich crease definition
    ld2 = np.array([-ld[0] * 0.5, ld[1] * 0.8, 0.9])
    ld2 /= np.linalg.norm(ld2)
    fill = np.clip(np.sum(nv * ld2[None, None, :], axis=-1), 0.0, 1.0) * 0.16

    hvec = ld[None, None, :] + vdir
    hvec /= np.clip(np.linalg.norm(hvec, axis=-1, keepdims=True), 1e-8, None)
    spec = np.clip(np.sum(nv * hvec, axis=-1), 0.0, 1.0) ** spec_pow * spec_gain

    zmin, zmax = float(np.min(Z)), float(np.max(Z))
    zn = (qc[..., 2] - zmin) / max(zmax - zmin, 1e-6)
    shade = np.clip(ambient + diffuse * ndotl + fill + spec - 0.12 * (1.0 - zn), 0.28, 1.0)

    # Sort back-to-front
    ny, nx = qd.shape
    verts = np.stack([
        np.stack([sx[:-1, :-1], sy[:-1, :-1]], axis=-1),
        np.stack([sx[1:, :-1], sy[1:, :-1]], axis=-1),
        np.stack([sx[1:, 1:], sy[1:, 1:]], axis=-1),
        np.stack([sx[:-1, 1:], sy[1:, 1:]], axis=-1),
    ], axis=2).reshape(-1, 4, 2)

    order = np.argsort(qd.reshape(-1))[::-1]
    verts_s = verts[order]
    shade_s = shade.reshape(-1)[order]
    zn_s = zn.reshape(-1)[order]

    if cfg["surf_cmap"] is not None:
        base_cols = cfg["surf_cmap"](0.12 + 0.78 * zn_s)[:, :3]
        face_rgb = np.clip(base_cols * (0.48 + 0.62 * shade_s[:, None]), 0.0, 1.0)
    else:
        face_rgb = np.clip(cfg["surf_base"][None, :] * shade_s[:, None], 0.0, 1.0)
    face_rgba = np.concatenate([face_rgb, np.full((len(face_rgb), 1), alpha)], axis=1)

    poly = PolyCollection(verts_s, facecolors=face_rgba, edgecolors=face_rgba, linewidths=0.18, antialiased=True)
    return poly


def _draw_surface_grid(ax, X, Y, Z, cam, step_x=4, step_y=4, color="#5A5A5E", lw=0.48, alpha=0.42):
    sx, sy, _ = cam.project(np.stack([X, Y, Z], axis=-1))
    segs = []
    for i in range(0, X.shape[0], step_x):
        segs.append(np.column_stack([sx[i, :], sy[i, :]]))
    for j in range(0, X.shape[1], step_y):
        segs.append(np.column_stack([sx[:, j], sy[:, j]]))
    lc = LineCollection(segs, colors=color, linewidths=lw, linestyles=(0, (2.2, 2.0)), alpha=alpha, zorder=4)
    ax.add_collection(lc)

    # Subtle outer boundary outline for sharp Nature edge polish
    edge_segs = [
        np.column_stack([sx[0, :], sy[0, :]]),
        np.column_stack([sx[-1, :], sy[-1, :]]),
        np.column_stack([sx[:, 0], sy[:, 0]]),
        np.column_stack([sx[:, -1], sy[:, -1]]),
    ]
    ec = LineCollection(edge_segs, colors="#58585C", linewidths=0.58, alpha=0.58, zorder=4.2)
    ax.add_collection(ec)


def _draw_glossy_arrow_2d(ax, p0, p1, color_rgb, shaft_lw=3.2, head_len=0.055, head_w=0.028,
                          alpha=1.0, zorder=10, edge_dark=0.35, highlight=True, round_cap=True):
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    vec = p1 - p0
    dist = float(np.linalg.norm(vec))
    if dist < 1e-6:
        return
    u = vec / dist
    n = np.array([-u[1], u[0]])
    hl = min(head_len, dist * 0.62)
    base = p1 - u * hl

    dark_col = _blend_rgb(color_rgb, [0.05, 0.05, 0.08], edge_dark)
    light_col = _blend_rgb(color_rgb, [1.0, 1.0, 1.0], 0.62)
    mid_col = np.asarray(color_rgb, dtype=float)

    cap = "round" if round_cap else "butt"
    # Outer dark border for crisp 3D cylinder silhouette
    ax.plot([p0[0], base[0]], [p0[1], base[1]], color=dark_col, lw=shaft_lw + 0.9,
            solid_capstyle=cap, alpha=alpha * 0.9, zorder=zorder)
    # Main saturated body
    ax.plot([p0[0], base[0]], [p0[1], base[1]], color=mid_col, lw=shaft_lw,
            solid_capstyle=cap, alpha=alpha, zorder=zorder + 0.02)
    if highlight:
        off = n * (shaft_lw * 0.0018)
        ax.plot([p0[0] + off[0], base[0] + off[0]], [p0[1] + off[1], base[1] + off[1]],
                color=light_col, lw=max(0.7, shaft_lw * 0.30),
                solid_capstyle=cap, alpha=alpha * 0.72, zorder=zorder + 0.04)

    # Conical arrowhead polygon
    tip = p1
    left_pt = base + n * (head_w * 0.5)
    right_pt = base - n * (head_w * 0.5)
    # Slight concave base gives sleek Nature vector feel
    mid_base = base + u * (hl * 0.14)
    poly = Polygon([tip, left_pt, mid_base, right_pt], closed=True,
                   facecolor=mid_col, edgecolor=dark_col, lw=0.42, alpha=alpha, zorder=zorder + 0.06)
    ax.add_patch(poly)
    if highlight:
        # Half-side highlight facet on cone
        facet = Polygon([tip, left_pt, mid_base], closed=True,
                        facecolor=light_col, edgecolor="none", alpha=alpha * 0.36, zorder=zorder + 0.07)
        ax.add_patch(facet)


def _draw_glossy_sphere(ax, pt, radius, color_rgb, alpha=1.0, zorder=12):
    dark = _blend_rgb(color_rgb, [0.05, 0.05, 0.08], 0.45)
    light = _blend_rgb(color_rgb, [1.0, 1.0, 1.0], 0.75)
    ax.add_patch(Circle(pt, radius, facecolor=color_rgb, edgecolor=dark, lw=0.45, alpha=alpha, zorder=zorder))
    ax.add_patch(Circle((pt[0] - radius * 0.28, pt[1] + radius * 0.30), radius * 0.33,
                        facecolor=light, edgecolor="none", alpha=alpha * 0.85, zorder=zorder + 0.05))


def _draw_axis_3d(ax, p_start, p_end, cam, surf_fn, xlim, ylim, head_len=0.050, head_w=0.021, lw=1.25):
    ts = np.linspace(0.0, 1.0, 120)
    pts = np.asarray(p_start)[None, :] * (1 - ts[:, None]) + np.asarray(p_end)[None, :] * ts[:, None]
    sx, sy, _ = cam.project(pts)
    vis = _is_in_front_of_surface(pts, cam, surf_fn, xlim, ylim)

    segs_back, segs_front = [], []
    for i in range(len(ts) - 1):
        seg = [[sx[i], sy[i]], [sx[i + 1], sy[i + 1]]]
        if vis[i] and vis[i + 1]:
            segs_front.append(seg)
        else:
            segs_back.append(seg)
    if segs_back:
        ax.add_collection(LineCollection(segs_back, colors="#3C3C40", linewidths=lw * 0.92, alpha=0.42, zorder=2.2))
    if segs_front:
        ax.add_collection(LineCollection(segs_front, colors="#08080A", linewidths=lw, alpha=1.0, zorder=9.0))

    # Arrowhead at end
    p0_2d = np.array([sx[-3], sy[-3]])
    p1_2d = np.array([sx[-1], sy[-1]])
    vec = p1_2d - p0_2d
    dist = np.linalg.norm(vec)
    if dist > 1e-6:
        u = vec / dist
        n = np.array([-u[1], u[0]])
        base = p1_2d - u * head_len
        poly = Polygon([p1_2d, base + n * head_w * 0.5, base + u * (head_len * 0.14), base - n * head_w * 0.5],
                       closed=True, facecolor="#08080A", edgecolor="#08080A", lw=0.3,
                       alpha=1.0 if vis[-1] else 0.48, zorder=9.2 if vis[-1] else 2.3)
        ax.add_patch(poly)


def _draw_wave_vector_3d(ax, p_start, p_end, cam, surf_fn, xlim, ylim, color_rgb,
                         shaft_lw=4.0, head_len=0.072, head_w=0.042, front_only_override=None):
    ts = np.linspace(0.0, 1.0, 80)
    pts = np.asarray(p_start)[None, :] * (1 - ts[:, None]) + np.asarray(p_end)[None, :] * ts[:, None]
    sx, sy, _ = cam.project(pts)
    if front_only_override is None:
        vis = _is_in_front_of_surface(pts, cam, surf_fn, xlim, ylim)
    else:
        vis = np.full(len(ts), bool(front_only_override))

    # Draw split shaft segments
    p_tip = np.array([sx[-1], sy[-1]])
    u_dir = p_tip - np.array([sx[-3], sy[-3]])
    u_len = np.linalg.norm(u_dir)
    if u_len < 1e-6:
        return
    u = u_dir / u_len
    n = np.array([-u[1], u[0]])

    # Find shaft end index right before arrowhead
    dists = np.hypot(sx - p_tip[0], sy - p_tip[1])
    head_cut = np.argmax(dists <= head_len * 0.88)
    if head_cut <= 2:
        head_cut = len(ts) - 5

    # Group contiguous front/back runs
    dark_col = _blend_rgb(color_rgb, [0.05, 0.10, 0.05], 0.36)
    light_col = _blend_rgb(color_rgb, [1.0, 1.0, 1.0], 0.65)
    off = n * (shaft_lw * 0.0018)

    i = 0
    while i < head_cut:
        v_flag = vis[i]
        j = i + 1
        while j <= head_cut and vis[j] == v_flag:
            j += 1
        xs = sx[i:j + 1]
        ys = sy[i:j + 1]
        al = 0.98 if v_flag else 0.38
        zo = 11.2 if v_flag else 2.4
        ax.plot(xs, ys, color=dark_col, lw=shaft_lw + 1.0, solid_capstyle="round", alpha=al * 0.85, zorder=zo)
        ax.plot(xs, ys, color=color_rgb, lw=shaft_lw, solid_capstyle="round", alpha=al, zorder=zo + 0.02)
        ax.plot(xs + off[0], ys + off[1], color=light_col, lw=shaft_lw * 0.32,
                solid_capstyle="round", alpha=al * 0.72, zorder=zo + 0.04)
        i = j

    # Conical arrowhead
    al_h = 0.99 if vis[-1] else 0.42
    zo_h = 11.4 if vis[-1] else 2.5
    base = p_tip - u * head_len
    mid_base = base + u * (head_len * 0.14)
    left_pt = base + n * (head_w * 0.5)
    right_pt = base - n * (head_w * 0.5)
    ax.add_patch(Polygon([p_tip, left_pt, mid_base, right_pt], closed=True,
                         facecolor=color_rgb, edgecolor=dark_col, lw=0.45, alpha=al_h, zorder=zo_h))
    ax.add_patch(Polygon([p_tip, left_pt, mid_base], closed=True,
                         facecolor=light_col, edgecolor="none", alpha=al_h * 0.42, zorder=zo_h + 0.02))


def _draw_orbit_unit(ax, center, R_vec, S_vec, cam, surf_fn, xlim, ylim, cfg,
                     n_pts=140, phase_shift=0.0, ring_lw=2.85, arrow_lw=2.25,
                     force_front=None, center_dot_r=0.0115, tip_dot_r=0.0105,
                     r_head=(0.044, 0.023), s_head=(0.048, 0.026), s_scale=1.0,
                     ring_scale=1.0, cmap_dir=1.0):
    """Draw 3D rainbow elliptical trajectory R(r,t) + blue R(r,0) vector + red S(r) vector."""
    center = np.asarray(center, dtype=float)
    Re = np.real(R_vec) * ring_scale
    Im = np.imag(R_vec) * ring_scale
    S_vec = np.asarray(S_vec, dtype=float) * s_scale

    ts = np.linspace(0.0, 2.0 * np.pi, n_pts + 1)
    # R(t) = Re[R_vec * exp(-i t)] = Re cos t + Im sin t
    ring_pts = center[None, :] + np.cos(ts)[:, None] * Re[None, :] + np.sin(ts)[:, None] * Im[None, :]
    sx, sy, _ = cam.project(ring_pts)

    if force_front is None:
        vis = _is_in_front_of_surface(ring_pts, cam, surf_fn, xlim, ylim, eps=0.045)
    else:
        vis = np.full(len(ts), bool(force_front))

    # Build segments colored smoothly by periodic rainbow colormap
    phase_u = ((cmap_dir * (ts[:-1] / (2.0 * np.pi))) + phase_shift) % 1.0
    cols = cfg["ring_cmap"](phase_u)

    segs_back, cols_back = [], []
    segs_front, cols_front = [], []
    for i in range(n_pts):
        seg = [[sx[i], sy[i]], [sx[i + 1], sy[i + 1]]]
        if vis[i] and vis[i + 1]:
            segs_front.append(seg)
            cols_front.append(cols[i])
        else:
            segs_back.append(seg)
            cols_back.append(cols[i])

    # Back segments (drawn underneath the translucent wave surface)
    if segs_back:
        cb = np.array(cols_back)
        cb_edge = np.column_stack([cb[:, :3] * 0.45, np.full(len(cb), 0.36)])
        cb_main = np.column_stack([cb[:, :3], np.full(len(cb), 0.44)])
        ax.add_collection(LineCollection(segs_back, colors=cb_edge, linewidths=ring_lw + 0.9,
                                         capstyle="round", zorder=2.5))
        ax.add_collection(LineCollection(segs_back, colors=cb_main, linewidths=ring_lw,
                                         capstyle="round", zorder=2.6))

    # Front segments (vivid glossy 3D tube above wave surface)
    if segs_front:
        cf = np.array(cols_front)
        cf_edge = np.column_stack([cf[:, :3] * 0.42, np.full(len(cf), 0.92)])
        cf_main = np.column_stack([cf[:, :3], np.full(len(cf), 0.99)])
        cf_hi = np.column_stack([np.clip(cf[:, :3] * 0.48 + 0.52, 0.0, 1.0), np.full(len(cf), 0.52)])
        ax.add_collection(LineCollection(segs_front, colors=cf_edge, linewidths=ring_lw + 1.1,
                                         capstyle="round", zorder=7.8))
        ax.add_collection(LineCollection(segs_front, colors=cf_main, linewidths=ring_lw,
                                         capstyle="round", zorder=8.0))
        ax.add_collection(LineCollection(segs_front, colors=cf_hi, linewidths=max(0.7, ring_lw * 0.28),
                                         capstyle="round", zorder=8.2))

    # Center point, R(0) vector, S vector projection
    c2x, c2y, _ = cam.project(center)
    r_tip_3d = center + Re
    s_tip_3d = center + S_vec
    rx, ry, _ = cam.project(r_tip_3d)
    sx_t, sy_t, _ = cam.project(s_tip_3d)

    c_front = bool(force_front) if force_front is not None else bool(_is_in_front_of_surface(center, cam, surf_fn, xlim, ylim, eps=0.05))
    r_front = bool(force_front) if force_front is not None else bool(_is_in_front_of_surface(r_tip_3d, cam, surf_fn, xlim, ylim, eps=0.05))
    s_front = bool(force_front) if force_front is not None else bool(_is_in_front_of_surface(s_tip_3d, cam, surf_fn, xlim, ylim, eps=0.05))

    # Center gray glossy bead
    _draw_glossy_sphere(ax, (c2x, c2y), center_dot_r, np.array([0.36, 0.36, 0.39]),
                        alpha=0.98 if c_front else 0.42, zorder=8.8 if c_front else 2.75)

    # Blue R(x,y,0) arrow from center to blue dot on ring
    r_vis = c_front or r_front
    _draw_glossy_arrow_2d(ax, (c2x, c2y), (rx, ry), cfg["r_color"],
                          shaft_lw=arrow_lw, head_len=r_head[0], head_w=r_head[1],
                          alpha=0.99 if r_vis else 0.42, zorder=9.1 if r_vis else 2.8)
    _draw_glossy_sphere(ax, (rx, ry), tip_dot_r, cfg["r_color"],
                        alpha=0.99 if r_front else 0.45, zorder=9.4 if r_front else 2.85)

    # Red S(x,y) spin arrow perpendicular to orbital ellipse
    s_vis = c_front or s_front
    _draw_glossy_arrow_2d(ax, (c2x, c2y), (sx_t, sy_t), cfg["s_color"],
                          shaft_lw=arrow_lw + 0.15, head_len=s_head[0], head_w=s_head[1],
                          alpha=0.99 if s_vis else 0.40, zorder=9.5 if s_vis else 2.85)


def _draw_colorbar(ax, x0, y0, width, height, cmap, lw=0.45):
    """Draw smooth horizontal colorbar without altering axes aspect ratio."""
    n = 128
    xs = np.linspace(x0, x0 + width, n + 1)
    u = np.linspace(0.0, 1.0, n)
    cols = cmap(u)
    verts = np.array([
        [[xs[i], y0], [xs[i + 1], y0], [xs[i + 1], y0 + height], [xs[i], y0 + height]]
        for i in range(n)
    ])
    pc = PolyCollection(verts, facecolors=cols, edgecolors=cols, linewidths=0.25, antialiased=False, zorder=14)
    ax.add_collection(pc)
    ax.add_patch(Rectangle((x0, y0), width, height, facecolor="none",
                           edgecolor="#505056", lw=lw, zorder=14.2))


def _render_panel_a(ax, cfg):
    W = 1.64
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Panel label & localized title
    ax.text(0.014, 0.968, "a", fontsize=14.5, fontweight="bold", color="#0A0A0C",
            ha="left", va="top", zorder=20)
    ax.text(0.145, 0.960, "平面波", fontsize=12.8, color="#121216",
            ha="left", va="top", zorder=20)

    # Plane wave surface: z(x,y) = A * cos(k * x + phi)
    k = 1.92
    A = 0.34
    phi = -0.58

    def surf_a(x, y):
        return A * np.cos(k * x + phi)

    # Camera tuned to match exact x/y/z axis projection and keep ALL 6 rings wide open
    cam = Camera3D(
        eye=(5.30, -3.15, 2.65),
        target=(0.0, -0.05, 0.12),
        fov_dist=8.6,
        scale=0.148,
        offset=(0.825, 0.445),
        roll_deg=-4.5,
    )

    xlim = (-2.95, 2.95)
    ylim = (-2.75, 2.75)
    xs = np.linspace(xlim[0], xlim[1], 92)
    ys = np.linspace(ylim[0], ylim[1], 68)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = surf_a(X, Y)

    # Semi-transparent shaded wave surface
    poly = _build_surface_collections(
        X, Y, Z, cam, cfg, light_dir=(0.45, 0.65, 1.35),
        alpha=0.79, ambient=0.58, diffuse=0.40, spec_pow=16.0, spec_gain=0.14,
    )
    poly.set_zorder(3.5)
    ax.add_collection(poly)
    _draw_surface_grid(ax, X, Y, Z, cam, step_x=4, step_y=4, color="#68686E", lw=0.44, alpha=0.42)

    # Coordinate axes (x, y, z) kept strictly inside frame
    _draw_axis_3d(ax, (-2.35, 0.0, 0.0), (2.52, 0.0, 0.0), cam, surf_a, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)
    _draw_axis_3d(ax, (0.0, -1.95, 0.0), (0.0, 2.55, 0.0), cam, surf_a, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)
    _draw_axis_3d(ax, (0.0, 0.0, -0.05), (0.0, 0.0, 2.12), cam, surf_a, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)

    # Axis labels
    px, py, _ = cam.project(np.array([2.76, 0.0, -0.08]))
    ax.text(px, py, "$x$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)
    px, py, _ = cam.project(np.array([0.0, 2.78, -0.06]))
    ax.text(px, py, "$y$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)
    px, py, _ = cam.project(np.array([-0.14, 0.14, 2.15]))
    ax.text(px, py, "$z$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)

    # Green wavevector k arrow pointing along +x
    _draw_wave_vector_3d(ax, (-1.95, -0.58, 0.88), (-0.18, -0.58, 0.88), cam, surf_a, xlim, ylim,
                         cfg["k_color"], shaft_lw=4.4, head_len=0.078, head_w=0.045, front_only_override=True)
    kx, ky, _ = cam.project(np.array([-0.92, -0.28, 1.08]))
    ax.text(kx, ky, r"$\mathbf{k}$", fontsize=12.2, fontweight="bold", color=cfg["k_label"],
            ha="center", va="center", zorder=18)

    # 6 plane-wave orbital trajectories: 2 rows (y = -1.62, +1.35) x 3 positions along x
    r_amp = 0.50
    x_positions = [-1.35, 0.25, 1.78]
    y_positions = [-1.62, 1.35]
    phases = [np.pi + 0.18, 0.12, np.pi + 0.18]
    force_flags = [True, False, True]

    for yi_idx, y0 in enumerate(y_positions):
        for xi_idx, (x0, th0) in enumerate(zip(x_positions, phases)):
            z0 = surf_a(x0, y0)
            z_center = z0 + 0.34
            # For wave propagating in +x: R(r) = r_amp * e^{i th0} * (i x_hat + z_hat)
            R_vec = r_amp * np.exp(1j * th0) * np.array([1j, 0.0, 1.0])
            # Spin vector S strictly along +y
            S_vec = np.array([0.0, 0.78, 0.0])
            ps = 0.10 + (th0 / (2.0 * np.pi))
            _draw_orbit_unit(
                ax, (x0, y0, z_center), R_vec, S_vec, cam, surf_a, xlim, ylim, cfg,
                phase_shift=ps, ring_lw=2.95, arrow_lw=2.3,
                force_front=force_flags[xi_idx],
                center_dot_r=0.0130, tip_dot_r=0.0118,
                r_head=(0.046, 0.025), s_head=(0.050, 0.027),
                cmap_dir=-1.0,
            )

    # Annotations for Panel a cleanly separated from arrows & orbits
    _draw_colorbar(ax, 0.155, 0.720, 0.305, 0.019, cfg["bar_cmap"], lw=0.45)
    ax.text(0.307, 0.748, r"$\mathcal{R}(x, y, t)$", fontsize=11.0, color="#141418",
            ha="center", va="bottom", zorder=20)

    # Red S(x,y) label positioned cleanly above the back-left red arrow
    ax.text(0.455, 0.625, r"$\mathbf{S}(x, y)$", fontsize=10.8, color=cfg["s_label"],
            ha="left", va="bottom", zorder=20)
    # Blue R(x,y,0) label left of the back-left blue arrow
    ax.text(0.215, 0.495, r"$\mathcal{R}(x, y, 0)$", fontsize=10.8, color=cfg["r_label"],
            ha="center", va="center", zorder=20)
    # Gray Z(x,y,0) label near bottom-left surface
    ax.text(0.225, 0.125, r"$\mathcal{Z}(x, y, 0)$", fontsize=11.2, color=cfg["z_label"],
            ha="center", va="center", zorder=20)


def _render_panel_b(ax, cfg):
    W = 1.62
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Panel label & localized title
    ax.text(0.012, 0.968, "b", fontsize=14.5, fontweight="bold", color="#0A0A0C",
            ha="left", va="top", zorder=20)
    ax.text(0.145, 0.960, "干涉场", fontsize=12.8, color="#121216",
            ha="left", va="top", zorder=20)

    # Three-wave symmetric interference field: k1 + k2 + k3 = 0
    k_mag = 1.60
    A_wave = 0.25
    k_dirs = [
        np.array([0.5, 0.8660254]),
        np.array([0.5, -0.8660254]),
        np.array([-1.0, 0.0]),
    ]
    k_vecs = [k_mag * d for d in k_dirs]
    phis = [0.65, -0.45, -0.10]

    def surf_b(x, y):
        z = np.zeros_like(x, dtype=float)
        for kv, ph in zip(k_vecs, phis):
            z = z + A_wave * np.cos(kv[0] * x + kv[1] * y + ph)
        return z

    def field_R_S(x0, y0):
        R_tilde = np.zeros(3, dtype=complex)
        for kd, kv, ph in zip(k_dirs, k_vecs, phis):
            e_phase = np.exp(1j * (kv[0] * x0 + kv[1] * y0 + ph))
            R_tilde += e_phase * np.array([1j * kd[0], 1j * kd[1], 1.0])
        S = np.imag(np.cross(np.conj(R_tilde), R_tilde))
        nS = np.linalg.norm(S)
        if nS > 1e-8:
            S = S / nS
        return R_tilde, S

    cam = Camera3D(
        eye=(5.50, -2.75, 2.62),
        target=(0.05, 0.05, 0.10),
        fov_dist=8.4,
        scale=0.156,
        offset=(0.805, 0.440),
        roll_deg=-3.2,
    )

    xlim = (-2.85, 2.85)
    ylim = (-2.85, 2.85)
    xs = np.linspace(xlim[0], xlim[1], 92)
    ys = np.linspace(ylim[0], ylim[1], 92)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = surf_b(X, Y)

    poly = _build_surface_collections(
        X, Y, Z, cam, cfg, light_dir=(0.40, 0.55, 1.35),
        alpha=0.79, ambient=0.56, diffuse=0.42, spec_pow=18.0, spec_gain=0.14,
    )
    poly.set_zorder(3.5)
    ax.add_collection(poly)
    _draw_surface_grid(ax, X, Y, Z, cam, step_x=5, step_y=5, color="#5C5C62", lw=0.44, alpha=0.42)

    # Coordinate axes (x, y, z) kept strictly inside frame
    _draw_axis_3d(ax, (-0.15, 0.0, 0.0), (2.52, 0.0, 0.0), cam, surf_b, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)
    _draw_axis_3d(ax, (0.0, -0.10, 0.0), (0.0, 2.65, 0.0), cam, surf_b, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)
    _draw_axis_3d(ax, (0.0, 0.0, 0.0), (0.0, 0.0, 2.15), cam, surf_b, xlim, ylim, head_len=0.052, head_w=0.023, lw=1.35)

    px, py, _ = cam.project(np.array([2.74, -0.04, -0.08]))
    ax.text(px, py, "$x$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)
    px, py, _ = cam.project(np.array([0.0, 2.86, -0.04]))
    ax.text(px, py, "$y$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)
    px, py, _ = cam.project(np.array([-0.14, 0.05, 2.18]))
    ax.text(px, py, "$z$", fontsize=12.5, style="italic", color="#101014", ha="center", va="center", zorder=18)

    # Three green wavevector arrows k1, k2, k3
    _draw_wave_vector_3d(ax, (-0.18, -2.42, 0.56), (0.58, -1.10, 0.56), cam, surf_b, xlim, ylim,
                         cfg["k_color"], shaft_lw=4.4, head_len=0.078, head_w=0.045, front_only_override=True)
    k1x, k1y, _ = cam.project(np.array([0.32, -2.08, 0.16]))
    ax.text(k1x, k1y, r"$\mathbf{k}_1$", fontsize=11.8, fontweight="bold", color=cfg["k_label"],
            ha="center", va="center", zorder=18)

    _draw_wave_vector_3d(ax, (-1.75, 1.88, 0.72), (-0.90, 0.42, 0.72), cam, surf_b, xlim, ylim,
                         cfg["k_color"], shaft_lw=4.4, head_len=0.078, head_w=0.045, front_only_override=True)
    k2x, k2y, _ = cam.project(np.array([-1.32, 1.65, 0.38]))
    ax.text(k2x, k2y, r"$\mathbf{k}_2$", fontsize=11.8, fontweight="bold", color=cfg["k_label"],
            ha="center", va="center", zorder=18)

    _draw_wave_vector_3d(ax, (2.25, 0.18, 0.22), (0.82, 0.18, 0.22), cam, surf_b, xlim, ylim,
                         cfg["k_color"], shaft_lw=4.4, head_len=0.078, head_w=0.045, front_only_override=True)
    k3x, k3y, _ = cam.project(np.array([1.68, 0.62, 0.16]))
    ax.text(k3x, k3y, r"$\mathbf{k}_3$", fontsize=11.8, fontweight="bold", color=cfg["k_label"],
            ha="center", va="center", zorder=18)

    # 4 representative 3D elliptical orbits in the interference field
    # Top-center crest orbit uses an open tilted orientation matching the large halo in original b
    orbit_specs = [
        ((-0.82, -1.35), 0.36, 0.35, 0.78, 2.35, True, False),
        ((-1.05, 0.50), 0.56, 0.40, 0.72, 0.78, True, True),
        ((1.22, -0.78), 0.40, 0.38, 0.80, 3.85, True, False),
        ((0.40, 1.98), 0.36, 0.36, 0.82, 5.20, True, False),
    ]

    for (x0, y0), z_lift, r_sc, s_sc, p_rot, f_front, open_crest in orbit_specs:
        z0 = surf_b(x0, y0)
        if open_crest:
            # Open halo facing viewer on central interference crest (with S pointing down-left toward origin)
            R_tilde = np.array([0.30, 0.90, 0.32]) + 1j * np.array([-0.38, -0.10, 0.92])
            S_dir = np.array([-0.55, -0.35, -0.58])
            S_dir = S_dir / np.linalg.norm(S_dir)
        else:
            R_tilde, S_dir = field_R_S(x0, y0)
        rmax = np.sqrt(np.max(np.sum(np.abs(np.real(R_tilde * np.exp(-1j * np.linspace(0, 2 * np.pi, 64))[:, None])) ** 2, axis=1)))
        if rmax > 1e-6:
            R_tilde = R_tilde / rmax
        R_rot = R_tilde * np.exp(-1j * p_rot)
        _draw_orbit_unit(
            ax, (x0, y0, z0 + z_lift), R_rot, S_dir, cam, surf_b, xlim, ylim, cfg,
            phase_shift=p_rot / (2.0 * np.pi),
            ring_lw=3.15, arrow_lw=2.45,
            force_front=f_front,
            center_dot_r=0.0132, tip_dot_r=0.0120,
            r_head=(0.050, 0.026), s_head=(0.054, 0.028),
            s_scale=s_sc, ring_scale=r_sc * 1.62,
            cmap_dir=-1.0,
        )

    # Annotations for Panel b cleanly separated from orbits & arrows
    _draw_colorbar(ax, 0.365, 0.790, 0.305, 0.019, cfg["bar_cmap"], lw=0.45)
    ax.text(0.518, 0.818, r"$\mathcal{R}(x, y, t)$", fontsize=11.0, color="#141418",
            ha="center", va="bottom", zorder=20)
    ax.text(0.185, 0.725, r"$\mathcal{Z}(x, y, 0)$", fontsize=11.2, color=cfg["z_label"],
            ha="center", va="center", zorder=20)
    ax.text(0.878, 0.445, r"$\mathbf{S}(x, y)$", fontsize=10.8, color=cfg["s_label"],
            ha="left", va="bottom", zorder=20)
    ax.text(0.845, 0.055, r"$\mathcal{R}(x, y, 0)$", fontsize=10.8, color=cfg["r_label"],
            ha="center", va="center", zorder=20)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cfg = _get_theme_config()

    # Exact aspect ratio matching 1532 x 482 (AR = 3.178)
    fig = plt.figure(figsize=(12.71, 4.00), facecolor="#FFFFFF")

    # Invisible full-figure frame anchors to lock exact AR under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.02)

    # Panel a (left half) and Panel b (right half) matching true AR ~ 1.64 / 1.62
    ax_a = fig.add_axes([0.000, 0.00, 0.516, 1.00])
    ax_b = fig.add_axes([0.492, 0.00, 0.508, 1.00])

    _render_panel_a(ax_a, cfg)
    _render_panel_b(ax_b, cfg)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
