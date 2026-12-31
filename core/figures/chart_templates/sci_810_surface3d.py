# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection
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


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _mix_rgb(c1, c2, t):
    return np.clip((1.0 - t) * np.asarray(c1) + t * np.asarray(c2), 0.0, 1.0)


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env or cmap_env)
    if not recolor:
        return {
            "blue": _hex_to_rgb("#070EFF"),
            "red": _hex_to_rgb("#EB0808"),
            "purple": _hex_to_rgb("#9E2CE2"),
            "disk": _hex_to_rgb("#BC88E0"),
            "disk_edge": _hex_to_rgb("#5A168B"),
            "node": _hex_to_rgb("#7C7C82"),
            "cloud": _hex_to_rgb("#C6C3CA"),
            "axis_gray": _hex_to_rgb("#626268"),
            "alpha_text": "#1A2848",
            "black": _hex_to_rgb("#08080B"),
            "text": "#111115",
            "recolor": False,
        }
    pal = []
    if pal_env or cust_env:
        try:
            pal = list(get_palette("auto"))
        except Exception:
            pal = []
    if len(pal) < 4 and cmap_env:
        cm = plt.get_cmap(cmap_env)
        pal = [mcolors.to_hex(cm(v)) for v in (0.16, 0.84, 0.50, 0.34)]
    elif len(pal) < 4:
        cm = plt.get_cmap("viridis")
        pal = [mcolors.to_hex(cm(v)) for v in (0.18, 0.82, 0.52, 0.35)]
    c0, c1, c2, c3 = (_hex_to_rgb(pal[i % len(pal)]) for i in range(4))
    return {
        "blue": c0,
        "red": c1,
        "purple": c2,
        "disk": _mix_rgb(c2, np.ones(3), 0.30),
        "disk_edge": _mix_rgb(c2, np.zeros(3), 0.35),
        "node": _mix_rgb(_hex_to_rgb("#6E6E74"), c3, 0.25),
        "cloud": _mix_rgb(_hex_to_rgb("#D2CFD6"), c3, 0.48),
        "axis_gray": _mix_rgb(_hex_to_rgb("#525258"), c0, 0.22),
        "alpha_text": mcolors.to_hex(_mix_rgb(c0, np.zeros(3), 0.35)),
        "black": _hex_to_rgb("#0A0A0D"),
        "text": "#111115",
        "recolor": True,
    }


def _ortho_basis(axis):
    a = np.asarray(axis, dtype=float)
    n = np.linalg.norm(a)
    if n < 1e-12:
        return np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
    w = a / n
    ref = np.array([1.0, 0.0, 0.0]) if abs(w[0]) < 0.82 else np.array([0.0, 1.0, 0.0])
    u = np.cross(w, ref)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    return u, v, w


class Camera3D:
    def __init__(self, center_fig, scale, ar, azim_deg=48.0, elev_deg=34.0, roll_deg=0.0):
        self.cx, self.cy = float(center_fig[0]), float(center_fig[1])
        self.scale = float(scale)
        self.ar = float(ar)
        az = np.deg2rad(azim_deg)
        el = np.deg2rad(elev_deg)
        self.fwd = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        right0 = np.array([-np.sin(az), np.cos(az), 0.0])
        up0 = np.cross(self.fwd, right0)
        up0 /= np.linalg.norm(up0)
        rl = np.deg2rad(roll_deg)
        self.right = np.cos(rl) * right0 + np.sin(rl) * up0
        self.up = -np.sin(rl) * right0 + np.cos(rl) * up0

    def project(self, pts):
        p = np.asarray(pts, dtype=float)
        sx = p @ self.right
        sy = p @ self.up
        sz = p @ self.fwd
        fx = self.cx + sx * self.scale / self.ar
        fy = self.cy + sy * self.scale
        return fx, fy, sz


