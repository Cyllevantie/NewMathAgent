# -*- coding: utf-8 -*-
"""
d00568: 半透明六方对称域与 3D 极化等值面组合图 (Nature 风格 1:1 纯代码复刻)
使用纯 NumPy 3D 光线/Z-buffer 软渲染引擎实现无伪影的半透明节点平面交切与
Phong 光照 3D 等值面，再叠加矢量棱线、坐标轴三元组与面板标注。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def _resolve_colors():
    """Default: exact Nature reference colors. Hooked for theme recolor testing."""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_custom or cmap_name:
        pal = get_palette("auto")
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            c_pos = np.array(cm(0.85)[:3], dtype=np.float64)
            c_neg = np.array(cm(0.22)[:3], dtype=np.float64)
            c_plane = np.array(cm(0.55)[:3], dtype=np.float64)
            c_arrow_hi = np.array(cm(0.10)[:3], dtype=np.float64)
        else:
            c_pos = _hex_to_rgb(pal[0])
            c_neg = _hex_to_rgb(pal[1])
            c_plane = _hex_to_rgb(pal[2 % len(pal)])
            c_arrow_hi = _hex_to_rgb(pal[3 % len(pal)])
        if use_custom:
            c_pos = _hex_to_rgb(pal[0])
            c_neg = _hex_to_rgb(pal[1 % len(pal)])
            c_plane = _hex_to_rgb(pal[2 % len(pal)])
            c_arrow_hi = _hex_to_rgb(pal[3 % len(pal)])
        return dict(
            pos=c_pos,
            neg=c_neg,
            plane=c_plane,
            plane_alpha_v=0.34,
            plane_alpha_h=0.30,
            arrow_hi=c_arrow_hi,
            arrow_dark=np.array([0.05, 0.05, 0.06]),
            edge=np.array([0.08, 0.08, 0.09]),
            edge_back=np.array([0.28, 0.28, 0.30]),
            bg=np.array([1.0, 1.0, 1.0]),
        )

    return dict(
        pos=_hex_to_rgb("#B04741"),        # brick red / coral-terracotta (Nature matte)
        neg=_hex_to_rgb("#4B878F"),        # muted teal / cyan
        plane=_hex_to_rgb("#885F77"),      # translucent dusty mauve / plum
        plane_alpha_v=0.28,
        plane_alpha_h=0.22,
        arrow_hi=_hex_to_rgb("#2C2273"),   # deep indigo-navy arrow
        arrow_dark=_hex_to_rgb("#070709"), # solid black arrows
        edge=_hex_to_rgb("#0A0A0C"),
        edge_back=_hex_to_rgb("#2E272F"),
        bg=np.array([1.0, 1.0, 1.0]),
    )


class Camera:
    """Exact pinhole perspective camera looking at origin (0, 0, 0)."""

    def __init__(self, azim_deg=-80.0, elev_deg=23.5, dist=8.2, f=1.0,
                 img_w=1212, img_h=904, cx=666.0, cy=452.0, scale=285.0):
        az = np.deg2rad(azim_deg)
        el = np.deg2rad(elev_deg)
        # Camera position in world coords
        self.eye = dist * np.array([
            np.cos(el) * np.cos(az),
            np.cos(el) * np.sin(az),
            np.sin(el),
        ])
        fwd = -self.eye / np.linalg.norm(self.eye)
        world_up = np.array([0.0, 0.0, 1.0])
        right = np.cross(fwd, world_up)
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        up /= np.linalg.norm(up)

        self.right = right
        self.up = up
        self.fwd = fwd
        self.dist = dist
        self.f = f
        self.img_w = img_w
        self.img_h = img_h
        self.cx = cx
        self.cy = cy
        self.scale = scale

    def world_to_cam(self, pts: np.ndarray):
        """pts: (..., 3) -> (xc, yc, zc) where zc > 0 is forward depth."""
        d = pts - self.eye
        xc = d @ self.right
        yc = d @ self.up
        zc = d @ self.fwd
        return xc, yc, zc

    def project(self, pts: np.ndarray):
        """Returns pixel (px, py) and depth zc."""
        xc, yc, zc = self.world_to_cam(pts)
        factor = (self.dist * self.f) / np.maximum(zc, 1e-4)
        px = self.cx + xc * factor * self.scale
        py = self.cy - yc * factor * self.scale
        return px, py, zc

    def pixel_rays(self):
        """For each pixel (H, W), return camera-space ray direction (unit) in world coords."""
        xs = (np.arange(self.img_w, dtype=np.float64) + 0.5 - self.cx) / (self.scale * self.dist * self.f)
        ys = -(np.arange(self.img_h, dtype=np.float64) + 0.5 - self.cy) / (self.scale * self.dist * self.f)
        gx, gy = np.meshgrid(xs, ys)
        # ray_world = right * gx + up * gy + fwd
        rd = (
            gx[..., None] * self.right[None, None, :]
            + gy[..., None] * self.up[None, None, :]
            + self.fwd[None, None, :]
        )
        norm = np.linalg.norm(rd, axis=-1, keepdims=True)
        return rd / norm


def _build_fermi_surface(n_u=140, n_phi=216, h_surf=0.58, phi0_deg=-90.0):
    """
    Build a high-resolution parametric 3D slender fluted hourglass surface with
    exact 3-fold rotational + horizontal mirror-flip polarization sign:
      sign(z, phi) = sign(z * cos(3 * (phi - phi0)))
    """
    phi0 = np.deg2rad(phi0_deg)
    us = np.linspace(-1.0, 1.0, n_u)
    phis = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)

    # Slender sculpted hourglass profile matching Nature g-wave Fermi surface
    au = np.abs(us)
    cap = np.sqrt(np.clip(1.0 - au ** 5.8, 0.0, 1.0))
    # Sharp flared shoulders around |u| = 0.72, slender concave waist around |u| = 0.25
    shoulder = 0.145 * np.exp(-((au - 0.72) / 0.20) ** 2)
    upper_taper = 0.032 * np.exp(-((au - 0.86) / 0.11) ** 2)
    waist_collar = 0.036 * np.exp(-(au / 0.085) ** 2)
    waist_dip = -0.028 * np.exp(-((au - 0.20) / 0.10) ** 2)
    base_r = (0.112 + shoulder + upper_taper + waist_collar + waist_dip) * cap

    U, PHI = np.meshgrid(us, phis, indexing="ij")
    R_env = np.broadcast_to(base_r[:, None], U.shape).copy()

    dphi = PHI - phi0
    c3 = np.cos(3.0 * dphi)
    c6 = np.cos(6.0 * dphi)
    sign_u = np.tanh(U * 16.0)
    # Crisp chiseled 6-petal fluted blades with subtle angular wing peaks
    flute_depth = 0.34 + 0.22 * np.exp(-((np.abs(U) - 0.70) / 0.24) ** 2)
    ridge = np.abs(c3) ** 0.88
    wing_asym = 1.0 - 0.15 * (c3 * sign_u) * np.exp(-((np.abs(U) - 0.68) / 0.28) ** 2)
    # Distinct small stepped equatorial pinch & notch right at z=0
    eq_pinch = 1.0 - 0.18 * (1.0 - np.abs(c3)) * np.exp(-(U / 0.10) ** 2)
    collar_bump = 0.018 * c6 * np.exp(-(U / 0.07) ** 2)

    R = R_env * ((1.0 - flute_depth) + flute_depth * (0.24 + 1.04 * ridge)) * wing_asym * eq_pinch + collar_bump
    R[0, :] = 0.0
    R[-1, :] = 0.0

    # Slightly sculpted crown cap
    Z = h_surf * np.sign(U) * (np.abs(U) ** 0.90)
    X = R * np.cos(PHI)
    Y = R * np.sin(PHI)

    verts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)

    # Polarization sign per vertex (+1 -> brick red, -1 -> teal)
    pol_val = U * c3
    vert_pol = pol_val.reshape(-1)

    # Triangle connectivity
    faces = []
    for i in range(n_u - 1):
        row0 = i * n_phi
        row1 = (i + 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            a = row0 + j
            b = row0 + jn
            c = row1 + jn
            d = row1 + j
            if i > 0:
                faces.append((a, b, c))
            if i < n_u - 2:
                faces.append((a, c, d))
    faces = np.array(faces, dtype=np.int32)

    # Compute smooth vertex normals
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    vn = np.zeros_like(verts)
    np.add.at(vn, faces[:, 0], fn)
    np.add.at(vn, faces[:, 1], fn)
    np.add.at(vn, faces[:, 2], fn)
    # Force pole normals strictly vertical
    vn[:n_phi] = np.array([0.0, 0.0, -1.0])
    vn[-n_phi:] = np.array([0.0, 0.0, 1.0])
    nrm = np.linalg.norm(vn, axis=-1, keepdims=True)
    vn = vn / np.maximum(nrm, 1e-9)

    return verts, faces, vn, vert_pol


def _rasterize_mesh_zbuf(cam: Camera, verts, faces, vn, vert_pol, colors,
                         zbuf, color_buf, alpha_buf):
    """Vectorized per-triangle bounding-box barycentric rasterizer with Phong shading."""
    px, py, zc = cam.project(verts)

    # Lighting directions (in world space, aligned with camera top-left key + soft fill)
    l_key = -0.38 * cam.right + 0.62 * cam.up - 0.68 * cam.fwd
    l_key /= np.linalg.norm(l_key)
    l_fill = 0.65 * cam.right + 0.12 * cam.up - 0.75 * cam.fwd
    l_fill /= np.linalg.norm(l_fill)
    l_rim = 0.05 * cam.right + 0.70 * cam.up + 0.71 * cam.fwd
    l_rim /= np.linalg.norm(l_rim)
    view_dir = -cam.fwd

    h, w = zbuf.shape
    c_pos = colors["pos"]
    c_neg = colors["neg"]

    # Back-face / depth-cull check not strictly needed since zbuf handles it,
    # but flip normals toward camera for safety on thin seams.
    ndotv = vn @ view_dir
    vn_oriented = np.where(ndotv[:, None] < 0, -vn, vn)

    # Precompute smooth matte-satin Phong shading factor at vertices
    diff1 = np.clip(vn_oriented @ l_key, 0.0, 1.0)
    diff2 = np.clip(vn_oriented @ l_fill, 0.0, 1.0)
    half1 = l_key + view_dir
    half1 /= np.linalg.norm(half1)
    spec1 = np.clip(vn_oriented @ half1, 0.0, 1.0) ** 14.0
    wrap = np.clip((vn_oriented @ l_key + 0.40) / 1.40, 0.0, 1.0)
    rim = (1.0 - np.clip(np.abs(vn_oriented @ view_dir), 0.0, 1.0)) ** 3.4

    shade = 0.30 + 0.50 * diff1 + 0.20 * diff2 + 0.14 * wrap
    spec = 0.09 * spec1
    rim_v = 0.05 * rim

    f_x = px[faces]
    f_y = py[faces]
    f_z = zc[faces]

    # Signed area in pixels for bounding & culling
    x0, x1, x2 = f_x[:, 0], f_x[:, 1], f_x[:, 2]
    y0, y1, y2 = f_y[:, 0], f_y[:, 1], f_y[:, 2]
    z0, z1, z2 = f_z[:, 0], f_z[:, 1], f_z[:, 2]

    area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)

    # Compute base face polarity (crisp transition right on nodal planes!)
    p0 = vert_pol[faces[:, 0]]
    p1 = vert_pol[faces[:, 1]]
    p2 = vert_pol[faces[:, 2]]
    s0, s1, s2 = shade[faces[:, 0]], shade[faces[:, 1]], shade[faces[:, 2]]
    sp0, sp1, sp2 = spec[faces[:, 0]], spec[faces[:, 1]], spec[faces[:, 2]]
    rm0, rm1, rm2 = rim_v[faces[:, 0]], rim_v[faces[:, 1]], rim_v[faces[:, 2]]

    valid_idx = np.where(np.abs(area) > 1e-4)[0]
    for fi in valid_idx:
        ar = area[fi]
        ax0, ax1, ax2 = x0[fi], x1[fi], x2[fi]
        ay0, ay1, ay2 = y0[fi], y1[fi], y2[fi]
        minx = max(0, int(np.floor(min(ax0, ax1, ax2))))
        maxx = min(w - 1, int(np.ceil(max(ax0, ax1, ax2))))
        miny = max(0, int(np.floor(min(ay0, ay1, ay2))))
        maxy = min(h - 1, int(np.ceil(max(ay0, ay1, ay2))))
        if minx > maxx or miny > maxy:
            continue

        xs = np.arange(minx, maxx + 1, dtype=np.float64)[None, :] + 0.5
        ys = np.arange(miny, maxy + 1, dtype=np.float64)[:, None] + 0.5

        w0 = ((ax1 - xs) * (ay2 - ys) - (ay1 - ys) * (ax2 - xs)) / ar
        w1 = ((ax2 - xs) * (ay0 - ys) - (ay2 - ys) * (ax0 - xs)) / ar
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        # Perspective-correct-ish linear depth (very accurate at d=8.2)
        zz = w0 * z0[fi] + w1 * z1[fi] + w2 * z2[fi]
        zb_sub = zbuf[miny:maxy + 1, minx:maxx + 1]
        mask = inside & (zz < zb_sub)
        if not np.any(mask):
            continue

        zb_sub[mask] = zz[mask]
        mw0, mw1, mw2 = w0[mask], w1[mask], w2[mask]

        # Crisp nodal-plane color boundary with tiny anti-aliased blend
        pv = mw0 * p0[fi] + mw1 * p1[fi] + mw2 * p2[fi]
        t_col = np.clip(0.5 + pv * 260.0, 0.0, 1.0)[:, None]
        base = c_neg[None, :] * (1.0 - t_col) + c_pos[None, :] * t_col

        sh = (mw0 * s0[fi] + mw1 * s1[fi] + mw2 * s2[fi])[:, None]
        sp = (mw0 * sp0[fi] + mw1 * sp1[fi] + mw2 * sp2[fi])[:, None]
        rm = (mw0 * rm0[fi] + mw1 * rm1[fi] + mw2 * rm2[fi])[:, None]

        # Rich tinted shadow + cool-warm satin highlight
        shaded = np.clip(base * sh + sp * np.array([1.0, 0.97, 0.96]) + rm * (base * 0.5 + 0.5), 0.0, 1.0)
        cb_sub = color_buf[miny:maxy + 1, minx:maxx + 1]
        ab_sub = alpha_buf[miny:maxy + 1, minx:maxx + 1]
        cb_sub[mask] = shaded
        ab_sub[mask] = 1.0


def _build_arrow_mesh(start, end, r_shaft=0.024, r_head=0.056, head_len=0.145, n_seg=24):
    """Build 3D cylinder shaft + conical arrowhead triangles."""
    p0 = np.asarray(start, dtype=np.float64)
    p1 = np.asarray(end, dtype=np.float64)
    v = p1 - p0
    length = np.linalg.norm(v)
    axis = v / length
    neck = p1 - axis * head_len

    ref = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(axis, ref)
    u /= np.linalg.norm(u)
    w = np.cross(axis, u)

    ang = np.linspace(0.0, 2.0 * np.pi, n_seg, endpoint=False)
    circ = np.cos(ang)[:, None] * u[None, :] + np.sin(ang)[:, None] * w[None, :]

    verts = []
    vnorms = []
    faces = []

    # Shaft rings: 0..n_seg-1 at p0, n_seg..2*n_seg-1 at neck
    for ring_p in (p0, neck):
        verts.append(ring_p[None, :] + r_shaft * circ)
        vnorms.append(circ)
    # Cone base ring (with back cap & cone slope normal)
    cone_n = circ + (r_head / head_len) * axis[None, :]
    cone_n /= np.linalg.norm(cone_n, axis=-1, keepdims=True)
    verts.append(neck[None, :] + r_head * circ)
    vnorms.append(cone_n)
    # Cone cap ring (normal = -axis)
    verts.append(neck[None, :] + r_head * circ)
    vnorms.append(np.broadcast_to(-axis[None, :], circ.shape))
    # Tip vertex
    verts.append(p1[None, :])
    vnorms.append(axis[None, :])
    # Neck center for cap
    verts.append(neck[None, :])
    vnorms.append(-axis[None, :])

    verts = np.vstack(verts)
    vnorms = np.vstack(vnorms)
    tip_i = 4 * n_seg
    cap_c = 4 * n_seg + 1

    for j in range(n_seg):
        jn = (j + 1) % n_seg
        # shaft
        faces.append((j, jn, n_seg + jn))
        faces.append((j, n_seg + jn, n_seg + j))
        # cone side
        faces.append((2 * n_seg + j, 2 * n_seg + jn, tip_i))
        # cone back cap
        faces.append((3 * n_seg + jn, 3 * n_seg + j, cap_c))

    return verts, np.array(faces, dtype=np.int32), vnorms


def _rasterize_arrow(cam: Camera, start, end, arrow_color, zbuf, color_buf, alpha_buf,
                     r_shaft=0.023, r_head=0.056, head_len=0.145):
    verts, faces, vn = _build_arrow_mesh(start, end, r_shaft, r_head, head_len)
    colors = {"pos": arrow_color, "neg": arrow_color}
    vert_pol = np.ones(len(verts))
    _rasterize_mesh_zbuf(cam, verts, faces, vn, vert_pol, colors, zbuf, color_buf, alpha_buf)


def _ray_quad_hit(ro, rd, corners):
    """
    Intersect rays (H, W, 3) with a planar parallelogram defined by corners [c0, c1, c2, c3]
    in CCW order. Returns hit distance t (inf where no hit).
    """
    c0, c1, c3 = corners[0], corners[1], corners[3]
    e1 = c1 - c0
    e2 = c3 - c0
    n = np.cross(e1, e2)
    denom = rd @ n
    valid = np.abs(denom) > 1e-6
    t = np.full(rd.shape[:2], np.inf, dtype=np.float64)
    t_num = float(np.dot(c0 - ro, n))
    t_cand = np.where(valid, t_num / np.where(valid, denom, 1.0), np.inf)
    hit_mask = (t_cand > 0.0) & np.isfinite(t_cand)
    if not np.any(hit_mask):
        return t

    p = ro[None, :] + t_cand[hit_mask, None] * rd[hit_mask] - c0[None, :]
    d11 = float(np.dot(e1, e1))
    d12 = float(np.dot(e1, e2))
    d22 = float(np.dot(e2, e2))
    inv_det = 1.0 / (d11 * d22 - d12 * d12)
    dp1 = p @ e1
    dp2 = p @ e2
    u = (d22 * dp1 - d12 * dp2) * inv_det
    v = (d11 * dp2 - d12 * dp1) * inv_det
    in_quad = (u >= 0.0) & (u <= 1.0) & (v >= 0.0) & (v <= 1.0)
    idx_y, idx_x = np.where(hit_mask)
    t[idx_y[in_quad], idx_x[in_quad]] = t_cand[idx_y[in_quad], idx_x[in_quad]]
    return t


def _render_scene(cam: Camera, colors, hex_verts_top, hex_verts_bot, r_hex, h_hex):
    """
    Full exact z-buffered scene render:
    1) Opaque 3D fluted hourglass surface + 4 solid 3D vector arrows
    2) Exact per-pixel depth-sorted alpha compositing of 4 semi-transparent mirror planes
       cutting cleanly through both the surface and arrows!
    """
    h, w = cam.img_h, cam.img_w
    zbuf = np.full((h, w), np.inf, dtype=np.float64)
    color_buf = np.ones((h, w, 3), dtype=np.float64)
    alpha_buf = np.zeros((h, w), dtype=np.float64)

    # 1) Opaque sculpted 3D surface
    verts, faces, vn, vert_pol = _build_fermi_surface(
        n_u=144, n_phi=216, h_surf=0.58, phi0_deg=-90.0
    )
    _rasterize_mesh_zbuf(cam, verts, faces, vn, vert_pol, colors, zbuf, color_buf, alpha_buf)

    # 2) 4 sleek solid 3D arrows emanating from the central waist
    # (1) deep indigo/navy arrow pointing left-slightly-down
    _rasterize_arrow(
        cam,
        start=np.array([-0.10, -0.02, 0.02]),
        end=np.array([-1.06, -0.08, -0.01]),
        arrow_color=colors["arrow_hi"],
        zbuf=zbuf, color_buf=color_buf, alpha_buf=alpha_buf,
        r_shaft=0.017, r_head=0.044, head_len=0.115,
    )
    # (2) black arrow pointing front-left-down
    _rasterize_arrow(
        cam,
        start=np.array([-0.09, -0.08, -0.01]),
        end=np.array([-1.06, -0.52, -0.15]),
        arrow_color=colors["arrow_dark"],
        zbuf=zbuf, color_buf=color_buf, alpha_buf=alpha_buf,
        r_shaft=0.017, r_head=0.044, head_len=0.115,
    )
    # (3) black arrow pointing right-down (upper right)
    _rasterize_arrow(
        cam,
        start=np.array([0.08, -0.06, -0.01]),
        end=np.array([0.52, -0.46, -0.22]),
        arrow_color=colors["arrow_dark"],
        zbuf=zbuf, color_buf=color_buf, alpha_buf=alpha_buf,
        r_shaft=0.016, r_head=0.042, head_len=0.110,
    )
    # (4) black arrow pointing right-down (lower right)
    _rasterize_arrow(
        cam,
        start=np.array([0.08, -0.09, -0.02]),
        end=np.array([0.50, -0.54, -0.39]),
        arrow_color=colors["arrow_dark"],
        zbuf=zbuf, color_buf=color_buf, alpha_buf=alpha_buf,
        r_shaft=0.016, r_head=0.042, head_len=0.110,
    )

    # Convert zbuf (zc along camera fwd) to ray distance t_opaque
    rd = cam.pixel_rays()
    cos_theta = rd @ cam.fwd
    t_opaque = np.where(np.isfinite(zbuf), zbuf / np.maximum(cos_theta, 1e-6), np.inf)

    # 3) Define 4 semi-transparent mirror planes
    planes = []
    # 3 vertical mirror planes passing through opposite hexagon vertices
    for ang_deg, wp, hp, alpha_v, shade_tint in [
        (0.0, 1.13 * r_hex, 1.14 * h_hex, colors["plane_alpha_v"] * 0.94, 1.00),
        (60.0, 1.07 * r_hex, 1.38 * h_hex, colors["plane_alpha_v"] * 1.04, 0.93),
        (120.0, 1.07 * r_hex, 1.38 * h_hex, colors["plane_alpha_v"] * 1.04, 0.96),
    ]:
        a = np.deg2rad(ang_deg)
        d = np.array([np.cos(a), np.sin(a), 0.0])
        z_vec = np.array([0.0, 0.0, 1.0])
        quad = np.array([
            -wp * d - hp * z_vec,
            wp * d - hp * z_vec,
            wp * d + hp * z_vec,
            -wp * d + hp * z_vec,
        ])
        col = np.clip(colors["plane"] * shade_tint, 0.0, 1.0)
        planes.append((quad, col, alpha_v))

    # 1 horizontal mirror plane (z = 0), wide tilted diamond matching reference
    hs_x = 1.54 * r_hex
    hs_y = 1.16 * r_hex
    rot = np.deg2rad(-28.0)
    ux = np.array([np.cos(rot), np.sin(rot), 0.0])
    uy = np.array([-np.sin(rot), np.cos(rot), 0.0])
    h_quad = np.array([
        -hs_x * ux - hs_y * uy,
        hs_x * ux - hs_y * uy,
        hs_x * ux + hs_y * uy,
        -hs_x * ux + hs_y * uy,
    ])
    h_col = np.clip(colors["plane"] * 1.06 + 0.05, 0.0, 1.0)
    planes.append((h_quad, h_col, colors["plane_alpha_h"]))

    # Compute exact per-pixel ray intersections with all 4 planes
    plane_ts = np.stack([_ray_quad_hit(cam.eye, rd, q) for q, _, _ in planes], axis=-1)
    plane_cols = np.array([c for _, c, _ in planes], dtype=np.float64)
    plane_alphas = np.array([a for _, _, a in planes], dtype=np.float64)

    # Sort hits per pixel by distance ascending (front-to-back compositing!)
    order = np.argsort(plane_ts, axis=-1)
    n_planes = len(planes)

    # Split planes into: in front of opaque object (t < t_opaque) vs behind (t >= t_opaque)
    # Using exact front-to-back "over" compositing so translucent planes cut straight through!
    out_rgb = np.zeros((h, w, 3), dtype=np.float64)
    trans = np.ones((h, w), dtype=np.float64)  # remaining transmittance

    row_idx = np.arange(h)[:, None]
    col_idx = np.arange(w)[None, :]
    opaque_done = np.zeros((h, w), dtype=bool)

    for k in range(n_planes):
        pi = order[:, :, k]
        tk = plane_ts[row_idx, col_idx, pi]
        hit = np.isfinite(tk)

        # If opaque object is closer than this plane hit, composite opaque surface first
        do_op = (~opaque_done) & (t_opaque <= tk) & np.isfinite(t_opaque)
        if np.any(do_op):
            out_rgb[do_op] += trans[do_op, None] * color_buf[do_op]
            trans[do_op] = 0.0
            opaque_done[do_op] = True

        # Now composite this translucent plane where hit and still visible
        do_pl = hit & (trans > 1e-4)
        if np.any(do_pl):
            p_a = plane_alphas[pi[do_pl]]
            p_c = plane_cols[pi[do_pl]]
            out_rgb[do_pl] += (trans[do_pl] * p_a)[:, None] * p_c
            trans[do_pl] *= (1.0 - p_a)

    # Any remaining opaque pixels behind all plane hits
    do_op_rem = (~opaque_done) & np.isfinite(t_opaque)
    if np.any(do_op_rem):
        out_rgb[do_op_rem] += trans[do_op_rem, None] * color_buf[do_op_rem]
        trans[do_op_rem] = 0.0

    # Composite white background
    out_rgb += trans[:, :, None] * colors["bg"][None, None, :]
    return np.clip(out_rgb, 0.0, 1.0)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact reference aspect ratio 606 x 452 (AR = 1.3407)
    ref_w, ref_h = 606, 452
    ss = 2  # 2x supersampling -> 1212 x 904 for razor-smooth anti-aliased edges
    img_w, img_h = ref_w * ss, ref_h * ss

    cam = Camera(
        azim_deg=-80.5,
        elev_deg=21.8,
        dist=8.6,
        f=1.0,
        img_w=img_w,
        img_h=img_h,
        cx=333.0 * ss,
        cy=226.0 * ss,
        scale=141.0 * ss,
    )

    # Hexagonal prism geometry (vertices at 0, 60, 120, 180, 240, 300 deg)
    r_hex = 1.0
    h_hex = 0.72
    angs = np.deg2rad(np.arange(6) * 60.0)
    hex_top = np.stack([r_hex * np.cos(angs), r_hex * np.sin(angs), np.full(6, h_hex)], axis=-1)
    hex_bot = np.stack([r_hex * np.cos(angs), r_hex * np.sin(angs), np.full(6, -h_hex)], axis=-1)

    rgb_hi = _render_scene(cam, colors, hex_top, hex_bot, r_hex, h_hex)
    # 2x2 box-filter downsample for crisp anti-aliasing
    rgb = rgb_hi.reshape(ref_h, ss, ref_w, ss, 3).mean(axis=(1, 3))

    # Build figure with exact matching aspect ratio (6.06 x 4.52 in @ 240 dpi)
    fig = plt.figure(figsize=(ref_w / 100.0, ref_h / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, ref_w)
    ax.set_ylim(ref_h, 0)
    ax.set_axis_off()
    ax.imshow(rgb, extent=[0, ref_w, ref_h, 0], interpolation="bilinear", zorder=1)

    # Project hexagonal prism wireframe edges cleanly onto figure coordinates
    def proj_ref(pts):
        px, py, zc = cam.project(pts)
        return px / ss, py / ss, zc

    tx, ty, tz = proj_ref(hex_top)
    bx, by, bz = proj_ref(hex_bot)

    edges = []
    for k in range(6):
        kn = (k + 1) % 6
        # Top edge, bottom edge, vertical edge
        edges.append(((tx[k], ty[k]), (tx[kn], ty[kn]), 0.5 * (tz[k] + tz[kn])))
        edges.append(((bx[k], by[k]), (bx[kn], by[kn]), 0.5 * (bz[k] + bz[kn])))
        edges.append(((tx[k], ty[k]), (bx[k], by[k]), 0.5 * (tz[k] + bz[k])))

    # Sort back-to-front so back edges sit subtly softer behind translucent planes
    z_med = np.median([e[2] for e in edges])
    for (x0, y0), (x1, y1), zm in sorted(edges, key=lambda e: -e[2]):
        is_back = zm > z_med + 0.25
        ax.plot(
            [x0, x1], [y0, y1],
            color=colors["edge_back"] if is_back else colors["edge"],
            linewidth=0.62 if is_back else 0.88,
            alpha=0.58 if is_back else 0.94,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3 if is_back else 4,
        )

    # Bottom-left coordinate triad (c vertical up, a down-right, ab down-left)
    ox, oy = 133.5, 371.0
    triad_arrows = [
        ((ox, oy), (ox, 321.0)),          # c (straight up)
        ((ox, oy), (153.0, 392.0)),       # a (down-right)
        ((ox, oy), (74.0, 389.0)),        # ab (down-left)
    ]
    for p0, p1 in triad_arrows:
        arr = FancyArrowPatch(
            p0, p1,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            linewidth=1.18,
            color="#0A0A0C",
            mutation_scale=1.0,
            shrinkA=0,
            shrinkB=0,
            zorder=6,
        )
        ax.add_patch(arr)

    # Crisp italic triad labels matching reference placement
    ax.text(ox - 1.0, 305.0, "$c$", fontsize=15.0, ha="center", va="center", color="#0A0A0C", zorder=7)
    ax.text(159.5, 404.5, "$a$", fontsize=15.0, ha="center", va="center", color="#0A0A0C", zorder=7)
    ax.text(55.0, 391.5, "$ab$", fontsize=15.0, ha="center", va="center", color="#0A0A0C", zorder=7)

    # Bold panel label 'd' in top-left corner
    ax.text(
        82.0, 58.0, "d",
        fontsize=19.5, fontweight="bold",
        ha="center", va="center", color="#000000",
        zorder=8,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