class MeshCollector:
    """Pure NumPy 3D triangle mesh collector with unified Phong shading & painter's sort."""

    def __init__(self, camera, light_dir=(-0.55, -0.35, 0.85)):
        self.cam = camera
        ld = np.asarray(light_dir, dtype=float)
        self.light_cam = ld / np.linalg.norm(ld)
        self.fill_cam = np.array([0.62, -0.42, 0.66])
        self.fill_cam /= np.linalg.norm(self.fill_cam)
        self.tri_verts = []
        self.tri_normals = []
        self.tri_colors = []
        self.tri_alphas = []
        self.tri_spec = []
        self.tri_shine = []
        self.tri_amb = []
        self.tri_fresnel = []
        self.tri_depth_bias = []

    def add_mesh(
        self,
        verts,
        faces,
        color,
        alpha=1.0,
        spec=0.32,
        shine=24.0,
        amb=0.34,
        fresnel=0.0,
        depth_bias=0.0,
    ):
        v = np.asarray(verts, dtype=float)
        f = np.asarray(faces, dtype=int)
        if f.size == 0:
            return
        tris = v[f]  # (M, 3, 3)
        e1 = tris[:, 1] - tris[:, 0]
        e2 = tris[:, 2] - tris[:, 0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        valid = ln[:, 0] > 1e-12
        tris = tris[valid]
        n = n[valid] / ln[valid]
        m = len(tris)
        if m == 0:
            return
        self.tri_verts.append(tris)
        self.tri_normals.append(n)
        col = np.asarray(color, dtype=float)
        if col.ndim == 1:
            col = np.broadcast_to(col[None, :], (m, 3)).copy()
        self.tri_colors.append(col)
        self.tri_alphas.append(np.full(m, float(alpha)))
        self.tri_spec.append(np.full(m, float(spec)))
        self.tri_shine.append(np.full(m, float(shine)))
        self.tri_amb.append(np.full(m, float(amb)))
        self.tri_fresnel.append(np.full(m, float(fresnel)))
        self.tri_depth_bias.append(np.full(m, float(depth_bias)))

    def add_sphere(self, center, radius, color, n_lat=14, n_lon=24, alpha=1.0, spec=0.48, shine=34.0, amb=0.30):
        c = np.asarray(center, dtype=float)
        thetas = np.linspace(0.0, np.pi, n_lat + 1)
        phis = np.linspace(0.0, 2.0 * np.pi, n_lon, endpoint=False)
        verts = []
        for th in thetas:
            st, ct = np.sin(th), np.cos(th)
            for ph in phis:
                verts.append(c + radius * np.array([st * np.cos(ph), st * np.sin(ph), ct]))
        verts = np.array(verts)
        faces = []
        for i in range(n_lat):
            for j in range(n_lon):
                jn = (j + 1) % n_lon
                p00 = i * n_lon + j
                p01 = i * n_lon + jn
                p10 = (i + 1) * n_lon + j
                p11 = (i + 1) * n_lon + jn
                if i > 0:
                    faces.append((p00, p10, p11))
                if i < n_lat - 1:
                    faces.append((p00, p11, p01))
        self.add_mesh(verts, faces, color, alpha=alpha, spec=spec, shine=shine, amb=amb)

    def add_lobed_cloud(self, center, radius, axis, color, n_lat=16, n_lon=32, alpha=0.44):
        """Translucent 4-lobed orbital cloud wrapping around a core sphere."""
        c = np.asarray(center, dtype=float)
        u, v, w = _ortho_basis(axis)
        thetas = np.linspace(0.0, np.pi, n_lat + 1)
        phis = np.linspace(0.0, 2.0 * np.pi, n_lon, endpoint=False)
        verts = []
        for th in thetas:
            st, ct = np.sin(th), np.cos(th)
            for ph in phis:
                lobe = 0.85 + 0.21 * (st ** 2) * (0.60 + 0.40 * np.cos(4.0 * ph + np.pi / 4.0))
                lobe *= (0.95 + 0.05 * (1.0 - abs(ct)))
                r = radius * lobe
                pt = c + r * (st * np.cos(ph) * u + st * np.sin(ph) * v + ct * 0.92 * w)
                verts.append(pt)
        verts = np.array(verts)
        faces = []
        for i in range(n_lat):
            for j in range(n_lon):
                jn = (j + 1) % n_lon
                p00 = i * n_lon + j
                p01 = i * n_lon + jn
                p10 = (i + 1) * n_lon + j
                p11 = (i + 1) * n_lon + jn
                if i > 0:
                    faces.append((p00, p10, p11))
                if i < n_lat - 1:
                    faces.append((p00, p11, p01))
        self.add_mesh(verts, faces, color, alpha=alpha, spec=0.42, shine=24.0, amb=0.70, fresnel=0.65)

    def add_cylinder(self, p0, p1, r0, r1, color, n_seg=18, n_len=1, cap0=True, cap1=True,
                     alpha=1.0, spec=0.28, shine=22.0, amb=0.32):
        p0 = np.asarray(p0, dtype=float)
        p1 = np.asarray(p1, dtype=float)
        d = p1 - p0
        if np.linalg.norm(d) < 1e-10:
            return
        u, v, w = _ortho_basis(d)
        phis = np.linspace(0.0, 2.0 * np.pi, n_seg, endpoint=False)
        cs, ss = np.cos(phis), np.sin(phis)
        verts = []
        for k in range(n_len + 1):
            t = k / n_len
            pc = (1.0 - t) * p0 + t * p1
            rr = (1.0 - t) * r0 + t * r1
            for j in range(n_seg):
                verts.append(pc + rr * (cs[j] * u + ss[j] * v))
        c0_idx = len(verts)
        verts.append(p0)
        c1_idx = len(verts)
        verts.append(p1)
        verts = np.array(verts)
        faces = []
        for k in range(n_len):
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                a = k * n_seg + j
                b = k * n_seg + jn
                c = (k + 1) * n_seg + j
                dd = (k + 1) * n_seg + jn
                if r0 > 1e-7 or k > 0:
                    faces.append((a, b, dd))
                if r1 > 1e-7 or k < n_len - 1:
                    faces.append((a, dd, c))
        if cap0 and r0 > 1e-7:
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                faces.append((c0_idx, jn, j))
        if cap1 and r1 > 1e-7:
            base = n_len * n_seg
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                faces.append((c1_idx, base + j, base + jn))
        self.add_mesh(verts, faces, color, alpha=alpha, spec=spec, shine=shine, amb=amb)

    def add_arrow(self, p0, p1, r_shaft, r_head, color, head_frac=0.34, n_seg=18, n_len=4,
                  spec=0.28, shine=22.0, amb=0.32):
        p0 = np.asarray(p0, dtype=float)
        p1 = np.asarray(p1, dtype=float)
        neck = p0 + (1.0 - head_frac) * (p1 - p0)
        self.add_cylinder(p0, neck, r_shaft, r_shaft, color, n_seg=n_seg, n_len=n_len,
                          cap0=True, cap1=False, spec=spec, shine=shine, amb=amb)
        self.add_cylinder(neck, p1, r_head, 0.0, color, n_seg=n_seg, n_len=1,
                          cap0=True, cap1=False, spec=spec * 1.15, shine=shine, amb=amb)

    def add_torus_arc(self, center, u, v, radius, ang0, ang1, r_tube, color, n_arc=48, n_tube=14,
                      closed=False, spec=0.25, shine=20.0, amb=0.28, depth_bias=0.0):
        c = np.asarray(center, dtype=float)
        u = np.asarray(u, dtype=float)
        v = np.asarray(v, dtype=float)
        w = np.cross(u, v)
        angs = np.linspace(ang0, ang1, n_arc, endpoint=not closed)
        ths = np.linspace(0.0, 2.0 * np.pi, n_tube, endpoint=False)
        verts = []
        for a in angs:
            er = np.cos(a) * u + np.sin(a) * v
            pc = c + radius * er
            for th in ths:
                verts.append(pc + r_tube * (np.cos(th) * er + np.sin(th) * w))
        verts = np.array(verts)
        faces = []
        n_rings = n_arc if closed else n_arc - 1
        for i in range(n_rings):
            inext = (i + 1) % n_arc
            for j in range(n_tube):
                jn = (j + 1) % n_tube
                p00 = i * n_tube + j
                p01 = i * n_tube + jn
                p10 = inext * n_tube + j
                p11 = inext * n_tube + jn
                faces.append((p00, p10, p11))
                faces.append((p00, p11, p01))
        self.add_mesh(verts, faces, color, spec=spec, shine=shine, amb=amb, depth_bias=depth_bias)

    def add_curved_arrow(self, center, u, v, radius, ang0, ang1, r_tube, r_head, head_rad_len, color,
                         n_arc=30, n_tube=12, spec=0.30, shine=20.0, amb=0.34):
        sgn = 1.0 if ang1 >= ang0 else -1.0
        a_neck = ang1 - sgn * head_rad_len
        self.add_torus_arc(center, u, v, radius, ang0, a_neck, r_tube, color,
                           n_arc=n_arc, n_tube=n_tube, closed=False, spec=spec, shine=shine, amb=amb)
        er_n = np.cos(a_neck) * u + np.sin(a_neck) * v
        er_e = np.cos(ang1) * u + np.sin(ang1) * v
        pn = center + radius * er_n
        pe = center + radius * er_e
        self.add_cylinder(pn, pe, r_head, 0.0, color, n_seg=14, n_len=1,
                          cap0=True, cap1=False, spec=spec, shine=shine, amb=amb)

    def add_disk(self, center, normal, radius, color, n_seg=64, alpha=0.32):
        c = np.asarray(center, dtype=float)
        u, v, _ = _ortho_basis(normal)
        angs = np.linspace(0.0, 2.0 * np.pi, n_seg, endpoint=False)
        verts = [c]
        for a in angs:
            verts.append(c + radius * (np.cos(a) * u + np.sin(a) * v))
        verts = np.array(verts)
        faces = [(0, 1 + i, 1 + (i + 1) % n_seg) for i in range(n_seg)]
        self.add_mesh(verts, faces, color, alpha=alpha, spec=0.0, shine=1.0, amb=0.95)

    def render(self, ax, zorder=3):
        if not self.tri_verts:
            return
        tris = np.concatenate(self.tri_verts, axis=0)
        norms = np.concatenate(self.tri_normals, axis=0)
        cols = np.concatenate(self.tri_colors, axis=0)
        alphas = np.concatenate(self.tri_alphas, axis=0)
        specs = np.concatenate(self.tri_spec, axis=0)
        shines = np.concatenate(self.tri_shine, axis=0)
        ambs = np.concatenate(self.tri_amb, axis=0)
        fresnels = np.concatenate(self.tri_fresnel, axis=0)
        dbias = np.concatenate(self.tri_depth_bias, axis=0)

        # Transform vertices and normals into camera frame
        fx, fy, sz = self.cam.project(tris)
        nx = norms @ self.cam.right
        ny = norms @ self.cam.up
        nz = norms @ self.cam.fwd
        n_cam = np.stack([nx, ny, nz], axis=-1)

        # Two-sided flip for translucent surfaces; backface cull only for opaque
        is_opaque = alphas >= 0.999
        flip = nz < 0
        # For translucent triangles flip normal toward viewer
        n_eff = n_cam.copy()
        n_eff[~is_opaque & flip] *= -1.0

        # Keep front-facing opaque triangles and all translucent triangles
        keep = (~is_opaque) | (nz >= -1e-4)
        fx, fy, sz = fx[keep], fy[keep], sz[keep]
        n_eff = n_eff[keep]
        cols = cols[keep]
        alphas = alphas[keep]
        specs = specs[keep]
        shines = shines[keep]
        ambs = ambs[keep]
        fresnels = fresnels[keep]
        is_opaque = is_opaque[keep]
        dbias = dbias[keep]

        # Camera-space Blinn-Phong lighting
        view = np.array([0.0, 0.0, 1.0])
        diff1 = np.clip(n_eff @ self.light_cam, 0.0, 1.0)
        diff2 = np.clip(n_eff @ self.fill_cam, 0.0, 1.0)
        hv = self.light_cam + view
        hv /= np.linalg.norm(hv)
        ndh = np.clip(n_eff @ hv, 0.0, 1.0)
        sp = specs * (ndh ** shines)

        shade = ambs + (1.0 - ambs) * (0.78 * diff1 + 0.24 * diff2)
        rgb = np.clip(cols * shade[:, None] + sp[:, None] * np.ones((1, 3)), 0.0, 1.0)

        # Soft Fresnel opacity lift for glossy translucent clouds
        ndv = np.clip(n_eff[:, 2], 0.0, 1.0)
        eff_alpha = alphas.copy()
        has_fr = fresnels > 0
        if np.any(has_fr):
            eff_alpha[has_fr] = np.clip(
                alphas[has_fr] * (0.52 + 0.62 * ((1.0 - ndv[has_fr]) ** 1.35)),
                0.14,
                0.64,
            )
            # Gentle silver-gray shading near silhouette (avoid harsh dark outlines)
            rim = ((1.0 - ndv[has_fr]) ** 2.4) * 0.07
            rgb[has_fr] = np.clip(rgb[has_fr] - rim[:, None], 0.0, 1.0)

        # Sort back-to-front by centroid depth
        depths = sz.mean(axis=1) + dbias
        order = np.argsort(depths)
        verts_2d = np.stack([fx, fy], axis=-1)[order]
        rgba = np.concatenate([rgb[order], eff_alpha[order, None]], axis=1)

        # Render in compact batches separating opaque (seam-free edge) vs translucent (no edge)
        op_sorted = is_opaque[order]
        n_tot = len(order)
        start = 0
        while start < n_tot:
            cur_op = op_sorted[start]
            end = start + 1
            while end < n_tot and op_sorted[end] == cur_op:
                end += 1
            if cur_op:
                pc = PolyCollection(
                    verts_2d[start:end],
                    facecolors=rgba[start:end],
                    edgecolors=rgba[start:end],
                    linewidths=0.35,
                    antialiased=True,
                    zorder=zorder,
                )
            else:
                pc = PolyCollection(
                    verts_2d[start:end],
                    facecolors=rgba[start:end],
                    edgecolors="none",
                    linewidths=0.0,
                    antialiased=True,
                    zorder=zorder,
                )
            ax.add_collection(pc)
            start = end


def _draw_line_3d(ax, cam, p0, p1, color="#111115", lw=1.3, ls="-", dashes=None, zorder=5, alpha=1.0):
    fx, fy, _ = cam.project(np.vstack([p0, p1]))
    kw = dict(color=color, linewidth=lw, linestyle=ls, zorder=zorder, alpha=alpha, solid_capstyle="round")
    if dashes is not None:
        kw["dashes"] = dashes
    ax.plot(fx, fy, **kw)


def _draw_triad(ax, cam, origin, length, labels, label_offsets, lw=1.45, zorder=8):
    axes = [np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])]
    fx0, fy0, _ = cam.project(origin)
    for vec, lab, (dx, dy) in zip(axes, labels, label_offsets):
        p1 = np.asarray(origin) + vec * length
        fx1, fy1, _ = cam.project(p1)
        ax.annotate(
            "",
            xy=(fx1, fy1),
            xytext=(fx0, fy0),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.52,head_width=0.28",
                color="#0A0A0D",
                lw=lw,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=zorder,
        )
        ax.text(
            fx1 + dx,
            fy1 + dy,
            lab,
            fontsize=19.0,
            color="#0A0A0D",
            ha="center",
            va="center",
            zorder=zorder + 1,
        )


def _build_panel_a_lattice(ax, ar, col):
    cam = Camera3D(center_fig=(0.212, 0.800), scale=0.118, ar=ar, azim_deg=48.0, elev_deg=34.0)
    mc = MeshCollector(cam, light_dir=(-0.55, -0.35, 0.85))

    # 4 x 2 lattice (4 along -x going up-right, 2 along y)
    xs = [1.72, 0.57, -0.57, -1.72]
    ys = [-0.56, 0.56]
    z_vec = np.array([0.0, 0.0, 1.0])

    # Dashed unit cell around front-left site (x=1.72, y=0.56)
    cx, cy = 1.72, 0.56
    hx, hy = 0.52, 0.52
    z_plane = -0.38
    corners = [
        np.array([cx - hx, cy - hy, z_plane]),
        np.array([cx + hx, cy - hy, z_plane]),
        np.array([cx + hx, cy + hy, z_plane]),
        np.array([cx - hx, cy + hy, z_plane]),
    ]
    for i in range(4):
        _draw_line_3d(ax, cam, corners[i], corners[(i + 1) % 4],
                      color="#1A1A1F", lw=1.2, ls="--", dashes=(5, 3), zorder=2)

    for xv in xs:
        for yv in ys:
            pos = np.array([xv, yv, 0.0])
            mc.add_sphere(pos, 0.21, col["node"], n_lat=14, n_lon=22, spec=0.55, shine=32.0, amb=0.34)
            mc.add_lobed_cloud(pos, 0.43, z_vec, col["cloud"], n_lat=16, n_lon=30, alpha=0.45)
            mc.add_arrow(
                pos - 0.52 * z_vec,
                pos + 0.90 * z_vec,
                r_shaft=0.068,
                r_head=0.192,
                head_frac=0.36,
                color=col["blue"],
                n_seg=18,
                n_len=6,
                spec=0.28,
                shine=22.0,
                amb=0.48,
            )

    mc.render(ax, zorder=4)

    # Coordinate triad x, y, z
    cam_tri = Camera3D(center_fig=(0.345, 0.692), scale=0.095, ar=ar, azim_deg=48.0, elev_deg=34.0)
    _draw_triad(
        ax,
        cam_tri,
        origin=(0.0, 0.0, 0.0),
        length=1.0,
        labels=["$x$", "$y$", "$z$"],
        label_offsets=[(-0.018, -0.014), (0.019, -0.013), (0.017, 0.010)],
        lw=1.75,
        zorder=8,
    )


def _build_panel_a_ring(ax, ar, col):
    cam = Camera3D(center_fig=(0.742, 0.798), scale=0.218, ar=ar, azim_deg=48.0, elev_deg=31.0)
    mc = MeshCollector(cam, light_dir=(-0.50, -0.35, 0.82))

    R = 1.0
    n_arrows = 88
    for i in range(n_arrows):
        th = 2.0 * np.pi * i / n_arrows
        base = np.array([R * np.cos(th), R * np.sin(th), -0.25])
        tip = np.array([R * np.cos(th), R * np.sin(th), 0.25])
        mc.add_arrow(
            base,
            tip,
            r_shaft=0.042,
            r_head=0.043,
            head_frac=0.05,
            color=col["blue"],
            n_seg=12,
            n_len=1,
            spec=0.22,
            shine=18.0,
            amb=0.45,
        )

    mc.render(ax, zorder=4)

    # Coordinate triad kx, ky, kz
    cam_tri = Camera3D(center_fig=(0.514, 0.694), scale=0.095, ar=ar, azim_deg=48.0, elev_deg=34.0)
    _draw_triad(
        ax,
        cam_tri,
        origin=(0.0, 0.0, 0.0),
        length=1.0,
        labels=["$k_x$", "$k_y$", "$k_z$"],
        label_offsets=[(-0.022, -0.014), (0.022, -0.013), (0.020, 0.010)],
        lw=1.75,
        zorder=8,
    )


def _build_panel_b_lattice(ax, ar, col):
    cam = Camera3D(center_fig=(0.275, 0.348), scale=0.118, ar=ar, azim_deg=48.0, elev_deg=34.0)
    mc = MeshCollector(cam, light_dir=(-0.55, -0.35, 0.85))

    # 4 columns along -x, 2 rows along y
    xs = [2.10, 0.70, -0.70, -2.10]
    ys = [-0.62, 0.62]

    # Spin directions (matching the helical / canted texture around the -x screw axis)
    def _dir(ang_deg):
        a = np.deg2rad(ang_deg)
        return np.array([0.0, np.sin(a), np.cos(a)])

    dirs_front = [_dir(0.0), _dir(112.0), _dir(180.0), _dir(-108.0)]
    dirs_back = [_dir(0.0), _dir(112.0), _dir(-6.0), _dir(-68.0)]

    # Dashed elongated unit cell enclosing the front row (y=+0.62) in a horizontal plane
    z_cell = -0.30
    x_min, x_max = -2.68, 2.68
    y_min, y_max = 0.08, 1.18
    rect = [
        np.array([x_min, y_min, z_cell]),
        np.array([x_max, y_min, z_cell]),
        np.array([x_max, y_max, z_cell]),
        np.array([x_min, y_max, z_cell]),
    ]
    for i in range(4):
        _draw_line_3d(ax, cam, rect[i], rect[(i + 1) % 4],
                      color="#1A1A1F", lw=1.2, ls="--", dashes=(5, 3), zorder=2)

    # Connector dashed line from front-left site to tail of red translation arrow
    p_tail_red = np.array([1.72, 1.78, -0.36])
    p_head_red = np.array([-1.68, 1.78, -0.36])
    _draw_line_3d(ax, cam, np.array([2.10, 0.62, -0.30]), p_tail_red,
                  color="#1F1F24", lw=1.1, ls=":", dashes=(2, 2.5), zorder=2)

    # Plot all 8 purple lattice sites
    for k, xv in enumerate(xs):
        for yv, dlist in [(ys[0], dirs_back), (ys[1], dirs_front)]:
            pos = np.array([xv, yv, 0.0])
            dv = dlist[k]
            mc.add_sphere(pos, 0.20, col["node"], n_lat=14, n_lon=22, spec=0.55, shine=32.0, amb=0.34)
            mc.add_lobed_cloud(pos, 0.42, dv, col["cloud"], n_lat=16, n_lon=30, alpha=0.43)
            mc.add_arrow(
                pos - 0.50 * dv,
                pos + 0.88 * dv,
                r_shaft=0.068,
                r_head=0.190,
                head_frac=0.36,
                color=col["purple"],
                n_seg=18,
                n_len=6,
                spec=0.28,
                shine=24.0,
                amb=0.50,
            )

    # Translucent purple rotation plane (in y-z plane at the 4th front site x=-2.10)
    disk_center = np.array([-2.10, 0.62, 0.0])
    disk_normal = np.array([-1.0, 0.0, 0.0])
    disk_r = 1.00
    mc.add_disk(disk_center, disk_normal, disk_r, col["disk"], n_seg=64, alpha=0.29)

    # Small curved purple rotation arrow on the upper-right rim of the dashed disk
    u_d = np.array([0.0, 1.0, 0.0])
    v_d = np.array([0.0, 0.0, 1.0])
    mc.add_curved_arrow(
        disk_center,
        u_d,
        v_d,
        radius=disk_r,
        ang0=np.deg2rad(68.0),
        ang1=np.deg2rad(20.0),
        r_tube=0.032,
        r_head=0.125,
        head_rad_len=np.deg2rad(22.0),
        color=col["purple"],
        n_arc=16,
        n_tube=10,
        spec=0.25,
        amb=0.48,
    )

    # Bold red translation arrow [C2perp || t1/2] / [T || t1/2]
    mc.add_arrow(
        p_tail_red,
        p_head_red,
        r_shaft=0.090,
        r_head=0.275,
        head_frac=0.23,
        color=col["red"],
        n_seg=22,
        n_len=2,
        spec=0.28,
        shine=24.0,
        amb=0.52,
    )

    # Gray alpha axis arrow emerging past the purple disk along -x
    p_a0 = np.array([-2.86, 0.62, 0.08])
    p_a1 = np.array([-3.92, 0.62, 0.08])
    mc.add_arrow(
        p_a0,
        p_a1,
        r_shaft=0.056,
        r_head=0.168,
        head_frac=0.33,
        color=col["axis_gray"],
        n_seg=18,
        n_len=2,
        spec=0.35,
        shine=26.0,
        amb=0.42,
    )

    mc.render(ax, zorder=4)

    # Dashed dark-purple circle outline around the translucent disk (drawn crisply in 2D)
    angs = np.linspace(0.0, 2.0 * np.pi, 90)
    ring_pts = np.array([disk_center + disk_r * (np.cos(a) * u_d + np.sin(a) * v_d) for a in angs])
    fx_r, fy_r, _ = cam.project(ring_pts)
    ax.plot(fx_r, fy_r, color=mcolors.to_hex(col["disk_edge"]), lw=2.0, ls="--", dashes=(5, 3), zorder=6)

    # Tiny circular rotation arrow loop around the gray alpha arrow shaft
    loop_c = 0.72 * p_a0 + 0.28 * p_a1
    loop_r = 0.24
    la = np.linspace(np.deg2rad(-40.0), np.deg2rad(250.0), 48)
    lpts = np.array([loop_c + loop_r * (np.cos(a) * u_d + np.sin(a) * v_d) for a in la])
    fxl, fyl, _ = cam.project(lpts)
    ax.plot(fxl, fyl, color=mcolors.to_hex(col["axis_gray"]), lw=1.6, zorder=7, solid_capstyle="round")
    ax.annotate(
        "",
        xy=(fxl[-1], fyl[-1]),
        xytext=(fxl[-4], fyl[-4]),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.35,head_width=0.20",
            color=mcolors.to_hex(col["axis_gray"]),
            lw=1.4,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=7,
    )

    # Label α beside the upper gray arrow
    fx_tip, fy_tip, _ = cam.project(p_a1)
    ax.text(fx_tip + 0.017, fy_tip - 0.006, r"$\boldsymbol{\alpha}$",
            fontsize=20.0, color=col["alpha_text"], ha="left", va="center", zorder=9)

    # Red symmetry labels beneath the red arrow
    ax.text(0.422, 0.098, "$[C_{2\\perp}\\ \\|\\ \\mathbf{t}_{1/2}]$\n$[\\mathcal{T}\\ \\|\\ \\mathbf{t}_{1/2}]$",
            fontsize=17.5, color=mcolors.to_hex(col["red"]), ha="center", va="center",
            linespacing=1.30, zorder=9)


def _build_panel_b_ring(ax, ar, col):
    cam = Camera3D(center_fig=(0.728, 0.254), scale=0.218, ar=ar, azim_deg=48.0, elev_deg=29.0)
    mc = MeshCollector(cam, light_dir=(-0.48, -0.35, 0.85))

    R = 1.0
    n_arrows = 88
    # Nodal plane is kx = 0 (along y axis); normal α points along -x.
    # +x (cos th > 0, lower-left side) -> BLUE; -x (cos th < 0, upper-right side) -> RED;
    # narrow band right across cos th = 0 -> BLACK, with smooth continuous tilt (no spiky corners).
    for i in range(n_arrows):
        th = 2.0 * np.pi * i / n_arrows
        cx_t, cy_t = np.cos(th), np.sin(th)
        er = np.array([cx_t, cy_t, 0.0])
        ez = np.array([0.0, 0.0, 1.0])
        center_pt = R * er

        # Smooth tilt from radial-down (blue side) through flat radial (black) to radial-up (red side)
        z_tilt = -0.52 * np.tanh(cx_t / 0.14)
        dv = 0.86 * er + z_tilt * ez
        dv /= np.linalg.norm(dv)

        if abs(cx_t) < 0.075:
            arrow_col = col["black"]
            amb_v = 0.20
        elif cx_t > 0:
            arrow_col = col["blue"]
            amb_v = 0.48
        else:
            arrow_col = col["red"]
            amb_v = 0.50

        mc.add_arrow(
            center_pt - 0.16 * dv,
            center_pt + 0.22 * dv,
            r_shaft=0.042,
            r_head=0.048,
            head_frac=0.14,
            color=arrow_col,
            n_seg=12,
            n_len=1,
            spec=0.25,
            shine=20.0,
            amb=amb_v,
        )

    # Smooth black nodal equator band hugging the inner edge of the red half
    mc.add_torus_arc(
        np.array([0.0, 0.0, -0.06]),
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        radius=R - 0.025,
        ang0=np.deg2rad(88.0),
        ang1=np.deg2rad(272.0),
        r_tube=0.042,
        color=col["black"],
        n_arc=48,
        n_tube=12,
        closed=False,
        spec=0.18,
        amb=0.16,
    )

    # Gray α axis arrow at the center pointing along -x (perpendicular to nodal line)
    p_a0 = np.array([0.28, 0.0, 0.0])
    p_a1 = np.array([-0.50, 0.0, 0.0])
    mc.add_arrow(
        p_a0,
        p_a1,
        r_shaft=0.032,
        r_head=0.105,
        head_frac=0.34,
        color=col["axis_gray"],
        n_seg=18,
        n_len=2,
        spec=0.36,
        shine=24.0,
        amb=0.44,
    )

    mc.render(ax, zorder=4)

    # Dashed black nodal-plane line cutting cleanly across the ring along y
    _draw_line_3d(
        ax,
        cam,
        np.array([0.0, -1.20, 0.0]),
        np.array([0.0, 1.32, 0.0]),
        color="#141418",
        lw=1.45,
        ls="--",
        dashes=(5, 3.5),
        zorder=8,
    )

    # α label near the ring's central arrow tip
    fx_a, fy_a, _ = cam.project(p_a1)
    ax.text(fx_a + 0.022, fy_a - 0.010, r"$\boldsymbol{\alpha}$",
            fontsize=20.0, color=col["alpha_text"], ha="left", va="center", zorder=9)

    # Chinese-localized label for Nodal plane -> 节面
    fx_n, fy_n, _ = cam.project(np.array([0.0, 1.34, 0.0]))
    ax.text(fx_n + 0.018, fy_n - 0.020, "节面",
            fontsize=19.0, color=col["text"], ha="left", va="top", zorder=9)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00810.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Reference dimensions: 1115 x 754 (AR = 1.4788)
    fig_w, fig_h = 11.15, 7.54
    ar = fig_w / fig_h

    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Tiny invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.scatter([0.001, 0.999], [0.001, 0.999], s=0.5, color="#FFFFFF", alpha=0.01, zorder=0)

    col = _resolve_colors()

    # Build all 4 3D sub-scenes
    _build_panel_a_lattice(ax, ar, col)
    _build_panel_a_ring(ax, ar, col)
    _build_panel_b_lattice(ax, ar, col)
    _build_panel_b_ring(ax, ar, col)

    # Panel labels a, b
    ax.text(0.040, 0.912, "a", fontsize=22, fontweight="bold", color=col["text"], ha="left", va="center", zorder=10)
    ax.text(0.040, 0.456, "b", fontsize=22, fontweight="bold", color=col["text"], ha="left", va="center", zorder=10)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
